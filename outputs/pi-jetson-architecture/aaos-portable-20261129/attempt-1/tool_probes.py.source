#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Version/search/help queries only; no source file or build task is passed."""

import json
import os
from pathlib import Path
import subprocess


ROOT = '/home/builder/aaos-rpi5'
SOURCE = ROOT + '/source'


def main():
    commands = [[p, '--version'] for p in ['/usr/bin/gcc', '/usr/bin/g++', '/usr/bin/clang',
        '/usr/bin/ld.lld', '/usr/bin/as', '/usr/bin/ld', '/usr/bin/make', '/usr/bin/ninja',
        '/usr/bin/cmake', '/usr/bin/rustc', '/usr/bin/cargo', '/usr/bin/ccache', '/usr/bin/git',
        '/usr/bin/python3', '/usr/bin/zstd', '/usr/bin/tar', '/usr/bin/qemu-x86_64']]
    commands += [['/usr/bin/java', '-version'], ['/usr/bin/javac', '--version']]
    commands += [['/usr/bin/gcc', flag] for flag in ['-print-sysroot', '-print-search-dirs', '-print-prog-name=cc1']]
    native = SOURCE + '/prebuilts/clang/host/linux-arm64/clang-r584948b/bin/'
    commands += [[native + name, '--version'] for name in ['clang', 'clang++', 'ld.lld', 'llvm-ar', 'llvm-readelf']]
    commands += [[SOURCE + '/prebuilts/build-tools/linux-arm64/bin/' + name, '--version']
                 for name in ['ninja', 'make', 'bison', 'flex', 'm4']]
    commands += [[SOURCE + '/prebuilts/go/linux-arm64/bin/go', 'version'],
                 [SOURCE + '/prebuilts/go/linux-arm64/bin/go', 'env', 'GOOS', 'GOARCH', 'GOROOT', 'GOTOOLCHAIN'],
                 [SOURCE + '/prebuilts/jdk/jdk21/linux-arm64/bin/java', '-version'],
                 [SOURCE + '/prebuilts/rust-toolchain/linux-arm64/1.93.1/bin/rustc', '--version'],
                 [SOURCE + '/prebuilts/rust-toolchain/linux-arm64/1.93.1/bin/rustc', '--print', 'sysroot']]
    commands += [[ROOT + '/tools/clang-tools-x86-emulated/bin/' + name, '--help']
                 for name in ['header-abi-dumper', 'header-abi-linker', 'header-abi-diff']]
    commands += [['/usr/bin/python3', '-B', '-c',
        'import hashlib,json,sqlite3,ssl,lzma;print(json.dumps(dict(openssl=ssl.OPENSSL_VERSION,sqlite=sqlite3.sqlite_version)))']]
    env = dict(os.environ, LC_ALL='C', LANG='C', PYTHONDONTWRITEBYTECODE='1', HOME='/home/builder',
               PATH='/usr/bin:/bin:/usr/sbin:/sbin', GOENV='off', GOWORK='off', GOTOOLCHAIN='local',
               GOPROXY='off', GOSUMDB='off')
    env.pop('LD_LIBRARY_PATH', None)
    records = []
    for command in commands:
        if not Path(command[0]).exists():
            raise ValueError('Expected compiler/tool path is missing: ' + command[0])
        r = subprocess.run(command, capture_output=True, text=True, env=env, check=False, timeout=60)
        records.append(dict(command=command, exit=r.returncode, stdout=r.stdout, stderr=r.stderr))
    print(json.dumps(dict(commands=records, environment={k: env[k] for k in ['LC_ALL', 'PATH', 'GOENV',
        'GOWORK', 'GOTOOLCHAIN', 'GOPROXY', 'GOSUMDB']}, compilationRun=False, bitbakeOrSoongTasks=0)))


if __name__ == '__main__':
    main()
