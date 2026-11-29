#!/usr/bin/env python3
"""One bounded scenario: mocked host preparation, then a real paused QEMU smoke check.

No network downloads, package installs, Ubuntu boot, or existing VM changes.
All fixtures and the small sparse test disk live in a new temporary directory.
"""
import hashlib
import argparse
import ast
import json
import os
from pathlib import Path
import pty
import runpy
import select
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import yaml
from unittest.mock import patch


SCRIPT = Path(__file__).with_name("prepare-macos-x5h.sh").resolve()
DNS_HELPER = SCRIPT.with_name('host-dns.py')
ISO_NAME = "ubuntu-22.04.5-live-server-amd64.iso"
EXPECTED = "9bc6028870aef3f74f4e16b900008179e78b130e6b0b9a140635434a46aa98b0"


def executable(path, content):
    path.write_text(content)
    path.chmod(0o700)


def run(args, env=None, success=True):
    result = subprocess.run(args, env=env, text=True, capture_output=True, timeout=30)
    if (result.returncode == 0) != success:
        raise AssertionError(f"Unexpected result {result.returncode}: {args}\n{result.stdout}\n{result.stderr}")
    return result


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run_terminal(args, env, interrupt_after=None):
    """Exercise real terminal rendering and ensure owned progress helpers exit."""
    master, slave = pty.openpty()
    output = bytearray()
    process = None
    started = time.monotonic()
    interrupted = False
    try:
        process = subprocess.Popen(args, env={**env, "TERM": "xterm-256color"},
                                   stdin=subprocess.DEVNULL, stdout=slave, stderr=slave,
                                   start_new_session=True)
        os.close(slave)
        slave = None
        while time.monotonic() - started < 30:
            if interrupt_after is not None and not interrupted and time.monotonic() - started >= interrupt_after:
                os.killpg(process.pid, signal.SIGINT)
                interrupted = True
            if select.select([master], [], [], 0.1)[0]:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                output.extend(chunk)
        else:
            raise AssertionError("Terminal scenario timed out")
        process.wait(timeout=5)
        # A surviving renderer/timer would also retain the PTY and prevent EOF.
        try:
            os.killpg(process.pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise AssertionError("A terminal scenario helper remained running")
        return process.returncode, output.decode(errors="replace")
    finally:
        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)
        if slave is not None:
            os.close(slave)
        os.close(master)


