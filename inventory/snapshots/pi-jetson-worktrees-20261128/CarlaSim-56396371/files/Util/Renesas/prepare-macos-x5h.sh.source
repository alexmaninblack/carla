#!/bin/bash
# SPDX-License-Identifier: MIT
# Prepare a local Ubuntu SDK VM. Does not run the Renesas installer or flash a board.
# Compatible with the Bash 3.2 shipped with macOS.
set -euo pipefail
export LC_ALL=C
umask 077

ARCH=x86
MARKER_VALUE=renesas-x5h-qemu-v1
VM_DIR=
SDK_DIR='/Volumes/SDV-Lab/Renesas - Rox'
RAM_GB=20
CPUS=4
DISK_GB=160
SSH_PORT=
DNS_PORT=
GUEST_USER=renesas
ACTION=setup
OPEN_SHELL=yes
INSTALL_TIMEOUT=7200
BOOT_TIMEOUT=1800
LOCK_DIR=
SETUP_LOCK_DIR=
STAGE_NUMBER=0
STAGE_TOTAL=6
PROGRESS_PID=
PROGRESS_LABEL=
PROGRESS_STARTED=0
PROGRESS_TTY=no
PROGRESS_COLUMNS=120
if [ -t 2 ] && [ "${TERM:-dumb}" != dumb ]; then
    PROGRESS_TTY=yes
    PROGRESS_COLUMNS=$(/usr/bin/tput cols 2>/dev/null || printf 80)
fi
SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/$(basename "${BASH_SOURCE[0]}")"

say() { printf '%s\n' "$*"; }
die() { progress_end 1; printf 'Error: %s\n' "$*" >&2; exit 1; }

# Stages are navigation, never a percentage or a time estimate.
stage() {
    STAGE_NUMBER=$1
    printf '\nStep %s of %s: %s\n' "$STAGE_NUMBER" "$STAGE_TOTAL" "$2" >&2
}

progress_frame() {
    local elapsed=$1 tick=$2 spinner='-\|/' label=$PROGRESS_LABEL width=$PROGRESS_COLUMNS
    [[ "$width" =~ ^[0-9]+$ ]] || width=120
    if [ "$width" -lt 30 ]; then width=30; fi
    if [ "$label" = 'Install Ubuntu' ]; then
        label=$(installer_phase)
        label="$label | $("$PYTHON" "$PROGRESS_HELPER" activity "$INSTALL_LOG")"
    fi
    if [ "$PROGRESS_TTY" = yes ]; then
        printf '\r\033[2K' >&2
        printf '%s %.*s | elapsed %02d:%02d:%02d' \
            "${spinner:tick%4:1}" "$((width - 24))" "$label" \
            "$((elapsed / 3600))" "$((elapsed / 60 % 60))" "$((elapsed % 60))" >&2
    elif [ "$((tick % 10))" -eq 0 ]; then
        printf '[RUN] %s (%02d:%02d:%02d elapsed)\n' "$label" \
            "$((elapsed / 3600))" "$((elapsed / 60 % 60))" "$((elapsed % 60))" >&2
    fi
}

progress_start() {
    PROGRESS_LABEL=$1
    PROGRESS_STARTED=$SECONDS
    progress_frame 0 0
    (
        # This helper owns only its timer. Never signal QEMU or a guest operation.
        trap - EXIT
        timer=
        trap 'if [ -n "$timer" ]; then kill "$timer" 2>/dev/null || true; wait "$timer" 2>/dev/null || true; fi; exit 0' INT TERM HUP
        tick=0
        while true; do
            sleep 1 & timer=$!
            wait "$timer" || true
            timer=
            tick=$((tick + 1))
            progress_frame "$((SECONDS - PROGRESS_STARTED))" "$tick"
        done
    ) &
    PROGRESS_PID=$!
}

progress_end() {
    local result=${1:-0} elapsed status=OK
    [ -n "$PROGRESS_PID" ] || return 0
    kill "$PROGRESS_PID" 2>/dev/null || true
    wait "$PROGRESS_PID" 2>/dev/null || true
    PROGRESS_PID=
    elapsed=$((SECONDS - PROGRESS_STARTED))
    if [ "$result" -ne 0 ]; then status=FAILED; fi
    if [ "$result" -eq 129 ] || [ "$result" -eq 130 ] || [ "$result" -eq 143 ]; then status=STOPPED; fi
    if [ "$PROGRESS_TTY" = yes ]; then printf '\r\033[2K' >&2; fi
    printf '[%s] %s (%02d:%02d:%02d)\n' "$status" "$PROGRESS_LABEL" \
        "$((elapsed / 3600))" "$((elapsed / 60 % 60))" "$((elapsed % 60))" >&2
}

