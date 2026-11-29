#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Execute version/search/import queries only, never compiler or BitBake tasks."""

import glob
import json
import os
from pathlib import Path
import subprocess


ROOT = '/home/builder/jetson/build/tmp'


def main():
    libraries = [ROOT + '/sysroots-uninative/aarch64-linux/lib']
    libraries += sorted(glob.glob(ROOT + '/sysroots-components/aarch64/*-native/usr/lib'))
    env = dict(os.environ, LC_ALL='C', PYTHONDONTWRITEBYTECODE='1',
               LD_LIBRARY_PATH=':'.join(libraries), PATH='/usr/bin:/bin:/usr/sbin:/sbin')
    commands = [[path, '--version'] for path in ['/usr/bin/gcc', '/usr/bin/g++', '/usr/bin/as', '/usr/bin/ld',
                 '/usr/bin/make', '/usr/bin/git', '/usr/bin/python3', '/usr/bin/zstd', '/usr/bin/tar']]
    commands += [['/usr/bin/gcc', flag] for flag in ['-print-sysroot', '-print-search-dirs', '-print-prog-name=cc1']]
    patterns = [ROOT + '/sysroots-components/aarch64/gcc-cross-aarch64/usr/bin/*/*-gcc',
                ROOT + '/sysroots-components/aarch64/gcc-cross-aarch64/usr/bin/*/*-g++',
                ROOT + '/sysroots-components/aarch64/gcc-for-nvcc-cross-aarch64/usr/bin/*/*-gcc',
                ROOT + '/sysroots-components/aarch64/gcc-for-nvcc-cross-aarch64/usr/bin/*/*-g++',
                ROOT + '/sysroots-components/aarch64/binutils-cross-aarch64/usr/bin/*/*-ld']
    for pattern in patterns:
        for path in sorted(glob.glob(pattern)):
            commands.extend([[path, '--version'], [path, '-print-search-dirs']] if path.endswith(('-gcc', '-g++'))
                            else [[path, '--version']])
    commands.append(['/usr/bin/python3', '-B', '-c',
        'import hashlib,json,sqlite3,ssl,lzma;print(json.dumps(dict(openssl=ssl.OPENSSL_VERSION,sqlite=sqlite3.sqlite_version)))'])
    bitbake = Path('/home/builder/jetson/sources/poky/bitbake/bin/bitbake')
    if bitbake.exists():
        commands.append(['/usr/bin/python3', '-B', str(bitbake), '--version'])
    results = []
    for command in commands:
        selected = dict(env)
        context = 'yocto' if command[0].startswith(ROOT) else 'host'
        if context == 'host':
            selected.pop('LD_LIBRARY_PATH', None)
        result = subprocess.run(command, capture_output=True, text=True, env=selected, timeout=30)
        results.append(dict(command=command, context=context, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
    print(json.dumps(dict(schema=1, commands=results, environment={name: env[name]
        for name in ['LC_ALL', 'LD_LIBRARY_PATH', 'PATH']}, compilationRun=False)))


if __name__ == '__main__':
    main()