def scenario(installer_iso=None, arch="x86"):
    global ISO_NAME, EXPECTED
    ISO_NAME = "ubuntu-22.04.5-live-server-" + ("arm64" if arch == "arm" else "amd64") + ".iso"
    EXPECTED = ("eafec62cfe760c30cac43f446463e628fada468c2de2f14e0e2bc27295187505" if arch == "arm" else "9bc6028870aef3f74f4e16b900008179e78b130e6b0b9a140635434a46aa98b0")
    qemu_name = "qemu-system-aarch64" if arch == "arm" else "qemu-system-x86_64"
    real_qemu = shutil.which(qemu_name) or "/opt/homebrew/bin/" + qemu_name
    run(["/bin/bash", "-n", str(SCRIPT)])
    SCRIPT.read_text().encode("ascii")
    shellcheck = shutil.which("shellcheck") or "/opt/homebrew/bin/shellcheck"
    run([shellcheck, str(SCRIPT)])
    run(["/bin/bash", str(SCRIPT), "--help"])
    print("PASS: Bash syntax, ShellCheck, help", flush=True)
    with tempfile.TemporaryDirectory(prefix="renesas-host-scenario-", dir="/private/tmp") as tmp:
        root = Path(tmp)
        # Independent known-vector check of measured byte progress, without mocks.
        payload = root / 'hash-input'
        payload.write_bytes(b'abc' * 1048576)
        # Real rsync argument parsing must preserve SSH key/known_hosts paths.
        quote_bin = root / 'quote-bin'
        quote_bin.mkdir()
        executable(quote_bin / 'ssh', '''#!/usr/bin/python3
import json, os, sys
with open(os.environ['ARGUMENT_CAPTURE'], 'w') as output:
    json.dump(sys.argv[1:], output)
sys.exit(1)
''')
        ssh_arguments = ['ssh', '-i', str(root / "key with spaces and 'quotes'"),
                         '-o', 'UserKnownHostsFile=' + str(root / 'host file')]
        argument_capture = root / 'ssh-arguments.json'
        quote_env = {**os.environ, 'PATH': str(quote_bin) + ':/usr/bin:/bin',
                     'ARGUMENT_CAPTURE': str(argument_capture)}
        run(['/usr/bin/rsync', '--dry-run', '-e', ' '.join(shlex.quote(a) for a in ssh_arguments),
             str(payload), 'fixture@invalid:destination'], env=quote_env, success=False)
        captured = json.loads(argument_capture.read_text())
        assert captured[:4] == ssh_arguments[1:]
        result = run([sys.executable, str(SCRIPT.with_name('vm-progress.py')), 'hash', str(payload), 'Hash fixture'])
        assert result.stdout.strip() == hashlib.sha256(payload.read_bytes()).hexdigest()
        assert '100%' in result.stderr and '3.0/3.0 MiB' in result.stderr
        observer = runpy.run_path(str(SCRIPT.with_name('installer-progress.py')))
        dpkg = root / 'dpkg.log'
        dpkg.write_text('2000-01-01 00:00:00 status installed historical:arm64 1.0\n' +
                        time.strftime('%Y-%m-%d %H:%M:%S') + ' status installed example:arm64 1.0\n')
        observer['monitor'].__globals__['Path'] = lambda _: dpkg
        telemetry = root / 'telemetry.log'
        with patch('time.sleep', side_effect=InterruptedError):
            try:
                observer['monitor'](str(telemetry))
            except InterruptedError:
                pass
        data = json.loads(telemetry.read_text().split('RENESAS_ACTIVITY ', 1)[1])
        assert data['completed'] == 1 and data['package'] == 'example:arm64'
        result = run([sys.executable, str(SCRIPT.with_name('vm-progress.py')), 'activity', str(telemetry)])
        assert '1 configured' in result.stdout and 'example:arm64' in result.stdout
        data['time'] -= 60
        telemetry.write_text('RENESAS_ACTIVITY ' + json.dumps(data) + '\n')
        result = run([sys.executable, str(SCRIPT.with_name('vm-progress.py')), 'activity', str(telemetry)])
        assert 'observer silent' in result.stdout
        print('PASS: measured hash progress, current package events, historical-log filtering and stale telemetry', flush=True)
        mocks = root / "bin"
        mocks.mkdir()
        iso_source = root / "iso-source"
        (iso_source / "casper").mkdir(parents=True)
        (iso_source / "casper/vmlinuz").write_text("scenario kernel fixture")
        (iso_source / "casper/initrd").write_text("scenario initrd fixture")
        run(["/usr/bin/hdiutil", "makehybrid", "-o", str(root / "fixture.iso"),
             str(iso_source), "-iso", "-joliet"])
        env = os.environ.copy()
        env["PATH"] = f"{mocks}:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        env["SCENARIO_ROOT"] = str(root)
        env["SCENARIO_ARCH"] = arch
        env["SCENARIO_HASH"] = EXPECTED
        firmware = root / "share/qemu"
        firmware.mkdir(parents=True)
        for name in ("edk2-aarch64-code.fd", "edk2-arm-vars.fd"):
            (firmware / name).symlink_to(Path("/opt/homebrew/share/qemu") / name)
        executable(mocks / 'python3', f'''#!/bin/bash
case "${{1:-}}" in
  */manage.command)
    case "$2" in
      dns-start|dns-stop)
        printf '%s\\n' "${{2#dns-}}" >> "$SCENARIO_ROOT/dns-events.log"
        if [ "${{SCENARIO_BAD_DNS:-0}}" = 1 ] && [ "$2" = dns-start ]; then exit 1; fi
        exit 0;;
    esac
    exec '{sys.executable}' "$@";;
  */host-dns.py)
    printf '%s\\n' "$2" >> "$SCENARIO_ROOT/dns-events.log"
    if [ "${{SCENARIO_BAD_DNS:-0}}" = 1 ] && [ "$2" = start ]; then exit 1; fi
    exit 0;;
  */vm-progress.py)
    if [ "$2" = hash ]; then
      case "$3" in *.iso|*.part)
        if [ "${{SCENARIO_BAD_HASH:-0}}" = 1 ]; then printf 'bad\\n'; else printf '%s\\n' "$SCENARIO_HASH"; fi
        exit 0;;
      esac
    fi
    exec '{sys.executable}' "$@";;
  *) exec '{sys.executable}' "$@";;
esac
''')
        executable(mocks / "curl", """#!/bin/bash
set -eu
printf 'download\n' >> "$SCENARIO_ROOT/downloads.log"
while [ "$#" -gt 0 ]; do
  if [ "$1" = --output ]; then cp "$SCENARIO_ROOT/fixture.iso" "$2"; exit 0; fi
  shift
done
exit 1
""")
        executable(mocks / "shasum", f"""#!/bin/bash
case "${{!#}}" in *.sh)
  if [ "${{SCENARIO_SLOW_CHECKSUM:-0}}" = 1 ]; then sleep 2; fi
  exec /usr/bin/shasum "$@";; esac
if [ "${{SCENARIO_BAD_HASH:-0}}" = 1 ]; then printf 'bad checksum\n'; else printf '{EXPECTED}  fixture\n'; fi
""")
        executable(mocks / qemu_name, """#!/bin/bash
case "${1:-}" in
  -accel) printf 'tcg\nhvf\n';;
  -display) printf 'cocoa\n';;
  --version) printf 'QEMU scenario fixture\n';;
  *)
     printf '%s\n' "$@" > "$SCENARIO_ROOT/qemu-args.log"
     printf 'launch\n' >> "$SCENARIO_ROOT/launches.log"
     daemon=no; installer=no; disk=; pidfile=
     while [ "$#" -gt 0 ]; do
       case "$1" in
         -daemonize) daemon=yes;;
         -kernel) installer=yes;;
         -pidfile) pidfile=$2;;
         -drive) case "$2" in *id=system*) disk=${2#file=}; disk=${disk%%,format=*};; esac;;
       esac
       shift
     done
     if [ "$daemon" = yes ]; then
       printf '999991\n' > "$pidfile"
       if [ "$installer" = yes ]; then
         cp "$(dirname "$disk")/autoinstall-data/user-data" "$SCENARIO_ROOT/captured-user-data"
         cp "$(dirname "$disk")/autoinstall-seed.iso" "$SCENARIO_ROOT/captured-seed.iso"
         qemu-io -f qcow2 -c 'write -P 1 0 512' "$disk" >/dev/null
         printf 'Installer completed.\n' > "$(dirname "$disk")/ubuntu-install-console.log"
         printf 'install\n' >> "$SCENARIO_ROOT/phases.log"
       else
         printf '%s\n' "$disk" > "$SCENARIO_ROOT/running"
         printf 'boot\n' >> "$SCENARIO_ROOT/phases.log"
       fi
     fi;;
esac
""")
        executable(mocks / "ps", """#!/bin/bash
if [ "${1:-}" = -axo ]; then exit 0; fi
if [ -f "$SCENARIO_ROOT/running" ]; then
  printf 'qemu-system-%s file=%s\n' "$(if [ "$SCENARIO_ARCH" = arm ]; then echo aarch64; else echo x86_64; fi)" "$(cat "$SCENARIO_ROOT/running")"
else exit 1
fi
""")
        executable(mocks / "ssh", """#!/bin/bash
command=${!#}
case "$command" in
  *'python3 - hash'*)
    if [ "${SCENARIO_SLOW_CHECKSUM:-0}" = 1 ]; then sleep 2; fi
    python3 - hash "$SCENARIO_ROOT/guest/renesas-packages/rcar-xos_platform-sdk1_v4.39.0_release.sh" 'Verify Ubuntu Renesas package';;
  *mkdir*) mkdir -p "$SCENARIO_ROOT/guest/renesas-packages";;
  *poweroff*) rm -f "$SCENARIO_ROOT/running";;
  *'apt-get clean'*)
    printf 'cache-cleanup\n' >> "$SCENARIO_ROOT/ssh-events.log"
    if [ "${SCENARIO_BAD_CLEANUP:-0}" = 1 ]; then exit 1; fi;;
  *cloud-init*) printf 'ready\n' >> "$SCENARIO_ROOT/ssh-events.log";;
  *'exec bash -l'*) printf 'shell\n' >> "$SCENARIO_ROOT/ssh-events.log";;
  *) exit 1;;
esac
""")
        executable(mocks / "rsync", """#!/bin/bash
for arg in "$@"; do
  case "$arg" in */rcar-xos*.sh)
    cp "$arg" "$SCENARIO_ROOT/guest/renesas-packages/"
    if [ "${SCENARIO_BAD_COPY:-0}" = 1 ]; then printf 'corrupt' >> "$SCENARIO_ROOT/guest/renesas-packages/$(basename "$arg")"; fi;;
  esac
done
""")
        vm = root / "vm with spaces"
        packages = root / "Renesas - Rox"
        packages.mkdir()
        (packages / "rcar-xos_platform-sdk1_v4.39.0_release.sh").write_text("not executed\n")
        port = free_port()

        def invoke(action, target=vm, extra=(), environment=env, success=True):
            return run(["/bin/bash", str(SCRIPT), arch, action, "--vm-dir", str(target),
                        "--sdk-dir", str(packages), "--disk-gb", "20", "--ssh-port", str(port),
                        *extra], env=environment, success=success)

        invoke("check")
        assert not vm.exists(), "Read-only check created the VM directory"
        invoke("prepare")
        disk = vm / "ubuntu.qcow2"
        assert disk.exists()
        disk_digest = hashlib.sha256(disk.read_bytes()).hexdigest()
        disk_inode = disk.stat().st_ino
        (vm / "user-data.txt").write_text("keep me")
        assert [p.name for p in vm.glob("*.command")] == ["manage.command"]
        ast.parse((vm / "manage.command").read_text())
        assert not list(vm.glob("*.py"))
        assert "Missing:" in invoke("check").stdout
        invoke("prepare", extra=("--disk-gb", "40"))
        assert disk.stat().st_ino == disk_inode
        assert hashlib.sha256(disk.read_bytes()).hexdigest() == disk_digest
        assert (vm / "user-data.txt").read_text() == "keep me"
        assert (root / "downloads.log").read_text().count("download") == 1
        assert not (vm / ".prepare-lock").exists()
        print("PASS: read-only preflight, first preparation, repeat preserves disk and cached ISO", flush=True)

        invoke("install")
        args = (root / "qemu-args.log").read_text().splitlines()
        assert args[args.index("-accel") + 1] == ("hvf" if arch == "arm" else "tcg,thread=multi")
        if arch == "arm":
            assert "virt,gic-version=3" in args and "host" in args
            assert "scsi-cd,drive=installcd,bootindex=1" in args
            assert "edk2-arm-vars.fd" in " ".join(args)
        else:
            assert args[args.index("-cdrom") + 1] == str(vm / ISO_NAME)
        before = disk.read_bytes()
        result = run(["/bin/bash", str(SCRIPT), "x86" if arch == "arm" else "arm", "start", "--vm-dir", str(vm)], env=env, success=False)
        assert "directory belongs to" in result.stderr and disk.read_bytes() == before
        assert f"file={disk},format=qcow2,if=none,id=system" in args
        assert "virtio-blk-pci,drive=system,serial=RENESAS_X5H_DEV_DISK" in args
        assert f"user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:{port}-:22" in args
        invoke("start")
        args = (root / "qemu-args.log").read_text().splitlines()
        assert "-cdrom" not in args and args[args.index("-boot") + 1] == "order=c"
        print("PASS: generated install/start commands, quoting, loopback-only SSH", flush=True)

        bad_env = env.copy()
        bad_env["SCENARIO_BAD_HASH"] = "1"
        bad_vm = root / "bad-checksum"
        launches_before = (root / "launches.log").read_text()
        result = invoke("prepare", target=bad_vm, environment=bad_env, success=False)
        assert "ISO checksum mismatch" in result.stderr
        assert not (bad_vm / "ubuntu.qcow2").exists()
        assert not (bad_vm / ".prepare-lock").exists()
        assert (root / "launches.log").read_text() == launches_before
        unmanaged = root / "unmanaged"
        unmanaged.mkdir()
        (unmanaged / "important.txt").write_text("keep")
        invoke("prepare", target=unmanaged, success=False)
        assert (unmanaged / "important.txt").read_text() == "keep"
        invoke("check", target=Path("/Volumes/renesas-scenario-volume-not-mounted/vm"), success=False)
        assert not Path("/Volumes/renesas-scenario-volume-not-mounted").exists()
        iso = vm / ISO_NAME
        iso.rename(vm / "original.iso")
        iso.symlink_to(vm / "original.iso")
        invoke("prepare", success=False)
        assert (vm / "original.iso").read_bytes() == (root / "fixture.iso").read_bytes()
        iso.unlink()
        (vm / "original.iso").rename(iso)
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", port))
            busy.listen()
            result = invoke("start", success=False)
            assert "is in use" in result.stderr
        print("PASS: checksum, unmanaged directory, missing volume, symlink and busy-port guards", flush=True)

        # Full controller sequence with simulated guest operations; no actual OS installation.
        (vm / (ISO_NAME + '.part')).write_text('leftover partial download')
        result = invoke("setup", extra=("--no-shell",))
        assert "All setup steps completed and verified." in result.stderr
        assert "\x1b" not in result.stdout + result.stderr
        for number in range(1, 7):
            assert f"Step {number} of 6:" in result.stderr
        assert (root / "phases.log").read_text().splitlines() == ["install", "boot"]
        assert not (vm / ".prepare-lock").exists()
        assert (vm / "ssh/id_ed25519").stat().st_mode & 0o777 == 0o600
        seed = (root / 'captured-user-data').read_text()
        cloud_config = yaml.safe_load(seed)
        config = cloud_config['autoinstall']
        reporter = config['early-commands'][0].split("<<'TELEMETRY'\n", 1)[1].split('\nTELEMETRY', 1)[0]
        compile(reporter, '<installer progress observer>', 'exec')
        assert reporter == SCRIPT.with_name('installer-progress.py').read_text().rstrip('\n')
        assert config['apt']['primary'][0]['arches'] == ['arm64' if arch == 'arm' else 'amd64']
        boot_script = root / 'bootcmd.sh'
        boot_script.write_text(cloud_config['bootcmd'][0])
        run(['/bin/bash', '-n', str(boot_script)])
        assert 'DNS=10.0.2.2:' + ('53536' if arch == 'arm' else '53535') in cloud_config['bootcmd'][0]
        assert 'systemctl --no-block restart systemd-resolved' in cloud_config['bootcmd'][0], \
            'Early DNS setup must not wait for a service ordered after cloud-init-local'
        assert cloud_config['ssh_authorized_keys'][0].startswith('ssh-ed25519 ')
        assert config['network']['ethernets']['renesas']['dhcp4-overrides']['use-dns'] is False
        early_script = root / 'early-commands.sh'
        early_script.write_text(config['early-commands'][1])
        run(['/bin/bash', '-n', str(early_script)])
        early_python = config['early-commands'][1].split("<<'DNSCHECK'\n", 1)[1].rsplit('\nDNSCHECK', 1)[0]
        compile(early_python, '<guest DNS preflight>', 'exec')
        assert "serial: RENESAS_X5H_DEV_DISK" in seed and "shutdown: poweroff" in seed
        assert "ssh_deletekeys: false" in seed and "allow-pw: false" in seed
        assert 'DNS=10.0.2.2:' + ('53536' if arch == 'arm' else '53535') in seed and 'use-dns: false' in seed
        assert 'early-commands:' in seed and 'Guest DNS and Ubuntu repository access verified.' in seed
        assert '/target/etc/systemd/resolved.conf.d/90-renesas-host.conf' in seed
        assert not (vm / 'host-dns.py').exists()
        assert 'def probe(' in (vm / 'manage.command').read_text()
        assert "PRIVATE KEY" not in seed and "ssh-ed25519 " in seed
        assert (root / "guest/renesas-packages/rcar-xos_platform-sdk1_v4.39.0_release.sh").read_text() == "not executed\n"
        disposable = [ISO_NAME, ISO_NAME + '.part', '.iso-verified', 'autoinstall-seed.iso',
                      'autoinstall-seed.new.iso', 'autoinstall-data', 'boot', 'ubuntu-install-console.log']
        assert all(not (vm / name).exists() for name in disposable)
        assert (vm / 'user-data.txt').read_text() == 'keep me'
        for name in ('ubuntu.qcow2', '.auto-install', '.renesas-x5h-vm', '.qemu-mode',
                     'ssh/id_ed25519', 'known_hosts', 'manage.command'):
            # Mock SSH does not create known_hosts; all other runtime assets are real.
            if name != 'known_hosts':
                assert (vm / name).exists(), name
        assert 'cache-cleanup' in (root / 'ssh-events.log').read_text()
        assert (root / "downloads.log").read_text().count("download") == 2  # valid + intentionally corrupt fixture
        invoke("setup")
        invoke('ssh')
        assert (root / "ssh-events.log").read_text().splitlines()[-1] == "shell"
        assert (root / "phases.log").read_text().splitlines() == ["install", "boot"]
        assert not (vm / ".setup-lock").exists()
        # Never remove files still in use, follow symlinks, or clean up after failure.
        pending_seed = vm / 'autoinstall-seed.iso'
        pending_seed.write_text('closed installer media')
        partial = vm / (ISO_NAME + '.part')
        partial.write_text('preserve until verification and cleanup pass')
        with pending_seed.open('rb'):
            result = invoke('setup', extra=('--no-shell',), success=False)
            assert 'cleanup was deferred' in result.stderr
            assert 'All setup steps completed and verified.' not in result.stderr
            assert pending_seed.exists() and partial.exists()
        pending_seed.unlink()
        pending_seed.symlink_to(vm / 'user-data.txt')
        result = invoke('setup', extra=('--no-shell',), success=False)
        assert 'symbolic link' in result.stderr
        assert partial.exists() and (vm / 'user-data.txt').read_text() == 'keep me'
        pending_seed.unlink()
        result = invoke('setup', extra=('--no-shell',), environment={**env, 'SCENARIO_BAD_CLEANUP': '1'}, success=False)
        assert 'All setup steps completed and verified.' not in result.stderr and partial.exists()
        # Unknown files inside generated folders are also retained.
        (vm / 'boot').mkdir()
        (vm / 'boot/user-notes.txt').write_text('keep these notes')
        invoke('setup', extra=('--no-shell',))
        assert not partial.exists()
        assert (vm / 'boot/user-notes.txt').read_text() == 'keep these notes'
        print('PASS: successful-only cleanup, runtime/user file preservation, open-file and symlink guards', flush=True)
        terminal_env = {**env, "SCENARIO_SLOW_CHECKSUM": "1"}
        terminal_args = ["/bin/bash", str(SCRIPT), arch, "setup", "--vm-dir", str(vm),
                         "--sdk-dir", str(packages), "--ssh-port", str(port), "--no-shell"]
        code, display = run_terminal(terminal_args, terminal_env)
        assert code == 0 and "All setup steps completed and verified." in display
        assert "100%" in display and "Verify Ubuntu Renesas package" in display
        assert "5/6" not in display
        code, display = run_terminal(terminal_args, terminal_env, interrupt_after=1)
        assert code != 0 and "All setup steps completed and verified." not in display
        assert not (vm / ".setup-lock").exists()
        assert (root / "running").exists(), "Interrupting progress must not stop the user's VM"
        # Resume an in-progress installer and interrupt only its controller.
        (vm / ".qemu-mode").write_text("auto-install\n")
        install_log = vm / 'ubuntu-install-console.log'
        retry_log = ('start:     subiquity/Install/install/curtin_install/run_curtin_step/cmd-install/stage-extract: writing install sources to disk\n'
                     'finish:    subiquity/Install/install/postinstall/install_build-essential/retrieving: Command returned non-zero exit status 100.\n'
                     'start:    subiquity/Install/install/postinstall/install_build-essential/retrieving: retrieving build-essential\n')
        install_log.write_text(retry_log)
        try:
            code, display = run_terminal(terminal_args, env, interrupt_after=1.5)
            assert code != 0 and "Step 3 of 6: Install Ubuntu" in display
            assert "2/6 done" not in display
            assert 'Download build-essential' in display
            assert 'fatal error' not in display, 'A recoverable package retry is not a terminal installer failure'
            assert "[STOPPED] Install Ubuntu" in display
            assert "All setup steps completed and verified." not in display
            assert (root / "running").exists() and not (vm / ".setup-lock").exists()
            launches = (root / 'launches.log').read_text()
            disk_before = hashlib.sha256(disk.read_bytes()).hexdigest()
            for marker in ['An error occurred. Press enter to start a shell',
                           'start: subiquity/ErrorReporter/1792058919.661914825.install_fail/add_info:']:
                install_log.write_text(retry_log + marker + '\n')
                result = invoke('setup', extra=('--no-shell',), success=False)
                assert 'fatal error' in result.stderr
                assert 'Step 4 of 6:' not in result.stderr and 'All setup steps completed and verified.' not in result.stderr
                assert (root / 'running').exists() and not (vm / '.setup-lock').exists()
            assert 'Ubuntu installation: FAILED' in invoke('status').stdout
            # A failed, stopped installer must not be mistaken for a complete OS.
            (root / 'running').unlink()
            invoke('setup', extra=('--no-shell',), success=False)
            assert (root / 'launches.log').read_text() == launches
            assert hashlib.sha256(disk.read_bytes()).hexdigest() == disk_before
            (root / 'running').write_text(str(disk) + '\n')
        finally:
            (vm / ".qemu-mode").write_text("start\n")
            install_log.unlink()
        print('PASS: real installer phase labels, recoverable retries, fatal errors and incomplete disk preservation', flush=True)
        print("PASS: real terminal progress, elapsed timer, plain redirected output and interrupt cleanup", flush=True)
        bad_copy_env = env.copy()
        bad_copy_env["SCENARIO_BAD_COPY"] = "1"
        pending_seed.write_text('preserve failed setup diagnostics')
        shell_count = (root / "ssh-events.log").read_text().splitlines().count("shell")
        result = invoke("setup", environment=bad_copy_env, success=False)
        assert "Transferred installer checksum mismatch" in result.stderr
        assert "All setup steps completed and verified." not in result.stderr
        assert (root / "ssh-events.log").read_text().splitlines().count("shell") == shell_count
        assert not (vm / ".setup-lock").exists()
        assert pending_seed.exists(), 'A failed transfer must preserve installation artifacts'
        invoke("stop")
        assert not (root / "running").exists()
        bad_dns_env = {**env, 'SCENARIO_BAD_DNS': '1'}
        launches = (root / 'launches.log').read_text()
        invoke('start', environment=bad_dns_env, success=False)
        assert (root / 'launches.log').read_text() == launches, 'DNS failure must prevent VM launch'
        invoke("setup", extra=("--no-shell",))
        assert (root / "phases.log").read_text().splitlines() == ["install", "boot", "boot"]
        assert not pending_seed.exists()
        assert (root / 'downloads.log').read_text().count('download') == 2, 'Cold repeat must not download removed installation media again'
        invoke("stop")
        installed_digest = hashlib.sha256(disk.read_bytes()).hexdigest()
        (vm / ".auto-install").rename(vm / ".auto-install.saved")
        invoke("setup", extra=("--no-shell",), success=False)
        assert hashlib.sha256(disk.read_bytes()).hexdigest() == installed_digest
        (vm / ".auto-install.saved").rename(vm / ".auto-install")
        print("PASS: simulated automatic installation, SSH readiness, transfer, shell, resume and no-reinstall guard", flush=True)

        # Exercise the real DNS adapter offline through the native localhost resolver.
        dns_vm = root / 'dns-vm'
        dns_vm.mkdir()
        dns_port = free_port()
        helper_args = ['--vm-dir', str(dns_vm), '--port', str(dns_port), '--probe-host', 'localhost']
        try:
            run([sys.executable, str(DNS_HELPER), 'start', *helper_args])
            dns_pid = (dns_vm / 'dns.pid').read_text()
            run([sys.executable, str(DNS_HELPER), 'start', *helper_args])
            assert (dns_vm / 'dns.pid').read_text() == dns_pid
            for mode in [[], ['--tcp']]:
                run([sys.executable, str(DNS_HELPER), 'probe', *helper_args, *mode])
            # Invalid packets must not take down the helper.
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
                client.sendto(b'not a DNS packet', ('127.0.0.1', dns_port))
            run([sys.executable, str(DNS_HELPER), 'probe', *helper_args])
        finally:
            run([sys.executable, str(DNS_HELPER), 'stop', *helper_args])
        assert not (dns_vm / 'dns.pid').exists()
        with socket.socket() as client:
            assert client.connect_ex(('127.0.0.1', dns_port)) != 0
        print('PASS: native host DNS over UDP/TCP, idempotent start, malformed input and helper cleanup', flush=True)

        # Real QEMU device and accelerator validation: no OS boots (-S), no Internet NIC.
        media_args = []
        if installer_iso:
            real_boot = root / "real-boot"
            real_boot.mkdir()
            run(["/usr/bin/tar", "-xf", str(installer_iso), "-C", str(real_boot),
                 "casper/vmlinuz", "casper/initrd"])
            media_args = ["-kernel", str(real_boot / "casper/vmlinuz"),
                          "-initrd", str(real_boot / "casper/initrd"),
                          "-append", "autoinstall ds=nocloud console=" +
                          ("ttyAMA0" if arch == "arm" else "ttyS0") + ",115200n8"]
            if arch == 'arm':
                media_args += ['-device', 'virtio-scsi-pci,id=scsi',
                               '-drive', f'file={installer_iso},format=raw,media=cdrom,readonly=on,if=none,id=installcd',
                               '-device', 'scsi-cd,drive=installcd',
                               '-drive', f"file={root / 'captured-seed.iso'},format=raw,media=cdrom,readonly=on,if=none,id=seedcd",
                               '-device', 'scsi-cd,drive=seedcd']
            else:
                media_args += ['-cdrom', str(installer_iso), '-drive',
                               f"file={root / 'captured-seed.iso'},format=raw,media=cdrom,readonly=on,if=ide,index=3"]
            print("PASS: real Ubuntu installer kernel/initrd extraction", flush=True)
        qmp_path = root / "qmp.sock"
        log_path = root / "qemu-smoke.log"
        started = time.monotonic()
        qmp_socket = None
        process = None
        with log_path.open("w") as log:
            try:
                process = subprocess.Popen([
                    real_qemu, "-name", "renesas-host-scenario",
                    *(["-machine", "virt,gic-version=3", "-accel", "hvf", "-cpu", "host",
                       "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={vm}/edk2-aarch64-code.fd",
                       "-drive", f"if=pflash,format=raw,unit=1,file={vm}/edk2-arm-vars.fd"] if arch == "arm" else
                      ["-machine", "q35", "-accel", "tcg,thread=multi", "-cpu", "max"]),
                    "-smp", "4", "-m", "2048M",
                    "-drive", f"file={disk},format=qcow2,if=none,id=system",
                    "-device", "virtio-blk-pci,drive=system,serial=RENESAS_X5H_DEV_DISK", "-nic", "none",
                    "-display", "none", "-S", "-qmp", f"unix:{qmp_path},server=on,wait=off",
                    *media_args
                ], stdout=log, stderr=log)
                while not qmp_path.exists():
                    if process.poll() is not None or time.monotonic() - started > 15:
                        raise AssertionError(f"QEMU startup failed: {log_path.read_text()}")
                    time.sleep(0.1)
                qmp_socket = socket.socket(socket.AF_UNIX)
                qmp_socket.settimeout(10)
                qmp_socket.connect(str(qmp_path))
                with qmp_socket.makefile("rwb") as stream:
                    assert "QMP" in json.loads(stream.readline())

                    def command(name):
                        stream.write(json.dumps({"execute": name}).encode() + b"\n")
                        stream.flush()
                        while True:
                            reply = json.loads(stream.readline())
                            if "error" in reply:
                                raise AssertionError(reply)
                            if "return" in reply:
                                return reply["return"]

                    command("qmp_capabilities")
                    assert command("query-status")["running"] is False
                    if installer_iso:
                        assert len(command("query-block")) >= 3
                    command("quit")
                process.wait(timeout=10)
                assert process.returncode == 0
            finally:
                if qmp_socket:
                    qmp_socket.close()
                if process is not None and process.poll() is None:
                    # Only this scenario's own paused QEMU, never a user VM.
                    process.terminate()
                    process.wait(timeout=10)
        assert process.poll() is not None
        print(f"PASS: real QEMU {arch}/virtio initialization and clean exit ({time.monotonic()-started:.1f}s)", flush=True)
    print("PASS: scenario complete; all owned processes stopped and temporary fixtures removed", flush=True)