with_progress() {
    local label=$1 result=0
    shift
    progress_start "$label"
    "$@" || result=$?
    progress_end "$result"
    return "$result"
}
usage() {
    cat <<'HELP'
Prepare Ubuntu ARM64 or AMD64 for Renesas X5H work on Apple Silicon.

  bash prepare-macos-x5h.sh [x86|arm] [command] [options]

Architectures:
  arm       ARM64 Ubuntu with hardware acceleration (HVF).
  x86       AMD64 Ubuntu with CPU emulation (TCG); default for compatibility.
  --arch x86|arm is also accepted. Architecture cannot change an existing VM.

Commands:
  setup     Prepare, install Ubuntu, copy Renesas packages and open SSH (default).
  prepare   Prepare host files only, without starting or installing Ubuntu.
  check     Check the host, dependencies, disk space and packages without changes.
  install   Open the Ubuntu installer; partitioning and OS installation are manual.
  start     Start the installed Ubuntu system without the installation ISO.
  ssh       Connect to Ubuntu.
  copy-sdk  Copy available rcar-xos packages to ~/renesas-packages inside Ubuntu.
  stop      Request a graceful shutdown over SSH; never force-kill the VM.
  status    Show this VM's process and SSH port status.

Options:
  --vm-dir PATH      x86 default: /Volumes/SDV-Lab/renesas-x5h-vm
                     ARM default: /Volumes/SDV-Lab/renesas-x5h-arm64-vm
  --sdk-dir PATH     Renesas package directory; source files are preserved.
  --memory-gb N      Guest RAM in GiB (default: 20).
  --cpus N           Virtual CPU count (default: 4).
  --disk-gb N        NEW disk capacity in GiB (default: 160); existing disks are preserved.
  --ssh-port N       Local SSH port (x86: 2225; ARM: 2226); loopback only.
  --dns-port N       macOS DNS adapter port (x86: 53535; ARM: 53536).
  --user NAME        Ubuntu username (default: renesas; created by automatic setup).
  --no-shell         Finish setup after verification and package transfer, without SSH login.
  -h, --help         Show this help.

If QEMU is missing, setup/prepare installs it using an existing Homebrew installation.
Setup installs Ubuntu only on an empty managed virtual disk. It creates a VM-specific
SSH key and a guest administrator with passwordless sudo and no password login.
Existing installations are preserved. The Renesas installer is copied, not executed.
After successful verification, setup removes installation media, extracted boot
files, temporary seed data, the installer log and the guest package download cache.
The running VM, SSH keys, runtime settings and Renesas packages remain available.
Keep host-dns.py, vm-progress.py, installer-progress.py and vm-control.py beside this setup script.
The VM directory gets one self-contained manage.command with Start, Stop, Status and Console.
The bundled host-dns.py adapter uses the native macOS resolver for guest A/AAAA
lookups. It listens only on loopback and runs while the VM needs it.
Obtain missing BSP/Poky packages separately. ARM compatibility of the Renesas tools
must be checked separately; copying them does not establish compatibility.
Use install for manual OS installation.
HELP
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        setup|prepare|check|install|start|ssh|copy-sdk|stop|status) ACTION=$1; shift ;;
        x86|X86|amd64|x86_64) ARCH=x86; shift ;;
        arm|ARM|arm64|aarch64) ARCH=arm; shift ;;
        -h|--help) usage; exit 0 ;;
        --no-shell) OPEN_SHELL=no; shift ;;
        --arch|--vm-dir|--sdk-dir|--memory-gb|--cpus|--disk-gb|--ssh-port|--dns-port|--user)
            [ "$#" -ge 2 ] || die "A value is required for $1."
            case "$1" in
                --arch) case "$2" in
                    x86|X86|amd64|x86_64) ARCH=x86 ;;
                    arm|ARM|arm64|aarch64) ARCH=arm ;;
                    *) die 'Architecture must be x86 or arm.' ;;
                esac ;;
                --vm-dir) VM_DIR=$2 ;; --sdk-dir) SDK_DIR=$2 ;;
                --memory-gb) RAM_GB=$2 ;; --cpus) CPUS=$2 ;;
                --disk-gb) DISK_GB=$2 ;; --ssh-port) SSH_PORT=$2 ;;
                --dns-port) DNS_PORT=$2 ;;
                --user) GUEST_USER=$2 ;;
            esac
            shift 2 ;;
        *) die "Unknown argument: $1. See --help." ;;
    esac
done

# Pin both official Ubuntu 22.04.5 images (SHA256SUMS checked 2026-10-15).
if [ "$ARCH" = arm ]; then
    VM_DIR=${VM_DIR:-/Volumes/SDV-Lab/renesas-x5h-arm64-vm}
    SSH_PORT=${SSH_PORT:-2226}; DNS_PORT=${DNS_PORT:-53536}
    DEB_ARCH=arm64; UNAME_ARCH=aarch64; QEMU_NAME=qemu-system-aarch64
    ACCEL=hvf; SERIAL=ttyAMA0
    ISO_BASE=https://cdimage.ubuntu.com/releases/22.04.5/release
    ISO_SHA256=eafec62cfe760c30cac43f446463e628fada468c2de2f14e0e2bc27295187505
    REPO_HOST=ports.ubuntu.com; REPO_PATH=ubuntu-ports
else
    VM_DIR=${VM_DIR:-/Volumes/SDV-Lab/renesas-x5h-vm}
    SSH_PORT=${SSH_PORT:-2225}; DNS_PORT=${DNS_PORT:-53535}
    DEB_ARCH=amd64; UNAME_ARCH=x86_64; QEMU_NAME=qemu-system-x86_64
    ACCEL=tcg; SERIAL=ttyS0
    ISO_BASE=https://releases.ubuntu.com/22.04
    ISO_SHA256=9bc6028870aef3f74f4e16b900008179e78b130e6b0b9a140635434a46aa98b0
    REPO_HOST=archive.ubuntu.com; REPO_PATH=ubuntu
fi
ISO_NAME="ubuntu-22.04.5-live-server-$DEB_ARCH.iso"
ISO_URL="$ISO_BASE/$ISO_NAME"

