#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Seal AAOS restore inputs and declare persistent CAS dependency pins."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

from export_vm import HERE, STORAGE


def main():
    destination = HERE / 'portable.lock.json'
    if destination.exists():
        raise ValueError('Existing lock; reconcile instead of replacing it')
    campaigns = [json.loads((HERE / n).read_text()) for n in ['export-campaign.json', 'warm-export-campaign.json']]
    if any(c['status'] != 'PASS' or not c['sshListenersClosed'] for c in campaigns):
        raise ValueError('Source capture has not passed and stopped')
    baseline = json.loads((HERE / 'source-tool-probes.json').read_text())
    if len(baseline['commands']) != 41 or any(r['exit'] for r in baseline['commands']):
        raise ValueError('Source tool baseline is incomplete')
    previous = json.loads((HERE.parent / 'jetson-portable-20261129/portable.lock.json').read_text())
    groups = [group for c in campaigns for group in c['objects']]
    lock = dict(schema=1, groups=groups, base=previous['base'], firmware=previous['firmware'],
        bootstrap=previous['bootstrap'], packages=json.loads((HERE / 'guest-discovery.json').read_text())['packages']['stdout'],
        toolProbeSha256=hashlib.sha256((HERE / 'tool_probes.py').read_bytes()).hexdigest(),
        parentMetadataSha256=hashlib.sha256((HERE / 'parent-directories.json').read_bytes()).hexdigest(),
        cacheLayoutSha256=hashlib.sha256((HERE / 'cache-layout.json').read_bytes()).hexdigest(),
        publicRuntime=json.loads((HERE / 'public-runtime-plan.json').read_text()),
        hostQemuVersion=subprocess.check_output(['qemu-system-aarch64', '--version'], text=True),
        machine='virt-11.0', accelerator='hvf', cpu='host', guestArchitecture='aarch64',
        profileRoot='/srv/aaos-portable', restoredSourcePath='/home/builder/aaos-rpi5/source',
        originalBuilderDiskRequired=False, originalBuilderCredentialsRequired=False,
        sourceWorkspaceCheckoutRecreated=False, compileOrNinjaOrSoongTasksAuthorized=False,
        network='user,restrict=on; SSH loopback only',
        bootstrapProvenance='Reused sealed ARM64 decoder, pristine Ubuntu base and EDK2 from the previous independent proof')
    objects = [lock['base'], lock['firmware'], lock['bootstrap']['external']]
    outputs = []
    objects.append(lock['publicRuntime']['packageArchive'])
    outputs.append(str(Path(lock['publicRuntime']['packageArchive']['path']).relative_to(STORAGE.EXTERNAL)))
    for group in groups:
        objects += [group['external'], group['manifest']]
        outputs += [str(Path(r['path']).relative_to(STORAGE.EXTERNAL)) for r in [group['external'], group['manifest']]]
    for item in objects:
        p = Path(item['path'])
        if p.is_symlink() or p.stat().st_size != item['bytes'] or p.stat().st_mode & 0o222:
            raise ValueError('CAS input is not the sealed regular object')
    tools = Path('/Volumes/SDV-Lab/sdv-carplay/tools/lab')
    sys.path.insert(0, str(tools))
    import artifact_lifecycle

    external = STORAGE.EXTERNAL
    proof = external / 'proofs/aaos-portable-20261129-capture.json'
    proof.parent.mkdir(exist_ok=True)
    proof.write_text(json.dumps(dict(status='CAPTURED', objects=objects), indent=2) + '\n')
    producer = artifact_lifecycle.declare(external / 'artifact-catalog', external, 'aaos-portable-20261129',
        ('proofs/aaos-portable-20261129-capture.json', 'status', 'CAPTURED'), outputs=outputs,
        inputs=[r['path'] for r in [lock['base'], lock['firmware'], lock['bootstrap']['external']]])
    consumer_work = external / 'proofs/aaos-portable-20261129'
    consumer_work.mkdir(exist_ok=True)
    (consumer_work / 'pin.json').write_text('{"status":"PINNED"}\n')
    consumer = artifact_lifecycle.declare(external / 'artifact-catalog', consumer_work,
        'aaos-portable-offline-proof-20261129', ('pin.json', 'status', 'PINNED'), inputs=[r['path'] for r in objects])
    (HERE / 'artifact-lifecycle.json').write_text(json.dumps(dict(producer=str(producer), consumer=str(consumer),
        collectionInvoked=False, sourceSha256=hashlib.sha256((tools / 'artifact_lifecycle.py').read_bytes()).hexdigest()), indent=2) + '\n')
    destination.write_text(json.dumps(lock, indent=2) + '\n')
    print('AAOS portable lock sealed: ' + str(len(objects)) + ' external objects', flush=True)


if __name__ == '__main__':
    main()
