#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read retained Jetson build inputs without running BitBake or target commands."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess


ROOT = Path('/home/builder/jetson')
SENSITIVE = re.compile(rb'-----BEGIN (?:[A-Z ]*PRIVATE KEY|CERTIFICATE)-----|'
                       rb'eyJ[\w-]{15,}\.[\w-]{15,}\.[\w-]{15,}')


def record(path, text=False):
    result = dict(path=str(path), exists=os.path.lexists(path))
    if not result['exists']:
        return result
    before = path.lstat()
    result.update(bytes=before.st_size, mtimeNs=before.st_mtime_ns, inode=before.st_ino,
                  mode=oct(stat.S_IMODE(before.st_mode)))
    if path.is_symlink():
        result['symlink'] = os.readlink(path)
    elif text and stat.S_ISREG(before.st_mode) and before.st_size < 2 * 1024**2:
        raw = path.read_bytes()
        if SENSITIVE.search(raw):
            result['omitted'] = 'Sensitive content; no payload or digest retained'
        else:
            try:
                result['text'] = raw.decode()
                result['sha256'] = hashlib.sha256(raw).hexdigest()
            except UnicodeDecodeError:
                result['omitted'] = 'Non-text metadata'
    after = path.lstat()
    if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
        raise RuntimeError('Input changed while reading')
    return result


def git(path, *args):
    return subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'gc.auto=0',
                           '-c', 'safe.directory=' + str(path), '-C', str(path), *args],
                          capture_output=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'), timeout=90)


def repository(path, worktree=False):
    result = dict(path=str(path))
    for field, args in [('head', ['rev-parse', 'HEAD']), ('tree', ['rev-parse', 'HEAD^{tree}']),
                        ('shallow', ['rev-parse', '--is-shallow-repository'])]:
        value = git(path, *args)
        result[field] = value.stdout.decode().strip() if not value.returncode else None
    result['refs'] = git(path, 'for-each-ref', '--format=%(objectname) %(refname)').stdout.decode().splitlines()
    if worktree:
        result['porcelainZ'] = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all').stdout.decode()
    return result


def main():
    result = dict(schema=1, operation='Read-only Jetson source/cache/artifact discovery',
                  metadata=[], artifacts=[], repositories=[], downloadFiles=[], mirrors=[], sourceFiles=[])
    for path in sorted((ROOT / 'sources').iterdir()):
        if (path / '.git').exists():
            result['repositories'].append(repository(path, True))
    configs = [ROOT / 'build/conf', ROOT / 'control', ROOT / 'nvme-preparation/20261122T035714Z-nvme-camera/build/conf']
    for directory in configs:
        for path in sorted(directory.glob('*')):
            if path.suffix in ('.conf', '.json', '.py') and path.is_file():
                result['metadata'].append(record(path, True))
    for name in ('20261121T043318Z-166b709f', '20261121T001913Z-6f3d0e70'):
        stage = ROOT / 'attempts' / name
        for path in sorted(stage.glob('*')):
            if path.is_file() and path.suffix == '.json':
                result['metadata'].append(record(path, True))
        for path in sorted((stage / 'outputs').glob('*')):
            if path.is_file():
                result['artifacts'].append(record(path, path.suffix in ('.json', '.manifest', '.config', '.txt')))
    downloads = ROOT / 'cache/downloads'
    for directory, names, files in os.walk(downloads, followlinks=False):
        parent = Path(directory)
        if (parent / 'objects').is_dir() and (parent / 'HEAD').is_file():
            result['mirrors'].append(repository(parent))
            names[:] = []
            continue
        names[:] = sorted(n for n in names if n not in ('.git', 'objects'))
        for name in sorted(files):
            path = parent / name
            if name.endswith(('.lock', '.tmp')):
                continue
            result['downloadFiles'].append(record(path))
    source_roots = [ROOT / 'meta-aos-jetson',
                    ROOT / 'nvme-preparation/20261122T035714Z-nvme-camera/meta-aos-vehicle-platform']
    for directory in source_roots:
        for parent, names, files in os.walk(directory, followlinks=False):
            names[:] = sorted(n for n in names if n not in ('.git', '__pycache__', 'build'))
            for name in sorted(files):
                if name in ('authorized_keys',) or name.endswith(('.pem', '.key', '.crt')):
                    continue
                result['sourceFiles'].append(record(Path(parent) / name, True))
    result['diskUsage'] = dict(freeBytes=os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