positive_integer() { [[ "$2" =~ ^[1-9][0-9]{0,5}$ ]] || die "$1: a positive integer is required."; }
positive_integer memory-gb "$RAM_GB"
positive_integer cpus "$CPUS"
positive_integer disk-gb "$DISK_GB"
positive_integer ssh-port "$SSH_PORT"
positive_integer dns-port "$DNS_PORT"
[ "$SSH_PORT" -ge 1024 ] && [ "$SSH_PORT" -le 65535 ] || die 'SSH port must be between 1024 and 65535.'
[ "$DNS_PORT" -ge 1024 ] && [ "$DNS_PORT" -le 65535 ] && [ "$DNS_PORT" -ne "$SSH_PORT" ] || die 'DNS port must be between 1024 and 65535 and differ from the SSH port.'
[ "$RAM_GB" -ge 4 ] && [ "$RAM_GB" -le 256 ] || die 'RAM must be between 4 and 256 GiB.'
[ "$CPUS" -le 32 ] || die 'At most 32 virtual CPUs are supported.'
[ "$DISK_GB" -ge 20 ] || die 'Disk capacity must be at least 20 GiB.'
[[ "$GUEST_USER" =~ ^[a-z_][a-z0-9_-]*$ ]] || die 'Invalid Ubuntu username.'
for path in "$VM_DIR" "$SDK_DIR"; do
    case "$path" in /*) ;; *) die 'Use absolute paths for --vm-dir and --sdk-dir.' ;; esac
    case "$path" in *$'\n'*|*,*) die 'Commas and newlines are not supported in paths.' ;; esac
done
[ "$VM_DIR" != / ] || die 'The root directory cannot be used as the VM directory.'
[ ! -L "$VM_DIR" ] || die 'The VM directory must not be a symbolic link.'

cleanup() {
    local result=$?
    progress_end "$result"
    # A failed launch must not leave a helper behind. A running VM keeps its DNS.
    if [ -n "${DNS_STARTED:-}" ] && ! vm_pid >/dev/null; then
        dns_control stop >/dev/null 2>&1 || true
    fi
    if [ -n "$LOCK_DIR" ]; then rmdir "$LOCK_DIR" 2>/dev/null || true; fi
    if [ -n "$SETUP_LOCK_DIR" ]; then rmdir "$SETUP_LOCK_DIR" 2>/dev/null || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

find_tool() {
    local name=$1 candidate
    if command -v "$name" >/dev/null 2>&1; then command -v "$name"; return; fi
    for candidate in "/opt/homebrew/bin/$name" "/usr/local/bin/$name"; do
        if [ -x "$candidate" ]; then printf '%s\n' "$candidate"; return; fi
    done
    return 1
}

check_host() {
    [ "$(uname -s)" = Darwin ] || die 'This script requires macOS.'
    [ "$(uname -m)" = arm64 ] || die 'Run from a native ARM64 terminal, without Rosetta.'
    [ "$EUID" -ne 0 ] || die 'Run as your normal user, without sudo.'
    # Avoid silently creating /Volumes/SDV-Lab on the internal disk if it is unplugged.
    case "$VM_DIR" in
        /Volumes/*)
            local tail volume
            tail=${VM_DIR#/Volumes/}; volume="/Volumes/${tail%%/*}"
            [ -d "$volume" ] || die "Connect the volume: $volume"
            /sbin/mount | /usr/bin/grep -Fq " on $volume (" || die "$volume is not a mounted volume."
            ;;
    esac
    local host_memory
    host_memory=$(/usr/sbin/sysctl -n hw.memsize 2>/dev/null || true)
    if [[ "$host_memory" =~ ^[0-9]+$ ]]; then
        [ "$host_memory" -ge "$(((RAM_GB + 8) * 1024 * 1024 * 1024))" ] ||
            die 'Leave at least 8 GiB RAM for macOS. Reduce --memory-gb.'
    else
        say 'Cannot read host RAM capacity: make sure at least 8 GiB remains for macOS.'
    fi
}

check_space() {
    local parent=$VM_DIR available
    while [ ! -d "$parent" ]; do parent=$(dirname "$parent"); done
    available=$(df -Pk "$parent" | awk 'END {print $4}')
    [[ "$available" =~ ^[0-9]+$ ]] || die 'Could not determine available disk space.'
    say "Available on the selected volume: $((available / 1024 / 1024)) GiB."
    [ "$available" -ge 62914560 ] || die 'Preparation requires at least 60 GiB of free space.'
}

get_qemu() {
    QEMU=$(find_tool "$QEMU_NAME" || true)
    QEMU_IMG=$(find_tool qemu-img || true)
    if [ -z "$QEMU" ] || [ -z "$QEMU_IMG" ]; then
        if [ "$ACTION" != prepare ] && [ "$ACTION" != setup ]; then die 'QEMU is missing. Run setup or prepare first.'; fi
        local brew_cmd
        brew_cmd=$(find_tool brew || true)
        [ -n "$brew_cmd" ] || die 'Install Homebrew from https://brew.sh first, then run this script again.'
        say 'Installing QEMU using Homebrew...'
        "$brew_cmd" install qemu
        QEMU=$(find_tool "$QEMU_NAME") || die "$QEMU_NAME was not found after installation."
        QEMU_IMG=$(find_tool qemu-img) || die 'qemu-img was not found after installation.'
    fi
    "$QEMU" -accel help | /usr/bin/grep -qx "$ACCEL" || die "This QEMU build does not support $ACCEL."
    "$QEMU" -display help | /usr/bin/grep -q '^cocoa$' || die 'This QEMU build does not support the Cocoa display.'
    "$QEMU" --version | head -n 1
}

report_packages() {
    local suffix filename
    say "Renesas packages: $SDK_DIR"
    for suffix in platform-sdk1 tool_linux_bsp tool_poky_toolchain_ubuntu; do
        filename="rcar-xos_${suffix}_v4.39.0_release"
        if [ "$suffix" = platform-sdk1 ]; then filename="$filename.sh"; else filename="$filename.tar.gz"; fi
        if [ -f "$SDK_DIR/$filename" ]; then say "  Found: $filename"; else say "  Missing: $filename"; fi
    done
}

require_managed() {
    [ -f "$VM_DIR/.renesas-x5h-vm" ] && [ ! -L "$VM_DIR/.renesas-x5h-vm" ] || die 'Run prepare first.'
    [ "$(cat "$VM_DIR/.renesas-x5h-vm")" = "$MARKER_VALUE" ] || die 'Unknown VM directory format.'
    local saved_arch=x86
    # Legacy directories created before architecture selection are always x86.
    if [ -e "$VM_DIR/.vm-arch" ] || [ -L "$VM_DIR/.vm-arch" ]; then
        [ -f "$VM_DIR/.vm-arch" ] && [ ! -L "$VM_DIR/.vm-arch" ] || die 'Invalid VM architecture record.'
        saved_arch=$(cat "$VM_DIR/.vm-arch")
    fi
    [ "$saved_arch" = "$ARCH" ] || die "This directory belongs to $saved_arch, not $ARCH. Existing VM preserved; choose a different directory."
}

set_paths() {
    ISO_PATH="$VM_DIR/$ISO_NAME"
    DISK_PATH="$VM_DIR/ubuntu.qcow2"
    PID_PATH="$VM_DIR/qemu.pid"
    KEY_PATH="$VM_DIR/ssh/id_ed25519"
    AUTO_STATE="$VM_DIR/.auto-install"
    INSTALL_LOG="$VM_DIR/ubuntu-install-console.log"
    BOOT_LOG="$VM_DIR/ubuntu-console.log"
    SEED_PATH="$VM_DIR/autoinstall-seed.iso"
    DNS_HELPER="$VM_DIR/host-dns.py"
    PROGRESS_HELPER="$(dirname "$SELF")/vm-progress.py"
    SSH_OPTIONS=(-o "UserKnownHostsFile=$VM_DIR/known_hosts" -o StrictHostKeyChecking=ask -o ConnectTimeout=10)
    if [ -f "$KEY_PATH" ] && [ ! -L "$KEY_PATH" ]; then
        SSH_OPTIONS=(-i "$KEY_PATH" -o IdentitiesOnly=yes -o "UserKnownHostsFile=$VM_DIR/known_hosts"
                     -o StrictHostKeyChecking=accept-new -o ConnectTimeout=5)
    fi
}

vm_pid() {
    local pid command_line
    [ -f "$PID_PATH" ] || return 1
    pid=$(cat "$PID_PATH")
    [[ "$pid" =~ ^[1-9][0-9]*$ ]] || return 1
    command_line=$(ps -p "$pid" -o command= 2>/dev/null) || return 1
    case "$command_line" in *"$QEMU_NAME"*"$DISK_PATH"*) printf '%s\n' "$pid" ;; *) return 1 ;; esac
}

port_in_use() { /usr/sbin/lsof -nP -iTCP:"$SSH_PORT" -sTCP:LISTEN >/dev/null 2>&1; }

write_runtime_manager() {
    "$PYTHON" "$(dirname "$SELF")/vm-control.py" --vm-dir "$VM_DIR" --arch "$ARCH" \
        --memory-gb "$RAM_GB" --cpus "$CPUS" --ssh-port "$SSH_PORT" --dns-port "$DNS_PORT" --user "$GUEST_USER"
}

dns_control() {
    local action=$1
    if [ -f "$VM_DIR/manage.command" ] && /usr/bin/grep -q '^CONFIG = {' "$VM_DIR/manage.command"; then
        "$PYTHON" "$VM_DIR/manage.command" "dns-$action"
    else
        [ -f "$DNS_HELPER" ] && [ ! -L "$DNS_HELPER" ] || die 'VM DNS support is missing; run prepare first.'
        "$PYTHON" "$DNS_HELPER" "$action" --vm-dir "$VM_DIR" --port "$DNS_PORT"
    fi
}

prepare_firmware() {
    [ "$ARCH" = arm ] || return 0
    local share candidate
    share="$(dirname "$QEMU")/../share/qemu"
    for candidate in edk2-aarch64-code.fd edk2-arm-vars.fd; do
        [ ! -L "$VM_DIR/$candidate" ] || die 'VM firmware must not be a symbolic link.'
        if [ ! -f "$VM_DIR/$candidate" ]; then
            [ -f "$share/$candidate" ] || die "QEMU ARM firmware is missing: $share/$candidate"
            cp "$share/$candidate" "$VM_DIR/$candidate"
        fi
        [ -s "$VM_DIR/$candidate" ] || die 'VM firmware is empty.'
    done
}

ensure_dns() {
    PYTHON=$(find_tool python3) || die 'The macOS DNS adapter requires Python 3.'
    dns_control start
    DNS_STARTED=yes
}

verify_iso() {
    local candidate=$1 receipt="$VM_DIR/.iso-verified" fingerprint actual
    [ -f "$candidate" ] && [ ! -L "$candidate" ] || die "ISO is missing or is not a regular file: $candidate"
    fingerprint=$(stat -f '%d:%i:%z:%m:%c' "$candidate")
    if [ "$candidate" = "$ISO_PATH" ] && [ -f "$receipt" ] && [ ! -L "$receipt" ] &&
       [ "$(cat "$receipt")" = "$ISO_SHA256 $fingerprint" ]; then
        say 'Ubuntu ISO: the previously verified file is unchanged.'
        return
    fi
    say 'Verifying the Ubuntu ISO SHA-256 checksum...'
    actual=$("$PYTHON" "$PROGRESS_HELPER" hash "$candidate" 'Verify Ubuntu image')
    [ "$actual" = "$ISO_SHA256" ] || die "ISO checksum mismatch. File preserved: $candidate. Move it aside and run prepare again."
    if [ "$candidate" = "$ISO_PATH" ]; then
        [ ! -L "$receipt" ] || die 'The ISO verification receipt must not be a symbolic link.'
        printf '%s %s\n' "$ISO_SHA256" "$fingerprint" > "$receipt"
    fi
}

download_iso() {
    if [ -e "$ISO_PATH" ] || [ -L "$ISO_PATH" ]; then verify_iso "$ISO_PATH"; return; fi
    [ ! -L "$ISO_PATH.part" ] || die 'The partial ISO must not be a symbolic link.'
    say "Downloading Ubuntu Server 22.04.5 $DEB_ARCH; interrupted downloads will resume."
    local meter=(--show-error)
    if [ "$PROGRESS_TTY" = yes ]; then meter=(--progress-bar); fi
    curl "${meter[@]}" --fail --location --proto '=https' --proto-redir '=https' --retry 3 \
        --connect-timeout 30 --continue-at - --output "$ISO_PATH.part" "$ISO_URL"
    verify_iso "$ISO_PATH.part"
    mv "$ISO_PATH.part" "$ISO_PATH"
    # The just-verified file changed its name, not its content; record its new metadata.
    [ ! -L "$VM_DIR/.iso-verified" ] || die 'The ISO verification receipt must not be a symbolic link.'
    printf '%s %s\n' "$ISO_SHA256" "$(stat -f '%d:%i:%z:%m:%c' "$ISO_PATH")" > "$VM_DIR/.iso-verified"
}


prepare() {
    check_space
    if [ -e "$VM_DIR" ]; then
        [ -d "$VM_DIR" ] || die 'The VM path is already occupied by a file.'
        if [ ! -e "$VM_DIR/.renesas-x5h-vm" ]; then
            [ -z "$(ls -A "$VM_DIR")" ] || die 'Choose an empty directory: the existing directory is not managed by this script.'
        else require_managed
        fi
    fi
    mkdir -p "$VM_DIR"
    VM_DIR=$(cd "$VM_DIR" && pwd -P)
    set_paths
    mkdir "$VM_DIR/.prepare-lock" 2>/dev/null || die 'Preparation is already running, or .prepare-lock remains after a failure. Check for a running process before removing that empty directory.'
    LOCK_DIR="$VM_DIR/.prepare-lock"
    if vm_pid >/dev/null; then die 'This VM is running. Shut it down gracefully before preparing it again.'; fi
    printf '%s\n' "$MARKER_VALUE" > "$VM_DIR/.renesas-x5h-vm"
    [ ! -L "$VM_DIR/.vm-arch" ] || die 'The architecture record must not be a symbolic link.'
    printf '%s\n' "$ARCH" > "$VM_DIR/.vm-arch"
    get_qemu
    write_runtime_manager
    prepare_firmware
    # Successful setup removes its ISO. Reusing an installed disk must not
    # download installation media again; explicit prepare restores manual media.
    if [ "$ACTION" = setup ] && [ -f "$AUTO_STATE" ] && [ ! -L "$AUTO_STATE" ] &&
       [ -f "$DISK_PATH" ] && [ ! -L "$DISK_PATH" ]; then
        PYTHON=$(find_tool python3) || die 'Automatic setup requires Python 3 on the Mac.'
        if disk_is_empty; then download_iso; else say 'Existing installation: no Ubuntu ISO download is needed.'; fi
    else
        download_iso
    fi
    [ ! -L "$DISK_PATH" ] || die 'The virtual disk must not be a symbolic link.'
    if [ -e "$DISK_PATH" ]; then
        "$QEMU_IMG" info --output=json "$DISK_PATH" | /usr/bin/grep -Eq '"format": *"qcow2"' || die 'The existing disk is not QCOW2 or is in use.'
        say 'Existing disk preserved. Its capacity and contents are unchanged.'
    else
        "$QEMU_IMG" create -f qcow2 "$DISK_PATH" "${DISK_GB}G"
    fi
    report_packages
    say "Host files ready. VM controls: $VM_DIR/manage.command"
    say "Instructions: $VM_DIR/START-HERE.txt"
    say 'Preparation did not start the VM or the Renesas installer.'
}

launch() {
    local mode=${1:-$ACTION} background=${2:-no}
    get_qemu
    [ -f "$DISK_PATH" ] && [ ! -L "$DISK_PATH" ] || die 'ubuntu.qcow2 is missing or is not a regular file; run prepare first.'
    if vm_pid >/dev/null; then die 'This VM is already running.'; fi
    if port_in_use; then die "Port $SSH_PORT is in use. Stop its owner or choose another --ssh-port."; fi
    ensure_dns
    local boot_args=() machine_args=(-machine q35 -accel 'tcg,thread=multi' -cpu max) media_args=()
    if [ "$ARCH" = arm ]; then
        for firmware in edk2-aarch64-code.fd edk2-arm-vars.fd; do
            [ -s "$VM_DIR/$firmware" ] && [ ! -L "$VM_DIR/$firmware" ] || die 'ARM firmware is missing or invalid; run prepare first.'
        done
        machine_args=(-machine 'virt,gic-version=3' -accel hvf -cpu host
                      -drive "if=pflash,format=raw,unit=0,readonly=on,file=$VM_DIR/edk2-aarch64-code.fd"
                      -drive "if=pflash,format=raw,unit=1,file=$VM_DIR/edk2-arm-vars.fd"
                      -device virtio-gpu-pci -device qemu-xhci -device usb-kbd -device usb-tablet)
        media_args=(-device 'virtio-scsi-pci,id=scsi'
                    -drive "file=$ISO_PATH,format=raw,if=none,id=installcd,readonly=on,media=cdrom"
                    -device 'scsi-cd,drive=installcd,bootindex=1')
    else
        media_args=(-cdrom "$ISO_PATH")
    fi
    if [ "$mode" = auto-install ]; then
        verify_iso "$ISO_PATH"
        boot_args=("${media_args[@]}"
                   -kernel "$VM_DIR/boot/casper/vmlinuz" -initrd "$VM_DIR/boot/casper/initrd"
                   -append "autoinstall ds=nocloud console=$SERIAL,115200n8")
        if [ "$ARCH" = arm ]; then
            boot_args+=(-drive "file=$SEED_PATH,format=raw,media=cdrom,readonly=on,if=none,id=seedcd"
                        -device 'scsi-cd,drive=seedcd')
        else
            boot_args+=(-drive "file=$SEED_PATH,format=raw,media=cdrom,readonly=on,if=ide,index=3")
        fi
    elif [ "$mode" = install ]; then
        verify_iso "$ISO_PATH"
        say 'Opening the Ubuntu installer. Install the OS manually in the VM window.'
        boot_args=("${media_args[@]}" -boot once=d)
    else
        say 'Starting Ubuntu from the virtual disk. Use sudo poweroff in the guest to shut down.'
        boot_args=(-boot order=c)
    fi
    [ ! -L "$PID_PATH" ] || die 'qemu.pid must not be a symbolic link.'
    local qemu_args=(-name "renesas-x5h-$ARCH" "${machine_args[@]}"
                     -smp "$CPUS" -m "${RAM_GB}G"
                     -drive "file=$DISK_PATH,format=qcow2,if=none,id=system"
                     -device 'virtio-blk-pci,drive=system,serial=RENESAS_X5H_DEV_DISK'
                     "${boot_args[@]}"
                     -nic "user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:$SSH_PORT-:22"
                     -pidfile "$PID_PATH")
    [ ! -L "$VM_DIR/.qemu-mode" ] || die 'The QEMU mode file must not be a symbolic link.'
    printf '%s\n' "$mode" > "$VM_DIR/.qemu-mode"
    if [ "$background" = yes ]; then
        local console_log=$BOOT_LOG
        if [ "$mode" = auto-install ]; then console_log=$INSTALL_LOG; fi
        [ ! -L "$console_log" ] || die 'The console log must not be a symbolic link.'
        "$QEMU" "${qemu_args[@]}" -display none -serial "file:$console_log" -daemonize
    else
        # Foreground process: QEMU owns its pidfile and disk lock.
        exec "$QEMU" "${qemu_args[@]}" -display cocoa
    fi
}

require_running() { vm_pid >/dev/null || die 'This VM is not running; open manage.command and choose Start VM.'; }

disk_is_empty() {
    # Inspect guest-visible extents, not the host file size. Never wipe a disk with data.
    "$QEMU_IMG" map --output=json "$DISK_PATH" | "$PYTHON" -c '
import json, sys
extents = json.load(sys.stdin)
sys.exit(0 if extents and all(e.get("zero") is True and e.get("data") is False for e in extents) else 1)
'
}

load_auto_state() {
    local saved_user saved_port
    [ -f "$AUTO_STATE" ] && [ ! -L "$AUTO_STATE" ] || die 'Automatic installation state is missing or invalid.'
    read -r saved_user saved_port INSTALL_ID < "$AUTO_STATE"
    [[ "$INSTALL_ID" =~ ^[A-Fa-f0-9-]{36}$ ]] || die 'Invalid automatic installation ID.'
    [ "$saved_user" = "$GUEST_USER" ] && [ "$saved_port" = "$SSH_PORT" ] ||
        die "This VM was configured with --user $saved_user --ssh-port $saved_port. Use those settings."
}

prepare_autoinstall() {
    local key_dir="$VM_DIR/ssh" seed_dir="$VM_DIR/autoinstall-data" public_key telemetry
    telemetry=$(sed 's/^/      /' "$(dirname "$SELF")/installer-progress.py")
    for directory in "$key_dir" "$seed_dir" "$VM_DIR/boot"; do
        [ ! -L "$directory" ] || die "Directory must not be a symbolic link: $directory"
        mkdir -p "$directory"
    done
    for file in "$KEY_PATH" "$KEY_PATH.pub" "$seed_dir/user-data" "$seed_dir/meta-data" "$SEED_PATH"; do
        [ ! -L "$file" ] || die "File must not be a symbolic link: $file"
    done
    if [ ! -f "$KEY_PATH" ]; then
        say 'Creating a dedicated local SSH key for this VM...'
        ssh-keygen -q -t ed25519 -N '' -C renesas-x5h-sdk -f "$KEY_PATH"
    fi
    chmod 600 "$KEY_PATH"
    ssh-keygen -y -P '' -f "$KEY_PATH" > "$KEY_PATH.pub"
    public_key=$(awk '{print $1 " " $2}' "$KEY_PATH.pub")
    set_paths
    printf 'instance-id: renesas-x5h-%s\nlocal-hostname: renesas-x5h\n' "$INSTALL_ID" > "$seed_dir/meta-data"
    cat > "$seed_dir/user-data" <<SEED
#cloud-config
bootcmd:
  - |
    mkdir -p /etc/systemd/resolved.conf.d
    cat > /etc/systemd/resolved.conf.d/90-renesas-host.conf <<'DNSCONF'
    [Resolve]
    DNS=10.0.2.2:$DNS_PORT
    FallbackDNS=
    Domains=~.
    DNSCONF
    ln -sfn /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
    # The live installer runs bootcmd before network services may start.
    # Waiting here would deadlock cloud-init-local against systemd-resolved.
    systemctl --no-block restart systemd-resolved
ssh_authorized_keys:
  - '$public_key'
autoinstall:
  version: 1
  locale: en_US.UTF-8
  keyboard:
    layout: us
  refresh-installer:
    update: false
  source:
    id: ubuntu-server
  apt:
    geoip: false
    primary:
      - arches: [$DEB_ARCH]
        uri: http://$REPO_HOST/$REPO_PATH
  network:
    version: 2
    ethernets:
      renesas:
        match:
          name: "en*"
        dhcp4: true
        dhcp4-overrides:
          use-dns: false
        dhcp6: false
  early-commands:
    - |
      cat > /run/renesas-install-progress.py <<'TELEMETRY'
$telemetry
      TELEMETRY
      systemd-run --unit=renesas-install-progress --collect /usr/bin/python3 /run/renesas-install-progress.py /dev/$SERIAL
    - |
      mkdir -p /etc/systemd/resolved.conf.d
      cat > /etc/systemd/resolved.conf.d/90-renesas-host.conf <<'DNSCONF'
      [Resolve]
      DNS=10.0.2.2:$DNS_PORT
      FallbackDNS=
      Domains=~.
      DNSCONF
      ln -sfn /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
      systemctl restart systemd-resolved
      timeout 120s python3 - <<'DNSCHECK'
      import socket, time, urllib.request
      for attempt in range(12):
          try:
              for host in ('$REPO_HOST',):
                  socket.getaddrinfo(host, 80, socket.AF_INET, socket.SOCK_STREAM)
                  with urllib.request.urlopen('http://' + host + '/$REPO_PATH/dists/jammy/Release', timeout=5) as response:
                      response.read(1)
              print('Guest DNS and Ubuntu repository access verified.', flush=True)
              break
          except (OSError, ValueError):
              if attempt == 11:
                  raise SystemExit('Guest DNS or repository access failed; disk installation has not started.')
              time.sleep(3)
      DNSCHECK
  storage:
    layout:
      name: direct
      match:
        serial: RENESAS_X5H_DEV_DISK
  ssh:
    install-server: true
    allow-pw: false
  packages: [build-essential, git, curl, ca-certificates, unzip, xz-utils, python3, python3-pip, rsync, pkg-config]
  updates: security
  shutdown: poweroff
  late-commands:
    - [mkdir, -p, /target/etc/systemd/resolved.conf.d]
    - [cp, /etc/systemd/resolved.conf.d/90-renesas-host.conf, /target/etc/systemd/resolved.conf.d/90-renesas-host.conf]
    - [ln, -sfn, /run/systemd/resolve/stub-resolv.conf, /target/etc/resolv.conf]
    - [sh, -c, "printf '%s\\n' '$INSTALL_ID' > /target/etc/renesas-x5h-instance"]
  user-data:
    hostname: renesas-x5h
    timezone: Europe/Berlin
    disable_root: true
    ssh_pwauth: false
    ssh_deletekeys: false
    users:
      - name: $GUEST_USER
        gecos: Renesas SDK Developer
        groups: [adm, sudo]
        shell: /bin/bash
        lock_passwd: true
        sudo: 'ALL=(ALL) NOPASSWD:ALL'
        ssh_authorized_keys:
          - '$public_key'
SEED
    say 'Preparing the unattended Ubuntu installation media...'
    # Extract only the two boot files from the pinned, verified installer ISO.
    if [ ! -s "$VM_DIR/boot/casper/vmlinuz" ] || [ ! -s "$VM_DIR/boot/casper/initrd" ] ||
       [ ! -f "$VM_DIR/boot/.complete" ] || [ "$(cat "$VM_DIR/boot/.complete")" != "$ISO_SHA256" ]; then
        [ ! -L "$VM_DIR/boot/casper" ] || die 'The boot directory must not be a symbolic link.'
        for file in "$VM_DIR/boot/casper/vmlinuz" "$VM_DIR/boot/casper/initrd" "$VM_DIR/boot/.complete"; do
            [ ! -L "$file" ] || die "Boot file must not be a symbolic link: $file"
        done
        with_progress 'Extract Ubuntu boot files' /usr/bin/tar -xf "$ISO_PATH" -C "$VM_DIR/boot" casper/vmlinuz casper/initrd
        printf '%s\n' "$ISO_SHA256" > "$VM_DIR/boot/.complete"
    fi
    [ ! -L "$VM_DIR/autoinstall-seed.new.iso" ] || die 'Temporary seed ISO must not be a symbolic link.'
    with_progress 'Prepare installation media' /usr/bin/hdiutil makehybrid -o "$VM_DIR/autoinstall-seed.new.iso" "$seed_dir" \
        -iso -joliet -default-volume-name cidata -ov >/dev/null
    mv "$VM_DIR/autoinstall-seed.new.iso" "$SEED_PATH"
}

installer_phase() {
    if [ ! -f "$INSTALL_LOG" ]; then printf 'Boot Ubuntu installer\n'; return; fi
    # Only known Subiquity event names become display text. Never show raw log
    # lines, credentials, terminal escapes or shell commands in the progress bar.
    awk '
        BEGIN {label = "Boot Ubuntu installer"}
        /^start: .*subiquity\/Install\/install/ {
            if ($0 ~ /configure_apt:/) label = "Configure repositories"
            if ($0 ~ /stage-partitioning:/) label = "Partition virtual disk"
            if ($0 ~ /stage-extract:/) label = "Copy Ubuntu system"
            if ($0 ~ /stage-curthooks:/) label = "Configure Ubuntu system"
            if ($0 ~ /installing-kernel:/) label = "Install Ubuntu kernel"
            if ($0 ~ /configuring-bootloader:/) label = "Install bootloader"
            if ($0 ~ /postinstall:/) label = "Configure packages"
            if ($0 ~ /postinstall\/install_[a-zA-Z0-9.+-]+(:|\/(retrieving|unpacking):)/) {
                package = $0
                sub(/.*postinstall\/install_/, "", package)
                sub(/[:\/].*/, "", package)
                label = ($0 ~ /\/retrieving:/ ? "Download " : "Install ") package
            }
            if ($0 ~ /configure_cloud_init:/) label = "Configure first boot"
            if ($0 ~ /run_unattended_upgrades:/) label = "Apply security updates"
        }
        END {print label}
    ' "$INSTALL_LOG"
}

