<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Jetson portable compiler and cache profile, 29 November 2026

This packet extends [the Jetson input and image lineage inventory](../jetson-inputs-20261128/README.md).
It pins the retained Builder's public tool and cache inputs separately from its
VM disk. The operator authorized inventory and independent restoration, with no
builds and no access to the running stand.

The independent restoration passed: all 230,552 registered nodes and
55,972,452,635 regular payload bytes matched, all 23 executable queries matched
the source baseline, and all 744 package identities matched. Local verification
covered 124 Git mirrors, eight layer repositories and 54 unique SBOM recipe
mirror/commit pairs. Of the 6,428 retained sstate archives, all bytes were
verified and 33 compiler/binutils/kernel archives received additional decoder
integrity checks. Stock fsck succeeded in 131 stores; Poco used the exact
historical metadata exception described below. Ordinary stock warnings from
OpenSSL and systemd are retained in the result.

Both owned VM endpoints are closed. Lab qualification retired the diagnostic
VM, seed and ephemeral transport from managed scratch, reclaiming
56,839,229,440 allocated bytes. The original Builder disk, warm caches and
external CAS remain in place. See `sealed-verification.json`,
`recovery-verification.json`, `lab-qualification-result.json` and
`cleanup-verification.json` for the measured scope.

`portable.lock.json` identifies the five profile archives, five independently
sealed member manifests, a small ARM64 decoder runtime, EDK2 firmware and the
previously pinned pristine Ubuntu 22.04 ARM64 cloud image. Objects live in
`/Volumes/SDV-Releases/pi-jetson-inputs/sha256`, outside Git, as read-only files.
Their absolute locations are deployment hints; SHA-256, size and archive member
paths are the portable identities. Moving the CAS requires changing location
hints consistently, without changing object digests.

| Profile | Purpose | Nodes | Compressed bytes |
| --- | --- | ---: | ---: |
| host-tools | `/usr`, merged `/usr` aliases, alternatives, loader and locale configuration, dpkg status and APT archives | 113271 | 620929644 |
| yocto-sysroots | Native and cross sysroot components, uninative runtime, build configuration | 58702 | 4487348937 |
| fetch-cache | Source downloads and local Git object stores | 3352 | 15875669847 |
| sstate-cache | Retained public shared-state objects and signature records | 34092 | 27018319696 |
| layer-sources | Eight upstream layer worktrees, public Git state and the local Jetson layer | 21135 | 51828196 |

The five archives total 48,054,096,320 bytes. They describe 230,552 filesystem
nodes and 55,972,452,635 regular payload bytes, excluding duplicate hardlink
payloads. Member manifests retain SHA-256, type, mode, numeric ownership,
symlink/hardlink relationships, nanosecond modification times and selected
POSIX ACL/capability attributes. The restored absolute build path remains
`/home/builder/jetson`, inside the disposable VM's isolated profile root.

The captured package registry contains 744 package identities. It is a version
inventory, not a claim that every original package is complete: identity files,
private inputs, certificate material and transient files are excluded.
The active configuration names `cache/downloads` as `DL_DIR` and `cache/sstate`
as `SSTATE_DIR`; it does not enable ccache, and ccache is absent from the package
registry. The sysroot snapshot also retains the CUDA 12.6 nvcc native tool
directory. The 23 matched executable queries cover GCC and cross binutils;
they do not qualify nvcc execution or GPU compilation.

The executable baseline distinguishes Ubuntu host tools from Yocto tools:

* Ubuntu GCC/G++ 11.4, GNU binutils, make, Git, Python, zstd and tar use the
  Ubuntu loader and libraries.
* Yocto GCC/G++ 13.5, GCC/G++ 13.2 for nvcc, and cross binutils 2.42 use the
  captured sysroot and uninative library search profile.
* BitBake is invoked with `--version` only. Python checks import SSL, SQLite,
  LZMA and hashing modules. Compiler queries use `--version` and search-path
  flags; none supplies a source file or creates an object.

Do not export the Yocto `LD_LIBRARY_PATH` globally. The first diagnostic
`tool_probes.py` did so and caused Ubuntu loader errors. Its result remains in
`source-tool-probes.json` as diagnostic evidence, not a successful baseline.
`qualified_tool_probes.py` separates the two contexts; the source baseline in
`source-qualified-tool-probes.json` has 23 successful queries.

## Independent restoration scenario

Run from this worktree, using the host's QEMU 11.0, HVF-capable ARM64 Mac,
Python 3, zstd and the existing Lab tools:

```sh
python3 -B outputs/pi-jetson-architecture/jetson-portable-20261129/lab_qualified.py \
  python3 -B outputs/pi-jetson-architecture/jetson-portable-20261129/run_recovery.py
```

