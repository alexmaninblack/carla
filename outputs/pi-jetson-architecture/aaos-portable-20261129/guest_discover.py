#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read existing AAOS tool/cache locations and versions without running tasks."""

import glob
import json
import os
from pathlib import Path
import shutil
import subprocess


ROOT = Path('/home/builder/aaos-rpi5')


def run(command):
    r = subprocess.run(command, capture_output=True, text=True, timeout=180, check=False)
    return dict(exit=r.returncode, stdout=r.stdout, stderr=r.stderr[-1800:])


def main():
    roots = ['/usr', '/opt', '/var/cache/apt/archives', '/home/builder/.cache',
        '/home/builder/.ccache', '/home/builder/.cargo', '/home/builder/.rustup',
        '/home/builder/.gradle/caches', '/home/builder/.gradle/wrapper', '/home/builder/.m2/repository',
        '/home/builder/aaos-rpi5/tools', '/home/builder/aaos-rpi5/downloads',
        '/home/builder/aaos-rpi5/ccache', '/home/builder/aaos-rpi5/cache']
    candidates = [ROOT / 'aosp', ROOT / 'android', ROOT / 'source', ROOT / 'src']
    aosp = [p for p in candidates if (p / '.repo').is_dir()]
    for base in aosp:
        roots += [str(base / name) for name in ['prebuilts', '.repo', 'out', 'build', 'external', 'tools']]
        roots += glob.glob(str(base / 'out/host/*'))
    result = dict(roots=[], aospRoots=[str(p) for p in aosp], tools={}, binfmt=[], processes=[],
        packages=run(['dpkg-query', '-W', '-f=${binary:Package}\t${Version}\t${Architecture}\n']),
        childDirectories={}, environment={k: os.environ[k] for k in ['PATH', 'JAVA_HOME', 'ANDROID_HOME',
        'ANDROID_SDK_ROOT', 'CARGO_HOME', 'RUSTUP_HOME', 'CCACHE_DIR', 'CCACHE_BASEDIR'] if k in os.environ})
    for root in roots:
        p = Path(root)
        record = dict(path=root, exists=p.exists(), symlink=os.readlink(p) if p.is_symlink() else None)
        if p.exists():
            record['du'] = run(['du', '-sk', '--', root])
            if p.is_dir():
                result['childDirectories'][root] = [str(c) for c in sorted(p.iterdir()) if c.is_dir() and not c.is_symlink()]
        result['roots'].append(record)
    for name in ['gcc', 'g++', 'clang', 'ld.lld', 'make', 'ninja', 'cmake', 'rustc', 'cargo',
                 'java', 'javac', 'ccache', 'git', 'python3', 'zstd', 'qemu-x86_64', 'qemu-x86_64-static']:
        path = shutil.which(name)
        flag = '-version' if name == 'java' else '--version'
        result['tools'][name] = dict(path=path, result=run([path, flag]) if path else None)
    if shutil.which('ccache'):
        result['ccacheConfig'] = run(['ccache', '--show-config'])
        result['ccacheStats'] = run(['ccache', '--show-stats'])
    for p in Path('/proc/sys/fs/binfmt_misc').glob('*'):
        if p.name != 'register' and p.is_file():
            result['binfmt'].append(dict(name=p.name, text=p.read_text()))
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            names = [Path(os.fsdecode(a)).name for a in (p / 'cmdline').read_bytes().split(b'\0')[:2] if a]
            if any(n in ['ninja', 'soong_ui', 'soong_build', 'make', 'javac', 'cc1', 'cc1plus',
                         'clang', 'clang++', 'rustc', 'bitbake', 'apt-get', 'dpkg'] for n in names):
                result['processes'].append(dict(pid=p.name, executable=names[0]))
        except OSError:
            pass
    print(json.dumps(result))


if __name__ == '__main__':
    main()
