#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Verify archived worktree sources and optionally restore one into a new directory.

Archives preserve local source variants; they do not qualify product changes.
Git objects are written only to disposable verification repositories.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def relative_path(value):
    path = Path(value)
    require(bool(value) and not path.is_absolute()
            and '..' not in path.parts and '.git' not in path.parts,
            f'Unsafe source path: {value}')
    return path


def git(repo, *args, data=None, index=None):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    if index is not None:
        env['GIT_INDEX_FILE'] = str(index)
    result = subprocess.run(
        ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'gc.auto=0',
         '-c', 'commit.gpgsign=false', '-c', 'tag.gpgsign=false',
         '-C', str(repo), *args], input=data, capture_output=True, env=env,
        check=True)
    return result.stdout


def reconstruct(repo, commit, checkpoint, index):
    """Recreate the selected source tree without modifying an owner's index."""
    git(repo, 'read-tree', checkpoint['baseCommit'], index=index)
    paths = set()
    for entry in checkpoint['files']:
        path = str(relative_path(entry['path']))
        require(path not in paths, f'Duplicate source path: {path}')
        paths.add(path)
        if entry['mode'] == 'deleted':
            deletion = ('0 ' + '0' * 40 + '\t' + path + '\0').encode()
            git(repo, 'update-index', '-z', '--index-info',
                data=deletion, index=index)
            continue
        require(entry['mode'] in ('100644', '100755', '120000'),
                f'Unsupported source mode: {path}')
        archived = str(relative_path(entry['archivePath']))
        blob = git(repo, 'cat-file', 'blob', f'{commit}:{archived}')
        require(len(blob) == entry['bytes'] and digest(blob) == entry['sha256'],
                f'Archived source mismatch: {path}')
        oid = git(repo, 'hash-object', '-w', '--stdin', data=blob).decode().strip()
        git(repo, 'update-index', '--add', '--cacheinfo',
            entry['mode'], oid, path, index=index)
    tree = git(repo, 'write-tree', index=index).decode().strip()
    require(tree == checkpoint['restoredTree'],
            f"Restored source tree mismatch: {checkpoint['id']}")
    return tree


def verify(directory, manifest, scratch, overrides=None, restore=None,
           destination=None):
    """Check bundles, exact archive refs, source digests and reconstructed trees."""
    overrides = overrides or {}
    restored = False
    counts = {'owners': 0, 'worktrees': 0, 'files': 0}
    with tempfile.TemporaryDirectory(prefix='source-checkpoints-',
                                     dir=scratch) as temporary:
        temp = Path(temporary)
        for number, owner in enumerate(manifest['owners']):
            source = Path(overrides.get(owner['name'], owner['repositoryPath']))
            bundle = directory / relative_path(owner['bundle']['path'])
            raw = bundle.read_bytes()
            require(len(raw) == owner['bundle']['bytes']
                    and digest(raw) == owner['bundle']['sha256'],
                    f"Bundle mismatch: {owner['name']}")
            repo = temp / str(number)
            repo.mkdir()
            git(repo, 'init', '--bare', '--quiet')
            objects = git(source, 'rev-parse', '--path-format=absolute',
                          '--git-path', 'objects')
            (repo / 'objects/info/alternates').write_bytes(objects)
            git(repo, 'update-ref', 'refs/heads/prerequisite',
                owner['prerequisite'])
            git(repo, 'bundle', 'verify', str(bundle.resolve()))
            refs = [owner['tagRef'], *owner['baseRefs']]
            advertised = {
                row.split()[1].decode() for row in
                git(repo, 'bundle', 'list-heads', str(bundle.resolve())).splitlines()
            }
            require(owner['tagRef'] in advertised, 'Archive ref missing from bundle')
            git(repo, '-c', 'protocol.file.allow=always', 'fetch', '--quiet',
                '--no-tags', str(bundle.resolve()),
                *(f'{ref}:{ref}' for ref in refs if ref in advertised))
            for ref, oid in owner['baseRefs'].items():
                if ref not in advertised:
                    # Git omits lightweight refs excluded by the prerequisite.
                    git(repo, 'merge-base', '--is-ancestor', oid,
                        owner['prerequisite'])
                    git(repo, 'update-ref', ref, oid)
            for target in (source, repo):
                require(git(target, 'rev-parse', owner['tagRef']).decode().strip()
                        == owner['tagObject'], 'Archive tag object mismatch')
                require(git(target, 'rev-parse',
                            owner['tagRef'] + '^{commit}').decode().strip()
                        == owner['commit'], 'Archive commit mismatch')
                for ref, oid in owner['baseRefs'].items():
                    require(git(target, 'rev-parse', ref).decode().strip() == oid,
                            f'Base ref mismatch: {ref}')
            stored = json.loads(git(repo, 'show',
                                    owner['commit'] + ':' + owner['manifestPath']))
            require(stored['checkpoints'] == owner['checkpoints'],
                    'Owner and integration checkpoint manifests disagree')
            for checkpoint in owner['checkpoints']:
                index = temp / 'restore.index'
                if index.exists():
                    index.unlink()
                reconstruct(repo, owner['commit'], checkpoint, index)
                key = owner['name'] + ':' + checkpoint['id']
                if restore == key:
                    require(destination is not None,
                            'Restoration needs --destination')
                    destination.mkdir(parents=False, exist_ok=False)
                    git(repo, '--work-tree=' + str(destination.resolve()),
                        'checkout-index', '--all',
                        '--prefix=' + str(destination.resolve()) + '/',
                        index=index)
                    restored = True
                counts['worktrees'] += 1
                counts['files'] += len(checkpoint['files'])
            counts['owners'] += 1
    require(restore is None or restored, f'Unknown checkpoint: {restore}')
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=Path(__file__).with_name(
        'worktree-source-snapshots.json'))
    parser.add_argument('--scratch', type=Path, default=Path.cwd() / '.tmp')
    parser.add_argument('--repository', action='append', default=[],
                        metavar='OWNER=PATH', help='Override an owner repository')
    parser.add_argument('--restore', metavar='OWNER:CHECKPOINT')
    parser.add_argument('--destination', type=Path,
                        help='New directory for the selected recovered source tree')
    args = parser.parse_args()
    require(bool(args.restore) == bool(args.destination),
            'Use --restore and --destination together')
    args.scratch.mkdir(parents=True, exist_ok=True)
    result = verify(args.manifest.resolve().parent,
                    json.loads(args.manifest.read_text()), args.scratch,
                    dict(item.split('=', 1) for item in args.repository),
                    args.restore, args.destination)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'FAIL: {exc}') from None
