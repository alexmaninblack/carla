#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Offline Git-tree and exact-file verification for retained source inputs.

All Git writes belong to a caller-owned temporary bare repository and index.
Captured modes retain POSIX permissions; Git trees encode executable status.
"""

import hashlib
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import tarfile
import zlib


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def file_digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def safe_relative(value):
    """Accept a canonical non-empty relative file path, without traversal."""
    path = PurePosixPath(value)
    if not value or path.is_absolute() or '..' in path.parts or str(path) != value or value == '.':
        raise ValueError('Unsafe relative path: ' + value)
    if '.git' in path.parts or '\0' in value:
        raise ValueError('Unsafe Git path')
    return value


def checked_archive(path, records, destination=None):
    """Check all members before restoring into a new, empty owned directory.

    Only regular members with exact names, sizes, modes and digests are valid.
    No tar extraction API, link following or overwrite of existing paths is used.
    """
    expected = {safe_relative(r['path']): r for r in records}
    if len(expected) != len(records):
        raise ValueError('Duplicate expected artifact')
    if destination is not None and Path(destination).exists():
        raise ValueError('Restore destination already exists')
    with tarfile.open(path, 'r:gz') as archive:
        members = archive.getmembers()
        if len(members) != len(expected) or {m.name for m in members} != set(expected):
            raise ValueError('Archive membership mismatch')
        for member in members:
            record = expected[member.name]
            if not member.isfile() or member.size != record['bytes'] or member.mode != int(record['mode'], 8):
                raise ValueError('Artifact type, size or mode mismatch: ' + member.name)
            if sha256(archive.extractfile(member).read()) != record['sha256']:
                raise ValueError('Artifact digest mismatch: ' + member.name)
        if destination is not None:
            destination = Path(destination)
            destination.mkdir(mode=0o700)
            for member in members:
                target = destination / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(archive.extractfile(member).read())
                target.chmod(member.mode)
            for relative, record in expected.items():
                target = destination / relative
                valid_mode = stat.S_IMODE(target.stat().st_mode) == int(record['mode'], 8)
                if file_digest(target) != record['sha256'] or not valid_mode:
                    raise ValueError('Restored artifact mismatch: ' + relative)
    return len(expected)


def captured_entries(tree):
    """Validate captured source bytes and reject unimplemented overlay semantics."""
    result = {}
    for node in tree['nodes']:
        attributes = node.get('xattrs', {})
        if any(name not in ('trusted.overlay.origin', 'trusted.overlay.impure',
                            'user.overlay.origin', 'user.overlay.impure') for name in attributes):
            raise ValueError('Unsupported overlay metadata: ' + node['path'])
        if node.get('whiteout') or ('specialMode' in node and not stat.S_ISDIR(node['specialMode'])):
            raise ValueError('Unsupported overlay special node: ' + node['path'])
        if 'specialMode' in node:
            continue
        path = safe_relative(node['relativePath'])
        if 'symlink' in node:
            result[path] = ('120000', os.fsencode(node['symlink']))
        elif 'text' in node:
            raw = node['text'].encode('utf-8')
            if len(raw) != node['bytes'] or sha256(raw) != node['sha256']:
                raise ValueError('Captured source digest mismatch: ' + path)
            mode = '100755' if int(node['mode'], 8) & 0o111 else '100644'
            result[path] = (mode, raw)
        elif 'omitted' not in node:
            raise ValueError('Source payload unavailable: ' + path)
    return result


class GitStore:
    """Create and replay source trees without worktree, author or owner writes."""

    def __init__(self, path):
        self.path = Path(path)
        subprocess.run(['git', 'init', '--bare', '--quiet', str(self.path)], check=True)
        self.env = dict(os.environ, GIT_INDEX_FILE=str(self.path / 'binding-index'),
                        GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        self.empty = self.command('mktree', input=b'').decode().strip()

    def command(self, *args, input=None):
        return subprocess.run(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                               '-c', 'gc.autoDetach=false', '-c', 'core.fsmonitor=false',
                               '-C', str(self.path), *args], input=input,
                              capture_output=True, check=True, env=self.env).stdout

    def import_bundle(self, path, name, commit):
        self.command('fetch', '--quiet', '--no-auto-maintenance', '--no-tags',
                     str(path), 'refs/heads/source:refs/archive/' + name)
        actual = self.command('rev-parse', 'refs/archive/' + name).decode().strip()
        if actual != commit:
            raise ValueError('Upstream bundle commit mismatch')

    def blob(self, raw):
        obj = b'blob ' + str(len(raw)).encode() + b'\0' + raw
        oid = hashlib.sha1(obj).hexdigest()
        path = self.path / 'objects' / oid[:2] / oid[2:]
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            with path.open('xb') as stream:
                stream.write(zlib.compress(obj))
        return oid

    def tree(self, base, entries, deleted=()):
        self.command('read-tree', base)
        changes = []
        for path in deleted:
            changes.append(b'0 ' + b'0' * 40 + b'\t' + os.fsencode(safe_relative(path)) + b'\0')
        for path, (mode, raw) in sorted(entries.items()):
            oid = self.blob(raw)
            changes.append(mode.encode() + b' ' + oid.encode() + b'\t' + os.fsencode(safe_relative(path)) + b'\0')
        if changes:
            self.command('update-index', '-z', '--index-info', input=b''.join(changes))
        return self.command('write-tree').decode().strip()

    def compose(self, components):
        self.command('read-tree', '--empty')
        for relative, tree in sorted(components.items()):
            self.command('read-tree', '-i', '--prefix=' + safe_relative(relative) + '/', tree)
        return self.command('write-tree').decode().strip()

    def patch(self, before, after):
        return self.command('diff-tree', '--no-commit-id', '--no-ext-diff', '--no-renames',
                            '--binary', '--full-index', '-p', before, after)

    def replay(self, before, patch):
        self.command('read-tree', before)
        if patch:
            self.command('apply', '--cached', '--whitespace=nowarn', '-', input=patch)
        return self.command('write-tree').decode().strip()

    def verify_entries(self, tree, entries):
        actual = {}
        for row in self.command('ls-tree', '-r', '-z', tree).split(b'\0'):
            if row:
                metadata, path = row.split(b'\t', 1)
                mode, _, oid = metadata.split()
                actual[os.fsdecode(path)] = (mode.decode(), oid.decode())
        for path, (mode, raw) in entries.items():
            if actual.get(path) != (mode, self.blob(raw)):
                raise ValueError('Source tree mismatch: ' + path)