The checked-in receipt prevents accidental replay. An intentional new
qualification needs a fresh packet/receipt owner. `--resume` is reserved for a
classified failed qualification with its exact retained diagnostic disk and
owner record; it is not a request to recreate a VM.

`lab_qualified.py` invokes the actual `lab qualify -- COMMAND` implementation.
It isolates the qualification directory under this worktree's `.tmp`, so
automatic retirement can only see this packet's scratch and older attempts.
The Lab volume preflight remains active. No backend, stand RPC or source
Builder campaign is invoked during restoration.

The scenario requires the source Builder SSH listener, QMP socket and disk
handles to be closed. It creates one disposable 256 GiB sparse child of the
sealed pristine Ubuntu image. Its backing chain contains exactly that base
and the new child; the original Builder disk is never attached. A fresh
ephemeral SSH identity lives only in managed scratch. QEMU user networking
uses `restrict=on` with one loopback SSH forward, without a bridge or external
network access. No package update or installation is requested.
An absent original Builder disk is accepted by preflight; an existing source
disk must have zero open handles. The absent-disk and active-owner branches
are covered by the local tests.

The archives are streamed into `/srv/jetson-portable` in the new VM, using the
sealed decoder runtime. Verification checks every registered node, payload
digest, mode, numeric owner and link relationship, and restores selected
metadata from the independent manifests. Tools and cache checks execute in a
chroot as UID/GID 1000. The host VM's `/usr` cannot satisfy the restored tools'
runtime dependencies. Only that VM's `/proc` is mounted temporarily for the
read-only checks, and is unmounted before shutdown.

Cache verification compares the package registry, performs full local Git
object-store integrity checks and checks that SBOM recipe commits are present.
It also exercises zstd integrity checking on actual compiler, binutils and
kernel sstate objects. All other retained cache bytes are checked against
their member digests. This is not a BitBake setscene or cache-hit claim.
The Poco mirror has one preserved historical `badTimezone` commit and one
`gitmodulesParse` blob warning. Stock fsck fails on that metadata. The qualified
check downgrades only `badTimezone` in that mirror, rejects diagnostics for any
object/rule outside the two recorded identities, and retains the distinction
between stock fsck and this exact exception. Object hashes and connectivity
are still checked. No Git history is rewritten.

`recovery-verification.json` is the authoritative scenario result, including
the backing chain, exact executable output, cache results, transferred archive
digests, timings, source independence and final process/listener checks.
The Lab result and cleanup receipts establish managed scratch retirement.

## Exclusions and diagnostic history

The exporter prunes private directories, Git hooks/reflogs and certificate
stores before reading payloads. It excludes sensitive filename classes,
transient lock files and detected PEM/JWT payloads before hashing. Shared-state
archives are decoded and inspected before export. Git configurations are
generated from fixed safe values without reading the owner's configuration.
Public upstream Git objects and refs are retained; remote credentials and
hooks are unnecessary for offline verification.

There are 260 explicit omitted entries in `export-campaign.json`, in addition
to pruned directory trees. Some pattern matches are public library/test data;
they remain excluded. No ignored entry is silently represented as restored.
Consequently this filtered profile does not establish an unattended build,
certificate provisioning, complete source worktree checkout, or full shared
state reuse. The previous packet's authenticated source archives remain the
source provenance evidence. No private root/state, SSH credentials, cloud
identities or QSPI dump is part of this profile.

The first recovery attempt failed before archive extraction because `/run`
was mounted `noexec`. A second attempt found that volatile diagnostic path
gone after shutdown. Both failed receipts are retained. The corrected scenario
keeps its control runtime on the executable root filesystem and resumes the
same preserved diagnostic disk and hardware UUID. It never substitutes a
new Builder image or resets source caches.
The third attempt completed archive transfer and node verification before
stock fsck found the Poco metadata issue. The continuation reuses that exact
restored disk without replaying archive extraction, repeats byte verification,
and records successful Git checks durably for bounded diagnostic continuation.
The fourth attempt exposed an overly strict wrapper rejecting a normal stock
Git warning; the corrected wrapper preserves warnings and still rejects errors.
The final qualification reused its 90 completed Git-store checkpoints after
independently verifying the profile bytes again. Optional supplemental version
queries produced no qualified result during a failed attempt's shutdown; their
diagnostic sources are retained under `diagnostics/` and excluded from the
successful 23-query baseline.

`artifact-lifecycle.json` records declarations through the actual Lab lifecycle
API: persistent CAS outputs have a producer proof and an explicit consumer
dependency pin. No collection of original artifacts or warm caches is invoked.
The lifecycle implementation snapshot retains its Apache-2.0 notice; authored
research tooling follows this inventory's MIT license.

No image/package/compiler build, BitBake task, source fetch, board access,
flashing, deployment or running-stand operation is authorized by this packet.
The recovery proof cannot replace a future explicitly authorized clean build.
