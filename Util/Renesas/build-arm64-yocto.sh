#!/usr/bin/env bash
# Run a persistent Ironhide image build and stream its observed progress.
set -Eeuo pipefail
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 PYTHONUNBUFFERED=1 GIT_TERMINAL_PROMPT=0
root="$HOME/Renesas"
workspace="$root/yocto-v4.39.0"
build="$workspace/build-ironhide-adas"
if [[ ${1:-} == --watch ]]; then
    run=$(cat "$root/logs/ironhide-image-latest.txt")
    [[ $run == "$root/logs/ironhide-image-"* && -f $run/worker.sh ]]
    exec python3 "$run/assets/watch-build.py" "$run"
fi
if [[ ${1:-} != --worker ]]; then
    [[ $(uname -m) == aarch64 && -f $build/conf/.managed-renesas-v439 ]]
    run=$(mktemp -d "$root/logs/ironhide-image-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXXXX")
    cp "${BASH_SOURCE[0]}" "$run/worker.sh"
    cp -R "${BASH_SOURCE[0]%.sh}-assets" "$run/assets"
    printf 'Detached build directory: %s\n' "$run"
    nohup setsid bash "$run/worker.sh" --worker "$run" > "$run/output.log" 2>&1 < /dev/null &
    printf '%s\n' "$!" > "$run/launcher.pid"
    printf '%s\n' "$run" > "$root/logs/ironhide-image-latest.txt"
    exec python3 "$run/assets/watch-build.py" "$run"
fi
run=$2
started=$SECONDS
finish() {
    code=$?
    trap - EXIT
    printf '\nImage build exit code: %s; elapsed: %s seconds\n' "$code" "$((SECONDS-started))"
    echo "Build evidence: $run"
    python3 - "$run" "$code" <<'PY'
import datetime,json,pathlib,sys
run=pathlib.Path(sys.argv[1])
temp=run/'result.tmp'
temp.write_text(json.dumps(dict(exit_code=int(sys.argv[2]),finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n')
temp.replace(run/'result.json')
PY
    exit "$code"
}
trap finish EXIT
trap 'echo "ERROR: Image build stopped at line $LINENO; all caches and logs are retained."' ERR
exec 9>"$root/.arm64-yocto.lock"
flock -n 9 || { echo 'ERROR: Another Yocto operation is running.'; exit 1; }
printf '\n=== Verify the existing Ironhide workspace and storage ===\n'
[[ $(uname -m) == aarch64 && $(id -u) != 0 ]]
[[ -f $workspace/.managed-arm64-yocto && -f $build/conf/.managed-renesas-v439 ]]
available=$(df -PB1 "$HOME" | awk 'NR==2 {print $4}')
(( available >= 60*1024*1024*1024 )) || { echo 'ERROR: Less than 60 GiB free guest storage.'; exit 1; }
while read -r name revision; do
    [[ $(git -C "$workspace/$name" rev-parse HEAD) == "$revision" ]]
    git -C "$workspace/$name" diff --exit-code --quiet
    git -C "$workspace/$name" diff --cached --exit-code --quiet
done <<'REVISIONS'
bitbake 33581c84f3a85008239acbd940501a35de48dc91
meta-yocto 904846ae078ee20de073040ebb77c86e19250f56
openembedded-core 42fa856a00ac16b2a7a83d7ecfa60a5be192b16c
meta-openembedded 76700b6eaf327bb30e2c47b78713e2e409cfab7c
meta-renesas e21049649120f10d5c644e8e1a9c589f9930ad02
REVISIONS
assets="$root/prepare-arm64-yocto-assets"
(cd "$assets"; sha256sum -c SHA256SUMS)
for name in rcar_gen5_mp_phy.bin rcar_gen5_pcie6_iccm.bin rcar_gen5_pcie6_dccm.bin; do
    cmp "$assets/$name" "$workspace/meta-renesas/meta-rcar-gen5/recipes-kernel/linux/linux-renesas/$name"
done
# The vendor's dynamic strftime('%s') expression produced -1 in a task's
# exported environment. Freeze a valid timestamp once and retain it on resume.
if [[ ! -f $build/conf/build-epoch.conf ]]; then
    epoch=$(date -u +%s)
    printf 'SOURCE_DATE_EPOCH = "%s"\nREPRODUCIBLE_TIMESTAMP_ROOTFS = "%s"\n' \
        "$epoch" "$epoch" > "$build/conf/build-epoch.conf"
fi
if ! grep -qx 'require conf/build-epoch.conf' "$build/conf/arm64-host.conf"; then
    printf '\n# Stable numeric timestamp shared by this build and its resumptions.\nrequire conf/build-epoch.conf\n' >> "$build/conf/arm64-host.conf"
fi
cp "$build/conf/local.conf" "$build/conf/bblayers.conf" "$build/conf/arm64-host.conf" "$build/conf/build-epoch.conf" "$run/"
set +u
source "$workspace/openembedded-core/oe-init-build-env" "$build"
set -u
[[ $(bitbake-getvar --value MACHINE) == ironhide ]]
epoch=$(bitbake-getvar --value SOURCE_DATE_EPOCH)
[[ $epoch =~ ^[0-9]+$ ]] && (( epoch <= 253402300799 ))
printf '\n=== Verify the progress observer using the warm native build ===\n'
python3 "$run/assets/bitbake-live.py" "$workspace" "$run/progress.json" zlib-native unzip-native
printf '\n=== Build the full rcar-image-adas Linux image for Ironhide ===\n'
python3 "$run/assets/bitbake-live.py" "$workspace" "$run/progress.json" rcar-image-adas
printf '\n=== Verify the generated kernel, device trees, and root filesystem ===\n'
deploy="$build/tmp/deploy/images/ironhide"
python3 - "$deploy" "$run" <<'PY'
import hashlib,json,pathlib,sys
deploy,run=map(pathlib.Path,sys.argv[1:])
kernel=deploy/'Image'
dtbs=sorted(deploy.glob('*ironhide*.dtb'))
rootfs=sorted(deploy.glob('rcar-image-adas*rootfs.tar.*'))
if not rootfs:
 rootfs=sorted(deploy.glob('rcar-image-adas*.tar.bz2'))
assert kernel.is_file() and kernel.stat().st_size>0, 'Kernel image missing'
assert dtbs, 'Ironhide device trees missing'
assert rootfs, 'Root filesystem archive missing'
records=[];seen=set()
for f in [kernel]+dtbs+rootfs:
 actual=f.resolve()
 if actual in seen: continue
 seen.add(actual)
 digest=hashlib.sha256()
 with actual.open('rb') as stream:
  for data in iter(lambda:stream.read(8*1024*1024),b''):digest.update(data)
 records.append(dict(path=str(actual),bytes=actual.stat().st_size,sha256=digest.hexdigest()))
 print(f'Verified artifact: {actual.name} ({actual.stat().st_size} bytes)',flush=True)
(run/'artifacts.json').write_text(json.dumps(records,indent=2)+'\n')
PY
cat > "$root/ARM64-BUILD-STATUS.txt" <<STATUS
Renesas v4.39.0 rcar-image-adas for Ironhide: built successfully on ARM64.
Kernel, device trees, and root filesystem verified and hashed.
Artifacts: $deploy
Build evidence: $run
Hardware boot and functional tests have not been performed.
STATUS
cat "$root/ARM64-BUILD-STATUS.txt"
df -h "$HOME"
