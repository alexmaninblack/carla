#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read restored AAOS Git and cache state without checkout, fetch or tasks."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


ROOT = Path('/home/builder/aaos-rpi5')
ENV = dict(os.environ, LC_ALL='C', GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_OPTIONAL_LOCKS='0')


def checked(command, timeout=300):
    r = subprocess.run(command, capture_output=True, text=True, check=False, timeout=timeout, env=ENV)
    if r.returncode:
        raise RuntimeError('Read-only cache check failed: ' + repr(command) + '\n' + r.stderr[-2500:])
    return r.stdout


def check_store(path):
    command = ['git', '--git-dir=' + str(path), '-c', 'gc.auto=0', '-c', 'core.fsmonitor=false']
    r = subprocess.run(command + ['fsck', '--full', '--no-reflogs', '--no-dangling'],
                       capture_output=True, text=True, check=False, timeout=900, env=ENV)
    if r.returncode:
        raise RuntimeError('Stock Git fsck failed: ' + str(path) + '\n' + r.stderr[-3000:])
    refs = checked(command + ['for-each-ref', '--format=%(refname) %(objectname)'])
    return dict(path=str(path), fsckPassed=True, stockFsckPassed=True, warnings=r.stderr,
                refs=len(refs.splitlines()), refsSha256=hashlib.sha256(refs.encode()).hexdigest(),
                shallow=(path / 'shallow').exists())


def validate_download_layout(downloads, archives, expected):
    actual = sorted(str(p).lstrip('/') for p in archives)
    if len(downloads) != expected['downloadGitStores'] or actual != sorted(expected['rustArchives']):
        raise ValueError('Source-download cache types differ from the sealed member manifest')


def main():
    packages = checked(['dpkg-query', '-W', '-f=${binary:Package}\t${Version}\t${Architecture}\n'])
    repo = ROOT / 'source/.repo'
    object_stores = sorted(p.parent for p in (repo / 'project-objects').rglob('HEAD') if (p.parent / 'objects').is_dir())
    downloads = sorted(p.parent for p in (ROOT / 'downloads').rglob('HEAD') if (p.parent / 'objects').is_dir())
    expected = json.loads(Path('/opt/portable-proof/resolved-projects.json').read_text())['projects']
    layout = json.loads(Path('/opt/portable-proof/cache-layout.json').read_text())
    xz = sorted((ROOT / 'downloads').glob('*.tar.xz'))
    validate_download_layout(downloads, xz, layout)
    # Project contexts carry the shallow boundaries and refs associated with
    # the shared object databases. Checking an unreferenced common database
    # alone would discard that necessary Git context.
    stores = [repo / 'projects' / (p['path'] + '.git') for p in expected]
    stores += [repo / 'manifests.git', repo / 'repo/.git']
    checkpoint = Path('/home/builder/aaos-cache-progress.json')
    identity = Path('/opt/portable-proof/vm-id').read_text()
    progress = json.loads(checkpoint.read_text()) if checkpoint.exists() else dict(identity=identity, git={})
    if progress['identity'] != identity:
        raise ValueError('Cache proof belongs to another VM')
    records = []
    pending = []
    for path in stores + downloads:
        previous = progress['git'].get(str(path))
        if previous:
            # The caller independently verified every registered byte before
            # reusing this same-VM, same-source-profile checkpoint.
            records.append(dict(previous, reusedAfterByteVerification=True))
        else:
            pending.append(path)
    heartbeat = time.monotonic()
    failures = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        work = {pool.submit(check_store, p): p for p in pending}
        for future in as_completed(work):
            try:
                record = future.result()
            except Exception as error:
                failures.append(dict(path=str(work[future]), error=str(error)))
                continue
            records.append(record)
            progress['git'][record['path']] = record
            temporary = checkpoint.with_suffix('.pending')
            temporary.write_text(json.dumps(progress))
            temporary.replace(checkpoint)
            if time.monotonic() - heartbeat > 20:
                print('AAOS cache integrity: ' + str(len(records)) + ' Git stores checked', flush=True)
                heartbeat = time.monotonic()
    if failures:
        raise RuntimeError('Git integrity failures: ' + json.dumps(failures))
    for project in expected:
        path = repo / 'projects' / (project['path'] + '.git')
        actual = checked(['git', '--git-dir=' + str(path), 'rev-parse', 'HEAD']).strip()
        if actual != project['head']:
            raise ValueError('Resolved AOSP project HEAD differs: ' + project['path'])
        checked(['git', '--git-dir=' + str(path), 'cat-file', '-e', actual + '^{commit}'])
    if not stores or len(expected) != 1074:
        raise ValueError('Expected AOSP/source-download cache coverage is missing')
    # Decode the retained upstream Rust downloads as actual cache read checks.
    for path in xz:
        checked(['xz', '-t', str(path)], timeout=300)
    parents = [Path('/home/builder'), Path('/home/builder/.cache'), ROOT, ROOT / 'source', ROOT / 'out']
    writable = {str(p): os.access(p, os.W_OK | os.X_OK) for p in parents}
    if not all(writable.values()):
        raise ValueError('Restored builder/cache parents are not writable by UID 1000')
    result = dict(packages=packages, packageCount=len(packages.splitlines()), git=sorted(records, key=lambda r: r['path']),
        repoObjectStores=len(object_stores), projectGitContexts=len(stores),
        downloadObjectStores=len(downloads), resolvedProjectHeadsVerified=len(expected),
        rustDownloadArchivesVerified=[str(p) for p in xz],
        ccacheDirectoryExists=(Path('/home/builder/.cache/ccache').exists()),
        goCacheDirectoryExists=Path('/home/builder/.cache/go-build').is_dir(),
        soongCacheDirectoryExists=(ROOT / 'out/soong').is_dir(),
        hostOutputCacheDirectoryExists=(ROOT / 'out/host').is_dir(),
        builderParentsWritable=writable,
        compilationRun=False, sourceFetches=0, ninjaOrSoongTasks=0, cacheHitQualified=False)
    print('CACHE-RESULT ' + json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
