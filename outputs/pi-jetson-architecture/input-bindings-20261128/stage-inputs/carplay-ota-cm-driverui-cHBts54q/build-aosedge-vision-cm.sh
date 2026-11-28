#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: Apache-2.0
# Rebuild the six-resource Pi Communication Manager on the retained builder.
set -euo pipefail
runtime_capacity=${3:-5}
root=/srv/sdv/workspaces/aosedge-domd-platform/20261112T200533Z
work=$root/factory-wrynose-build/build/tmp/work/cortexa76-poky-linux/aos-communicationmanager/git
base=$root/har-cm-final-u5LApcRc
stage=$(realpath -e "$1")
case "$stage" in "$root"/vision-cm-six-* | "$root"/carplay-ota-cm-*) ;; *) exit 2;; esac
test "$(uname -m)" = aarch64
if [[ ${2:-} != namespace ]]; then
    : "${SDV_BUILD_LOCKED:?Use the shared SDV build lock}"
    exec sudo -n unshare --mount --net --propagation private bash "$0" "$stage" namespace "$runtime_capacity"
fi
test "$EUID" = 0
trap 'chown "$(stat -c %u:%g "$stage")" "$stage"/{aos_cm_app,receipt.json,tests.log} 2>/dev/null || :' EXIT
for name in sources build; do
  mkdir -p "$stage/$name"/{upper,work}
  mount -t overlay overlay -o "lowerdir=$base/$name/upper:$work/$name,upperdir=$stage/$name/upper,workdir=$stage/$name/work" "$work/$name"
done
core=$work/sources/service-update-deps/aos_core_lib_cpp
if ! grep -q "^#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RESOURCES 6$" "$core/src/core/common/config.hpp"; then
patch --batch --forward --fuzz=0 -p1 -d "$core" < "$stage/cm-launcher-monitoring.patch"
python3 - "$core/src/core/common/config.hpp" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
old='#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RESOURCES 4'
assert s.count(old)==1
p.write_text(s.replace(old,'#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RESOURCES 6'))
PY
fi
if [[ -f "$stage/configure-aosedge-runtime-capacity.py" ]]; then
    python3 -B "$stage/configure-aosedge-runtime-capacity.py" "$core/src/core/common/config.hpp" --capacity "$runtime_capacity"
fi
inventory_patch=$stage/cm-late-preinstalled-components.patch
if [[ -f "$inventory_patch" ]]; then
    patch --batch --forward --fuzz=0 -p1 -d "$core" < "$inventory_patch"
cm_tests=$work/sources/aos-communicationmanager-git/src/cm/communication/tests
install -m 0644 "$stage/cm-late-preinstalled-components-test.cpp" "$cm_tests/"
python3 - "$cm_tests/CMakeLists.txt" <<'ADD_INVENTORY_TEST'
from pathlib import Path
import sys
path = Path(sys.argv[1])
source = path.read_text()
sources = 'set(SOURCES communication.cpp)'
libraries = 'set(LIBRARIES aos::cm::communication '
assert source.count(sources) == source.count(libraries) == 1
path.write_text(source.replace(sources, 'set(SOURCES communication.cpp cm-late-preinstalled-components-test.cpp)')
                .replace(libraries, libraries + 'aos::core::cm::launcher '))
ADD_INVENTORY_TEST
fi
eval "$(grep '^export PATH=' "$work/temp/run.do_compile")"
cmake --build "$work/build" --target aos_cm_app aos_cm_communication_test --parallel 4
out="$work/build/src/cm/app/aos_cm_app"
install -m 0755 "$out" "$stage/aos_cm_app"
tool=$work/recipe-sysroot-native/usr/bin/aarch64-poky-linux/aarch64-poky-linux
"$tool-strip" --strip-unneeded "$stage/aos_cm_app"
"$tool-nm" -D -C "$stage/aos_cm_app" > "$stage/symbols.txt"
grep -q 'StaticArray<aos::ResourceInfo, 6ul>' "$stage/symbols.txt"
! grep -q 'StaticArray<aos::ResourceInfo, 4ul>' "$stage/symbols.txt"

mount -t tmpfs -o mode=1777 tmpfs /tmp
/usr/sbin/ip link set lo up
sysroot=$work/recipe-sysroot/usr/lib
tested=$work/build/src/cm/communication/tests
provider="${work%/aos-communicationmanager/git}/pkcs11-provider/1.2.0+git/package/usr/lib/ossl-modules/pkcs11.so"
test -r "$provider"
sed -e 's/^legacy[[:space:]]*=[[:space:]]*legacy_sect/# No legacy provider/' -e "s|module = /pkcs11.so|module = $provider|" "$tested/openssl.conf" >/tmp/openssl.conf
export OPENSSL_CONF=/tmp/openssl.conf
export SOFTHSM2_CONF="$tested/softhsm/softhsm2.conf"
cd "$tested"
/usr/bin/timeout 110 "$sysroot/ld-linux-aarch64.so.1" --library-path "$sysroot" ./aos_cm_communication_test '--gtest_filter=CMCommunicationTest.MessageIsRecentIfAckNotReceived:CMCommunicationTest.RetriesAfterNackWithoutOtherTraffic:CMCommunicationTest.SendAlerts:CMCommunicationTest.GetBlobsInfosTimeout:CMCommunicationTest.GetBlobsInfos' > "$stage/tests.log" 2>&1
grep -q '\[  PASSED  \] 5 tests' "$stage/tests.log"
if [[ -f "$inventory_patch" ]]; then
    /usr/bin/timeout 45 "$sysroot/ld-linux-aarch64.so.1" --library-path "$sysroot" "$tested/aos_cm_communication_test" \
        --gtest_filter=CMPreinstalledInventoryTest.AcceptsVerifiedComponentAfterInitialSnapshot >> "$stage/tests.log" 2>&1
    grep -q '\[  PASSED  \] 1 test' "$stage/tests.log"
fi

/usr/bin/python3 - "$stage" "$runtime_capacity" <<'PY'
from pathlib import Path
import hashlib,json,sys
p=Path(sys.argv[1])
def digest(name):
    return hashlib.sha256((p/name).read_bytes()).hexdigest()
r=dict(architecture='aarch64',binary_sha256=digest('aos_cm_app'),patch_sha256=digest('cm-launcher-monitoring.patch'),
       tests_passed=True,node_resource_capacity=6,parent_stage='45dba0bc14745a396f9cc574338554e1')
if (p/'configure-aosedge-runtime-capacity.py').is_file():
    r['runtime_capacity_sha256'] = digest('configure-aosedge-runtime-capacity.py')
    r['node_runtime_capacity'] = int(sys.argv[2])
if (p/'cm-late-preinstalled-components.patch').is_file():
    r['inventory_patch_sha256'] = digest('cm-late-preinstalled-components.patch')
    r['inventory_test_sha256'] = digest('cm-late-preinstalled-components-test.cpp')
(p/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
PY
