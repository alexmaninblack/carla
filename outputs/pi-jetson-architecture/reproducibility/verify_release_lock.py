#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Verify physical stand release records and restore source tags offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(directory, relative):
    path = Path(relative)
    check(not path.is_absolute() and '..' not in path.parts, f'Invalid relative path: {path}')
    return directory / path


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def git(repo, *args):
    cmd = ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'gc.auto=0', '-C', str(repo), *args]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode:
        raise ValueError(f'Git ({args[0]} in {repo}): {result.stderr.decode().strip()}')
    return result.stdout


def revision(repo, ref):
    return git(repo, 'rev-parse', '--verify', ref).decode().strip()


def check_tag(repo, record):
    ref = 'refs/tags/' + record['tag']
    check(revision(repo, ref) == record['tagObject'], f'Tag object mismatch: {ref}')
    check(revision(repo, ref + '^{commit}') == record['commit'], f'Commit mismatch: {ref}')
    return ref


def file_records(value):
    if isinstance(value, dict):
        if {'root', 'path', 'bytes', 'sha256'} <= value.keys():
            yield value
        else:
            for child in value.values():
                yield from file_records(child)
    elif isinstance(value, list):
        for child in value:
            yield from file_records(child)


def verify_files(lock, roots):
    seen = {}
    for rec in file_records(lock):
        path = safe_path(roots[rec['root']], rec['path'])
        if path not in seen:
            seen[path] = (path.stat().st_size, file_sha256(path))
        check(seen[path] == (rec['bytes'], rec['sha256']), f'Artifact mismatch: {path}')
    return len(seen)


def verify_git_records(lock, owners):
    integration = owners['sdv-carplay']
    for record in lock['sdvCarplayTagIndex']:
        ref = check_tag(integration, record)
        if 'inTreeManifest' in record:
            manifest = record['inTreeManifest']
            blob_ref = record['commit'] + ':' + manifest['path']
            check(revision(integration, blob_ref) == manifest['blob'], f'Manifest blob mismatch: {ref}')
            check(sha256(git(integration, 'cat-file', 'blob', blob_ref)) == manifest['sha256'],
                  f'Manifest bytes mismatch: {ref}')
        else:
            apk_hash = record['receiverAnchoredInTagAnnotation']['sha256']
            check(apk_hash.encode() in git(integration, 'cat-file', 'tag', ref),
                  f'Receiver digest missing from tag annotation: {ref}')
    check_tag(owners['carla'], lock['carlaRelease'])
    assembly = lock['visionBootKit']['assemblySource']
    for rec in assembly['blobs']:
        file_ref = assembly['commit'] + ':' + rec['path']
        check(revision(integration, file_ref) == rec['blob'], f'Assembly source blob: {file_ref}')
        check(sha256(git(integration, 'cat-file', 'blob', file_ref)) == rec['sha256'],
              f'Assembly source bytes: {file_ref}')
    for profile in lock['profiles'].values():
        for component in profile['pi'].values():
            if 'sourceCommit' in component:
                revision(integration, component['sourceCommit'] + '^{commit}')


def verify_external_sources(lock, roots, owners):
    kit = lock['visionBootKit']
    manifest = safe_path(roots[kit['manifest']['root']], kit['manifest']['path'])
    receipt = json.loads(manifest.read_text())
    check(receipt['files'] == kit['files'] and receipt['links'] == kit['links'],
          'Boot kit manifest and lock disagree')
    for path, digest in kit['files'].items():
        f = safe_path(manifest.parent, path)
        check(not f.is_symlink() and file_sha256(f) == digest, f'Boot kit file: {path}')
    for path, target in kit['links'].items():
        check(os.readlink(safe_path(manifest.parent, path)) == target, f'Boot kit symlink: {path}')

    retained = lock['jetsonG011BuildInputs']
    archive = safe_path(roots[retained['archive']['root']], retained['archive']['path'])
    receipt = safe_path(roots[retained['receipt']['root']], retained['receipt']['path'])
    receipt = json.loads(receipt.read_text())
    check(receipt['archive_sha256'] == retained['archive']['sha256'], 'G011 archive digest in receipt')
    recorded = {f['path']: f for f in receipt['files']}
    with tarfile.open(archive, 'r:gz') as source:
        for f in retained['sourceFiles']:
            path = f['archivePath']
            entry = source.getmember(path)
            check(recorded[path]['sha256'] == f['sha256'] and recorded[path]['bytes'] == f['bytes'],
                  f'G011 receipt: {path}')
            check(entry.isfile() and entry.size == f['bytes'], f'G011 source entry: {path}')
            check(sha256(source.extractfile(entry).read()) == f['sha256'], f'G011 archive member: {path}')
            if 'matchingGitCommit' in f:
                blob = f['matchingGitCommit'] + ':' + f['path']
                check(sha256(git(owners[f['owner']], 'cat-file', 'blob', blob)) == f['sha256'],
                      f'Owner source: {blob}')


def import_bundle(temp, name, owner, bundle, base, records):
    """Import only into an empty disposable repo with the owner object store available."""
    repo = temp / name
    repo.mkdir()
    git(repo, 'init', '--bare', '--quiet')
    objects = git(owner, 'rev-parse', '--path-format=absolute', '--git-path', 'objects')
    (repo / 'objects/info/alternates').write_bytes(objects)
    git(repo, 'update-ref', 'refs/heads/prerequisite', base)
    git(repo, 'bundle', 'verify', str(bundle))
    refs = ['refs/tags/' + rec['tag'] for rec in records]
    git(repo, '-c', 'protocol.file.allow=always', 'fetch', '--no-tags', '--no-recurse-submodules',
        str(bundle), *(ref + ':' + ref for ref in refs))
    for rec in records:
        ref = check_tag(repo, rec)
        check(revision(repo, ref + '^') == base, f'Source snapshot parent: {ref}')
    return repo


