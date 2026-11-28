#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Seal captured input evidence into an offline, replay-checked source catalog."""

import gzip
import json
from pathlib import Path
import tarfile
import tempfile

from source_binding import GitStore, captured_entries, file_digest, sha256


HERE = Path(__file__).resolve().parent
ROOT = '/srv/sdv/workspaces/aosedge-domd-platform/20261112T200533Z/'
SM = 'aos-servicemanager'
CM = 'aos-communicationmanager'
INVENTORY = 'inventory-node-LogPX4/native'
CM_FINAL = 'har-cm-final-u5LApcRc'
CM_CAPACITY = 'carplay-ota-cm-capacity-9uwLdKFy'
HAR_CLOUD = 'har-cloud-ids-afdVgP8A'


def load(name):
    return json.loads((HERE / name).read_text())


def save(name, data):
    (HERE / name).write_text(json.dumps(data, indent=2) + '\n')


def object_record(record):
    path = Path(record['path'])
    return dict(relativePath=str(path.relative_to('/Volumes/SDV-Releases/pi-jetson-inputs')),
                bytes=record['bytes'], sha256=record['sha256'])


def retained_patch(store, before, after, name):
    raw = store.patch(before, after)
    if store.replay(before, raw) != after:
        raise ValueError('Canonical patch replay mismatch: ' + name)
    path = HERE / 'patches' / (name + '.patch')
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(raw)
    return dict(path=str(path.relative_to(HERE)), bytes=len(raw), sha256=sha256(raw))


def layer_plan(name):
    if name == INVENTORY:
        return SM, [], True
    if name == CM_FINAL:
        return CM, [], True
    if name == CM_CAPACITY:
        return CM, [CM_FINAL], True
    if name.startswith('har-'):
        return SM, [INVENTORY], True
    if name.startswith('carplay-ota-nvme-'):
        return SM, [HAR_CLOUD], True
    if name.startswith('carplay-ota-cm-driverui-'):
        return CM, [CM_FINAL], True
    if name == 'carplay-ota-cm-inventory-sljwbFf0':
        return CM, [CM_FINAL, CM_CAPACITY], True
    if name == 'carplay-ota-cm-inventory-6e5hvEkK':
        # No stage receipt or command identifies this experiment's lowerdir.
        # Its complete upper delta is bound to the authenticated CM source.
        return CM, [], False
    raise ValueError('Unclassified source layer: ' + name)


def stage_input(source, name, package):
    filename = Path(source['path']).name
    target = 'stage orchestration/evidence'
    if filename.startswith('slot-'):
        target = 'systemd-slot-component'
    elif filename in ('cm-launcher-monitoring.patch', 'cm-late-preinstalled-components.patch'):
        target = 'service-update-deps/aos_core_lib_cpp'
    elif filename.startswith('configure-aosedge-runtime-capacity'):
        target = 'service-update-deps/aos_core_lib_cpp'
    elif filename.endswith('.patch'):
        target = package + '-git'
    elif filename.endswith(('.hpp', '.cpp')):
        target = package + '-git'
    record = dict(path=source['path'], sha256=source['sha256'], bytes=source['bytes'], sourceTarget=target)
    if 'text' in source:
        raw = source['text'].encode()
        if len(raw) != source['bytes'] or sha256(raw) != source['sha256']:
            raise ValueError('Stage input digest mismatch: ' + filename)
        path = HERE / 'stage-inputs' / name.replace('/', '--') / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        record['retainedPath'] = str(path.relative_to(HERE))
    return record


