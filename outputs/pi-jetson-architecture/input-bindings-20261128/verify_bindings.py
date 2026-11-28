#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Run the offline input-restore scenario without VMs, mounts or compilation."""

import argparse
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import tarfile
import tempfile
import time

from source_binding import GitStore, captured_entries, checked_archive, file_digest, safe_relative, sha256


HERE = Path(__file__).resolve().parent


def checked_file(record):
    path = HERE / safe_relative(record['path'])
    raw = path.read_bytes()
    if len(raw) != record['bytes'] or sha256(raw) != record['sha256']:
        raise ValueError('Packet input digest mismatch: ' + record['path'])
    return raw


def verify(lock, external_root, scratch, restore_to=None):
    """Verify immutable inputs, replay source patches and check restored bytes."""
    paths = {}
    for name, record in lock['externalObjects'].items():
        path = external_root / safe_relative(record['relativePath'])
        if path.is_symlink() or path.stat().st_size != record['bytes'] or file_digest(path) != record['sha256']:
            raise ValueError('External input digest mismatch: ' + name)
        paths[name] = path
    captures = {}
    for name, digest in lock['captures'].items():
        path = HERE / safe_relative(name)
        if file_digest(path) != digest:
            raise ValueError('Capture digest mismatch: ' + name)
        captures[name] = json.loads(path.read_text())
    restore_to = restore_to or scratch / 'restored-aaos'
    count = checked_archive(paths['aaos-prebuilts'], lock['aaos']['members'], restore_to)
    print('AAOS: restored and checked every artifact byte and mode', flush=True)
    image = (restore_to / 'device/brcm/rpi5-kernel/Image').read_bytes()
    start = image.index(b'IKCFG_ST')
    end = image.index(b'IKCFG_ED', start)
    config = gzip.decompress(image[start + 8:end])
    if config != checked_file(lock['aaos']['kernel']['imageConfig']):
        raise ValueError('Embedded Image configuration mismatch')
    if not all(value in config.splitlines() for value in (b'CONFIG_NFS_FS=y', b'CONFIG_NFS_V3=y')):
        raise ValueError('Required built-in NFS configuration missing')
    versions = set()
    modules = list((restore_to / 'device/brcm/rpi5-kernel/modules').glob('*.ko'))
    for module in modules:
        raw = module.read_bytes()
        start = raw.index(b'vermagic=') + len(b'vermagic=')
        versions.add(raw[start:raw.index(b'\0', start)].decode())
    if len(versions) != 1 or not next(iter(versions)).startswith('6.18.33-v8-netboot-g1bc0869a3e52 '):
        raise ValueError('Kernel module release mismatch')
    store = GitStore(scratch / 'source-restore.git')
    for upstream in lock['native']['upstreams']:
        store.import_bundle(paths[upstream['object']], upstream['name'], upstream['commit'])
    for base in lock['native']['bases']:
        node = captures[base['capture']]['sourceBases'][base['index']]
        if node['package'] != base['package'] or node['relative'] != base['relative']:
            raise ValueError('Base capture reference mismatch')
        if base['base'] != ((node['git'] or {}).get('head') or store.empty):
            raise ValueError('Base upstream reference mismatch')
        entries = captured_entries(node['tree'])
        after = store.replay(base['base'], checked_file(base['patch']))
        if after != base['tree']:
            raise ValueError('Base patch replay mismatch: ' + base['id'])
        store.verify_entries(after, entries)
    for package, root in lock['native']['sourceRoots'].items():
        if store.compose(root['components']) != root['tree']:
            raise ValueError('Source-root composition mismatch: ' + package)
    slot = lock['native']['slotOwnerBinding']
    before = checked_file(slot['before'])
    if store.blob(before) != slot['blob']:
        raise ValueError('Slot owner blob mismatch')
    slot_before = store.tree(store.empty, {'pocovisstransport.cpp': ('100644', before)})
    slot_after = store.replay(slot_before, checked_file(slot['patch']))
    slot_source = next(b for b in captures['sdv-source-context.json']['sourceBases']
                       if b['relative'] == 'systemd-slot-component' and b['tree']['exists'])
    slot_nodes = captured_entries(slot_source['tree'])
    store.verify_entries(slot_after, {'pocovisstransport.cpp': slot_nodes['pocovisstransport.cpp']})
    layers = {value['id']: value for value in lock['native']['layers']}

    def entries(layer):
        tree = captures[layer['capture']]['layers'][layer['index']]
        if tree['path'] != layer['path']:
            raise ValueError('Layer capture reference mismatch')
        return captured_entries(tree)

    for layer in layers.values():
        before = lock['native']['sourceRoots'][layer['package']]['tree']
        for parent in layer['lowerLayersLowToHigh']:
            before = store.tree(before, entries(layers[parent]))
        if before != layer['beforeTree']:
            raise ValueError('Lower-layer composition mismatch: ' + layer['id'])
        upper = entries(layer)
        after = store.replay(before, checked_file(layer['patch']))
        if after != layer['tree'] or store.tree(before, upper) != after:
            raise ValueError('Layer patch replay mismatch: ' + layer['id'])
        store.verify_entries(after, upper)
        for source in layer['originalStageInputs']:
            if 'retainedPath' in source:
                checked_file(dict(source, path=source['retainedPath']))
    overlays = lock['native']['overlays']
    if len(overlays) != 14 or len({o['stage'] for o in overlays}) != 14:
        raise ValueError('Expected exactly fourteen unique overlay bindings')
    for overlay in overlays:
        layer = layers[overlay['layer']]
        expected_upper = layer['path'] + '/' + layer['package'] + '-git'
        if overlay['patch'] != layer['patch']['path'] or overlay['upper'] != expected_upper:
            raise ValueError('Overlay source/patch association mismatch')
    print('Native sources: all base and overlay patches replayed exactly', flush=True)
    original, retained = {}, {}
    kernel = lock['aaos']['kernel']
    source_inputs = captures['aaos-arm64-source-assets.json']['sourceInputs']
    with tarfile.open(paths['kernel-source'], 'r:gz') as archive:
        for record in kernel['retainedSourceFiles']:
            member = archive.getmember(safe_relative(record['archiveMember']))
            if not member.isfile():
                raise ValueError('Non-file kernel source member')
            raw = archive.extractfile(member).read()
            if sha256(raw) != record['baseSha256']:
                raise ValueError('Original kernel source mismatch')
            mode = '100755' if member.mode & 0o111 else '100644'
            original[record['path']] = (mode, raw)
            node = next(n for n in source_inputs if n['path'].endswith('/' + record['archiveMember']))
            current = node['text'].encode()
            if sha256(current) != record['sha256']:
                raise ValueError('Retained kernel source mismatch')
            retained[record['path']] = (mode, current)
    before = store.tree(store.empty, original)
    after = store.replay(before, checked_file(kernel['patch']))
    if before != kernel['beforeTree'] or after != kernel['tree']:
        raise ValueError('Kernel patch replay mismatch')
    store.verify_entries(after, retained)
    store.command('fsck', '--full', '--no-dangling')
    return dict(status='PASS', externalObjects=len(paths), artifactFiles=count, kernelModules=len(modules),
                moduleVermagic=sorted(versions), nativeBases=len(lock['native']['bases']),
                sourceLayers=len(layers), overlayBindings=len(overlays),
                verifiedHistoricalLowerdirs=sum(o['historicalLowerdirVerified'] for o in overlays),
                kernelSourceFiles=len(original), builtInNfsVerified=True,
                gitObjectIntegrityVerified=True, slotOwnerPatchReplayVerified=True,
                compilationRun=False, vmStarted=False,
                standAccessed=False, scratchCleanedOnExit=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--external-root', type=Path)
    parser.add_argument('--restore-aaos-to', type=Path, help='New destination to retain the exact restored artifacts')
    parser.add_argument('--report', type=Path, help='Write a new receipt without replacing prior evidence')
    args = parser.parse_args()
    if args.report and args.report.exists():
        raise ValueError('Verification receipt already exists')
    lock = json.loads((HERE / 'bindings.lock.json').read_text())
    external_root = args.external_root or Path(lock['externalRoot'])
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='input-offline-restore-') as temp:
        result = verify(lock, external_root, Path(temp), args.restore_aaos_to)
    result.update(finishedAt=datetime.now(timezone.utc).isoformat(),
                  elapsedSeconds=round(time.monotonic() - started, 3),
                  lockSha256=file_digest(HERE / 'bindings.lock.json'))
    if args.report:
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
