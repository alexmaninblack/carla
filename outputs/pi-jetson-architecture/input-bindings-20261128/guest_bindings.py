#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read exact AAOS inputs and unmounted native-source overlay metadata."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


ROOT = Path('/srv/sdv/workspaces/aosedge-domd-platform/20261112T200533Z')
SENSITIVE = re.compile(rb'-----BEGIN (?:[A-Z ]*PRIVATE KEY|CERTIFICATE)-----|'
                       rb'eyJ[\w-]{15,}\.[\w-]{15,}\.[\w-]{15,}')
READ_ALTERNATES = []


def parse_status(raw):
    """Decode porcelain v1 -z without stripping status spaces or path bytes."""
    parts = raw.split(b'\0')
    if raw and parts[-1] != b'':
        raise ValueError('Unterminated porcelain record')
    entries, index = [], 0
    while index < len(parts) and parts[index]:
        row = parts[index]
        if len(row) < 4 or row[2:3] != b' ':
            raise ValueError('Invalid porcelain record')
        entry = dict(status=row[:2].decode(), path=os.fsdecode(row[3:]))
        index += 1
        if 'R' in entry['status'] or 'C' in entry['status']:
            if index >= len(parts) or not parts[index]:
                raise ValueError('Missing rename/copy source')
            entry['previousPath'] = os.fsdecode(parts[index])
            index += 1
        entries.append(entry)
    return entries


def git(path, *args, check=False):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    if READ_ALTERNATES:
        env['GIT_ALTERNATE_OBJECT_DIRECTORIES'] = ':'.join(READ_ALTERNATES)
    result = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'gc.auto=0',
        '-c', 'safe.directory=' + str(path), '-C', str(path), *args],
        capture_output=True, env=env, timeout=90)
    if check and result.returncode:
        raise RuntimeError('Git read failed: ' + str(path) + ' ' + args[0])
    return result


def read_file(path, text=False, payload_hash=False):
    result = dict(path=str(path), exists=os.path.lexists(path))
    if not result['exists']:
        return result
    before = path.lstat()
    result.update(bytes=before.st_size, mode=oct(stat.S_IMODE(before.st_mode)),
                  mtimeNs=before.st_mtime_ns, inode=before.st_ino)
    if path.is_symlink():
        result['symlink'] = os.readlink(path)
        return result
    if not stat.S_ISREG(before.st_mode):
        result['specialMode'] = before.st_mode
        return result
    if not payload_hash and before.st_size > 2 * 1024**2:
        return result
    raw = path.read_bytes()
    if not payload_hash and SENSITIVE.search(raw):
        result['omitted'] = 'Sensitive content; no digest or payload retained'
        return result
    result['sha256'] = hashlib.sha256(raw).hexdigest()
    if text and b'\0' not in raw:
        try:
            result['text'] = raw.decode('utf-8')
        except UnicodeDecodeError:
            result['textOmitted'] = 'Non-UTF-8 source input'
    after = path.lstat()
    if (before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_ino, after.st_size, after.st_mtime_ns):
        raise RuntimeError('Input changed during read: ' + str(path))
    return result


def git_info(path):
    result = dict(path=str(path), exists=path.is_dir())
    if not path.is_dir():
        return result
    head = git(path, 'rev-parse', '--verify', 'HEAD')
    if head.returncode:
        result['headError'] = head.stderr.decode(errors='replace')[:500]
        return result
    result['head'] = head.stdout.decode().strip()
    for name in ('core.bare', 'core.worktree'):
        result[name] = git(path, 'config', '--get', name).stdout.decode().strip()
    objects = git(path, 'cat-file', '-t', 'HEAD')
    result['headObjectAvailable'] = objects.returncode == 0
    result['headObjectDiagnostic'] = objects.stderr.decode(errors='replace')[:1000]
    status_result = git(path, 'status', '--porcelain=v1', '--untracked-files=all', '-z')
    result['statusDiagnostic'] = status_result.stderr.decode(errors='replace')[:1000]
    result['status'] = parse_status(status_result.stdout) if status_result.returncode == 0 else []
    result['statusAvailable'] = status_result.returncode == 0
    result['changes'] = []
    for entry in result['status']:
        relative = Path(entry['path'])
        if relative.is_absolute() or '..' in relative.parts or '.git' in relative.parts:
            raise ValueError('Unsafe Git path')
        if any(p in ('__pycache__', 'build', 'generated', 'certificates',
                     'softhsm', 'private', 'credentials', 'keys') for p in relative.parts):
            continue
        result['changes'].append(dict(entry, file=read_file(path / relative, text=True)))
    return result


