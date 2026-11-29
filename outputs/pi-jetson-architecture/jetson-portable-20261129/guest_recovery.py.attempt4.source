#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Restore and validate a portable profile inside an independently booted VM."""

import base64
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import time


ROOT = Path('/srv/jetson-portable')
CONTROL = Path('/opt/portable-proof-control')


def safe_path(value):
    path = PurePosixPath(value)
    if not path.parts or '\0' in value or path.is_absolute() or '..' in path.parts or str(path) != value:
        raise ValueError('Unsafe portable member path')
    return ROOT / value


def guard(identity):
    if os.geteuid() != 0 or Path('/etc/jetson-portable-proof-id').read_text().strip() != identity:
        raise RuntimeError('Not the admitted disposable recovery VM')
    actual = Path('/sys/class/dmi/id/product_uuid').read_text().strip().lower()
    if actual != identity.lower():
        raise RuntimeError('Recovery VM hardware UUID mismatch')


def restore(request):
    if not (CONTROL / 'root-created').exists():
        if ROOT.exists():
            meta = ROOT.lstat()
            if (not request.get('resumeEmptyRoot') or not stat.S_ISDIR(meta.st_mode)
                    or meta.st_uid != 0 or stat.S_IMODE(meta.st_mode) != 0o700 or any(ROOT.iterdir())):
                raise RuntimeError('Unowned recovery destination already exists')
        else:
            ROOT.mkdir(mode=0o700)
        (CONTROL / 'root-created').write_text(request['identity'])
    if (CONTROL / 'root-created').read_text() != request['identity']:
        raise RuntimeError('Recovery root owner mismatch')
    decoder_error = (CONTROL / (request['name'] + '-zstd.stderr')).open('wb')
    tar_error = (CONTROL / (request['name'] + '-tar.stderr')).open('wb')
    decoder_root = CONTROL / 'bootstrap'
    decoder = subprocess.Popen([str(decoder_root / 'lib/ld-linux-aarch64.so.1'), '--library-path',
                                str(decoder_root / 'lib'), str(decoder_root / 'zstd'), '-qdc'],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=decoder_error)
    extract = subprocess.Popen(['tar', '--numeric-owner', '--same-owner', '-xpf', '-', '-C', str(ROOT)],
                               stdin=decoder.stdout, stdout=subprocess.DEVNULL, stderr=tar_error)
    decoder.stdout.close()
    value, size = hashlib.sha256(), 0
    try:
        while block := sys.stdin.buffer.read(4 * 1024**2):
            value.update(block)
            size += len(block)
            decoder.stdin.write(block)
        decoder.stdin.close()
        if decoder.wait() or extract.wait():
            raise RuntimeError('Archive extraction failed; inspect scoped decoder/tar diagnostics')
    finally:
        for child in (decoder, extract):
            if child.poll() is None:
                child.terminate()
                child.wait()
        decoder_error.close()
        tar_error.close()
    if size != request['bytes'] or value.hexdigest() != request['sha256']:
        raise ValueError('Transferred portable archive digest mismatch')
    return dict(name=request['name'], bytes=size, sha256=value.hexdigest(), extracted=True)


def prepare_root():
    ROOT.chmod(0o755)
    for relative, mode in [('tmp', 0o1777), ('var/tmp', 0o1777), ('dev', 0o755),
                           ('proc', 0o755), ('home/builder', 0o755), ('opt/portable-proof', 0o755)]:
        path = ROOT / relative
        path.mkdir(parents=True, exist_ok=True)
        path.chmod(mode)
    os.chown(ROOT / 'home/builder', 1000, 1000)
    for name, major, minor in [('null', 1, 3), ('zero', 1, 5), ('random', 1, 8), ('urandom', 1, 9)]:
        path = ROOT / 'dev' / name
        if not path.exists():
            os.mknod(path, stat.S_IFCHR | 0o666, os.makedev(major, minor))
        path.chmod(0o666)
    (ROOT / 'etc/passwd').write_text('root:x:0:0:root:/root:/bin/bash\nbuilder:x:1000:1000:portable:/home/builder:/bin/bash\n')
    (ROOT / 'etc/group').write_text('root:x:0:\nbuilder:x:1000:\n')