installer_failed() {
    [ -f "$INSTALL_LOG" ] && /usr/bin/grep -Eq \
        'An error occurred\. Press enter to start a shell|subiquity/ErrorReporter/[^[:space:]]*\.install_fail/' "$INSTALL_LOG"
}

check_installer_failure() {
    if installer_failed; then
        die "Ubuntu installer reported a fatal error and is waiting for intervention. VM and disk preserved. Inspect $INSTALL_LOG."
    fi
}

wait_for_installer() {
    local started now
    started=$(date +%s)
    say "Installation log: $INSTALL_LOG"
    progress_start 'Install Ubuntu'
    while vm_pid >/dev/null; do
        check_installer_failure
        now=$(date +%s)
        if [ "$((now - started))" -ge "$INSTALL_TIMEOUT" ]; then
            die "Installation is still running after ${INSTALL_TIMEOUT}s. VM and disk preserved; inspect $INSTALL_LOG."
        fi
        sleep 5
    done
    check_installer_failure
    progress_end
    say 'Installer process has stopped. Booting the disk to verify the installed system...'
}

wait_for_guest() {
    local started now
    started=$(date +%s)
    say "Boot log: $BOOT_LOG"
    progress_start 'Wait for Ubuntu and SSH'
    while true; do
        vm_pid >/dev/null || die "Ubuntu exited before becoming ready. Inspect $BOOT_LOG and $INSTALL_LOG."
        # Readiness requires our installation identity, the expected OS/architecture,
        # and successful cloud-init completion, not just an open SSH port.
        if ssh "${SSH_OPTIONS[@]}" -o BatchMode=yes -o ServerAliveInterval=5 -o ServerAliveCountMax=2 \
            -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" \
            "test \"\$(cat /etc/renesas-x5h-instance 2>/dev/null)\" = '$INSTALL_ID' &&
             test \"\$(uname -m)\" = '$UNAME_ARCH' &&
             test \"\$(dpkg --print-architecture)\" = '$DEB_ARCH' &&
             . /etc/os-release && test \"\$ID:\$VERSION_ID\" = ubuntu:22.04 &&
             state=\$(cloud-init status 2>/dev/null) && test \"\$state\" = 'status: done' &&
             sudo -n true && timeout 15s getent ahostsv4 '$REPO_HOST' >/dev/null &&
             curl --fail --silent --show-error --connect-timeout 5 --max-time 10 -o /dev/null 'http://$REPO_HOST/$REPO_PATH/dists/jammy/Release'" >/dev/null 2>&1; then
            progress_end
            say "Ubuntu 22.04 $DEB_ARCH is ready; SSH, cloud-init, DNS, repository access and administrator access verified."
            return
        fi
        now=$(date +%s)
        if [ "$((now - started))" -ge "$BOOT_TIMEOUT" ]; then
            die "Ubuntu did not become ready within ${BOOT_TIMEOUT}s. VM and disk preserved; inspect $BOOT_LOG."
        fi
        sleep 5
    done
}

