#!/usr/bin/env bash
# Prepare the existing ARM64 guest. This does not install the missing Linux BSP.
set -Eeuo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8
umask 022

[[ $(uname -m) == aarch64 ]] || { echo 'ERROR: An ARM64 guest is required.'; exit 1; }
[[ $(id -u) != 0 ]] || { echo 'ERROR: Run as the development user, not root.'; exit 1; }
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 22.04 ]] || { echo 'ERROR: Ubuntu 22.04 is required.'; exit 1; }
root="$HOME/Renesas"
mkdir -p "$root/logs"
exec 9>"$root/.arm64-setup.lock"
flock -n 9 || { echo 'ERROR: Another ARM64 setup is running.'; exit 1; }
run_id=$(date -u +%Y%m%dT%H%M%SZ)-$$
log="$root/logs/arm64-setup-$run_id.log"
exec > >(tee -a "$log") 2>&1
work=''
finished=no
cleanup() {
    result=$?
    if [[ $finished == yes && -n $work ]]; then
        rm -rf -- "$work"
        echo 'Temporary setup files removed. Original packages and build caches preserved.'
    elif [[ -n $work ]]; then
        echo "Setup interrupted; diagnostic files retained: $work"
    fi
    echo "Setup log: $log"
    echo "Setup exit code: $result"
}
trap cleanup EXIT
trap 'echo "ERROR: Setup failed at line $LINENO."' ERR
phase() { printf '\n=== %s ===\n' "$1"; }

phase 'Preflight: ARM64 Ubuntu and existing package'
sudo -n true
package="$HOME/renesas-packages/rcar-xos_platform-sdk1_v4.39.0_release.sh"
[[ -f $package ]] || { echo "ERROR: Missing $package"; exit 1; }
available=$(df -PB1 "$HOME" | awk 'NR==2 {print $4}')
(( available >= 60 * 1024 * 1024 * 1024 )) || { echo 'ERROR: At least 60 GiB free space is required.'; exit 1; }
printf 'Guest: %s; available space: %s GiB\n' "$(uname -m)" "$((available / 1024 / 1024 / 1024))"
getent hosts ports.ubuntu.com github.com >/dev/null
work=$(mktemp -d "$root/.arm64-setup.XXXXXXXX")
sdk="$root/rcar-xos/v4.39.0"
if [[ -e $sdk && ! -f $sdk/.arm64-base-installed ]]; then
    echo "ERROR: Existing unmanaged SDK at $sdk; refusing to overwrite it."
    exit 1
fi

phase 'Install native Ubuntu build prerequisites'
packages=(
    build-essential chrpath cpio debianutils diffstat file gawk gcc git
    iputils-ping libacl1 liblz4-tool locales python3 python3-git python3-jinja2
    python3-pexpect python3-pip python3-subunit socat texinfo unzip wget
    xz-utils zstd ca-certificates curl pkg-config bison flex bc libssl-dev
    libelf-dev libncurses-dev rsync ccache ninja-build cmake device-tree-compiler
    lzop zip python3-venv libgmp-dev libmpc-dev libmpfr-dev u-boot-tools
)
sudo -n env DEBIAN_FRONTEND=noninteractive apt-get \
    -o Acquire::Retries=2 -o Acquire::http::Timeout=30 \
    -o APT::Update::Error-Mode=any update
sudo -n env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l apt-get \
    -o Acquire::Retries=2 -o Acquire::http::Timeout=30 \
    -o DPkg::Lock::Timeout=60 -o Dpkg::Progress-Fancy=0 \
    install -y --no-remove --no-install-recommends "${packages[@]}"
if ! locale -a | grep -qx en_US.utf8; then
    sudo -n sed -i 's/^# *en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen
    sudo -n locale-gen en_US.UTF-8
fi
locale -a | grep -qx en_US.utf8

phase 'Install the supplied Renesas SDK base without optional host tools'
if [[ -f $sdk/.arm64-base-installed ]]; then
    echo "Using the existing managed SDK: $sdk"
else
    # The vendor installer copies its base payload and accepts explicit optional
    # component selections. It cannot download the separate Linux BSP archive.
    printf 'INSTALL_DESTINATION=%q\n' "$root" > "$work/install.conf"
    cat >> "$work/install.conf" <<'CONFIG'
LINUX_BSP=no
POKY_TOOLCHAIN=no
E2STUDIO=no
YOCTO_LINUX=no
XEN=no
VSCODE=no
FLS_PRGM=no
AES_ACC=no
ICUMXB=no
SHIPS=no
RSIP_LINUX=no
RSIP_QNX=no
CCIMP=no
FASTSIM=no
CMAKE=no
BUILD_ESSENTIAL=no
CONFIG
    (
        cd "$work"
        bash "$package" --nox11 --nochown -- --configuration_file "$work/install.conf"
    )
    test -s "$sdk/README.md"
    test -s "$sdk/CONTENT.md"
    test -d "$sdk/cmake"
    printf 'SDK v4.39.0 base installed; Linux BSP is not included.\n' > "$sdk/.arm64-base-installed"
fi

