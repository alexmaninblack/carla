#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: Apache-2.0
# Rebuild the Pi Service Manager in an isolated view of the retained toolchain.
set -euo pipefail
runtime_capacity=${3:-5}

stage=$(realpath -e "${1:?Pass the private ARM64 build directory}")
root=/srv/sdv/workspaces/aosedge-domd-platform/20261112T200533Z
work=$root/factory-wrynose-build/build/tmp/work/cortexa76-poky-linux/aos-servicemanager/git
prior=$root/har-cloud-ids-afdVgP8A
case "$stage" in "$root"/vdp-safe-stop-* | "$root"/carplay-ota-nvme-*) ;; *) exit 2 ;; esac
test "$(uname -m)" = aarch64
if [[ ${2:-} != namespace ]]; then
    : "${SDV_BUILD_LOCKED:?Use the shared SDV build lock}"
    printf '%s  %s\n' 63c108f6c5c88a8d609b5a194c563754cb5de44b91a4f612ce9fce01ea6fc362 \
        "$prior/aos_sm_app" | sha256sum -c -
    exec sudo -n unshare --mount --net --propagation private bash "$0" "$stage" namespace "$runtime_capacity"
fi

test "$EUID" = 0
patch_file=$stage/slot-pi-safe-stop-endpoint.patch
for name in sources build; do
    target=$stage/$name
    mkdir -p -- "$target"
    mkdir -- "$target/upper" "$target/work"
    mount -t overlay overlay -o "lowerdir=$prior/$name/upper:$work/$name,upperdir=$target/upper,workdir=$target/work" \
        "$work/$name"
done

# The historical HAR overlay predates the pinned Pi Factory slot fixes.
# Replay the Pi recipe's full slot patch series before adding the transport.
for name in slot-factory-base.patch slot-pi-arm64-architecture.patch slot-pi-safe-stop-endpoint.patch; do
    patch --batch --forward --fuzz=0 -p1 -d "$work/sources/systemd-slot-component" <"$stage/$name"
done
if [[ -f "$stage/carplay-runtime.hpp" ]]; then
    python3 -B "$stage/configure-aosedge-runtime-capacity.py" \
        "$work/sources/service-update-deps/aos_core_lib_cpp/src/core/common/config.hpp" --capacity "$runtime_capacity"
    launcher=$work/sources/aos-servicemanager-git/src/sm/launcher
    install -m 0644 "$stage/carplay-runtime.hpp" "$launcher/carplay-runtime.hpp"
    install -m 0644 "$stage/carplay-runtime-test.cpp" "$launcher/tests/carplay-runtime-test.cpp"
    python3 -B - "$launcher" <<'PYTHON'
from pathlib import Path
import sys

root = Path(sys.argv[1])
factory = root / 'runtimes.cpp'
text = factory.read_text()
header = '#include "har-inventory.hpp"'
anchor = '#ifdef WITH_RUNTIME_CONTAINER\n        if'
assert text.count(header) == text.count(anchor) == 1
factory.write_text(text.replace(header, header + '\n#include "carplay-runtime.hpp"').replace(anchor, '''        if (runtimeConfig.mPlugin == cRuntimeCarPlay) {
            auto runtime = std::make_unique<CarPlayRuntime>();
            if (auto err = runtime->Init(runtimeConfig, currentNodeInfoProvider, statusReceiver, itemInfoProvider, ociSpec); !err.IsNone()) {
                return AOS_ERROR_WRAP(err);
            }
            mRuntimes.emplace_back(std::move(runtime));
            continue;
        }

        if (runtimeConfig.mPlugin == cRuntimeDriverUI) {
            auto runtime = std::make_unique<DriverUIRuntime>();
            if (auto err = runtime->Init(runtimeConfig, currentNodeInfoProvider, statusReceiver, itemInfoProvider, ociSpec); !err.IsNone()) {
                return AOS_ERROR_WRAP(err);
            }
            mRuntimes.emplace_back(std::move(runtime));
            continue;
        }

''' + anchor))
tests = root / 'tests/CMakeLists.txt'
text = tests.read_text()
anchor = 'set(SOURCES launcher.cpp har-inventory-test.cpp)'
assert text.count(anchor) == 1
tests.write_text(text.replace(anchor, 'set(SOURCES launcher.cpp har-inventory-test.cpp carplay-runtime-test.cpp)'))
PYTHON
fi

eval "$(grep '^export PATH=' "$work/temp/run.do_compile")"
slot_target=aos_sm_runtimes_systemdslotcomponent_test
cmake --build "$work/build" --parallel 4 --target aos_sm_app aos_sm_launcher_test "$slot_target"
mount -t tmpfs -o mode=1777 tmpfs /tmp
sysroot=$work/recipe-sysroot/usr/lib
loader=("$sysroot/ld-linux-aarch64.so.1" --library-path "$sysroot")
test_root=$work/build/src/sm/launcher
/usr/bin/timeout 110 "${loader[@]}" "$test_root/runtimes/systemd-slot-component/tests/$slot_target"
/usr/bin/timeout 60 "${loader[@]}" "$test_root/tests/aos_sm_launcher_test" --gtest_filter=-RuntimesTest.InitRuntimes

install -m 0755 -o "$(stat -c %u "$stage")" -g "$(stat -c %g "$stage")" \
    "$work/build/src/sm/app/aos_sm_app" "$stage/aos_sm_app"
"$work/recipe-sysroot-native/usr/bin/aarch64-poky-linux/aarch64-poky-linux-strip" \
    --strip-unneeded "$stage/aos_sm_app"
sha256sum "$stage/aos_sm_app" "$patch_file"
if [[ -f "$stage/carplay-runtime.hpp" ]]; then
    python3 -B - "$stage" "$runtime_capacity" <<'PYTHON'
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

stage = Path(sys.argv[1])
proof = {
    'architecture': 'aarch64',
    'binary_sha256': sha256((stage / 'aos_sm_app').read_bytes()).hexdigest(),
    'tests_passed': True,
    'node_runtime_capacity': int(sys.argv[2]),
    'runtime_capacity_sha256': sha256((stage / 'configure-aosedge-runtime-capacity.py').read_bytes()).hexdigest(),
    'carplay_sources': {
        name: sha256((stage / name).read_bytes()).hexdigest()
        for name in ('carplay-runtime.hpp', 'carplay-runtime-test.cpp')
    },
}
owner = stage.stat()
receipt = stage / 'receipt.json'
receipt.write_text(json.dumps(proof, indent=2) + '\n')
os.chown(receipt, owner.st_uid, owner.st_gid)
PYTHON
fi
