#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""One named scenario: independent restore, read-only proof and owned shutdown."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

from recovery_vm import RecoveryVM, port_closed
from source_guard import assert_source_disk_unused


HERE = Path(__file__).resolve().parent
CONTROL = '/opt/portable-proof-control'


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def remote(vm, mode, request, evidence, source=None, timeout=7200):
    command = vm.ssh() + ['sudo -n python3 -B ' + CONTROL + '/guest_recovery.py ' + mode + ' '
                          + shlex.quote(json.dumps(request))]
    name = request.get('name', mode)
    log, error = evidence / (name + '.stdout'), evidence / (name + '.stderr')
    stream = Path(source).open('rb') if source else subprocess.DEVNULL
    try:
        with log.open('wb') as out, error.open('wb') as err:
            process = subprocess.Popen(command, stdin=stream, stdout=out, stderr=err)
            began = heartbeat = time.monotonic()
            while process.poll() is None:
                time.sleep(1)
                if time.monotonic() - heartbeat > 20:
                    progress = str(stream.tell() // 1024**2) + ' MiB sent' if source else 'read-only validation active'
                    print('Independent restore ' + name + ': ' + progress, flush=True)
                    heartbeat = time.monotonic()
                if time.monotonic() - began > timeout:
                    process.terminate()
                    process.wait(timeout=15)
                    raise RuntimeError('Recovery SSH operation deadline exceeded')
        if process.returncode:
            raise RuntimeError('Recovery ' + name + ' failed: ' + error.read_text(errors='replace')[-2500:])
        rows = [json.loads(line[16:]) for line in log.read_text().splitlines() if line.startswith('PORTABLE-RESULT ')]
        if len(rows) != 1:
            raise ValueError('Recovery result is missing or ambiguous')
        return rows[0]
    finally:
        if source:
            stream.close()


def main():
    if not all(os.environ.get(name) for name in ['SDV_QUALIFICATION_SCRATCH', 'SDV_QUALIFICATION_EVIDENCE']):
        raise RuntimeError('Invoke through lab_qualified.py (Lab qualify); no unmanaged disk allocation')
    scratch = Path(os.environ['SDV_QUALIFICATION_SCRATCH'])
    evidence = Path(os.environ['SDV_QUALIFICATION_EVIDENCE'])
    receipt = HERE / 'recovery-verification.json'
    resume = '--resume' in sys.argv[1:]
    verify_only = '--verify-only' in sys.argv[1:]
    if verify_only and not resume:
        raise ValueError('Verification-only resume requires the preserved diagnostic VM')
    if receipt.exists() and not resume:
        raise RuntimeError('Existing recovery receipt; reconcile before another scenario')
    resume_state = HERE / 'recovery-resume-state.json'
    previous = json.loads((resume_state if resume_state.exists() else receipt).read_text()) if resume else None
    if resume and (previous['status'] != 'FAILED' or not previous['recoveryProcessExited']):
        raise RuntimeError('Previous diagnostic VM has not stopped after a classified failure')
    lock = json.loads((HERE / 'portable.lock.json').read_text())
    if hashlib.sha256((HERE / 'cache-layout.json').read_bytes()).hexdigest() != lock['cacheLayoutSha256']:
        raise ValueError('Cache-layout validation input differs from the amended lock')
    captured = json.loads((HERE / 'export-campaign.json').read_text())
    warm = json.loads((HERE / 'warm-export-campaign.json').read_text())
    if (captured['status'] != 'PASS' or warm['status'] != 'PASS' or not captured['sshListenersClosed']
            or not warm['sshListenersClosed'] or not port_closed(10027)):
        raise RuntimeError('Original Builder has not been stopped after capture')
    # No source Builder transport/controller is imported or used by recovery.
    source_disk = Path('/Volumes/SDV-Lab/Raspberry Pi 5 - SDV Cockpit/builds/vm/local/ubuntu22-arm64.qcow2')
    source_disk_state = assert_source_disk_unused(source_disk)
    if Path('/tmp/rpi5-android17-builder.qmp').exists():
        raise RuntimeError('Original Builder QMP remains')
    if resume:
        old_scratch = Path(previous.get('managedScratch', str(Path(previous['managedEvidence']).parent / 'scratch')))
        admitted_owner = HERE.parents[2] / '.tmp/aaos-portable-qualification-20261129/.local/qualification-runs'
        if (old_scratch.resolve() != old_scratch or not old_scratch.is_relative_to(admitted_owner)
                or 'scratch' not in old_scratch.relative_to(admitted_owner).parts):
            raise RuntimeError('Preserved diagnostic scratch has the wrong qualification owner')
        # Rehome the stopped diagnostic state into the new managed scratch.
        # No disk is recreated, rebased or reset, and the original evidence stays.
        moved = scratch / 'preserved-diagnostic'
        old_scratch.rename(moved)
        scratch = moved
    vm = RecoveryVM(scratch, evidence, lock)
    report = dict(status='RUNNING', scenario='aaos-independent-portable-environment', startedAt=now(),
                  originalBuilderStopped=True, originalBuilderDiskOpenHandles=0, restored=[],
                  originalBuilderDiskState=source_disk_state,
                  managedEvidence=str(evidence), managedScratch=str(scratch),
                  resumedWithoutArchiveReplay=verify_only,
                  compilationRun=False, standAccessed=False)
    save(receipt, report)
    report['scriptSha256'] = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in
        ['run_recovery.py', 'recovery_vm.py', 'guest_recovery.py', 'cache_probes.py',
         'tool_probes.py', 'source_guard.py']}
    save(receipt, report)
    try:
        print('Starting independent VM from sealed pristine Ubuntu base', flush=True)
        if resume:
            vm.resume(previous)
        else:
            vm.start()
        report.update(vmIdentity=vm.identity, qemuCommand=vm.command, backingChain=vm.chain)
        save(receipt, report)
        subprocess.run(vm.ssh() + ['sudo -n mkdir -p -m 755 ' + CONTROL], check=True, timeout=30)
        for name in ['guest_recovery.py', 'tool_probes.py', 'cache_probes.py',
                     'source-tool-probes.json', 'parent-directories.json', 'cache-layout.json']:
            vm.put(HERE / name, CONTROL + '/' + name)
        vm.put(HERE / 'resolved-projects.json', CONTROL + '/resolved-projects.json')
        packages = scratch / 'expected-packages.txt'
        packages.write_text(lock['packages'])
        vm.put(packages, CONTROL + '/expected-packages.txt')
        runtime = lock['bootstrap']['external']
        vm.put(runtime['path'], CONTROL + '/bootstrap.tar.gz')
        vm.put(lock['publicRuntime']['packageArchive']['path'], CONTROL + '/public-runtime.deb')
        subprocess.run(vm.ssh() + ['sudo -n tar -xzf ' + CONTROL + '/bootstrap.tar.gz -C ' + CONTROL],
                       check=True, timeout=60)
        for group in lock['groups']:
            vm.put(group['manifest']['path'], CONTROL + '/' + group['name'] + '.jsonl.gz')
            if verify_only:
                restored = next(r for r in previous['restored'] if r['name'] == group['name'])
                if any(restored[k] != group['external'][k] for k in ['sha256', 'bytes']):
                    raise ValueError('Preserved archive transfer witness differs')
                report['restored'].append(restored)
                continue
            request = dict(identity=vm.identity, name=group['name'], resumeEmptyRoot=resume,
                           **{k: group['external'][k]
                           for k in ['bytes', 'sha256']})
            print('Restoring independent profile: ' + group['name'], flush=True)
            report['restored'].append(remote(vm, 'restore', request, evidence, group['external']['path']))
            save(receipt, report)
        request = dict(identity=vm.identity, publicRuntime=lock['publicRuntime'], groups=[dict(name=g['name'], nodes=g['summary']['nodes'],
                        manifestPath=CONTROL + '/' + g['name'] + '.jsonl.gz') for g in lock['groups']])
        print('Verifying every restored node and executing version/import/cache queries only', flush=True)
        report['verification'] = remote(vm, 'verify', request, evidence)
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        # Preserve bounded diagnostics before gracefully stopping the owned VM.
        if vm.process is not None and vm.process.poll() is None:
            command = 'sudo -n tail -c 4000 ' + CONTROL + '/*stderr'
            diagnostic = subprocess.run(vm.ssh() + [command], capture_output=True, timeout=30)
            (evidence / 'bounded-diagnostic.txt').write_bytes(diagnostic.stdout + diagnostic.stderr)
            for remote_path, name in [(CONTROL + '/file-verification.json', 'file-verification.json'),
                ('/srv/aaos-portable/home/builder/aaos-cache-progress.json', 'cache-progress.json')]:
                captured = subprocess.run(vm.ssh() + ['sudo -n cat ' + shlex.quote(remote_path)],
                    capture_output=True, check=False, timeout=30)
                if captured.returncode == 0:
                    (evidence / name).write_bytes(captured.stdout)
        raise
    finally:
        vm.stop()
        report.update(stoppedAt=now(), recoveryProcessExited=vm.process is None or vm.process.poll() is not None,
                      originalSshClosed=port_closed(10027), recoverySshClosed=port_closed(10037))
        report['vmIdentity'] = vm.identity
        save(receipt, report)
        save(evidence / 'recovery-verification.json', report)
    print('Independent AAOS environment proof passed; both VM endpoints closed', flush=True)


if __name__ == '__main__':
    main()
