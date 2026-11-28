#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Preserve selected public host evidence and immutable Jetson payloads."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat

from export_vm import STORAGE


HERE = Path(__file__).resolve().parent
LAB = Path('/Volumes/SDV-Lab')
ROOT = LAB / 'Jetson Orin Nano - AosEdge/results'
SECONDARY = ROOT / 'aos-secondary/20261121T043318Z-166b709f'
NVME = ROOT / 'nvme-preparation/20261122T035714Z-nvme-camera'
SENSITIVE = re.compile(rb'-----BEGIN (?:[A-Z ]*PRIVATE KEY|CERTIFICATE)-----|'
                       rb'eyJ[\w-]{15,}\.[\w-]{15,}\.[\w-]{15,}')


def source(path, records):
    if path.suffix in ('.key', '.pem', '.crt') or path.name in ('authorized_keys', 'known_hosts'):
        return
    if not path.is_file() or path.is_symlink():
        return
    before = path.stat()
    if before.st_size > 2 * 1024**2:
        raise ValueError('Oversized text evidence: ' + str(path))
    raw = path.read_bytes()
    if SENSITIVE.search(raw):
        records.append(dict(path=str(path), omitted='Sensitive content; no payload or digest retained'))
        return
    raw.decode('utf-8')
    after = path.stat()
    if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError('Evidence changed during read')
    relative = path.relative_to(LAB)
    retained = HERE / 'evidence' / (str(relative) + '.source')
    retained.parent.mkdir(parents=True, exist_ok=True)
    retained.write_bytes(raw)
    records.append(dict(path=str(path), retainedPath=str(retained.relative_to(HERE)), bytes=len(raw),
                        mode=oct(stat.S_IMODE(before.st_mode)), sha256=hashlib.sha256(raw).hexdigest()))


def tree(path, records):
    for directory, names, files in os.walk(path, followlinks=False):
        names[:] = sorted(n for n in names if n not in ('.git', '__pycache__', 'build', 'private', 'credentials'))
        for name in sorted(files):
            source(Path(directory) / name, records)


def artifact(path, objects, role, expected=None):
    before = path.stat()
    external = STORAGE.store_external(path, '.' + path.name)
    after = path.stat()
    if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError('Public artifact changed during transfer')
    if STORAGE.digest(Path(external['path'])) != external['sha256']:
        raise ValueError('External backup differs from source')
    objects.append(dict(role=role, source=str(path), external=external, mode=oct(stat.S_IMODE(before.st_mode)),
                        recordedSha256=expected, matchesRecorded=external['sha256'] == expected if expected else None))


