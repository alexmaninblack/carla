#!/usr/bin/env bash
# Prepare the pinned Renesas v4.39.0 Yocto workspace in the managed ARM guest.
set -Eeuo pipefail
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
export GIT_TERMINAL_PROMPT=0 PYTHONUNBUFFERED=1
umask 022
board=${1:-ironhide}
action=${2:-prepare}
[[ $board == ironhide || $board == perceptor ]] || { echo 'ERROR: Unsupported board.'; exit 2; }
[[ $action == prepare || $action == fetch ]] || { echo 'ERROR: Use prepare or fetch.'; exit 2; }
[[ $(uname -m) == aarch64 && $(id -u) != 0 ]] || { echo 'ERROR: Run as the ARM64 development user.'; exit 1; }
root="$HOME/Renesas"
workspace="$root/yocto-v4.39.0"
assets="${BASH_SOURCE[0]%.sh}-assets"
mkdir -p "$root/logs"
exec 9>"$root/.arm64-yocto.lock"
flock -n 9 || { echo 'ERROR: Another Yocto preparation is running.'; exit 1; }
run_id=$(date -u +%Y%m%dT%H%M%SZ)-$$
log="$root/logs/yocto-$board-$run_id.log"
exec > >(tee -a "$log") 2>&1
started=$SECONDS
finish() {
    result=$?
    printf '\nScenario exit code: %s; elapsed: %s seconds\nLog: %s\n' "$result" "$((SECONDS-started))" "$log"
    if (( result != 0 )); then
        echo 'Workspace and download caches retained for diagnosis and resumption.'
    fi
}
trap finish EXIT
trap 'echo "ERROR: Yocto preparation failed at line $LINENO."' ERR
phase() { printf '\n=== %s ===\n' "$1"; }

phase 'Preflight: guest, storage, network, and release attachments'
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 22.04 ]] || { echo 'ERROR: Ubuntu 22.04 is required.'; exit 1; }
sudo -n true
available=$(df -PB1 "$HOME" | awk 'NR==2 {print $4}')
(( available >= 60 * 1024 * 1024 * 1024 )) || { echo 'ERROR: At least 60 GiB free space is required.'; exit 1; }
printf 'Guest: %s; board: %s; free storage: %s GiB\n' "$(uname -m)" "$board" "$((available/1024/1024/1024))"
getent hosts github.com ports.ubuntu.com >/dev/null
(cd "$assets"; sha256sum -c SHA256SUMS)
if [[ -d $workspace && ! -f $workspace/.managed-arm64-yocto ]]; then
    echo "ERROR: Refusing to modify an unmanaged workspace: $workspace"; exit 1
fi
mkdir -p "$workspace"
printf 'Renesas SDK v4.39.0 ARM64 preparation\n' > "$workspace/.managed-arm64-yocto"

phase 'Install the additional Renesas BSP host prerequisites'
sudo -n env DEBIAN_FRONTEND=noninteractive apt-get \
    -o Acquire::Retries=2 -o Acquire::http::Timeout=30 -o APT::Update::Error-Mode=any update
sudo -n env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l apt-get \
    -o Acquire::Retries=2 -o Acquire::http::Timeout=30 -o DPkg::Lock::Timeout=60 \
    -o Dpkg::Progress-Fancy=0 install -y --no-remove --no-install-recommends \
    libegl1-mesa libsdl1.2-dev mesa-common-dev
audit=$(dpkg --audit)
[[ -z $audit ]] || { printf '%s\n' "$audit"; exit 1; }

phase 'Fetch the five exact revisions from the Renesas release script'
# Official project mirrors avoid transporting the full history. The vendor's
# immutable commit IDs are authoritative; branch tips are never substituted.
while read -r name url revision; do
    repo="$workspace/$name"
    printf '\nRepository: %s; required revision: %s\n' "$name" "$revision"
    if [[ ! -e $repo ]]; then
        git init -q "$repo"
        git -C "$repo" remote add origin "$url"
    fi
    [[ $(git -C "$repo" remote get-url origin) == "$url" ]] || {
        echo "ERROR: Unexpected repository origin: $repo"; exit 1;
    }
    git -C "$repo" diff --exit-code --quiet
    git -C "$repo" diff --cached --exit-code --quiet
    head=$(git -C "$repo" rev-parse --verify HEAD 2>/dev/null || true)
    [[ -z $head || $head == "$revision" ]] || {
        echo "ERROR: Unexpected checked-out revision: $repo"; exit 1;
    }
    if ! git -C "$repo" cat-file -e "$revision^{commit}" 2>/dev/null; then
        git -C "$repo" -c http.lowSpeedLimit=1024 -c http.lowSpeedTime=120 \
            fetch --progress --depth=1 origin "$revision"
    fi
    if [[ -z $head ]]; then git -C "$repo" checkout --detach "$revision"; fi
    [[ $(git -C "$repo" rev-parse HEAD) == "$revision" ]]
    printf 'Verified %s\n' "$name"
