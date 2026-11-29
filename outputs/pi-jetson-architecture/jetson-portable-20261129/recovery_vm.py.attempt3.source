#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Own a disposable ARM64 VM backed only by the sealed pristine cloud image."""

import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import time
import uuid


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def port_closed(port):
    with socket.socket() as probe:
        probe.settimeout(.2)
        return probe.connect_ex(('127.0.0.1', port)) != 0


class RecoveryVM:
    def __init__(self, scratch, evidence, lock):
        self.scratch, self.evidence, self.lock = scratch, evidence, lock
        self.identity = str(uuid.uuid4())
        self.name = 'jetson-portable-restore-' + self.identity[:8]
        self.port = 10039
        self.qmp_path = Path('/tmp') / ('jetson-portable-recovery-' + str(os.getuid()) + '.qmp')
        self.disk = scratch / 'recovery.qcow2'
        self.key = scratch / 'id_ed25519'
        self.known = scratch / 'known_hosts'
        self.process = None

    def qmp(self, command):
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(10)
            connection.connect(str(self.qmp_path))
            stream = connection.makefile('rwb', buffering=0)
            json.loads(stream.readline())
            def request(name):
                stream.write((json.dumps(dict(execute=name)) + '\n').encode())
                while True:
                    reply = json.loads(stream.readline())
                    if 'error' in reply:
                        raise RuntimeError('Recovery QMP command failed')
                    if 'return' in reply:
                        return reply['return']
            request('qmp_capabilities')
            if request('query-name')['name'] != self.name or request('query-uuid')['UUID'] != self.identity:
                raise RuntimeError('QMP is not the owned recovery VM')
            return request(command)

    def ssh(self):
        return ['ssh', '-p', str(self.port), '-i', str(self.key), '-o', 'IdentitiesOnly=yes',
                '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=5',
                '-o', 'UserKnownHostsFile="' + str(self.known) + '"', 'builder@127.0.0.1']

    def start(self):
        if not port_closed(10029) or not port_closed(self.port) or self.qmp_path.exists():
            raise RuntimeError('Original Builder or recovery endpoint is active')
        required = 80 * 1024**3 + sum(g['summary']['regularBytes'] for g in self.lock['groups'])
        if shutil.disk_usage(self.scratch).free < required:
            raise RuntimeError('Insufficient host reserve for independent restoration')
        for record in [self.lock['base'], self.lock['firmware']]:
            path = Path(record['path'])
            if path.is_symlink() or path.stat().st_size != record['bytes'] or digest(path) != record['sha256']:
                raise ValueError('Sealed recovery bootstrap input mismatch')
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', self.name, '-f', str(self.key)], check=True)
        seed = self.scratch / 'seed'
        seed.mkdir()
        public = self.key.with_suffix('.pub').read_text().strip()
        (seed / 'meta-data').write_text('instance-id: ' + self.identity + '\nlocal-hostname: portable-recovery\n')
        data = ('#cloud-config\nusers:\n  - name: builder\n    uid: 1000\n    groups: [sudo]\n'
                '    sudo: ALL=(ALL) NOPASSWD:ALL\n    lock_passwd: true\n    shell: /bin/bash\n'
                '    ssh_authorized_keys:\n      - ' + json.dumps(public) + '\n'
                'ssh_pwauth: false\ndisable_root: true\npackage_update: false\npackage_upgrade: false\n'
                'growpart:\n  mode: auto\n  devices: ["/"]\nresize_rootfs: true\nwrite_files:\n'
                '  - path: /etc/jetson-portable-proof-id\n    permissions: "0444"\n    content: '
                + self.identity + '\nruncmd:\n  - [echo, PORTABLE_RESTORE_BOOTSTRAP_READY]\n')
        (seed / 'user-data').write_text(data)
        iso = self.scratch / 'seed.iso'
        subprocess.run(['hdiutil', 'makehybrid', '-quiet', '-iso', '-joliet', '-default-volume-name',
                        'cidata', '-o', str(iso), str(seed)], check=True)
        subprocess.run(['qemu-img', 'create', '-q', '-f', 'qcow2', '-F', 'qcow2', '-b',
                        self.lock['base']['path'], str(self.disk), '256G'], check=True)
        chain = json.loads(subprocess.check_output(['qemu-img', 'info', '--backing-chain', '--output=json', str(self.disk)]))
        if len(chain) != 2 or Path(chain[1]['filename']) != Path(self.lock['base']['path']):
            raise ValueError('Recovery disk is not independently backed by the pristine base')
        self.chain = chain
        self.boot()

    def resume(self, previous):
        if not port_closed(10029) or not port_closed(self.port) or self.qmp_path.exists():
            raise RuntimeError('An original/recovery endpoint is active during resume')
        self.identity = previous['vmIdentity']
        uuid.UUID(self.identity)
        self.name = 'jetson-portable-restore-' + self.identity[:8]
        if not self.disk.is_file() or not self.key.is_file() or not self.known.is_file():
            raise ValueError('Preserved diagnostic VM transport/disk is incomplete')
        chain = json.loads(subprocess.check_output(
            ['qemu-img', 'info', '--backing-chain', '--output=json', str(self.disk)]))
        if len(chain) != 2 or Path(chain[1]['filename']) != Path(self.lock['base']['path']):
            raise ValueError('Preserved VM does not have the admitted pristine backing chain')
        self.chain = chain
        self.boot(resuming=True)

    def boot(self, resuming=False):
        iso = self.scratch / 'seed.iso'
        serial = self.evidence / 'recovery-serial.log'
        command = ['qemu-system-aarch64', '-name', self.name, '-uuid', self.identity,
            '-machine', 'virt-11.0', '-accel', 'hvf', '-cpu', 'host', '-smp', '4', '-m', '8192',
            '-bios', self.lock['firmware']['path'],
            '-drive', f'if=none,file={self.disk},format=qcow2,id=rootdisk,discard=unmap',
            '-device', 'virtio-blk-pci,drive=rootdisk',
            '-drive', f'if=none,file={iso},format=raw,readonly=on,id=seed',
            '-device', 'virtio-blk-pci,drive=seed', '-device', 'virtio-rng-pci',
            '-netdev', f'user,id=net0,restrict=on,hostfwd=tcp:127.0.0.1:{self.port}-:22',
            '-device', 'virtio-net-pci,netdev=net0,mac=52:54:00:17:00:39',
            '-display', 'none', '-serial', 'file:' + str(serial),
            '-qmp', f'unix:{self.qmp_path},server=on,wait=off']
        if any('builds/vm/local/ubuntu22-arm64.qcow2' in value for value in command):
            raise ValueError('Original Builder disk reference in recovery command')
        self.command = command
        with (self.evidence / 'recovery-qemu.log').open('wb') as log:
            self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        deadline, heartbeat = time.monotonic() + 300, time.monotonic()
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError('Independent recovery VM exited during bootstrap')
            console = serial.read_text(errors='replace') if serial.exists() else ''
            if resuming or 'PORTABLE_RESTORE_BOOTSTRAP_READY' in console:
                if not self.known.exists():
                    scan = subprocess.run(['ssh-keyscan', '-T', '2', '-p', str(self.port), '-t', 'ed25519',
                                           '127.0.0.1'], capture_output=True)
                    if scan.returncode == 0 and scan.stdout:
                        self.known.write_bytes(scan.stdout)
                        fingerprint = subprocess.check_output(['ssh-keygen', '-lf', str(self.known)], text=True).split()[1]
                        if fingerprint not in console:
                            raise ValueError('New SSH identity is not authenticated by the owned console')
                if self.known.exists() and subprocess.run(self.ssh() + ['true'], capture_output=True).returncode == 0:
                    self.qmp('query-status')
                    return
            if time.monotonic() - heartbeat > 20:
                print('Independent recovery VM: waiting for owned cloud bootstrap', flush=True)
                heartbeat = time.monotonic()
            time.sleep(2)
        raise RuntimeError('Recovery SSH bootstrap deadline reached')

    def put(self, source, target):
        with Path(source).open('rb') as stream:
            subprocess.run(self.ssh() + ['sudo -n tee ' + shlex.quote(target) + ' >/dev/null'],
                           stdin=stream, check=True, timeout=120)

    def stop(self):
        if self.process is not None and self.process.poll() is None:
            self.qmp('system_powerdown')
            self.process.wait(timeout=90)
        if self.qmp_path.exists() and self.process is not None:
            self.qmp_path.unlink()
        if not port_closed(self.port) or not port_closed(10029):
            raise RuntimeError('A Builder/recovery SSH listener remains')