automated_setup() {
    local mode installer=rcar-xos_platform-sdk1_v4.39.0_release.sh local_hash remote_hash
    [ -f "$SDK_DIR/$installer" ] && [ ! -L "$SDK_DIR/$installer" ] || die "Renesas installer not found: $SDK_DIR/$installer"
    PYTHON=$(find_tool python3) || die 'Automatic setup requires Python 3 on the Mac.'
    stage 2 'Prepare automatic installation'
    if [ -e "$AUTO_STATE" ] || [ -L "$AUTO_STATE" ]; then
        load_auto_state
    else
        if vm_pid >/dev/null; then die 'The running VM was not installed by automatic setup. Use its existing SSH connection.'; fi
        disk_is_empty || die 'The existing disk contains data and has no automatic setup record. It will not be reinstalled.'
        INSTALL_ID=$(uuidgen)
        printf '%s %s %s\n' "$GUEST_USER" "$SSH_PORT" "$INSTALL_ID" > "$AUTO_STATE"
    fi
    if [ -f "$VM_DIR/.qemu-mode" ] && [ "$(cat "$VM_DIR/.qemu-mode")" = auto-install ]; then
        check_installer_failure
    fi
    if ! vm_pid >/dev/null && disk_is_empty; then prepare_autoinstall; fi
    stage 3 'Install Ubuntu'
    if vm_pid >/dev/null; then
        ensure_dns
        mode=$(cat "$VM_DIR/.qemu-mode")
        if [ "$mode" = auto-install ]; then wait_for_installer; fi
    fi
    if ! vm_pid >/dev/null; then
        if disk_is_empty; then
            say 'Installing Ubuntu automatically on the empty managed virtual disk...'
            launch auto-install yes
            wait_for_installer
            if disk_is_empty; then die "The installer stopped before writing the virtual disk. Inspect $INSTALL_LOG."; fi
        else
            [ -f "$KEY_PATH" ] && [ ! -L "$KEY_PATH" ] || die 'The SSH key for this installation is missing. Disk preserved.'
            say 'Reusing the existing disk. No partitioning or reinstallation will be attempted.'
        fi
        stage 4 'Start Ubuntu and verify SSH'
        launch start yes
    else
        stage 4 'Start Ubuntu and verify SSH'
    fi
    set_paths
    ensure_dns
    wait_for_guest
    stage 5 'Copy Renesas packages'
    copy_sdk
    stage 6 'Verify installer and clean up'
    local_hash=$("$PYTHON" "$PROGRESS_HELPER" hash "$SDK_DIR/$installer" 'Verify local Renesas package')
    remote_hash=$(ssh "${SSH_OPTIONS[@]}" -o BatchMode=yes -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" \
        "python3 - hash \"\$HOME/renesas-packages/$installer\" 'Verify Ubuntu Renesas package' '$PROGRESS_TTY'" < "$PROGRESS_HELPER")
    [ "$local_hash" = "$remote_hash" ] || die 'Transferred installer checksum mismatch. The Renesas installer was not executed.'
    with_progress 'Remove installation files' remove_installation_artifacts
    with_progress 'Update VM controller' write_runtime_manager
    printf '\n[OK] All setup steps completed and verified.\n' >&2
    say 'Setup complete. Ubuntu is running and the Renesas installer is ready in ~/renesas-packages.'
    if [ "$ARCH" = x86 ]; then
        say "Run inside Ubuntu: bash ./$installer --nox11"
    else
        say 'ARM64 environment ready. Review the Renesas installer architecture requirements before running it.'
    fi
    say "After leaving SSH, open $VM_DIR/manage.command and choose Stop VM."
    cleanup
    SETUP_LOCK_DIR=
    if [ "$OPEN_SHELL" = yes ]; then
        exec ssh "${SSH_OPTIONS[@]}" -t -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" \
            'cd "$HOME/renesas-packages" && exec bash -l'
    fi
}

