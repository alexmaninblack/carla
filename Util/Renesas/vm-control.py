#!/usr/bin/env python3
"""Generate the single, self-contained management script for a prepared VM."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

CONFIG = None
# EMBEDDED_DNS_IMPLEMENTATION


def regular(path, required=True):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise RuntimeError('Expected a regular file: ' + str(path))
    if required and not path.is_file():
        raise RuntimeError('Missing file: ' + str(path))
    return path


def managed(root, arch):
    marker = regular(root / '.renesas-x5h-vm').read_text().strip()
    if marker != 'renesas-x5h-qemu-v1':
        raise RuntimeError('Unknown VM directory format')
    saved = regular(root / '.vm-arch', False)
    if (saved.read_text().strip() if saved.exists() else 'x86') != arch:
        raise RuntimeError('VM architecture mismatch; disk preserved')


def process_command(pid):
    result = subprocess.run(['ps', '-p', str(pid), '-o', 'command='], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ''


def qemu_pid(root, config):
    path = regular(root / 'qemu.pid', False)
    if not path.exists():
        return None
    value = path.read_text().strip()
    if not value.isdecimal():
        raise RuntimeError('Invalid QEMU PID file')
    command = process_command(value)
    if not command:
        return None
    executable = 'qemu-system-aarch64' if config['arch'] == 'arm' else 'qemu-system-x86_64'
    if executable not in command or str(root / 'ubuntu.qcow2') not in command:
        raise RuntimeError('PID belongs to another process; it was not touched')
    return int(value)


def listening(port):
    return subprocess.run(['/usr/sbin/lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN'],
                          capture_output=True).returncode == 0


def dns_args(root, config):
    return SimpleNamespace(vm_dir=root, port=config['dns_port'], probe_host='archive.ubuntu.com')


def ssh_args(root, config):
    regular(root / 'ssh/id_ed25519')
    regular(root / 'known_hosts', False)
    return ['ssh', '-i', str(root / 'ssh/id_ed25519'), '-o', 'IdentitiesOnly=yes',
            '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=accept-new',
            '-o', f'UserKnownHostsFile={root}/known_hosts', '-o', 'ConnectTimeout=5',
            '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=3',
            '-p', str(config['ssh_port'])]


def vm_status(root, config):
    pid = qemu_pid(root, config)
    print(f"VM: {config['arch']} | {root}")
    print(f'Running (PID {pid})' if pid else 'Stopped')
    print(f"SSH: 127.0.0.1:{config['ssh_port']} ({'listening' if listening(config['ssh_port']) else 'closed'})")
    try:
        dns_pid = owned_pid(root)
        print(f'DNS helper: running (PID {dns_pid})' if dns_pid else 'DNS helper: stopped')
    except RuntimeError:
        print('DNS helper: ownership could not be confirmed')


def vm_start(root, config):
    if qemu_pid(root, config):
        start(dns_args(root, config))
        print('The VM is already running.')
        return
    if listening(config['ssh_port']):
        raise RuntimeError('The SSH port is occupied; its owner was not touched')
    if (root / '.setup-lock').exists() or (root / '.prepare-lock').exists():
        raise RuntimeError('Setup is active or its lock remains; finish setup first')
    disk = regular(root / 'ubuntu.qcow2')
    if regular(root / '.qemu-mode', False).exists() and (root / '.qemu-mode').read_text().strip() == 'auto-install':
        raise RuntimeError('Automatic installation is incomplete; resume the main setup script')
    name = 'qemu-system-aarch64' if config['arch'] == 'arm' else 'qemu-system-x86_64'
    qemu = shutil.which(name)
    if not qemu:
        qemu = next((str(Path(prefix) / name) for prefix in ('/opt/homebrew/bin', '/usr/local/bin')
                     if (Path(prefix) / name).is_file()), None)
    if not qemu:
        raise RuntimeError('QEMU is missing; run the main setup script')
    args = [qemu, '-name', 'renesas-x5h-' + config['arch']]
    if config['arch'] == 'arm':
        for name in ('edk2-aarch64-code.fd', 'edk2-arm-vars.fd'):
            regular(root / name)
        args += ['-machine', 'virt,gic-version=3', '-accel', 'hvf', '-cpu', 'host',
                 '-drive', f'if=pflash,format=raw,unit=0,readonly=on,file={root}/edk2-aarch64-code.fd',
                 '-drive', f'if=pflash,format=raw,unit=1,file={root}/edk2-arm-vars.fd',
                 '-device', 'virtio-gpu-pci', '-device', 'qemu-xhci',
                 '-device', 'usb-kbd', '-device', 'usb-tablet']
    else:
        args += ['-machine', 'q35', '-accel', 'tcg,thread=multi', '-cpu', 'max']
    args += ['-smp', str(config['cpus']), '-m', f"{config['memory_gb']}G",
             '-drive', f'file={disk},format=qcow2,if=none,id=system',
             '-device', 'virtio-blk-pci,drive=system,serial=RENESAS_X5H_DEV_DISK',
             '-boot', 'order=c', '-nic', f"user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:{config['ssh_port']}-:22",
             '-pidfile', str(root / 'qemu.pid'), '-display', 'none',
             '-serial', f'file:{root}/ubuntu-console.log', '-daemonize']
    regular(root / 'ubuntu-console.log', False)
    start(dns_args(root, config))
    try:
        subprocess.run(args, check=True)
        (root / '.qemu-mode').write_text('start\n')
    except BaseException:
        if not qemu_pid(root, config):
            stop(root)
        raise
    print('VM started. Ubuntu is booting; use console to connect.')


def vm_stop(root, config):
    if (root / '.setup-lock').exists() or (root / '.prepare-lock').exists():
        raise RuntimeError('Setup is active or its lock remains; finish setup first')
    if not qemu_pid(root, config):
        stop(root)
        print('The VM is already stopped.')
        return
    print('Requesting a graceful Ubuntu shutdown...', flush=True)
    result = subprocess.run([*ssh_args(root, config), config['user'] + '@127.0.0.1', 'sudo -n poweroff'])
    if result.returncode not in (0, 255):
        raise RuntimeError('Ubuntu did not accept the shutdown request; no force-stop was attempted')
    for _ in range(60):
        if not qemu_pid(root, config):
            stop(root)
            if listening(config['ssh_port']):
                raise RuntimeError('QEMU stopped but its SSH port is still occupied')
            print('VM stopped. The disk is safe to disconnect.')
            return
        time.sleep(1)
    raise RuntimeError('Shutdown was not confirmed within 60 seconds; no force-stop was attempted')


def vm_console(root, config):
    if not qemu_pid(root, config):
        raise RuntimeError('The VM is stopped. Choose Start first.')
    command = 'if [ -d "$HOME/renesas-packages" ]; then cd "$HOME/renesas-packages"; fi; exec bash -l'
    print('Connecting to the Ubuntu terminal over SSH. Use exit to disconnect.', flush=True)
    return subprocess.run([*ssh_args(root, config), '-t', config['user'] + '@127.0.0.1', command]).returncode


def control(action, root, config):
    if action == 'status':
        vm_status(root, config)
    elif action in ('console', 'ssh'):
        return vm_console(root, config)
    else:
        lock_path = regular(root / '.control-lock', False)
        with lock_path.open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError('Another VM control action is running')
            (vm_start if action == 'start' else vm_stop)(root, config)
    return 0


def install_controller(args):
    root = args.vm_dir.resolve()
    config = dict(arch=args.arch, memory_gb=args.memory_gb, cpus=args.cpus,
                  ssh_port=args.ssh_port, dns_port=args.dns_port, user=args.user)
    managed(root, args.arch)
    if not (4 <= args.memory_gb <= 256 and 1 <= args.cpus <= 32 and
            1024 <= args.ssh_port <= 65535 and 1024 <= args.dns_port <= 65535 and
            args.ssh_port != args.dns_port and re.fullmatch(r'[a-z_][a-z0-9_-]*', args.user)):
        raise RuntimeError('Invalid VM settings')
    for state, expected in (('.dns-port', str(args.dns_port)),):
        path = regular(root / state, False)
        if path.exists() and path.read_text().strip() != expected:
            raise RuntimeError('Existing VM settings differ; migration refused')
    auto = regular(root / '.auto-install', False)
    if auto.exists() and auto.read_text().split()[:2] != [args.user, str(args.ssh_port)]:
        raise RuntimeError('Existing SSH settings differ; migration refused')
    names = ['0-setup-and-connect.command', '1-install-ubuntu.command', '2-start-vm.command',
             '3-connect-ssh.command', '4-copy-renesas-packages.command', '5-stop-vm.command',
             '6-status.command', 'host-dns.py', 'vm-progress.py', 'installer-progress.py']
    retired = [regular(root / name, False) for name in names]
    target = regular(root / 'manage.command', False)
    guide = regular(root / 'START-HERE.txt', False)
    previous = target.read_bytes() if target.exists() else None
    dns_source = Path(__file__).with_name('host-dns.py').read_text().split("\nif __name__ == '__main__':", 1)[0]
    source = Path(__file__).read_text().replace('CONFIG = None', 'CONFIG = ' + repr(config), 1)
    source = source.replace('# EMBEDDED_DNS_IMPLEMENTATION', dns_source, 1)
    source = source.replace('"""Generate the single, self-contained management script for a prepared VM."""',
                            '"""Renesas VM controller: start, stop, status, console. Double-click for a menu."""', 1)
    compile(source, str(target), 'exec')
    # Do not remove or replace a script used by an active setup/menu process.
    commands = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True, check=True).stdout.splitlines()
    for line in commands:
        if any(str(path) in line for path in [target, *retired]) and ' serve ' not in line:
            raise RuntimeError('A script is still in use; finish that operation before cleanup')
    legacy_dns = root / 'host-dns.py'
    legacy_running = False
    dns_pid_file = regular(root / 'dns.pid', False)
    if dns_pid_file.exists():
        command = process_command(dns_pid_file.read_text().strip())
        legacy_running = str(legacy_dns) in command and ' serve ' in command
    active_vm = qemu_pid(root, config)
    if legacy_running:
        subprocess.run([sys.executable, str(legacy_dns), 'stop', '--vm-dir', str(root), '--port', str(args.dns_port)], check=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile('w', dir=root, prefix='.manage-', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(source)
        temporary.chmod(0o700)
        temporary.replace(target)
        temporary = None
        if active_vm and not (previous and b'\nCONFIG = {' in previous):
            subprocess.run([sys.executable, str(target), 'dns-start'], check=True)
        existing = [str(path) for path in retired if path.exists()]
        if existing:
            opened = subprocess.run(['/usr/sbin/lsof', '-t', *existing], capture_output=True, text=True)
            if opened.returncode != 1 or opened.stdout.strip() or opened.stderr.strip():
                raise RuntimeError('A retired file is still open; cleanup deferred')
        for path in retired:
            if path.exists():
                path.unlink()
        guide.write_text('Renesas Ubuntu VM (' + args.arch + ')\n\n'
                         'Double-click manage.command for the menu, or run:\n'
                         '  ./manage.command start\n  ./manage.command stop\n'
                         '  ./manage.command status\n  ./manage.command console\n\n'
                         'Console opens the Ubuntu terminal over SSH. Use exit to disconnect.\n'
                         'Start runs the existing disk; it never reinstalls Ubuntu.\n'
                         'Keep the disk, ssh directory, firmware and hidden VM state files.\n'
                         'The controller includes its DNS adapter and needs no other scripts.\n'
                         'Use the original prepare-macos-x5h.sh for installation or package transfer.\n')
        print('Single VM controller ready: ' + str(target))
    except BaseException:
        # Roll back a failed DNS handover before removing any legacy files.
        if legacy_running and legacy_dns.exists():
            subprocess.run([sys.executable, str(target), 'dns-stop'], capture_output=True)
            if previous is not None:
                target.write_bytes(previous)
                target.chmod(0o700)
            subprocess.run([sys.executable, str(legacy_dns), 'start', '--vm-dir', str(root), '--port', str(args.dns_port)], check=True)
        raise
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def main():
    os.umask(0o077)
    if CONFIG is None:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--vm-dir', type=Path, required=True)
        parser.add_argument('--arch', choices=('x86', 'arm'), required=True)
        parser.add_argument('--memory-gb', type=int, required=True)
        parser.add_argument('--cpus', type=int, required=True)
        parser.add_argument('--ssh-port', type=int, required=True)
        parser.add_argument('--dns-port', type=int, required=True)
        parser.add_argument('--user', required=True)
        install_controller(parser.parse_args())
        return 0
    parser = argparse.ArgumentParser(description='Manage this Ubuntu VM. No command opens the menu.')
    parser.add_argument('action', nargs='?', metavar='{start,stop,status,console}',
                        choices=('start', 'stop', 'status', 'console', 'ssh', 'dns-start', 'dns-stop', 'serve'))
    # Private DNS child arguments; the controller always remains bound to its directory.
    parser.add_argument('--vm-dir', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--port', type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    managed(root, CONFIG['arch'])
    if args.vm_dir and args.vm_dir.resolve() != root:
        raise RuntimeError('This controller belongs to another VM directory')
    if args.port and args.port != CONFIG['dns_port']:
        raise RuntimeError('This controller uses another DNS port')
    if args.action == 'serve':
        serve(dns_args(root, CONFIG))
        return 0
    if args.action == 'dns-start':
        start(dns_args(root, CONFIG))
        return 0
    if args.action == 'dns-stop':
        stop(root)
        return 0
    if args.action:
        return control(args.action, root, CONFIG)
    if not sys.stdin.isatty():
        parser.print_help()
        return 0
    while True:
        print('\nRenesas Ubuntu VM (' + CONFIG['arch'] + ')\n'
              '1. Start VM\n2. Stop VM\n3. Status\n4. Ubuntu console\n0. Exit')
        choice = input('Choose an action: ').strip()
        if choice in ('0', 'q', 'exit'):
            return 0
        action = {'1': 'start', '2': 'stop', '3': 'status', '4': 'console'}.get(choice)
        if not action:
            print('Choose 0, 1, 2, 3 or 4.')
            continue
        try:
            control(action, root, CONFIG)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            print('Error: ' + str(exc))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('\nInterrupted. The VM was not force-stopped.', file=sys.stderr)
        sys.exit(130)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print('Error: ' + str(exc), file=sys.stderr)
        sys.exit(1)