def fresh_install_scenario(installer_iso, resume_root=None, arch="x86", sdk_dir=None):
    """A real fresh install and cold restart; never opens the user's disk."""
    if installer_iso:
        assert installer_iso.is_file()
    iso_name = "ubuntu-22.04.5-live-server-" + ("arm64" if arch == "arm" else "amd64") + ".iso"
    root = resume_root.resolve() if resume_root else Path(tempfile.mkdtemp(prefix='renesas-fresh-scenario-', dir='/Volumes/SDV-Lab'))
    vm, packages = root / 'vm', sdk_dir.resolve() if sdk_dir else root / 'packages'
    marker = root / '.scenario-owned'
    fixture = packages / 'rcar-xos_platform-sdk1_v4.39.0_release.sh'
    if resume_root:
        assert marker.read_text() == 'renesas-fresh-scenario-v1\n'
        assert root.name.startswith('renesas-fresh-scenario-')
        if not sdk_dir:
            assert fixture.read_text() == 'Scenario transfer fixture; never executed.\n'
        ssh_port = int((vm / '.auto-install').read_text().split()[1])
        dns_port = int((vm / '.dns-port').read_text())
    else:
        marker.write_text('renesas-fresh-scenario-v1\n')
        vm.mkdir()
        if not sdk_dir:
            packages.mkdir()
        (vm / '.renesas-x5h-vm').write_text('renesas-x5h-qemu-v1\n')
        (vm / '.vm-arch').write_text(arch + '\n')
        if installer_iso:
            run(['/bin/cp', '-c', str(installer_iso), str(vm / iso_name)])
        if not sdk_dir:
            fixture.write_text('Scenario transfer fixture; never executed.\n')
        ssh_port, dns_port = free_port(), free_port()
        while dns_port == ssh_port:
            dns_port = free_port()
    # Keep the running Bash source immutable even if development continues.
    runner_dir = root / 'runner'
    runner_dir.mkdir(exist_ok=True)
    runner = runner_dir / SCRIPT.name
    shutil.copyfile(SCRIPT, runner)
    for name in ('host-dns.py', 'vm-progress.py', 'installer-progress.py', 'vm-control.py'):
        shutil.copyfile(SCRIPT.with_name(name), runner_dir / name)
    options = [arch, '--vm-dir', str(vm), '--sdk-dir', str(packages), '--memory-gb', '8',
               '--cpus', '4', '--disk-gb', '30', '--ssh-port', str(ssh_port), '--dns-port', str(dns_port)]
    process, complete = None, False
    print(f'FRESH: scenario directory {root}', flush=True)
    try:
        for phase in ['fresh installation', 'cold restart']:
            started = time.monotonic()
            with (root / 'setup.log').open('a') as log:
                process = subprocess.Popen(['/bin/bash', str(runner), 'setup', '--no-shell', *options], stdout=log, stderr=log)
                while process.poll() is None:
                    if time.monotonic() - started > 5400:
                        raise RuntimeError('Fresh scenario exceeded its 90-minute bound')
                    lines = (root / 'setup.log').read_text(errors='replace').splitlines()
                    latest = next((line for line in reversed(lines) if line.startswith(('[RUN]', '[OK]', '[FAILED]', 'Error:', 'Step ', '[===='))), 'Preparing')
                    print(f'FRESH: {phase}, {int(time.monotonic()-started)}s: {latest}', flush=True)
                    time.sleep(15)
            assert process.returncode == 0, f'Setup failed; evidence preserved at {root}'
            machine = 'aarch64' if arch == 'arm' else 'x86_64'
            repository = 'http://ports.ubuntu.com/ubuntu-ports' if arch == 'arm' else 'http://security.ubuntu.com/ubuntu'
            command = (f'test "$(uname -m)" = {machine} && '
                       'test -s "$HOME/renesas-packages/rcar-xos_platform-sdk1_v4.39.0_release.sh" && '
                       'test -z "$(sudo dpkg --audit)" && '
                       'getent ahostsv4 archive.ubuntu.com >/dev/null && '
                       f'curl -fsS --max-time 15 -o /dev/null {repository}/dists/jammy-security/Release')
            ssh = ['ssh', '-i', str(vm / 'ssh/id_ed25519'), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
                   '-o', f'UserKnownHostsFile={vm}/known_hosts', '-p', str(ssh_port), 'renesas@127.0.0.1']
            run([*ssh, command])
            if phase == 'fresh installation':
                run([*ssh, 'printf preserved > "$HOME/restart-sentinel"'])
            else:
                assert run([*ssh, 'cat "$HOME/restart-sentinel"']).stdout == 'preserved'
            subprocess.run(['/bin/bash', str(runner), 'stop', *options], check=True, timeout=90)
            print(f'PASS: real {phase}, guest DNS, signed package setup, SSH, transfer and shutdown', flush=True)
        complete = True
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            process.wait(timeout=30)
        pidfile = vm / 'qemu.pid'
        if pidfile.exists():
            pid = pidfile.read_text().strip()
            info = subprocess.run(['ps', '-p', pid, '-o', 'command='], capture_output=True, text=True)
            if info.returncode == 0 and str(vm / 'ubuntu.qcow2') in info.stdout:
                # Only this explicitly owned test VM; preserve its failed disk/logs.
                os.kill(int(pid), signal.SIGTERM)
                for _ in range(100):
                    if subprocess.run(['ps', '-p', pid], capture_output=True).returncode != 0:
                        break
                    time.sleep(0.1)
                else:
                    raise RuntimeError('Owned scenario VM did not exit; preserved for inspection')
        if (vm / 'manage.command').exists():
            run([sys.executable, str(vm / 'manage.command'), 'dns-stop'])
        if complete:
            assert subprocess.run(['/usr/sbin/lsof', '-t', str(vm / 'ubuntu.qcow2')], capture_output=True).returncode != 0
            shutil.rmtree(root)
            print('PASS: fresh scenario complete; owned VM/helper stopped and fixtures removed', flush=True)
        else:
            print(f'FAILED: owned processes stopped; disk and logs preserved at {root}', flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", choices=("x86", "arm"), default="x86")
    parser.add_argument("--installer-iso", type=Path, help="Also validate real installer boot files and CD devices, without booting the OS")
    parser.add_argument('--sdk-dir', type=Path, help='Read-only source packages for a real transfer test')
    parser.add_argument('--fresh-install', action='store_true', help='Run a real fresh Ubuntu install and cold restart on a separate temporary disk')
    parser.add_argument('--resume-fresh', type=Path, help='Resume an owned fresh scenario after its previous controller has stopped; preserve the existing VM and disk')
    arguments = parser.parse_args()
    if arguments.fresh_install or arguments.resume_fresh:
        fresh_install_scenario(arguments.installer_iso, arguments.resume_fresh, arguments.arch, arguments.sdk_dir)
    else:
        scenario(arguments.installer_iso, arguments.arch)
