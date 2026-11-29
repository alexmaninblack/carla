#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read restored package identities and local cache objects; never run tasks."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time


def checked(command, timeout=300):
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                            env=dict(os.environ, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
                                     GIT_OPTIONAL_LOCKS='0', LC_ALL='C'))
    if result.returncode:
        raise RuntimeError('Read-only cache check failed: ' + repr(command) + '\n' + result.stderr[-1200:])
    return result.stdout


def validate_metadata_diagnostics(path, text):
    known = {('381ac1d9a82c9682a5046dd51802a687a81ace91', 'badTimezone'),
             ('2195b74d5492e0d1ab5c5b0f60658ccb7924ac54', 'gitmodulesParse')}
    found = re.findall(r'(error|warning) in (?:commit|blob|tree|tag) ([0-9a-f]{40}): (\w+):', text)
    identities = {(oid, rule) for _, oid, rule in found}
    if (path.name == 'github.com.pocoproject.poco.git' and not identities.issubset(known)) or any(
            severity == 'error' for severity, _, _ in found):
        raise ValueError('Unrecognized Git metadata error: ' + str(path) + '\n' + text[-2000:])
    return [dict(object=oid, rule=rule, severity=severity) for severity, oid, rule in found]


def main():
    packages = checked(['dpkg-query', '-W', '-f=${binary:Package}\t${Version}\t${Architecture}\n'])
    root = Path('/home/builder/jetson')
    mirrors = sorted(p for p in (root / 'cache/downloads/git2').iterdir()
                     if p.is_dir() and (p / 'objects').is_dir())
    layers = sorted((root / 'sources').glob('*/.git'))
    git_checks, heartbeat = [], time.monotonic()
    progress_path = Path('/home/builder/portable-proof-cache-progress.json')
    identity = Path('/opt/portable-proof/vm-id').read_text()
    progress = json.loads(progress_path.read_text()) if progress_path.exists() else dict(identity=identity, git={})
    if progress['identity'] != identity:
        raise ValueError('Cache checkpoint belongs to another VM')
    for path in mirrors + layers:
        command = ['git', '--git-dir=' + str(path), '-c', 'gc.auto=0', '-c', 'core.fsmonitor=false']
        refs = checked(command + ['for-each-ref', '--format=%(refname) %(objectname)'])
        refs_sha = hashlib.sha256(refs.encode()).hexdigest()
        previous = progress['git'].get(str(path))
        if previous and previous['refsSha256'] == refs_sha and previous['fsckPassed']:
            record = dict(previous, reusedAfterIndependentByteVerification=True)
        else:
            exception = path.name == 'github.com.pocoproject.poco.git'
            policy = ['-c', 'fsck.badTimezone=warn'] if exception else []
            result = subprocess.run(command + policy + ['fsck', '--full', '--no-reflogs', '--no-dangling'],
                capture_output=True, text=True, timeout=600, check=False,
                env=dict(os.environ, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
                         GIT_OPTIONAL_LOCKS='0', LC_ALL='C'))
            if result.returncode:
                raise RuntimeError('Git object integrity failure: ' + str(path) + '\n' + result.stderr[-2000:])
            diagnostics = validate_metadata_diagnostics(path, result.stderr)
            record = dict(path=str(path), fsckPassed=True, strictFsckPassed=not exception,
                fsckPolicy='exact-metadata-exception' if exception else 'stock',
                knownMetadataDiagnostics=diagnostics, refs=len(refs.splitlines()), refsSha256=refs_sha,
                shallow=(path / 'shallow').exists())
            progress['git'][str(path)] = record
            pending = progress_path.with_suffix('.pending')
            pending.write_text(json.dumps(progress))
            pending.replace(progress_path)
        git_checks.append(record)
        if time.monotonic() - heartbeat > 20:
            print('Cache integrity: ' + str(len(git_checks)) + ' local Git stores checked', flush=True)
            heartbeat = time.monotonic()
    expected = json.loads(Path('/opt/portable-proof/source-fetch-lock.json').read_text())
    commits = sorted({(r['mirror'], r['commit']) for r in expected['sources']
                      if r.get('mirror') and r.get('commit')})
    for mirror, commit in commits:
        checked(['git', '--git-dir=' + mirror, 'cat-file', '-e', commit + '^{commit}'])
    # All cache bytes are independently checked against the member manifests.
    # Also exercise the decoder on actual compiler/binutils/kernel sstate items.
    sstate = sorted((root / 'cache/sstate').rglob('*.tar.zst'))
    selected = [p for p in sstate if any(('sstate:' + recipe + ':') in p.name for recipe in
                ['gcc-cross-aarch64', 'gcc-for-nvcc-cross-aarch64', 'binutils-cross-aarch64', 'linux-tegra'])]
    if not mirrors or not layers or not selected:
        raise ValueError('Expected Git/layer/toolchain cache inputs are missing')
    for path in selected:
        checked(['zstd', '-qt', str(path)], timeout=600)
    result = dict(packages=packages, packageCount=len(packages.splitlines()), git=git_checks,
                  gitMirrorCount=len(mirrors), gitLayerCount=len(layers),
                  sbomMirrorCommitPairsVerified=len(commits), sstateArchiveCount=len(sstate),
                  sstateDecoderChecks=[str(p) for p in selected], networkFetches=0, bitbakeTasks=0,
                  compilationRun=False)
    print('CACHE-RESULT ' + json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
