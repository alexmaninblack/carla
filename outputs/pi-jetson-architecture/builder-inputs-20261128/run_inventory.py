#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Sequential Builder inventory scenario: start, read existing inputs, stop."""

import contextlib
import argparse
from datetime import datetime, timezone
import importlib.machinery
import importlib.util
import io
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shlex
import socket
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
LAB = Path('/Volumes/SDV-Lab')
DEV = Path('/Volumes/SDV-Dev/sdv')
CONTROLLERS = {
    'jetson-arm64': LAB / 'sdv-carplay/tools/build/jetson_builder.py',
    'aaos-arm64': LAB / 'sdv-carplay/tools/backend/scripts/rpi5_builder.py',
    'aos-yocto': DEV / 'workspace/aosedge-sdv-demo/scripts/r6-1-builder',
    'sdv-arm64': LAB / 'Xen - Renesas Gen5/tools/arm64_builder.py',
}
PORTS = {'jetson-arm64': 10029, 'aaos-arm64': 10027,
         'aos-yocto': 10024, 'sdv-arm64': 10028}
ROOTS = {
    'jetson-arm64': ['/home/builder/jetson'],
    'aaos-arm64': ['/home/builder/aaos-rpi5', '/home/builder/pi5-recovery',
                   '/srv/sdv/workspaces', '/srv/sdv-netboot'],
    'aos-yocto': ['/home/yocto/r61-build', '/home/yocto/yocto-cache'],
    'sdv-arm64': ['/srv/sdv/workspaces', '/srv/sdv-netboot'],
}
EXPECTED = {
    'jetson-arm64': [
        '/home/builder/jetson/attempts/20261121T043318Z-166b709f/outputs/'
        'jetson-image-aos-jetson-orin-nano-devkit-nvme.rootfs-20261121043729.tegraflash.tar.gz'],
    'aaos-arm64': [], 'aos-yocto': [], 'sdv-arm64': [],
}
CAMPAIGN_PATH = HERE / 'campaign.json'


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def record(value):
    temporary = CAMPAIGN_PATH.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(CAMPAIGN_PATH)


