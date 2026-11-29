#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read portable compiler, sysroot and cache inventory without building."""

import glob
import json
import os
from pathlib import Path
import shutil
import subprocess


ROOT = Path('/home/builder/jetson')


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=120)
    return dict(exit=result.returncode, stdout=result.stdout, stderr=result.stderr[-1500:])


def main():
    roots = ['/usr', '/usr/local', '/opt', '/home/builder/jetson/cache/downloads',
             '/home/builder/jetson/cache/sstate', '/home/builder/jetson/build/tmp/sysroots-components',
             '/home/builder/jetson/build/tmp/sysroots-uninative', '/home/builder/jetson/sources',
             '/var/cache/apt/archives']
    roots += glob.glob(str(ROOT / 'nvme-preparation/*/build/tmp/sysroots-*'))
    result = dict(schema=1, roots=[], tools={}, packages=run('dpkg-query', '-W',
        '-f=${binary:Package}\t${Version}\t${Architecture}\n'), toolchainFiles=[], activeWorkers=[])
    for value in roots:
        path = Path(value)
        entry = dict(path=value, exists=path.exists(), symlink=os.readlink(path) if path.is_symlink() else None)
        if path.exists():
            entry['du'] = run('du', '-sk', '--', value)
        result['roots'].append(entry)
    for tool in ['gcc', 'g++', 'as', 'ld', 'make', 'git', 'python3', 'ninja', 'cmake', 'zstd', 'tar', 'qemu-img']:
        path = shutil.which(tool)
        result['tools'][tool] = dict(path=path, version=run(path, '--version') if path else None)
    result['gccSearch'] = {flag: run('gcc', flag) for flag in
                          ['-print-search-dirs', '-print-sysroot', '-print-prog-name=cc1', '-print-prog-name=cc1plus']}
    for value in roots:
        if 'sysroots-' not in value:
            continue
        for directory, names, files in os.walk(value, followlinks=False):
            for name in files:
                if name in ('gcc', 'g++', 'cc1', 'cc1plus', 'rustc', 'clang', 'ld', 'as') or name.endswith(('-gcc', '-g++')):
                    path = Path(directory) / name
                    if os.access(path, os.X_OK):
                        result['toolchainFiles'].append(dict(path=str(path), bytes=path.stat().st_size,
                            symlink=os.readlink(path) if path.is_symlink() else None))
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            args = (process / 'cmdline').read_bytes().split(b'\0')
            names = [Path(os.fsdecode(x)).name for x in args[:2] if x]
            if any(x in ('bitbake', 'bitbake-worker', 'make', 'ninja', 'cc1', 'cc1plus', 'apt-get', 'dpkg') for x in names):
                result['activeWorkers'].append(dict(pid=process.name, executable=names[0]))
        except (OSError, ValueError):
            continue
    print(json.dumps(result))


if __name__ == '__main__':
    main()
