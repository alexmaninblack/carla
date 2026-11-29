#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Recover a small ARM64 decoder runtime from the sealed host tool profile."""

import hashlib
import io
import json
from pathlib import Path
import posixpath
import subprocess
import tarfile
import tempfile

from export_vm import HERE, STORAGE


def main():
    output = HERE / 'bootstrap-runtime.json'
    if output.exists():
        raise ValueError('Bootstrap runtime already sealed')
    source = next(r for r in json.loads((HERE / 'export-campaign.json').read_text())['objects']
                  if r['name'] == 'host-tools')
    prefixes = ('ld-linux-aarch64.so', 'ld-', 'libc.so', 'libc-', 'libm.so', 'libm-',
                'libpthread.so', 'libpthread-', 'libdl.so', 'libdl-', 'librt.so', 'librt-',
                'libzstd.so', 'libz.so', 'liblz4.so', 'liblzma.so', 'libgcc_s.so')
    selected, nodes = {}, []
    with tempfile.TemporaryDirectory(prefix='portable-bootstrap-', dir=HERE.parents[2] / '.tmp') as temp:
        archive_path = Path(temp) / 'bootstrap.tar.gz'
        with subprocess.Popen(['zstd', '-qdc', source['external']['path']], stdout=subprocess.PIPE) as decoder:
            with tarfile.open(fileobj=decoder.stdout, mode='r|') as archive:
                raw_files = {}
                pending = []
                for member in archive:
                    wanted = member.name == 'usr/bin/zstd' or (str(Path(member.name).parent) ==
                        'usr/lib/aarch64-linux-gnu' and Path(member.name).name.startswith(prefixes))
                    if not wanted:
                        # zstd is hardlinked to an earlier alias on Ubuntu.
                        if member.isfile() and member.name in ('usr/bin/unzstd', 'usr/bin/zstdcat'):
                            raw_files[member.name] = archive.extractfile(member).read()
                        continue
                    if member.isfile():
                        raw_files[member.name] = archive.extractfile(member).read()
                    else:
                        pending.append(member)
                for member in pending:
                    if member.islnk():
                        target = member.linkname
                    elif member.issym():
                        target = posixpath.join(posixpath.dirname(member.name), member.linkname)
                    else:
                        continue
                    target = posixpath.normpath(target).lstrip('/')
                    if target.startswith('lib/'):
                        target = 'usr/' + target
                    if target not in raw_files:
                        raise ValueError('Bootstrap library target unavailable: ' + member.name)
                    raw_files[member.name] = raw_files[target]
                for name, raw in raw_files.items():
                    if name == 'usr/bin/zstd':
                        selected['bootstrap/zstd'] = raw
                    elif name.startswith('usr/lib/aarch64-linux-gnu/'):
                        selected['bootstrap/lib/' + Path(name).name] = raw
            if decoder.wait():
                raise RuntimeError('Host profile decompression failed')
        if 'bootstrap/zstd' not in selected or 'bootstrap/lib/ld-linux-aarch64.so.1' not in selected:
            raise ValueError('Decoder runtime incomplete')
        with tarfile.open(archive_path, 'w:gz') as archive:
            for name, raw in sorted(selected.items()):
                if raw[:4] != b'\x7fELF':
                    continue  # Linker scripts are not decoder runtime libraries.
                if int.from_bytes(raw[18:20], 'little') != 183:
                    raise ValueError('Bootstrap runtime is not ARM64 ELF')
                member = tarfile.TarInfo(name)
                member.mode, member.size, member.mtime = 0o755, len(raw), 0
                archive.addfile(member, io.BytesIO(raw))
                nodes.append(dict(path=name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        external = STORAGE.store_external(archive_path, '.portable-decoder.tar.gz')
    output.write_text(json.dumps(dict(external=external, files=nodes, sourceArchive=source['external'],
                                     compilationRun=False), indent=2) + '\n')
    print('Portable ARM64 decoder sealed: ' + str(len(nodes)) + ' files', flush=True)


if __name__ == '__main__':
    main()