def verify_group(group):
    count, files, links, regular_bytes = 0, 0, 0, 0
    began = heartbeat = time.monotonic()
    hashes = {}
    with gzip.open(group['manifestPath'], 'rt') as stream:
        for line in stream:
            node = json.loads(line)
            path = safe_path(node['path'])
            meta = path.lstat()
            kind = node['kind']
            if kind == 'file' or kind == 'hardlink':
                if not stat.S_ISREG(meta.st_mode) or meta.st_size != node['bytes']:
                    raise ValueError('Restored regular input type/size mismatch: ' + node['path'])
                identity = meta.st_dev, meta.st_ino
                if identity not in hashes:
                    value = hashlib.sha256()
                    with path.open('rb') as source:
                        for block in iter(lambda: source.read(4 * 1024**2), b''):
                            value.update(block)
                    hashes[identity] = value.hexdigest()
                if hashes[identity] != node['sha256']:
                    raise ValueError('Restored input digest mismatch: ' + node['path'])
                if kind == 'hardlink':
                    target = safe_path(node['target']).stat()
                    if (meta.st_dev, meta.st_ino) != (target.st_dev, target.st_ino):
                        raise ValueError('Restored hardlink relationship mismatch')
                    links += 1
                else:
                    files += 1
                    regular_bytes += meta.st_size
            elif kind == 'symlink':
                if not stat.S_ISLNK(meta.st_mode) or os.readlink(path) != node['target']:
                    raise ValueError('Restored symlink mismatch')
                links += 1
            elif not stat.S_ISDIR(meta.st_mode):
                raise ValueError('Restored directory mismatch')
            if stat.S_IMODE(meta.st_mode) != int(node['mode'], 8) or (meta.st_uid, meta.st_gid) != (node['uid'], node['gid']):
                raise ValueError('Restored ownership/permissions mismatch: ' + node['path'])
            # Recover exact nanoseconds and selected ACL/capability metadata
            # from the independently sealed manifest, beyond tar float precision.
            if kind != 'directory':
                os.utime(path, ns=(node['mtimeNs'], node['mtimeNs']), follow_symlinks=False)
            for name, raw in node['xattrs'].items():
                expected = base64.b64decode(raw)
                os.setxattr(path, name, expected, follow_symlinks=False)
                if os.getxattr(path, name, follow_symlinks=False) != expected:
                    raise ValueError('Restored extended attribute mismatch')
            count += 1
            if time.monotonic() - heartbeat > 20:
                print('Verifying ' + group['name'] + ': ' + str(count) + ' nodes', flush=True)
                heartbeat = time.monotonic()
    if count != group['nodes']:
        raise ValueError('Restored member manifest count mismatch')
    return dict(name=group['name'], nodes=count, files=files, links=links, regularBytes=regular_bytes,
                seconds=round(time.monotonic() - began, 3), byteDigestsVerified=True,
                permissionsAndOwnershipVerified=True)


def verify(request):
    prepare_root()
    groups = [verify_group(group) for group in request['groups']]
    probe = CONTROL / 'qualified_tool_probes.py'
    (ROOT / 'opt/portable-proof/probes.py').write_bytes(probe.read_bytes())
    (ROOT / 'opt/portable-proof/vm-id').write_text(request['identity'])
    for name in ['cache_probes.py', 'source-fetch-lock.json']:
        (ROOT / 'opt/portable-proof' / name).write_bytes((CONTROL / name).read_bytes())
    mounted = False
    try:
        subprocess.run(['mount', '-t', 'proc', 'proc', str(ROOT / 'proc')], check=True)
        mounted = True
        result = subprocess.run(['chroot', '--userspec=1000:1000', str(ROOT), '/usr/bin/python3', '-B',
                                 '/opt/portable-proof/probes.py'], capture_output=True, text=True, timeout=180)
        if result.returncode:
            raise RuntimeError('Restored tool probes failed: ' + result.stderr[-1500:])
        probes = json.loads(result.stdout)
        (CONTROL / 'file-verification.json').write_text(json.dumps(dict(groups=groups, executableProbes=probes)))
        with (CONTROL / 'cache-checks.stdout').open('w') as out, (CONTROL / 'cache-checks.stderr').open('w') as err:
            child = subprocess.Popen(['chroot', '--userspec=1000:1000', str(ROOT), '/usr/bin/python3', '-B',
                                      '/opt/portable-proof/cache_probes.py'], stdout=out, stderr=err)
            began = heartbeat = time.monotonic()
            while child.poll() is None:
                time.sleep(1)
                if time.monotonic() - heartbeat > 20:
                    print('Checking restored Git/package/sstate inputs: ' + str(round(time.monotonic() - began)) + 's', flush=True)
                    heartbeat = time.monotonic()
                if time.monotonic() - began > 3600:
                    child.terminate()
                    child.wait(timeout=15)
                    raise RuntimeError('Read-only cache check deadline exceeded')
        if child.returncode:
            raise RuntimeError('Cache checks failed: ' + (CONTROL / 'cache-checks.stderr').read_text()[-2000:])
        cache = next(json.loads(line[13:]) for line in (CONTROL / 'cache-checks.stdout').read_text().splitlines()
                     if line.startswith('CACHE-RESULT '))
        if cache['packages'] != (CONTROL / 'expected-packages.txt').read_text():
            raise ValueError('Restored package registry differs from the source inventory')
    finally:
        if mounted:
            subprocess.run(['umount', str(ROOT / 'proc')], check=True)
    baseline = json.loads((CONTROL / 'source-qualified-tool-probes.json').read_text())
    if any(record['exit'] for record in probes['commands']):
        failures = [dict(command=r['command'], diagnostic=r['stderr'][-1000:]) for r in probes['commands'] if r['exit']]
        raise RuntimeError('Restored executable checks failed: ' + json.dumps(failures))
    if probes['commands'] != baseline['commands'] or probes['environment'] != baseline['environment']:
        raise ValueError('Restored version/search/import queries differ from the captured source profile')
    return dict(status='PASS', groups=groups, executableProbes=probes, cacheChecks=cache, compilationRun=False,
                originalBuilderUsed=False, originalBuilderDiskAttached=False, networkRestricted=True)


def main():
    request = json.loads(sys.argv[2])
    guard(request['identity'])
    result = restore(request) if sys.argv[1] == 'restore' else verify(request)
    print('PORTABLE-RESULT ' + json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