remove_installation_artifacts() {
    require_managed
    require_running
    [ "$(cat "$VM_DIR/.qemu-mode")" = start ] || die 'Cleanup requires Ubuntu running from its installed disk.'
    # This runs only after guest readiness and the transferred checksum passed.
    ssh "${SSH_OPTIONS[@]}" -o BatchMode=yes -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" \
        'sudo -n apt-get clean' || return $?
    "$PYTHON" - "$VM_DIR" "$ISO_NAME" <<'CLEANUP'
import os
from pathlib import Path
import stat
import subprocess
import sys

root, iso_name = Path(sys.argv[1]), sys.argv[2]
# Exact generated paths only. Never traverse/delete arbitrary backup or user folders.
names = [iso_name, iso_name + '.part', '.iso-verified',
         'autoinstall-seed.iso', 'autoinstall-seed.new.iso',
         'autoinstall-data/user-data', 'autoinstall-data/meta-data',
         'boot/casper/vmlinuz', 'boot/casper/initrd', 'boot/.complete',
         'ubuntu-install-console.log']
directories = [root / name for name in ('boot/casper', 'boot', 'autoinstall-data')]
files = [root / name for name in names]
try:
    # Validate every path before removing anything. A symlink is never followed.
    for path in files + directories:
        current = path
        while current != root:
            if current.is_symlink():
                raise RuntimeError('Cleanup refused a symbolic link: ' + str(current))
            current = current.parent
        if os.path.lexists(path):
            mode = path.stat().st_mode
            expected = stat.S_ISDIR(mode) if path in directories else stat.S_ISREG(mode)
            if not expected:
                raise RuntimeError('Unexpected installation artifact type: ' + str(path))
    existing = [path for path in files + directories if path.exists()]
    if existing:
        opened = subprocess.run(['/usr/sbin/lsof', '-t', *map(str, existing)],
                                capture_output=True, text=True)
        if opened.returncode != 1 or opened.stdout.strip() or opened.stderr.strip():
            raise RuntimeError('Installation files are still open or their ownership could not be checked; cleanup was deferred.')
    removed = 0
    for path in files:
        if path.exists():
            removed += path.stat().st_size
            path.unlink()
    for directory in directories:
        if directory.exists() and not any(directory.iterdir()):
            directory.rmdir()
    print('Installation artifacts removed ({:.1f} MiB). Guest package cache cleared.'.format(removed / 1024 / 1024))
except (OSError, RuntimeError) as exc:
    print('Cleanup error: ' + str(exc), file=sys.stderr)
    sys.exit(1)
CLEANUP
}

