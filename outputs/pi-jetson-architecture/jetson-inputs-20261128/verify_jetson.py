#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Offline Jetson source-tree and artifact-link verification; no build or target I/O."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile
import time


HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_text())


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def oid(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def relative(value):
    path = PurePosixPath(value)
    if not value or path.is_absolute() or '..' in path.parts or '.git' in path.parts or str(path) != value:
        raise ValueError('Unsafe archive member: ' + value)
    return path


def git_tree(entries):
    """Compute Git's canonical recursive tree ID, including gitlinks and modes."""
    root = {}
    for path, entry in entries.items():
        parts = relative(path).parts
        node = root
        for part in parts[:-1]:
            child = node.setdefault(part, {})
            if not isinstance(child, dict):
                raise ValueError('File/directory collision')
            node = child
        if parts[-1] in node:
            raise ValueError('Duplicate source entry')
        node[parts[-1]] = entry

    def encode(node):
        rows = []
        for name, value in node.items():
            encoded = os.fsencode(name)
            if isinstance(value, dict):
                mode, value = '40000', encode(value)
                sort_key = encoded + b'/'
            else:
                mode, value = value
                sort_key = encoded
            rows.append((sort_key, mode.encode() + b' ' + encoded + b'\0' + bytes.fromhex(value)))
        return oid('tree', b''.join(raw for _, raw in sorted(rows)))

    return encode(root)


def source_tree(record, transformations=None):
    entries = {}
    attributes, converted_candidates = {}, {}
    with tarfile.open(record['external']['path'], 'r:gz') as archive:
        for member in archive:
            name = member.name.rstrip('/') if member.isdir() else member.name
            relative(name)
            if member.isdir():
                continue
            if name in entries:
                raise ValueError('Duplicate source member')
            if member.issym():
                entries[name] = ('120000', oid('blob', os.fsencode(member.linkname)))
            elif member.isfile():
                value = hashlib.sha1(b'blob ' + str(member.size).encode() + b'\0')
                stream = archive.extractfile(member)
                blocks = []
                for raw in iter(lambda: stream.read(4 * 1024**2), b''):
                    value.update(raw)
                    blocks.append(raw)
                content = b''.join(blocks)
                if Path(name).name == '.gitattributes':
                    attributes[name] = content
                if b'\r\n' in content or b'$Id:' in content:
                    converted_candidates[name] = content
                entries[name] = ('100755' if member.mode & 0o111 else '100644', value.hexdigest())
            else:
                raise ValueError('Unexpected source member type')
    for link in record['gitlinks']:
        relative(link['path'])
        if link['path'] in entries:
            raise ValueError('Gitlink collides with a source file')
        entries[link['path']] = ('160000', link['commit'])
    actual = git_tree(entries)
    # git archive applies tracked checkout conversions (notably eol=crlf).
    # Git's clean conversion recovers canonical blobs; the authentic root ID
    # independently proves whether the inverse was complete and correct.
    changed = []
    if actual != record['tree'] and converted_candidates:
        with tempfile.TemporaryDirectory(prefix='jetson-archive-attributes-') as temp:
            root = Path(temp)
            env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
            subprocess.run(['git', 'init', '--quiet', str(root)], check=True, env=env)
            for name, raw in attributes.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            for name, raw in converted_candidates.items():
                clean = subprocess.check_output(['git', '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false',
                    '-c', 'core.attributesFile=' + os.devnull, '-C', str(root), 'hash-object', '--stdin',
                    '--path=' + name], input=raw, env=env).decode().strip()
                if clean != entries[name][1]:
                    changed.append(name)
                    entries[name] = entries[name][0], clean
        actual = git_tree(entries)
    if actual != record['tree']:
        raise ValueError('Authenticated source tree mismatch: ' + record['name'])
    if changed and transformations is not None:
        transformations.append(dict(source=record['name'], checkoutConversionsReversed=changed))
    commit = record['commitObject'].encode()
    resolved = record.get('resolvedCommit', record['head'])
    if oid('commit', commit) != resolved or not commit.startswith(('tree ' + actual + '\n').encode()):
        raise ValueError('Source commit/tree binding mismatch')
    if 'requestedObject' in record:
        if oid(record['requestedObjectType'], record['requestedObject'].encode()) != record['head']:
            raise ValueError('Requested revision object mismatch')
    return len(entries)


def verify_fetch_archive(record, restore=None):
    expected = {r['path']: r for r in record['members']}
    if restore and restore.exists():
        raise ValueError('Restore destination already exists')
    with tarfile.open(record['external']['path'], 'r:') as archive:
        members = archive.getmembers()
        if len(members) != len(expected) or {m.name for m in members} != set(expected):
            raise ValueError('Fetch archive membership mismatch')
        for member in members:
            relative(member.name)
            item = expected[member.name]
            if not member.isfile() or member.size != item['bytes'] or member.mode != int(item['mode'], 8):
                raise ValueError('Fetch member type/size/mode mismatch')
            value = hashlib.sha256()
            stream = archive.extractfile(member)
            for raw in iter(lambda: stream.read(4 * 1024**2), b''):
                value.update(raw)
            if value.hexdigest() != item['sha256']:
                raise ValueError('Fetch input digest mismatch')
        if restore:
            restore.mkdir(mode=0o700)
            for member in members:
                target = restore / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    source = archive.extractfile(member)
                    for raw in iter(lambda: source.read(4 * 1024**2), b''):
                        stream.write(raw)
                target.chmod(member.mode)
            for name, item in expected.items():
                target = restore / name
                if digest(target) != item['sha256'] or target.stat().st_mode & 0o777 != int(item['mode'], 8):
                    raise ValueError('Restored fetch input differs from source')
    return len(expected)


def shallow_sources(fetch_archive, fetch):
    """Verify the two retained BitBake shallow source repositories offline."""
    wanted = {s['cachedArchive']: s['commit'] for s in fetch['sources']
              if 'commit' in s and 'cachedArchive' in s}
    checked = []
    with tarfile.open(fetch_archive['external']['path'], 'r:') as archive:
        for name, commit in wanted.items():
            with tempfile.TemporaryDirectory(prefix='jetson-shallow-proof-') as temp:
                root = Path(temp)
                compressed = root / 'source.tar.gz'
                compressed.write_bytes(archive.extractfile(name).read())
                with tarfile.open(compressed, 'r:gz') as source:
                    destination = root / 'repository'
                    destination.mkdir()
                    seen = set()
                    for member in source.getmembers():
                        path = PurePosixPath(member.name)
                        if path.is_absolute() or '..' in path.parts:
                            raise ValueError('Shallow archive path escapes scratch')
                        if str(path) in seen:
                            raise ValueError('Duplicate shallow archive member')
                        seen.add(str(path))
                        if not (member.isfile() or member.isdir()):
                            raise ValueError('Unexpected shallow archive link or special file')
                        target = destination / str(path)
                        if member.isdir():
                            target.mkdir(parents=True, exist_ok=True)
                        else:
                            target.parent.mkdir(parents=True, exist_ok=True)
                            with target.open('xb') as output:
                                stream = source.extractfile(member)
                                for raw in iter(lambda: stream.read(4 * 1024**2), b''):
                                    output.write(raw)
                repos = [p.parent for p in (root / 'repository').rglob('HEAD') if (p.parent / 'objects').is_dir()]
                if len(repos) != 1:
                    raise ValueError('Ambiguous shallow source repository')
                repo = repos[0]
                env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
                raw = subprocess.check_output(['git', '--git-dir=' + str(repo), 'cat-file', 'commit', commit], env=env)
                if oid('commit', raw) != commit:
                    raise ValueError('Shallow source revision mismatch')
                subprocess.run(['git', '--git-dir=' + str(repo), 'fsck', '--full', '--no-dangling'],
                               check=True, capture_output=True, env=env)
                checked.append(dict(archive=name, commit=commit, tree=raw.splitlines()[0].decode().split()[1]))
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--restore-fetch-to', type=Path)
    parser.add_argument('--restore-proof', action='store_true', help='Restore into owned scratch and remove it on exit')
    parser.add_argument('--external-root', type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise ValueError('Verification report already exists')
    began = time.monotonic()
    exports = load('export-campaign.json')
    sources = load('git-sources-resume.json')
    host = load('host-capture.json')
    runtime = load('host-runtime-inputs.json')
    native = load('native-assessment-binding.json')
    secondary = load('secondary-boot-objects.json')
    all_objects = (exports['objects'] + sources['objects'] + host['objects'] + runtime['objects']
                   + native['objects'] + secondary['objects'])
    if args.external_root:
        for item in all_objects:
            path = Path(item['external']['path']).relative_to('/Volumes/SDV-Releases/pi-jetson-inputs')
            item['external']['path'] = str(args.external_root / path)
    unique = {r['external']['sha256']: r['external'] for r in all_objects}
    for record in unique.values():
        path = Path(record['path'])
        if path.is_symlink() or path.stat().st_size != record['bytes'] or digest(path) != record['sha256']:
            raise ValueError('External object mismatch')
    print('External objects: exact stored digests verified', flush=True)
    evidence = (host['evidence'] + load('supplemental-source-capture.json')['files']
                + native['files'] + load('host-firmware-reference.json')['files'])
    for record in evidence:
        if 'retainedPath' in record:
            path = HERE / record['retainedPath']
            if path.stat().st_size != record['bytes'] or digest(path) != record['sha256']:
                raise ValueError('Retained evidence mismatch')
    transformations = []
    count = sum(source_tree(record, transformations) for record in sources['objects'])
    print('Git archives: authenticated source trees and revision objects verified', flush=True)
    fetch_archive = next(r for r in exports['objects'] if r['name'] == 'fetch-files')
    if args.restore_proof:
        if args.restore_fetch_to:
            raise ValueError('Choose retained restore or disposable restore proof')
        with tempfile.TemporaryDirectory(prefix='jetson-fetch-restore-') as temp:
            members = verify_fetch_archive(fetch_archive, Path(temp) / 'downloads')
        if Path(temp).exists():
            raise ValueError('Owned restore scratch remains')
    else:
        members = verify_fetch_archive(fetch_archive, args.restore_fetch_to)
    fetch = load('source-fetch-lock.json')
    if fetch['unmapped'] or len(fetch['sources']) != 372:
        raise ValueError('Recipe source input mapping incomplete')
    available = {(r['path'], r['head']) for r in sources['objects']}
    sbom = next(r for r in exports['objects'] if r['name'].endswith('.spdx.tar.zst'))
    recipe_documents = []
    with subprocess.Popen(['zstd', '-dc', sbom['external']['path']], stdout=subprocess.PIPE) as child:
        with tarfile.open(fileobj=child.stdout, mode='r|') as archive:
            for member in archive:
                if member.isfile() and Path(member.name).name.startswith('recipe-') and member.name.endswith('.json'):
                    document = json.loads(archive.extractfile(member).read())
                    recipe_documents.append(dict(path=member.name, document=document))
        if child.wait():
            raise ValueError('Original SPDX archive decompression failed')
    if recipe_documents != load('spdx-recipes.json'):
        raise ValueError('Saved recipe graph differs from original image SPDX archive')
    package_sources = {(r['path'], p['name'], p['downloadLocation']): p.get('checksums', [])
                       for r in recipe_documents for p in r['document'].get('packages', [])
                       if p.get('downloadLocation', 'NOASSERTION') not in ('NOASSERTION', 'NONE')}
    cached = {r['path']: r for r in fetch_archive['members']}
    http_matches = 0
    for source in fetch['sources']:
        identity = source['recipe'], source['name'], source['downloadLocation']
        if package_sources.get(identity) != source['checksums']:
            raise ValueError('Recipe source metadata differs from original SPDX')
        if 'mirror' in source and (source['mirror'], source['commit']) not in available:
            raise ValueError('Recipe Git source unavailable')
        if 'commit' not in source:
            expected = next(c['checksumValue'] for c in source['checksums'] if c['algorithm'] == 'SHA256')
            if cached[source['cachedArchive']]['sha256'] != expected:
                raise ValueError('Recipe download SHA256 does not match preserved bytes')
            http_matches += 1
    shallow = shallow_sources(fetch_archive, fetch)
    print('Fetch inputs: 372 recipe sources and shallow archives verified', flush=True)
    result = dict(status='PASS', finishedAt=datetime.now(timezone.utc).isoformat(),
                  elapsedSeconds=round(time.monotonic() - began, 3), externalObjects=len(unique),
                  sourceTrees=len(sources['objects']), sourceTreeEntries=count, fetchFiles=members,
                  archiveCheckoutConversions=transformations,
                  recipeSources=len(fetch['sources']), httpSha256Matches=http_matches, shallowSources=shallow,
                  fetchRestoreVerified=args.restore_proof or bool(args.restore_fetch_to),
                  ownedRestoreScratchRemoved=args.restore_proof,
                  optionalUncachedSubmodules=sources['unresolvedSubmodules'],
                  compilationRun=False, vmStarted=False, standAccessed=False)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'optionalUncachedSubmodules'}))


if __name__ == '__main__':
    main()