def tree(path):
    result = dict(path=str(path), exists=path.is_dir(), nodes=[])
    if not path.is_dir():
        return result
    for directory, names, files in os.walk(path, followlinks=False):
        names[:] = sorted(n for n in names if n not in (
            '.git', 'build', '__pycache__', 'certificates', 'softhsm', 'private', 'credentials'))
        parent = Path(directory)
        for node in [parent, *(parent / n for n in files),
                     *(parent / n for n in names if (parent / n).is_symlink())]:
            if node.name == '.git':
                continue
            meta = read_file(node, text=True)
            meta['relativePath'] = str(node.relative_to(path))
            meta['xattrs'] = {}
            for name in os.listxattr(node, follow_symlinks=False):
                if name.startswith(('trusted.overlay.', 'user.overlay.')):
                    meta['xattrs'][name] = os.getxattr(node, name, follow_symlinks=False).hex()
            if stat.S_ISCHR(node.lstat().st_mode):
                meta['whiteout'] = os.major(node.lstat().st_rdev) == os.minor(node.lstat().st_rdev) == 0
            result['nodes'].append(meta)
    return result


def main():
    global READ_ALTERNATES
    request = json.loads(sys.argv[1])
    result = dict(schema=1, operation='read-only source/input binding')
    if request['kind'] == 'aaos':
        result['artifacts'] = [read_file(Path(value), payload_hash=True)
                               for value in request['artifactPaths']]
        result['projects'] = [git_info(Path(value)) for value in request['gitPaths']]
        result['sourceInputs'] = [read_file(Path(value), text=True)
                                  for value in request.get('sourceInputs', [])]
        result['externalFileMetadata'] = [read_file(Path(value['path']))
                                          for value in request.get('exports', [])
                                          if value['kind'] == 'file']
    elif request['kind'] == 'export-index':
        result['exports'] = request.get('exports', [])
    elif request['kind'] in ('context', 'layer-context'):
        mirrors = []
        for directory in [ROOT / 'factory-wrynose-build/download-upper',
                          Path('/srv/sdv/workspaces/agl-rpi5-upstream/yocto/common_data/downloads')]:
            for pattern in ('git2/*aos_core_cpp*', 'git2/*aos_core_lib_cpp*'):
                mirrors.extend(p for p in directory.glob(pattern) if p.is_dir())
        READ_ALTERNATES = [str(p / 'objects') for p in mirrors if (p / 'objects').is_dir()]
        result['mirrorPaths'] = [str(p) for p in mirrors]
        result['objectAlternates'] = READ_ALTERNATES
        result['sourceBases'] = []
        packages = () if request['kind'] == 'layer-context' else ('aos-servicemanager', 'aos-communicationmanager')
        for package in packages:
            work = ROOT / 'factory-wrynose-build/build/tmp/work/cortexa76-poky-linux' / package / 'git'
            for relative in (package + '-git', 'service-update-deps/aos_core_lib_cpp', 'systemd-slot-component'):
                path = work / 'sources' / relative
                result['sourceBases'].append(dict(package=package, relative=relative,
                    git=git_info(path) if (path / '.git').exists() else None, tree=tree(path)))
        result['layers'] = []
        for value in request['layerPaths']:
            path = Path(value)
            if ROOT not in path.parents:
                raise ValueError('Layer outside retained source workspace')
            result['layers'].append(tree(path))
        result['parentStageFiles'] = []
        for value in request.get('parentStages', []):
            for path in sorted(Path(value).iterdir()):
                if path.is_file() and path.suffix in ('.sh', '.py', '.json', '.patch'):
                    result['parentStageFiles'].append(read_file(path, text=True))
    else:
        result['overlays'] = []
        for value in request['overlayPaths']:
            upper = Path(value)
            if ROOT not in upper.parents:
                raise ValueError('Overlay outside the retained source workspace')
            stage = upper.parents[2]
            item = dict(upper=tree(upper), stage=str(stage), stageFiles=[], gitMetadata=[])
            for source in sorted(stage.iterdir()):
                if source.is_file() and source.suffix in ('.sh', '.py', '.json', '.patch', '.hpp', '.cpp'):
                    item['stageFiles'].append(read_file(source, text=True))
            metadata = upper / '.git'
            if metadata.is_dir():
                for source in sorted(metadata.rglob('*')):
                    rel = source.relative_to(metadata)
                    if source.is_file() and source.name in ('HEAD', 'commondir', 'alternates'):
                        item['gitMetadata'].append(read_file(source, text=True))
                    elif source.is_file() and rel.parts[0] == 'refs':
                        item['gitMetadata'].append(read_file(source, text=True))
            elif metadata.is_file():
                item['gitMetadata'].append(read_file(metadata, text=True))
            result['overlays'].append(item)
        result['bases'] = []
        for package in ('aos-servicemanager', 'aos-communicationmanager'):
            work = ROOT / 'factory-wrynose-build/build/tmp/work/cortexa76-poky-linux' / package / 'git'
            base = work / 'sources' / (package + '-git')
            metadata = base / '.git'
            files = []
            for rel in ('HEAD', 'commondir', 'objects/info/alternates', 'packed-refs'):
                files.append(read_file(metadata / rel, text=True))
            result['bases'].append(dict(work=str(work), source=git_info(base), gitMetadata=files))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