done <<'REPOS'
bitbake https://github.com/openembedded/bitbake.git 33581c84f3a85008239acbd940501a35de48dc91
meta-yocto https://github.com/yoctoproject/meta-yocto.git 904846ae078ee20de073040ebb77c86e19250f56
openembedded-core https://github.com/openembedded/openembedded-core.git 42fa856a00ac16b2a7a83d7ecfa60a5be192b16c
meta-openembedded https://github.com/openembedded/meta-openembedded.git 76700b6eaf327bb30e2c47b78713e2e409cfab7c
meta-renesas https://github.com/renesas-rcar/meta-renesas.git e21049649120f10d5c644e8e1a9c589f9930ad02
REPOS

phase 'Install the release firmware and configure the selected physical board'
firmware="$workspace/meta-renesas/meta-rcar-gen5/recipes-kernel/linux/linux-renesas"
for name in rcar_gen5_mp_phy.bin rcar_gen5_pcie6_iccm.bin rcar_gen5_pcie6_dccm.bin; do
    if [[ -e $firmware/$name ]]; then cmp "$assets/$name" "$firmware/$name"; fi
    install -m 644 "$assets/$name" "$firmware/$name"
done
build="$workspace/build-$board-adas"
if [[ -d $build && ! -f $build/conf/.managed-renesas-v439 ]]; then
    echo "ERROR: Refusing to overwrite an unmanaged build configuration: $build"; exit 1
fi
# oe-init-build-env expects an ordinary interactive shell without nounset.
set +u
source "$workspace/openembedded-core/oe-init-build-env" "$build"
set -u
sample="$workspace/meta-renesas/meta-rcar-gen5/docs/sample/conf/$board/poky-gcc/adas"
if [[ ! -e conf/.managed-renesas-v439 ]]; then
    cp "$sample/local.conf" "$sample/bblayers.conf" conf/
    cat >> conf/local.conf <<'CONF'

# Managed ARM64 host resources; target settings above are supplied by Renesas.
require conf/arm64-host.conf
CONF
    touch conf/.managed-renesas-v439
fi
if [[ ! -e conf/arm64-host.conf ]]; then
    cat > conf/arm64-host.conf <<'CONF'
BB_NUMBER_THREADS = "4"
PARALLEL_MAKE = "-j 4"
DL_DIR = "${TOPDIR}/../downloads"
SSTATE_DIR = "${TOPDIR}/../sstate-cache"
BB_DISKMON_DIRS = "STOPTASKS,${TMPDIR},60G,100K STOPTASKS,${DL_DIR},60G,100K HALT,${TMPDIR},5G,1K"
BB_SERVER_TIMEOUT = "0"
CONF
fi
cp "$assets/build_yocto.sh" "$workspace/vendor-build_yocto.sh"
cp "$assets/SHA256SUMS" "$workspace/release-attachments.sha256"
printf 'Workspace: %s\nBuild directory: %s\n' "$workspace" "$build"
python3 --version
bitbake --version

phase 'Parse all layers and validate the image dependency graph'
bitbake -p
bitbake -g rcar-image-adas
printf 'Image dependency graph: %s/task-depends.dot\n' "$build"
printf 'Recipes in the image build plan: %s\n' "$(wc -l < pn-buildlist)"
bitbake-layers show-layers

phase 'Build a native ARM64 tool through the actual Yocto pipeline'
bitbake zlib-native
native_lib=$(find tmp/work -path '*/zlib-native/*/image/*/libz.so.*' -type f -print -quit)
[[ -n $native_lib ]] || { echo 'ERROR: Native zlib output not found.'; exit 1; }
file "$native_lib"
file "$native_lib" | grep -q 'ARM aarch64'

if [[ $action == fetch ]]; then
    phase 'Fetch all sources required by rcar-image-adas'
    bitbake rcar-image-adas --runall=fetch
fi

phase 'Yocto preparation checks passed'
cat > "$root/ARM64-BUILD-STATUS.txt" <<STATUS
Renesas SDK v4.39.0; physical board: $board.
Native ARM64 Yocto workspace: $workspace
Pinned vendor revisions and three firmware attachments verified.
Layer parsing, full image dependency graph, and zlib-native build passed.
Source fetch mode for this run: $action.
The full X5H image has not been built or tested on hardware.
Downloads and shared-state caches are preserved for the next build.

To enter the build environment in Ubuntu:
  source $workspace/openembedded-core/oe-init-build-env $build
  bitbake rcar-image-adas

Scenario log: $log
STATUS
cat "$root/ARM64-BUILD-STATUS.txt"
df -h "$HOME"