def main():
    aaos = load('aaos-arm64.json')
    assets = load('aaos-arm64-source-assets.json')
    native_assets = load('sdv-arm64-source-assets.json')
    context = load('sdv-source-context.json')
    capacity = load('sdv-arm64-capacity.json')
    discovery = load('sdv-overlay-discovery.json')
    baseline = load('provenance/external-binary-baseline.json')
    old_hashes = {x['local_source']: x['recorded_baseline_sha256'] for x in baseline['changes']}
    lock = dict(schema=1, purpose='Offline retained input/source binding; no compilation or deployment',
                externalRoot='/Volumes/SDV-Releases/pi-jetson-inputs', externalObjects={},
                aaos={}, native=dict(upstreams=[], bases=[], sourceRoots={}, layers=[], overlays=[]))
    lock['externalObjects']['aaos-prebuilts'] = object_record(aaos['externalArchive'])
    lock['externalObjects']['kernel-source'] = object_record(assets['exportedInputs'][0]['external'])
    members = []
    for source in aaos['artifacts']:
        relative = str(Path(source['path']).relative_to('/home/builder/aaos-rpi5/source'))
        members.append(dict(path=relative, bytes=source['bytes'], mode=source['mode'],
                            sha256=source['sha256'], recordedBaselineSha256=old_hashes[source['path']],
                            matchesRecordedBaseline=source['sha256'] == old_hashes[source['path']]))
    lock['aaos'].update(artifactObject='aaos-prebuilts', members=members,
                        projects=[dict(path=p['path'], head=p['head'], status=p['status'])
                                  for p in aaos['projects']],
                        statusCorrection='Porcelain -z preserves leading spaces; prior first paths were truncated')
    for item in native_assets['exportedInputs']:
        lock['externalObjects'][item['name']] = object_record(item['external'])
        lock['native']['upstreams'].append(dict(name=item['name'], commit=item['commit'],
                                                object=item['name'], mirror=item['mirror']))
    captures = ['aaos-arm64.json', 'aaos-arm64-source-assets.json', 'sdv-source-context.json',
                'sdv-overlay-discovery.json', 'sdv-arm64-capacity.json']
    lock['captures'] = {name: file_digest(HERE / name) for name in captures}
    lock['native']['slotOwnerBinding'] = load('provenance/slot-owner-binding.json')
    with tempfile.TemporaryDirectory(prefix='input-source-seal-') as temp:
        store = GitStore(Path(temp) / 'objects.git')
        for item in native_assets['exportedInputs']:
            store.import_bundle(item['external']['path'], item['name'], item['commit'])
        components = {SM: {}, CM: {}}
        for index, item in enumerate(context['sourceBases']):
            if not item['tree']['exists']:
                continue
            identity = item['package'] + '--' + item['relative'].replace('/', '--')
            entries = captured_entries(item['tree'])
            git = item['git']
            before = git['head'] if git else store.empty
            if git:
                for change in git['status']:
                    if 'D' not in change['status'] and change['path'] not in entries:
                        raise ValueError('Changed source excluded from capture: ' + change['path'])
            deleted = [s['path'] for s in (git or {}).get('status', []) if 'D' in s['status']]
            after = store.tree(before, entries, deleted)
            store.verify_entries(after, entries)
            patch = retained_patch(store, before, after, 'base--' + identity)
            lock['native']['bases'].append(dict(id=identity, package=item['package'], relative=item['relative'],
                capture='sdv-source-context.json', index=index, base=before, tree=after, patch=patch,
                capturedFiles=len(entries), omittedUnchangedPaths=[n['relativePath'] for n in item['tree']['nodes']
                                                                  if 'omitted' in n],
                scope='Captured public source plus unchanged authenticated upstream blobs; '
                      'no runtime/generated secrets'))
            components[item['package']][item['relative']] = after
        for package, values in components.items():
            lock['native']['sourceRoots'][package] = dict(tree=store.compose(values), components=values)
        layer_data = {}
        for capture, data in [('sdv-source-context.json', context), ('sdv-arm64-capacity.json', capacity)]:
            for index, tree in enumerate(data['layers']):
                name = tree['path'].removeprefix(ROOT).removesuffix('/sources/upper')
                layer_data[name] = dict(capture=capture, index=index, tree=tree)
        stage_files = {}
        for overlay in discovery['overlays']:
            stage_files[overlay['stage']] = overlay['stageFiles']
        for source in context['parentStageFiles'] + capacity['parentStageFiles']:
            stage_files.setdefault(str(Path(source['path']).parent), []).append(source)
        ordered = [INVENTORY, CM_FINAL, CM_CAPACITY]
        ordered += [name for name in layer_data if name not in ordered]
        for name in ordered:
            item = layer_data[name]
            package, parents, verified = layer_plan(name)
            before = lock['native']['sourceRoots'][package]['tree']
            # A directory listed in lowerdir contributes its own upper files only;
            # it does not recursively inherit the layers from its earlier mount.
            for parent in parents:
                before = store.tree(before, captured_entries(layer_data[parent]['tree']))
            entries = captured_entries(item['tree'])
            after = store.tree(before, entries)
            store.verify_entries(after, entries)
            patch = retained_patch(store, before, after, 'layer--' + name.replace('/', '--'))
            stage = item['tree']['path'].removesuffix('/sources/upper')
            inputs = [stage_input(f, name, package)
                      for f in stage_files.get(stage, []) if 'sha256' in f]
            record = dict(id=name, package=package, capture=item['capture'], index=item['index'],
                          path=item['tree']['path'], lowerLayersLowToHigh=parents,
                          historicalLowerdirVerified=verified, beforeTree=before, tree=after,
                          upperFiles=len(entries), patch=patch, originalStageInputs=inputs)
            if not verified:
                record['limitation'] = 'Canonical upper delta against CM working base; historical lowerdir unrecorded'
            lock['native']['layers'].append(record)
        for overlay in discovery['overlays']:
            name = overlay['stage'].removeprefix(ROOT)
            layer = next(x for x in lock['native']['layers'] if x['id'] == name)
            files = captured_entries(layer_data[name]['tree'])
            targets = sorted({path.split('/')[0] for path in files})
            lock['native']['overlays'].append(dict(stage=name, upper=overlay['upper']['path'],
                layer=name, package=layer['package'], sourceTargets=targets, patch=layer['patch']['path'],
                upstreamCommit='9d613a46df3c7f550062e2f19ae3406c57715694',
                coreLibCommit='5560291ba6914e36a5b841ade4d8fc54134a9e91',
                historicalLowerdirVerified=layer['historicalLowerdirVerified']))
        source_archive = assets['exportedInputs'][0]['external']['path']
        prefix = '/home/builder/aaos-netboot-kernel/source/'
        changed = [x for x in assets['sourceInputs'] if x['path'].startswith(prefix)]
        original, retained, source_files = {}, {}, []
        with tarfile.open(source_archive) as archive:
            for node in changed:
                relative = node['path'].removeprefix(prefix).split('/', 1)[1]
                member_name = node['path'].removeprefix(prefix)
                member = archive.getmember(member_name)
                raw = archive.extractfile(member).read()
                mode = '100755' if member.mode & 0o111 else '100644'
                original[relative] = (mode, raw)
                retained[relative] = (mode, node['text'].encode())
                source_files.append(dict(path=relative, archiveMember=member_name,
                                         baseSha256=sha256(raw), sha256=node['sha256'], bytes=node['bytes']))
        original_tree = store.tree(store.empty, original)
        retained_tree = store.tree(original_tree, retained)
        kernel_patch = retained_patch(store, original_tree, retained_tree, 'kernel-current-three-files')
        with tarfile.open(aaos['externalArchive']['path']) as archive:
            image = archive.extractfile('device/brcm/rpi5-kernel/Image').read()
            start = image.index(b'IKCFG_ST')
            end = image.index(b'IKCFG_ED', start)
            config = gzip.decompress(image[start + 8:end])
            (HERE / 'kernel' / 'image.config').write_bytes(config)
            banner_start = image.index(b'Linux version ')
            banner = image[banner_start:image.index(b'\0', banner_start)].decode(errors='replace')
        lock['aaos']['kernel'] = dict(sourceObject='kernel-source',
            commit='1bc0869a3e521e36b5802396b193e9012a8a0015',
            sourceUrl='https://github.com/raspberry-vanilla/android_kernel_brcm_rpi',
            retainedSourceFiles=source_files, beforeTree=original_tree, tree=retained_tree, patch=kernel_patch,
            imageConfig=dict(path='kernel/image.config', bytes=len(config), sha256=sha256(config)),
            imageBanner=banner,
            scope='Three known source modifications only; unchanged kernel tree not fully re-audited',
            provenanceLimit='Current retained source patch differs from the earlier snapshot; '
                            'no new build links it to Image',
            privateSigningMaterial='Not captured; exact signed module bytes are retained in the artifact archive')
    save('bindings.lock.json', lock)
    print(json.dumps(dict(artifacts=len(members), overlays=len(lock['native']['overlays']),
                          layers=len(lock['native']['layers']), bases=len(lock['native']['bases']),
                          baselineMatches=sum(x['matchesRecordedBaseline'] for x in members))))


if __name__ == '__main__':
    main()