def verify_snapshot_bundles(snapshots, directory, lock, owners, temp):
    archived = {}
    for owner, bundle in snapshots['bundles'].items():
        path = safe_path(directory, bundle['path'])
        check(path.stat().st_size == bundle['bytes'] and file_sha256(path) == bundle['sha256'],
              f'Source bundle checksum: {path}')
        records = [rec for rec in snapshots['snapshots'] if rec['owner'] == owner]
        repo = import_bundle(temp, owner, owners[owner], path, bundle['prerequisite'], records)
        for rec in records:
            check(rec['base'] == bundle['prerequisite'], f"Owner base: {rec['tag']}")
            for f in rec['files']:
                blob = rec['commit'] + ':' + f['path']
                check(sha256(git(repo, 'cat-file', 'blob', blob)) == f['sha256'], f'Snapshot file: {blob}')
                mode = git(repo, 'ls-tree', rec['commit'], '--', f['path']).split()[0].decode()
                check(mode == f['gitMode'], f'Snapshot mode: {blob}')
                if rec['tag'].startswith('pi-jetson-source/g011-'):
                    archived[(owner, f['path'])] = f['sha256']
            print(f"  {owner}  {rec['tag']}  {len(rec['files'])} files")
    for f in snapshots['unchangedSources']:
        blob = f['commit'] + ':' + f['path']
        check(sha256(git(owners[f['owner']], 'cat-file', 'blob', blob)) == f['sha256'], blob)
        archived[(f['owner'], f['path'])] = f['sha256']
    expected = {(f['owner'], f['path']): f['sha256'] for f in lock['jetsonG011BuildInputs']['sourceFiles']}
    check(archived == expected, 'G011 archive and versioned source coverage disagree')


def verify_vision_sources(snapshots, directory, lock, owners):
    retained = {}
    for rec in snapshots['retainedVisionSources']:
        if 'packagedPath' in rec:
            digest = file_sha256(safe_path(directory, rec['packagedPath']))
        else:
            blob = rec['commit'] + ':' + rec['path']
            digest = sha256(git(owners[rec['owner']], 'cat-file', 'blob', blob))
        check(digest == rec['sha256'], f"Vision source: {rec['sourcePath']}")
        retained[(rec['sourceRoot'], rec['sourcePath'])] = digest
    inputs = lock['visionBootKit']['localSourceInputs'] + lock['m4CameraAgent']['files']
    expected = {(f['root'], f['path']): f['sha256'] for f in inputs}
    check(retained == expected, 'Vision source coverage disagrees with release lock')


def main():
    directory = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=Path, default=Path('/Volumes/SDV-Lab'))
    parser.add_argument('--dev', type=Path, default=Path('/Volumes/SDV-Dev/sdv'))
    parser.add_argument('--carla', type=Path, default=directory.parents[2])
    parser.add_argument('--scratch', type=Path, default=Path.cwd() / '.tmp')
    parser.add_argument('--sources-only', action='store_true',
                        help='Restore source snapshots using the owner Git histories without reading lab run directories')
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    roots = dict(lab=args.lab.resolve(), dev=args.dev.resolve(), carla=args.carla.resolve(), delivery=directory)
    owners = {'sdv-carplay': roots['lab'] / 'sdv-carplay',
              'aos-vehicle-platform': roots['dev'] / 'workspace/aos-vehicle-platform',
              'vision-pilot-services': roots['dev'] / 'worktrees/vision-pilot-services',
              'carla': roots['carla']}
    lock = json.loads((directory / 'pi-test-release-lock.json').read_text())
    snapshots = json.loads((directory / 'jetson-source-snapshots.json').read_text())
    verify_git_records(lock, owners)
    print(f"Verified {len(lock['sdvCarplayTagIndex'])} integration tags and the CARLA release.")
    if not args.sources_only:
        count = verify_files(lock, roots)
        verify_external_sources(lock, roots, owners)
        print(f"Verified {count} local files, the boot kit and the G011 source archive.")
        if 'externalInputAudit' in lock:
            audit = json.loads(safe_path(directory, lock['externalInputAudit']['path']).read_text())
            count = verify_files(audit, roots)
            for rec in audit['gitInputs']:
                blob = rec['commit'] + ':' + rec['path']
                check(sha256(git(owners[rec['owner']], 'cat-file', 'blob', blob)) == rec['sha256'],
                      f'External input manifest: {blob}')
            print(f'Verified {count} external-input metadata files and their pinned Git manifests.')
    verify_vision_sources(snapshots, directory, lock, owners)
    with tempfile.TemporaryDirectory(prefix='pi-jetson-verify-', dir=args.scratch) as scratch:
        temp = Path(scratch)
        rec = lock['carlaWorkingSourceSnapshot']
        bundle = safe_path(directory, rec['bundle']['path'])
        check(file_sha256(bundle) == rec['bundle']['sha256'], f'CARLA source bundle checksum: {bundle}')
        import_bundle(temp, 'carla', owners['carla'], bundle, rec['prerequisite'], [rec])
        verify_snapshot_bundles(snapshots, directory, lock, owners, temp)
        if 'worktreeSourceSnapshots' in lock:
            from source_checkpoints import verify
            manifest = safe_path(directory, lock['worktreeSourceSnapshots']['path'])
            result = verify(directory, json.loads(manifest.read_text()), temp)
            print(f"Verified {result['files']} source entries from "
                  f"{result['worktrees']} worktrees in {result['owners']} owner archives.")
    print('Verified source tags and all retained G011 source files. No system rebuild performed.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.CalledProcessError) as exc:
        sys.exit(f'FAIL: {exc}')
