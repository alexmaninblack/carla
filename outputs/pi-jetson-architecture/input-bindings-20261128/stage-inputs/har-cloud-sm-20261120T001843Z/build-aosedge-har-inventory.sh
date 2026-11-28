#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: Apache-2.0
# Build against the retained Pi Service Manager and run its launcher tests.
set -euo pipefail
stage=$1
root=${stage%/*}
work=$root/factory-wrynose-build/build/tmp/work/cortexa76-poky-linux/aos-servicemanager/git
prior=$root/inventory-node-LogPX4
test "$(uname -m)" = aarch64
test "$(realpath "$stage")" = "$stage"

if [[ ${2:-} != namespace ]]; then
    : "${SDV_BUILD_LOCKED:?Use the shared SDV build lock}"
    printf '%s  %s\n' b90cab22fc43f28c7dfc418422205aad99a9cf95d9cc9b1fab858319f07324c5 \
        "$prior/aos_sm_app" | sha256sum -c -
    exec sudo -n unshare --mount --net --propagation private bash "$0" "$stage" namespace
fi

test "$EUID" = 0
trap 'chown "$(stat -c %u:%g "$stage")" "$stage/aos_sm_app" "$stage/SHA256SUMS.sm" 2>/dev/null || :' EXIT
for name in sources build; do
    target=$stage/$name
    install -d -- "$target/upper" "$target/work"
    mount -t overlay overlay -o "lowerdir=$prior/native/$name/upper:$work/$name,upperdir=$target/upper,workdir=$target/work" \
        "$work/$name"
done

launcher=$work/sources/aos-servicemanager-git/src/sm/launcher
install -m 0644 "$stage/har-inventory.hpp" "$launcher/har-inventory.hpp"
install -m 0644 "$stage/har-inventory-test.cpp" "$launcher/tests/har-inventory-test.cpp"
python3 -B - "$launcher" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
def replace(path, old, new):
    source = root / path
    content = source.read_text()
    if new in content:
        return
    if content.count(old) != 1:
        raise ValueError(f"{path} no longer matches the pinned launcher")
    source.write_text(content.replace(old, new))

replace("runtimes.cpp", '#include "runtimes.hpp"', '#include "runtimes.hpp"\n#include "har-inventory.hpp"')
replace("runtimes.cpp", "#ifdef WITH_RUNTIME_CONTAINER\n        if", """        if (runtimeConfig.mPlugin == cRuntimeHarInventory) {
            auto runtime = std::make_unique<HarInventoryRuntime>();
            if (auto err = runtime->Init(runtimeConfig, currentNodeInfoProvider, statusReceiver, &itemInfoProvider, &ociSpec); !err.IsNone()) {
                return AOS_ERROR_WRAP(err);
            }
            mRuntimes.emplace_back(std::move(runtime));
            continue;
        }

#ifdef WITH_RUNTIME_CONTAINER
        if""")
replace("tests/CMakeLists.txt", "set(SOURCES launcher.cpp)", "set(SOURCES launcher.cpp har-inventory-test.cpp)")
PY

eval "$(grep '^export PATH=' "$work/temp/run.do_compile")"
cmake --build "$work/build" --target aos_sm_app aos_sm_launcher_test --parallel 4
sysroot=$work/recipe-sysroot/usr/lib
mount -t tmpfs -o mode=1777 tmpfs /tmp
tests=()
if grep -qx 'WITH_RUNTIME_BOOT:BOOL=OFF' "$work/build/CMakeCache.txt"; then
    # The upstream fixture requires the EFI boot plugin, which this Pi build excludes.
    tests+=(--gtest_filter=-RuntimesTest.InitRuntimes)
fi
"$sysroot/ld-linux-aarch64.so.1" --library-path "$sysroot" \
    "$work/build/src/sm/launcher/tests/aos_sm_launcher_test" "${tests[@]}"
install -m 0755 "$work/build/src/sm/app/aos_sm_app" "$stage/aos_sm_app"
"$work/recipe-sysroot-native/usr/bin/aarch64-poky-linux/aarch64-poky-linux-strip" --strip-unneeded "$stage/aos_sm_app"
(cd "$stage" && sha256sum aos_sm_app > SHA256SUMS.sm)