copy_sdk() {
    require_running
    [ -d "$SDK_DIR" ] || die "Directory not found: $SDK_DIR"
    local candidate transport files=()
    shopt -s nullglob
    for candidate in "$SDK_DIR"/rcar-xos*.sh "$SDK_DIR"/rcar-xos*.tar.gz "$SDK_DIR"/rcar-xos*.zip; do
        [ -f "$candidate" ] && [ ! -L "$candidate" ] && files+=("$candidate")
    done
    [ "${#files[@]}" -gt 0 ] || die 'No rcar-xos packages were found in the directory.'
    ssh "${SSH_OPTIONS[@]}" -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" 'mkdir -p "$HOME/renesas-packages"'
    # rsync parses quote-delimited arguments, not Bash's backslash escaping.
    transport=$("$PYTHON" -c 'import shlex, sys; print(" ".join(shlex.quote(arg) for arg in sys.argv[1:]))' \
        ssh "${SSH_OPTIONS[@]}" -p "$SSH_PORT")
    # rsync reports bytes and percentages even when output is redirected, and
    # resumes partial transfers instead of restarting multi-gigabyte files.
    rsync -t --partial --progress -e "$transport" "${files[@]}" "$GUEST_USER@127.0.0.1:renesas-packages/"
    say 'Packages copied to ~/renesas-packages. The Renesas installer was not started.'
}

