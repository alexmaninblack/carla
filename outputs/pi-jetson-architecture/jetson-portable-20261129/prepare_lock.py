#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Seal restoration inputs and declare their persistent lifecycle ownership."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

from export_vm import HERE, STORAGE


def main():
    output = HERE / 'portable.lock.json'
    if output.exists():
        raise ValueError('Portable lock already exists; reconcile instead of replacing')
    capture = json.loads((HERE / 'export-campaign.json').read_text())
    baseline = json.loads((HERE / 'source-qualified-tool-probes.json').read_text())
    if capture['status'] != 'PASS' or not capture['sshListenersClosed']:
        raise ValueError('Source export has not completed and stopped')
    if len(baseline['commands']) != 23 or any(r['exit'] for r in baseline['commands']):
        raise ValueError('Source executable baseline is incomplete')
    old = json.loads((HERE.parent / 'jetson-inputs-20261128/jetson-inputs.lock.json').read_text())
    base = old['externalObjects']['e720ae083f93baae47ac9b76a096243fe1027f60998cf1127a47a74c880f64ed']
    firmware = STORAGE.store_external(Path('/opt/homebrew/share/qemu/edk2-aarch64-code.fd'), '.portable-edk2.fd')
    bootstrap = json.loads((HERE / 'bootstrap-runtime.json').read_text())
    discovery = json.loads((HERE / 'guest-discovery.json').read_text())
    lock = dict(schema=1, groups=capture['objects'], base=base, firmware=firmware,
                bootstrap=bootstrap, packages=discovery['packages']['stdout'],
                sourceQualifiedProbeSha256=hashlib.sha256((HERE / 'qualified_tool_probes.py').read_bytes()).hexdigest(),
                hostQemuVersion=subprocess.check_output(['qemu-system-aarch64', '--version'], text=True),
                machine='virt-11.0', accelerator='hvf', cpu='host', guestArchitecture='aarch64',
                profileRoot='/srv/jetson-portable', restoredPath='/home/builder/jetson',
                originalBuilderDiskRequired=False, originalBuilderCredentialsRequired=False,
                compileOrBitbakeTasksAuthorized=False, network='user,restrict=on; SSH loopback only')
    objects = [base, firmware, bootstrap['external']]
    for group in lock['groups']:
        objects += [group['external'], group['manifest']]
    for record in objects:
        path = Path(record['path'])
        if path.is_symlink() or path.stat().st_size != record['bytes'] or path.stat().st_mode & 0o222:
            raise ValueError('External input is not the sealed regular object')
    # Producer and consumer dependency pins use the actual Lab lifecycle API.
    # Collection is deliberately not invoked by this research packet.
    tools = Path('/Volumes/SDV-Lab/sdv-carplay/tools/lab')
    sys.path.insert(0, str(tools))
    import artifact_lifecycle

    external = STORAGE.EXTERNAL
    producer_proof = external / 'proofs/jetson-portable-20261129-capture.json'
    producer_proof.parent.mkdir(exist_ok=True)
    producer_proof.write_text(json.dumps(dict(status='CAPTURED', objects=objects), indent=2) + '\n')
    new_objects = [r for r in objects if r != base]
    producer = artifact_lifecycle.declare(external / 'artifact-catalog', external,
        'jetson-portable-20261129', ('proofs/jetson-portable-20261129-capture.json', 'status', 'CAPTURED'),
        outputs=[str(Path(r['path']).relative_to(external)) for r in new_objects], inputs=[base['path']])
    consumer_work = external / 'proofs/jetson-portable-20261129'
    consumer_work.mkdir(exist_ok=True)
    (consumer_work / 'pin.json').write_text('{"status": "PINNED"}\n')
    consumer = artifact_lifecycle.declare(external / 'artifact-catalog', consumer_work,
        'jetson-portable-offline-proof-20261129', ('pin.json', 'status', 'PINNED'),
        inputs=[r['path'] for r in objects])
    lifecycle = dict(producer=str(producer), consumer=str(consumer), collectionInvoked=False,
                     sourceSha256=hashlib.sha256((tools / 'artifact_lifecycle.py').read_bytes()).hexdigest())
    (HERE / 'artifact-lifecycle.json').write_text(json.dumps(lifecycle, indent=2) + '\n')
    (HERE / 'artifact-lifecycle.py.source').write_bytes((tools / 'artifact_lifecycle.py').read_bytes())
    output.write_text(json.dumps(lock, indent=2) + '\n')
    print('Portable lock sealed: ' + str(len(objects)) + ' externally pinned objects', flush=True)


if __name__ == '__main__':
    main()
