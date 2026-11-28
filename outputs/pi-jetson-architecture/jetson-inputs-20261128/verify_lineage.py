#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Verify public Jetson payload relationships against retained installation evidence."""

from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import time

from verify_jetson import HERE, digest, load, oid


def sha_stream(stream):
    value, size = hashlib.sha256(), 0
    for block in iter(lambda: stream.read(4 * 1024**2), b''):
        value.update(block)
        size += len(block)
    return value.hexdigest(), size


def main():
    report_path = HERE / 'lineage-verification.json'
    if report_path.exists():
        raise ValueError('Lineage verification receipt already exists')
    began = time.monotonic()
    host = load('host-capture.json')
    records = {r['path']: r for r in host['evidence'] if 'retainedPath' in r}

    def evidence(suffix):
        record = next(r for path, r in records.items() if path.endswith(suffix))
        path = HERE / record['retainedPath']
        if digest(path) != record['sha256']:
            raise ValueError('Installation evidence digest mismatch')
        return json.loads(path.read_text())

    base = 'attempts/20261121T001342Z-7328f0ad/'
    delivery = 'attempts/20261121T001913Z-6f3d0e70/'
    secondary = 'aos-secondary/20261121T043318Z-166b709f/'
    nvme = 'nvme-preparation/20261122T035714Z-nvme-camera/'
    for stage in [base, delivery, secondary]:
        if evidence(stage + 'result.json')['status'] != 'PASS':
            raise ValueError('Unsuccessful lineage stage')
    validation = evidence(delivery + 'outputs/jetson-validation.json')
    if validation['source_run_id'] != '20261121T001342Z-7328f0ad':
        raise ValueError('Delivery source build mismatch')
    build_lock = evidence(delivery + 'build-lock.json')
    upstream = {r['name'].removeprefix('layer-'): r for r in load('git-sources-resume.json')['objects']
                if r['name'].startswith('layer-')}
    for source in build_lock['sources']:
        if upstream[source['name']]['head'] != source['revision']:
            raise ValueError('Build/source-layer revision mismatch')
    exports = load('export-campaign.json')['objects']
    archive = next(r for r in exports if r['name'].endswith('.tegraflash.tar.gz'))
    rootfs = next(r for r in exports if r['name'].endswith('.ext4'))
    current_boot = [r for r in host['objects'] if r['role'] == 'retained-nvme-boot']
    by_size = {r['external']['bytes']: r for r in current_boot if r['external']['bytes'] > 100000}
    boot_links, root_link = [], None
    with tarfile.open(archive['external']['path'], 'r|gz') as source:
        for member in source:
            if not member.isfile():
                continue
            if member.name.endswith('.ext4') and member.size == rootfs['external']['bytes']:
                value, size = sha_stream(source.extractfile(member))
                if value != rootfs['external']['sha256']:
                    raise ValueError('Tegraflash and original secondary rootfs differ')
                root_link = dict(member=member.name, bytes=size, sha256=value)
            elif member.size in by_size:
                value, size = sha_stream(source.extractfile(member))
                expected = by_size[size]
                if value == expected['external']['sha256']:
                    boot_links.append(dict(member=member.name, retainedFile=Path(expected['source']).name,
                                           bytes=size, sha256=value))
    if root_link is None:
        raise ValueError('Secondary rootfs missing from original boot archive')
    if not all(r['matchesRecorded'] for r in current_boot):
        raise ValueError('NVMe boot files differ from migration receipt')
    seed = evidence(nvme + 'cutover/seed/manifest.json')
    segment_proofs = []
    for segment in seed['segments']:
        record = next(r for r in host['objects'] if r['role'] == 'nvme-public-boot-segment'
                      and Path(r['source']).name == segment['file'])
        if record['external']['sha256'] != segment['transfer_sha256']:
            raise ValueError('NVMe seed transfer digest mismatch')
        with gzip.open(record['external']['path'], 'rb') as stream:
            value, size = sha_stream(stream)
        if size != segment['bytes'] or value != segment['sha256']:
            raise ValueError('NVMe public boot-segment contents mismatch')
        segment_proofs.append(dict(file=segment['file'], bytes=size, sha256=value))
    installed = evidence(nvme + 'cutover/result.json')
    if installed['status'] != 'PASS' or not installed['jetson_booted_from_nvme'] or installed['nfs_mounts']:
        raise ValueError('Retained NVMe installation evidence failed')
    service_proofs = []
    for record in [r for r in host['objects'] if r['role'] == 'vision-service-bundle']:
        if not record['matchesRecorded']:
            raise ValueError('Signed service bundle changed')
        stage = 'vision-double-buffer-cloud' if '/vision-double-buffer-cloud/' in record['source'] else 'vision-ipopt30'
        prepared = evidence(secondary + stage + '/prepared.json')
        with tarfile.open(record['external']['path']) as outer:
            member = next(m for m in outer if m.name.endswith('/batch.tar.gz'))
            inner_raw = outer.extractfile(member).read()
        checks, versions = {}, []
        with tarfile.open(fileobj=io.BytesIO(inner_raw)) as inner:
            for member in inner:
                if not member.isfile():
                    continue
                if member.name.endswith('.plan'):
                    checks[Path(member.name).stem], _ = sha_stream(inner.extractfile(member))
                elif member.name.endswith('/libvision_assessment.so'):
                    checks['nativeAssessment'], _ = sha_stream(inner.extractfile(member))
                elif member.name.endswith('/service-manifest.json'):
                    versions.append(json.loads(inner.extractfile(member).read())['version'])
        if versions != [prepared['version']]:
            raise ValueError('Service manifest/version mismatch')
        for name, value in prepared.get('fp32Engines', {}).items():
            if checks.get(name) != value:
                raise ValueError('FP32 engine differs from prepared package')
        if 'nativeSha256' in prepared and checks.get('nativeAssessment') != prepared['nativeSha256']:
            raise ValueError('Native Assessment payload mismatch')
        service_proofs.append(dict(stage=stage, version=prepared['version'], members=checks,
                                   signedBundleSha256=record['external']['sha256']))
    native = load('native-assessment-binding.json')
    if oid('commit', native['commitObject'].encode()) != native['revision']:
        raise ValueError('Native Assessment source revision mismatch')
    if digest(native['objects'][0]['external']['path']) != native['sourceArchiveSha256']:
        raise ValueError('Recorded native compilation archive unavailable')
    if native['librarySha256'] != next(s['members']['nativeAssessment'] for s in service_proofs
                                     if 'nativeAssessment' in s['members']):
        raise ValueError('Native compile and delivered Assessment library mismatch')
    result = dict(status='PASS', finishedAt=datetime.now(timezone.utc).isoformat(),
        elapsedSeconds=round(time.monotonic() - began, 3), sourceBuild='20261121T001342Z-7328f0ad',
        deliveryRun='20261121T001913Z-6f3d0e70', secondaryRun='20261121T043318Z-166b709f',
        sourceLayersMatched=len(build_lock['sources']), tegraflashRootfsLink=root_link,
        tegraflashBootLinks=boot_links, retainedNvmeBootFiles=len(current_boot), nvmePublicSegments=segment_proofs,
        recordedMigratedBytes=installed['migrated_bytes_verified'], services=service_proofs,
        assessmentSourceArchiveVerified=True, privateStateReadOrCopied=False,
        installedStateScope='Retained acceptance records only; no current physical-device read',
        compilationRun=False, standAccessed=False)
    report_path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status='PASS',rootfsArchiveLinked=True,bootLinks=len(boot_links),
                         nvmeBootFiles=len(current_boot),services=[s['version'] for s in service_proofs])))


if __name__ == '__main__':
    main()
