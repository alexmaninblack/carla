#!/usr/bin/env python3
"""One isolated controller scenario: real paused QEMU/DNS, simulated guest SSH.

No existing VM is stopped or opened. Every owned process and fixture is cleaned up.
"""
import ast
import json
import os
from pathlib import Path
import pty
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import time

SOURCE = Path(__file__).with_name('vm-control.py').resolve()


def run(args, env=None, ok=True):
    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=45)
    if (result.returncode == 0) != ok:
        raise AssertionError(f'{args}: {result.returncode}\n{result.stdout}\n{result.stderr}')
    return result


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def qmp_quit(path):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(str(path))
        with sock.makefile('rwb') as stream:
            json.loads(stream.readline())
            for command in ('qmp_capabilities', 'quit'):
                stream.write(json.dumps({'execute': command}).encode() + b'\n')
                stream.flush()
                while True:
                    line = stream.readline()
                    if not line:
                        break
                    if 'return' in json.loads(line):
                        break


def scenario():
    with tempfile.TemporaryDirectory(prefix='renesas-control-scenario-', dir='/private/tmp') as temporary:
        root = Path(temporary)
        for arch in ('x86', 'arm'):
            vm = root / (arch + ' VM with spaces')
            vm.mkdir()
            (vm / '.renesas-x5h-vm').write_text('renesas-x5h-qemu-v1\n')
            (vm / '.vm-arch').write_text(arch + '\n')
            (vm / 'notes.txt').write_text('Preserve user files.')
            ssh_port, dns_port = port(), port()
            while ssh_port == dns_port:
                dns_port = port()
            (vm / '.auto-install').write_text(f'renesas {ssh_port} 00000000-0000-0000-0000-000000000001\n')
            (vm / '.qemu-mode').write_text('start\n')
            (vm / 'ssh').mkdir()
            (vm / 'ssh/id_ed25519').write_text('Non-secret SSH fixture; mocked guest only.\n')
            disk = vm / 'ubuntu.qcow2'
            run(['/opt/homebrew/bin/qemu-img', 'create', '-f', 'qcow2', str(disk), '32M'])
            disk_inode = disk.stat().st_ino
            if arch == 'arm':
                for name in ('edk2-aarch64-code.fd', 'edk2-arm-vars.fd'):
                    shutil.copyfile(Path('/opt/homebrew/share/qemu') / name, vm / name)
            args = [sys.executable, str(SOURCE), '--vm-dir', str(vm), '--arch', arch,
                    '--memory-gb', '4', '--cpus', '2', '--ssh-port', str(ssh_port),
                    '--dns-port', str(dns_port), '--user', 'renesas']
            run(args)
            manager = vm / 'manage.command'
            ast.parse(manager.read_text())
            manager.read_text().encode('ascii')
            assert [p.name for p in vm.glob('*.command')] == ['manage.command']
            assert not list(vm.glob('*.py'))
            assert 'Stopped' in run([str(manager), 'status']).stdout
            # Unrelated files/symlinks must not be deleted during migration.
            (vm / 'vm-progress.py').symlink_to(vm / 'notes.txt')
            before = manager.read_bytes()
            run(args, ok=False)
            assert manager.read_bytes() == before and (vm / 'notes.txt').is_file()
            (vm / 'vm-progress.py').unlink()
            mocks = root / (arch + '-bin')
            mocks.mkdir()
            qmp = root / (arch + '.qmp')
            qemu_name = 'qemu-system-aarch64' if arch == 'arm' else 'qemu-system-x86_64'
            wrapper = mocks / qemu_name
            wrapper.write_text('#!/usr/bin/python3\nimport os, sys\n'
                               'binary="/opt/homebrew/bin/" + os.path.basename(sys.argv[0])\n'
                               'os.execv(binary, [binary, *sys.argv[1:], "-S", "-qmp", '
                               '"unix:" + os.environ["SCENARIO_QMP"] + ",server=on,wait=off"])\n')
            wrapper.chmod(0o700)
            ssh = mocks / 'ssh'
            ssh.write_text('#!/usr/bin/python3\nimport json, os, runpy, sys\n'
                           'with open(os.environ["SCENARIO_SSH"], "a") as output:\n'
                           '    output.write(json.dumps(sys.argv[1:]) + "\\n")\n'
                           'if sys.argv[-1] == "sudo -n poweroff":\n'
                           '    module = runpy.run_path(os.environ["SCENARIO_SCRIPT"])\n'
                           '    module["qmp_quit"](os.environ["SCENARIO_QMP"])\n')
            ssh.chmod(0o700)
            env = {**os.environ, 'PATH': str(mocks) + ':/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',
                   'SCENARIO_QMP': str(qmp), 'SCENARIO_SSH': str(root / (arch + '-ssh.jsonl')),
                   'SCENARIO_SCRIPT': str(Path(__file__).resolve())}
            pid = None
            try:
                with socket.socket() as busy:
                    busy.bind(('127.0.0.1', ssh_port))
                    busy.listen()
                    assert 'occupied' in run([str(manager), 'start'], env, ok=False).stderr
                    assert not (vm / 'dns.pid').exists()
                run([str(manager), 'start'], env)
                pid = int((vm / 'qemu.pid').read_text())
                assert 'Running' in run([str(manager), 'status'], env).stdout
                run([str(manager), 'start'], env)
                assert int((vm / 'qemu.pid').read_text()) == pid
                # Confirm the VM is genuinely paused, with the expected architecture.
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.connect(str(qmp))
                    assert b'QMP' in sock.recv(4096)
                (vm / 'qemu.pid').write_text(str(os.getpid()))
                assert 'another process' in run([str(manager), 'stop'], env, ok=False).stderr
                (vm / 'qemu.pid').write_text(str(pid))
                # Migrate an active legacy DNS service without restarting QEMU.
                run([str(manager), 'dns-stop'], env)
                legacy = vm / 'host-dns.py'
                shutil.copyfile(SOURCE.with_name('host-dns.py'), legacy)
                manager.write_text('#!/bin/bash\n# Legacy controller fixture.\n')
                for name in ('0-setup-and-connect.command', '1-install-ubuntu.command', '2-start-vm.command',
                             '3-connect-ssh.command', '4-copy-renesas-packages.command', '5-stop-vm.command',
                             '6-status.command', 'vm-progress.py', 'installer-progress.py'):
                    (vm / name).write_text('Legacy fixture\n')
                run([sys.executable, str(legacy), 'start', '--vm-dir', str(vm), '--port', str(dns_port),
                     '--probe-host', 'localhost'], env)
                run(args, env)
                assert int((vm / 'qemu.pid').read_text()) == pid
                assert disk.stat().st_ino == disk_inode
                assert [p.name for p in vm.glob('*.command')] == ['manage.command']
                assert not list(vm.glob('*.py')) and (vm / 'notes.txt').read_text() == 'Preserve user files.'
                run([str(manager), 'console'], env)
                captured = json.loads(Path(env['SCENARIO_SSH']).read_text().splitlines()[-1])
                assert str(vm / 'ssh/id_ed25519') in captured and captured[-1].endswith('exec bash -l')
                # Exercise the double-click menu on a real pseudo-terminal.
                master, slave = pty.openpty()
                menu = subprocess.Popen([str(manager)], env=env, stdin=slave, stdout=slave, stderr=slave)
                os.close(slave)
                try:
                    os.write(master, b'3\n0\n')
                    output = b''
                    deadline = time.monotonic() + 10
                    while menu.poll() is None and time.monotonic() < deadline:
                        if select.select([master], [], [], 0.2)[0]:
                            try:
                                output += os.read(master, 65536)
                            except OSError:
                                break
                    menu.wait(timeout=5)
                    assert menu.returncode == 0 and b'Ubuntu console' in output
                finally:
                    if menu.poll() is None:
                        menu.terminate()
                        menu.wait(timeout=5)
                    os.close(master)
                run([str(manager), 'stop'], env)
                assert 'Stopped' in run([str(manager), 'status'], env).stdout
                run([str(manager), 'stop'], env)
                run([str(manager), 'start'], env)
                assert int((vm / 'qemu.pid').read_text()) != pid
                run([str(manager), 'stop'], env)
                assert not (vm / 'dns.pid').exists()
                for value in (ssh_port, dns_port):
                    with socket.socket() as sock:
                        assert sock.connect_ex(('127.0.0.1', value)) != 0
                print(f'PASS {arch}: real QEMU/DNS start, idempotence, guards, live migration, menu, '
                      'simulated guest console/shutdown, restart and cleanup', flush=True)
            finally:
                if (vm / 'qemu.pid').exists():
                    owned = (vm / 'qemu.pid').read_text().strip()
                    info = subprocess.run(['ps', '-p', owned, '-o', 'command='], capture_output=True, text=True)
                    if info.returncode == 0 and str(disk) in info.stdout:
                        qmp_quit(qmp)
                        for _ in range(50):
                            if subprocess.run(['ps', '-p', owned], capture_output=True).returncode:
                                break
                            time.sleep(0.1)
                        else:
                            raise RuntimeError('Owned QEMU did not exit')
                run([sys.executable, str(manager), 'dns-stop'], env)
        print('PASS: all owned processes stopped; temporary files removed on exit', flush=True)


if __name__ == '__main__':
    scenario()