stop_vm() {
    require_running
    say 'Requesting a graceful Ubuntu shutdown (the guest sudo password may be required)...'
    local result=0 count
    ssh "${SSH_OPTIONS[@]}" -t -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" 'sudo poweroff' || result=$?
    # SSH can report 255 when poweroff closes the connection before returning.
    if [ "$result" -ne 0 ] && [ "$result" -ne 255 ]; then die 'Ubuntu did not confirm the shutdown command.'; fi
    for ((count=0; count<60; count++)); do
        if ! vm_pid >/dev/null; then
            if port_in_use; then die 'QEMU exited, but the SSH port is still in use. Check status before disconnecting the volume.'; fi
            if [ -f "$VM_DIR/manage.command" ] || [ -f "$DNS_HELPER" ]; then
                PYTHON=$(find_tool python3)
                dns_control stop
            fi
            say 'QEMU exited and the SSH port is free. The VM is shut down.'
            return
        fi
        sleep 1
    done
    die 'The VM did not shut down within 60 seconds. Check the Ubuntu window; no forced termination was attempted.'
}

check_host
PYTHON=$(find_tool python3) || die 'Setup requires Python 3 on the Mac.'
if [ -d "$VM_DIR" ]; then VM_DIR=$(cd "$VM_DIR" && pwd -P); fi
set_paths
case "$ACTION" in
    setup)
        stage 1 'Prepare host and Ubuntu image'
        if [ -f "$VM_DIR/.renesas-x5h-vm" ] && vm_pid >/dev/null; then
            require_managed
            get_qemu
            say 'Resuming setup using the running managed VM.'
        else
            prepare
            # exec into SSH later would bypass EXIT cleanup; release the preparation lock now.
            cleanup
            LOCK_DIR=
        fi
        mkdir "$VM_DIR/.setup-lock" 2>/dev/null || die 'Another setup controller is running, or a stale .setup-lock exists. Check before removing that empty directory.'
        SETUP_LOCK_DIR="$VM_DIR/.setup-lock"
        automated_setup
        ;;
    prepare) prepare ;;
    check) check_space; get_qemu; report_packages; say 'Check complete. Files and VMs are unchanged.' ;;
    *)
        require_managed
        case "$ACTION" in
            install|start) launch ;;
            ssh)
                require_running
                exec ssh "${SSH_OPTIONS[@]}" -t -p "$SSH_PORT" "$GUEST_USER@127.0.0.1" \
                    'if [ -d "$HOME/renesas-packages" ]; then cd "$HOME/renesas-packages"; fi; exec bash -l'
                ;;
            copy-sdk) copy_sdk ;;
            stop) stop_vm ;;
            status)
                if pid=$(vm_pid); then say "This VM is running, PID: $pid"; else say 'No process was found for this VM.'; fi
                if port_in_use; then say "Port $SSH_PORT is in use."; else say "Port $SSH_PORT is free."; fi
                if [ -f "$VM_DIR/.qemu-mode" ] && [ "$(cat "$VM_DIR/.qemu-mode")" = auto-install ]; then
                    if installer_failed; then
                        say "Ubuntu installation: FAILED. Inspect $INSTALL_LOG."
                    else
                        say "Last installer phase: $(installer_phase)."
                    fi
                fi
                ;;
        esac
        ;;
esac
