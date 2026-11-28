#!/usr/bin/env bash
set -euo pipefail
work=/srv/sdv/workspaces/aosedge-domd-platform/20261112T200533Z/factory-wrynose-build/build/tmp/work/cortexa76-poky-linux/aos-communicationmanager/git
src=$work/sources/aos-communicationmanager-git

stage=$(dirname "$(realpath "$0")")
test "$(uname -m)" = aarch64
if [[ ${1:-} != namespace ]]; then
    : "${SDV_BUILD_LOCKED:?Use the shared SDV build lock}"
    exec sudo -n unshare --mount --net --propagation private bash "$0" namespace
fi

sha256sum -c <<<"d3111b0d25dc95f7b5551c889cdecdd2fc3b969c9e63d8ef9c10491282962737  $src/src/cm/communication/communication.cpp"
for name in sources build; do
    target=$stage/$name
    install -d "$target/upper" "$target/work"
    mount -t overlay overlay -o "lowerdir=$work/$name,upperdir=$target/upper,workdir=$target/work" "$work/$name"
done
patch --batch --fuzz=0 -p1 -d "$src" <"$stage/cm-websocket-final.patch"
eval "$(grep '^export PATH=' "$work/temp/run.do_compile")"
cmake --build "$work/build" --target aos_cm_app aos_cm_communication_test --parallel 4

mount -t tmpfs -o mode=1777 tmpfs /tmp
/usr/sbin/ip link set lo up
ulimit -c 0
sysroot=$work/recipe-sysroot/usr/lib
tested=$work/build/src/cm/communication/tests
provider="${work%/aos-communicationmanager/git}/pkcs11-provider/1.2.0+git/package/usr/lib/ossl-modules/pkcs11.so"
test -r "$provider"
sed -e 's/^legacy[[:space:]]*=[[:space:]]*legacy_sect/# Legacy is absent in the pinned Factory sysroot./' \
    -e "s|module = /pkcs11.so|module = $provider|" "$tested/openssl.conf" >/tmp/openssl.conf
cd "$tested"
set +e
SOFTHSM2_CONF="$tested/softhsm/softhsm2.conf" OPENSSL_CONF=/tmp/openssl.conf timeout 200 \
    "$sysroot/ld-linux-aarch64.so.1" --library-path "$sysroot" ./aos_cm_communication_test \
    >"$stage/native-regression.log" 2>&1
status=$?
grep -E '^\[|Failure|cloud failed:' "$stage/native-regression.log" | tail -32
if (( status != 0 )); then exit "$status"; fi
install -m 0755 "$work/build/src/cm/app/aos_cm_app" "$stage/aos_cm_app"
"$work/recipe-sysroot-native/usr/bin/aarch64-poky-linux/aarch64-poky-linux-strip" --strip-unneeded "$stage/aos_cm_app"
sha256sum "$stage/aos_cm_app"