def main():
    output = HERE / 'host-capture.json'
    if output.exists():
        raise ValueError('Host capture already exists; reconcile before replay')
    if not os.path.ismount(LAB) or shutil.disk_usage(STORAGE.EXTERNAL).free < 60 * 1024**3:
        raise RuntimeError('Source volume or external storage reserve unavailable')
    evidence, objects = [], []
    for run in ['20261121T001342Z-7328f0ad', '20261121T001913Z-6f3d0e70']:
        stage = ROOT / 'attempts' / run
        tree(stage / 'source', evidence)
        for name in ['result.json', 'guest-result.json', 'artifacts.json', 'build-lock.json']:
            source(stage / name, evidence)
        for name in ['README.txt', 'jetson-validation.json', 'partition-table.json', 'SHA256SUMS']:
            source(stage / 'outputs' / name, evidence)
    tree(SECONDARY / 'source', evidence)
    tree(SECONDARY / 'boot-unit-fix', evidence)
    for name in ['result.json', 'build-lock.json', 'warm-build-artifacts.json', 'hardware-aos-observation.json',
                 'hardware-aos-boot.json', 'headless-restart-result.json', 'nft-counter-repair.json',
                 'storage-order-repair.json', 'compose-root.log']:
        source(SECONDARY / name, evidence)
    for name in ['result.json', 'retained-boot-receipt.json', 'builder-source-revisions.json', 'continuation.json',
                 'working-configuration-after-scope-correction.json', 'g011-image.log']:
        source(NVME / name, evidence)
    for name in ['jetson-cutover.py', 'prepare-reboot.py', 'boot-health.py', 'boot-health.json', 'restart-health.json',
                 'result.json', 'main-return-acceptance.json', 'main-return-local-health.json',
                 'main-return-cloud.json', 'prepare-boot.log', 'write.log', 'cold-map.json',
                 '20-jetson-nvme-network.conf', 'seed/manifest.json']:
        source(NVME / 'cutover' / name, evidence)
    for stage in ['vision-tensorrt', 'vision-fp32-assessment-quota', 'vision-ipopt30',
                  'vision-double-buffer-cloud', 'vision-exchange-input-retention', 'vision-exchange-oem-delivery']:
        for name in ['prepared.json', 'result.json', 'engines.json', 'onnx-reference.json', 'package-inputs.json',
                     'runtime-source-preflight.json', 'native-readback.json', 'adapter-proof.json']:
            source(SECONDARY / stage / name, evidence)
    for relative in ['vision-double-buffer-cloud/bundle/perception/arm64/app',
                     'vision-ipopt30/bundle/service/arm64/app']:
        app = SECONDARY / relative
        source(app / 'service-manifest.json', evidence)
        tree(app / 'notices', evidence)
        source(app / 'entry.py', evidence)
        for child in app.iterdir():
            if child.is_dir() and child.name in ('vision_perception', 'vision_assessment', 'common'):
                tree(child, evidence)
    source(LAB / 'sdv-carplay/.local/worktrees/pi-test-v0.11-integration/releases/v0.11/manifest.json', evidence)
    source(LAB / 'sdv-carplay/.local/worktrees/vision-rtsp-recovery/.local/qualification-runs/'
           '20261124T005000Z-ms2cbtdi/evidence/boot-kit/sha256.json', evidence)
    base = ROOT / 'attempts/20261121T001913Z-6f3d0e70/outputs'
    artifact(base / 'jetson-orin-nano-aoscore-nvme.img.zst', objects, 'original-delivery-disk',
             '33d90aea8673f7822a8ccff7ceb28d73229cc6543c693ceeb0f807f9d6a0e450')
    artifact(base / 'jetson-image-aos-jetson-orin-nano-devkit-nvme.rootfs-20261121001413.spdx.tar.zst',
             objects, 'original-delivery-sbom', 'b5d2828182fd0c9622ec8dd836507f3573c5847b4439c1eca7a97a1ba1c94c9a')
    artifact(LAB / 'Raspberry Pi 5 - SDV Cockpit/builds/vm/cache/ubuntu-22.04-server-cloudimg-arm64.img',
             objects, 'builder-base', 'e720ae083f93baae47ac9b76a096243fe1027f60998cf1127a47a74c880f64ed')
    boot_receipt = json.loads((NVME / 'retained-boot-receipt.json').read_text())
    for path in sorted((NVME / 'outputs/retained-boot').iterdir()):
        artifact(path, objects, 'retained-nvme-boot', boot_receipt['files'].get(path.name))
    seed = json.loads((NVME / 'cutover/seed/manifest.json').read_text())
    for segment in seed['segments']:
        artifact(NVME / 'cutover/seed' / segment['file'], objects, 'nvme-public-boot-segment',
                 segment['transfer_sha256'])
    for relative, prepared in [('vision-double-buffer-cloud/bundle/batch.tar.gz', 'vision-double-buffer-cloud'),
                                ('vision-ipopt30/bundle/batch.tar.gz', 'vision-ipopt30')]:
        expected = json.loads((SECONDARY / prepared / 'prepared.json').read_text())['bundleSha256']
        artifact(SECONDARY / relative, objects, 'vision-service-bundle', expected)
    models = json.loads((SECONDARY / 'vision-tensorrt/engines.json').read_text())
    for name, model in models.items():
        artifact(SECONDARY / ('vision-double-buffer-cloud/bundle/perception/arm64/app/models/' + name + '.plan'),
                 objects, 'fp32-tensorrt-plan', model['planSha256'])
        artifact(SECONDARY / ('vision-cpu-replay/bundle-perception/service/arm64/app/models/' + name + '_fp32.onnx'),
                 objects, 'fp32-onnx-source', model['modelSha256'])
    output.write_text(json.dumps(dict(schema=1, status='PASS', capturedAt=datetime.now(timezone.utc).isoformat(),
        evidence=evidence, objects=objects, standAccessed=False, privateStateCopied=False), indent=2) + '\n')
    print(json.dumps(dict(evidence=len(evidence), publicObjects=len(objects),
                         recordedMismatches=[x['source'] for x in objects if x['matchesRecorded'] is False])))


if __name__ == '__main__':
    main()