phase 'Install SDK-compatible native ARM64 CMake 3.21.0'
cmake_dir="$root/host-tools/cmake-3.21.0-linux-aarch64"
if [[ ! -d $cmake_dir ]]; then
    archive=cmake-3.21.0-linux-aarch64.tar.gz
    curl --fail --location --retry 2 --connect-timeout 15 --max-time 600 \
        --progress-bar -o "$work/$archive" \
        "https://github.com/Kitware/CMake/releases/download/v3.21.0/$archive"
    # SHA-256 published by Kitware in cmake-3.21.0-SHA-256.txt.
    (cd "$work"; printf '%s  %s\n' \
        b1e46825bf370f45f8f47c3a497b1122759ee41fbd60187e525f517a4b0934eb \
        "$archive" | sha256sum -c -)
    mkdir -p "$root/host-tools"
    tar -xzf "$work/$archive" -C "$work"
    file "$work/cmake-3.21.0-linux-aarch64/bin/cmake" | grep -q 'ARM aarch64'
    mv "$work/cmake-3.21.0-linux-aarch64" "$cmake_dir"
fi
file "$cmake_dir/bin/cmake" | grep -q 'ARM aarch64'
"$cmake_dir/bin/cmake" --version | grep -qx 'cmake version 3.21.0' || {
    echo 'ERROR: Native CMake version check failed.'; exit 1;
}
cat > "$root/env-arm64.sh" <<'ENV'
# Native host tools only. Source the BSP build environment separately when supplied.
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
export RCAR_SDK_ROOT="$HOME/Renesas/rcar-xos/v4.39.0"
export PATH="$HOME/Renesas/host-tools/cmake-3.21.0-linux-aarch64/bin:$PATH"
ENV
source "$root/env-arm64.sh"

phase 'Verify package state and compile real ARM64 C and C++ programs'
dpkg --audit > "$work/dpkg-audit.txt"
if [[ -s $work/dpkg-audit.txt ]]; then
    cat "$work/dpkg-audit.txt"
    echo 'ERROR: Package state needs attention.'
    exit 1
fi
dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\t${Status}\n' \
    "${packages[@]}" > "$work/packages.txt"
awk -F '\t' '$4 != "install ok installed" {bad=1} END {exit bad}' "$work/packages.txt"
test "$(gcc -dumpmachine)" = aarch64-linux-gnu
mkdir "$work/smoke"
cat > "$work/smoke/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.21)
project(native_arm64_smoke LANGUAGES C CXX)
enable_testing()
add_executable(check_c main.c)
add_executable(check_cpp main.cpp)
add_test(NAME native_c COMMAND check_c)
add_test(NAME native_cpp COMMAND check_cpp)
CMAKE
cat > "$work/smoke/main.c" <<'C'
#include <stdio.h>
int main(void) {
#ifndef __aarch64__
#error Expected an ARM64 compiler
#endif
    puts("Native ARM64 C executable: PASS");
    return 0;
}
C
cat > "$work/smoke/main.cpp" <<'CPP'
#include <iostream>
int main() {
#ifndef __aarch64__
#error Expected an ARM64 compiler
#endif
    std::cout << "Native ARM64 C++ executable: PASS\n";
    return 0;
}
CPP
cmake -S "$work/smoke" -B "$work/smoke/build" -G Ninja
cmake --build "$work/smoke/build"
ctest --test-dir "$work/smoke/build" --verbose
file "$work/smoke/build/check_c" "$work/smoke/build/check_cpp"
python3 - <<'PY'
import git, jinja2, pexpect, subunit, venv
print('Yocto Python host dependencies: PASS')
PY

phase 'Audit installed SDK executable architectures without executing vendor binaries'
python3 - "$sdk" "$root/logs/sdk-elf-architectures-$run_id.txt" <<'PY'
import collections, pathlib, sys
base = pathlib.Path(sys.argv[1])
counts = collections.Counter()
rows = []
for path in sorted(base.rglob('*')):
    if path.is_symlink() or not path.is_file():
        continue
    with path.open('rb') as stream:
        head = stream.read(20)
    if len(head) < 20 or head[:4] != b'\x7fELF':
        continue
    machine = int.from_bytes(head[18:20], 'little' if head[5] == 1 else 'big')
    arch = {3:'x86', 40:'ARM32', 62:'x86_64', 183:'aarch64'}.get(machine, str(machine))
    counts[arch] += 1
    rows.append(f'{arch}\t{path.relative_to(base)}')
pathlib.Path(sys.argv[2]).write_text('\n'.join(rows) + '\n')
print('SDK ELF files by architecture:', dict(counts))
print('Target binaries and optional x86 tools remain in the SDK payload; none were executed.')
print('Architecture audit:', sys.argv[2])
PY
cp "$work/packages.txt" "$root/logs/arm64-packages-$run_id.txt"
phase 'Host preparation complete; Linux BSP still required'
cat > "$root/ARM64-BUILD-STATUS.txt" <<'STATUS'
ARM64 Ubuntu build host: prepared and native C/C++ smoke tests passed.
Renesas SDK v4.39.0 base: installed.
CMake 3.21.0: native ARM64, available through ~/Renesas/env-arm64.sh.

Required next package:
  rcar-xos_tool_linux_bsp_v4.39.0_release.tar.gz
  Expected vendor MD5: 560e220fe1b9f81c894e0a840e7a72c8

The vendor installer expects this archive locally and does not download it.
Linux BSP source/layers, board configuration and any additional release packages
must be inspected when supplied. ARM64 BSP build compatibility is not yet proven.
No X5H Linux image has been built. No board has been flashed.
The SDK's prebuilt target libraries are not a replacement for the Linux BSP.
Optional IDE, simulator, CVe, flash programmer and x86 Poky SDK were not installed.

In Ubuntu:
  source ~/Renesas/env-arm64.sh
  cd "$RCAR_SDK_ROOT"
STATUS
cat "$root/ARM64-BUILD-STATUS.txt"
cmake --version | head -1
gcc --version | head -1
git --version
df -h "$HOME"
finished=yes