def load(name):
    path = CONTROLLERS[name]
    sys.path.insert(0, str(path.parent))
    if name == 'aos-yocto':
        volume = plistlib.loads(subprocess.check_output(
            ['diskutil', 'info', '-plist', '/Volumes/SDV-Dev']))
        os.environ.update(R61_BUILDER_ROOT=str(DEV / 'build/factory-builder'),
                          R61_BUILDER_VOLUME_UUID=volume['VolumeUUID'],
                          R61_BUILDER_SSH_PORT='10024')
    loader = importlib.machinery.SourceFileLoader('inventory_' + name.replace('-', '_'), str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    if name == 'aos-yocto':
        # The retained disk was expanded; admit its current exact capacity.
        info = json.loads(subprocess.check_output(
            ['qemu-img', 'info', '--output=json', str(module.OVERLAY)]))
        if info['virtual-size'] != 320 * 1024**3:
            raise RuntimeError('Unexpected retained Factory disk capacity')
        module.DISK_GIB = 320
    return module


def assert_ports_closed():
    for name, port in PORTS.items():
        with socket.socket() as probe:
            probe.settimeout(0.2)
            if probe.connect_ex(('127.0.0.1', port)) == 0:
                raise RuntimeError('Builder already reachable: ' + name)


def main():
    global CAMPAIGN_PATH
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='+', choices=list(CONTROLLERS))
    parser.add_argument('--campaign', default='campaign.json')
    parser.add_argument('--request-file', type=Path)
    parser.add_argument('--report-suffix', default='')
    args = parser.parse_args()
    if Path(args.campaign).name != args.campaign:
        raise ValueError('Campaign filename must be local to the evidence directory')
    if args.report_suffix and (not args.report_suffix.startswith('-')
                              or not args.report_suffix[1:].replace('-', '').isalnum()):
        raise ValueError('Invalid report suffix')
    requests = json.loads(args.request_file.read_text()) if args.request_file else {}
    CAMPAIGN_PATH = HERE / args.campaign
    if CAMPAIGN_PATH.exists():
        raise ValueError('Campaign evidence already exists; reconcile instead of replaying')
    assert_ports_closed()
    volume = plistlib.loads(subprocess.check_output(
        ['diskutil', 'info', '-plist', str(LAB)]))
    if volume['VolumeUUID'].upper() != 'A9523BCA-821F-4A69-B71B-514D4EC85458':
        raise RuntimeError('SDV-Lab volume identity changed')
    campaign = dict(schema=1, startedAt=timestamp(), status='RUNNING',
                    authorization='Sequential VM startup for read-only input inventory. No builds or stand changes.',
                    builders=[])
    campaign['guestScriptSha256'] = hashlib.sha256((HERE / 'guest_inventory.py').read_bytes()).hexdigest()
    record(campaign)
    scratch = WORKSPACE / '.tmp'
    scratch.mkdir(exist_ok=True)
    script = (HERE / 'guest_inventory.py').read_text()
    for name in CONTROLLERS:
        if args.only and name not in args.only:
            continue
        assert_ports_closed()
        entry = dict(id=name, startedAt=timestamp(), status='RUNNING',
                     controller=str(CONTROLLERS[name]))
        campaign['builders'].append(entry)
        record(campaign)
        print(name + ': starting retained VM', flush=True)
        module = load(name)
        if name == 'aos-yocto':
            entry['retainedDiskCapacityGiB'] = 320
            entry['capacityAdmission'] = (
                'Existing expanded disk; controller default 220 GiB overridden '
                'only in this inventory process.')
        proc = None
        lifecycle = io.StringIO()
        with tempfile.TemporaryDirectory(prefix='builder-inputs-', dir=scratch) as temporary:
            temp = Path(temporary)
            try:
                with contextlib.redirect_stdout(lifecycle):
                    if name == 'jetson-arm64':
                        module.preflight()
                        lock = module.configuration()
                        vm = module.ROOT / 'builds/vm'
                        proc = module.start(lock['builder'], vm, temp)
                        module.connect(lock['builder'], vm, temp, proc)
                        ssh = module.ssh_args(lock['builder'], vm)
                    elif name == 'aos-yocto':
                        module.start(False)
                        ssh = module.ssh_base()
                        ssh[-1:-1] = ['-o', 'ConnectTimeout=5']
                        known = subprocess.run(['ssh-keygen', '-F', '[127.0.0.1]:10024',
                            '-f', str(module.KNOWN_HOSTS)], capture_output=True)
                        if known.returncode:
                            ssh[-1:-1] = ['-o', 'HostKeyAlias=[127.0.0.1]:10023']
                    else:
                        module.start()
                        ssh = module.ssh_args()
                deadline = time.monotonic() + 180
                while True:
                    ready = subprocess.run(ssh + ['true'], capture_output=True, timeout=8)
                    if ready.returncode == 0:
                        break
                    if time.monotonic() > deadline:
                        raise RuntimeError('Authenticated SSH readiness timed out')
                    time.sleep(2)
                print(name + ': reading existing source, package and cache metadata', flush=True)
                request = dict(id=name, roots=ROOTS[name], expectedFiles=EXPECTED[name])
                request.update(requests.get(name, {}))
                command = 'python3 -B - ' + shlex.quote(json.dumps(request))
                result = subprocess.run(ssh + [command], input=script, text=True,
                                        capture_output=True, timeout=1200)
                if result.returncode:
                    entry['guestError'] = result.stderr[-3000:]
                    raise RuntimeError('Guest inventory failed')
                data = json.loads(result.stdout)
                filename = name + args.report_suffix + '.json'
                (HERE / filename).write_text(json.dumps(data, indent=2) + '\n')
                entry.update(status='PASS', inventory=filename,
                             repositories=len(data['gitRepositories']),
                             androidWorkspaces=len(data['androidWorkspaces']),
                             metadataFiles=len(data['metadataFiles']))
            except Exception as error:
                entry.update(status='FAILED', error=str(error))
            finally:
                print(name + ': shutting down owned VM', flush=True)
                with contextlib.redirect_stdout(lifecycle):
                    if name == 'jetson-arm64':
                        if proc is not None:
                            module.stop(lock['builder'], vm, proc)
                    else:
                        module.stop()
                assert_ports_closed()
                entry.update(stoppedAt=timestamp(), sshListenersClosed=True)
                (HERE / (name + args.report_suffix + '-lifecycle.txt')).write_text(lifecycle.getvalue())
                record(campaign)
        print(name + ': ' + entry['status'] + '; VM stopped', flush=True)
    campaign.update(status='PASS' if all(e['status'] == 'PASS' for e in campaign['builders'])
                    else 'PARTIAL', finishedAt=timestamp())
    record(campaign)
    print('Campaign: ' + campaign['status'], flush=True)


if __name__ == '__main__':
    main()
