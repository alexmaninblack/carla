<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AAOS portable compiler and cache profile, 29 November 2026

This research packet extends the [Builder inventory](../builder-inputs-20261128/README.md)
and [AAOS external-input/source binding](../input-bindings-20261128/README.md).
The operator authorized pinning the retained AAOS build environment and checking
independent restoration, with no builds and no access to the running stand.

Independent qualification passed: all 1,279,579 registered nodes and
207,964,101,223 regular payload bytes matched; all 41 tool queries and 824
package identities matched the source baseline. Stock fsck completed for
1,076 Git contexts covering 1,074 shared project object stores, and all 1,074
resolved project HEADs matched. Six retained Rust archives passed decoder
checks. Six parent directories retained their source ownership/modes, and
the builder workspace/cache parents were writable as UID 1000.

The original Builder, its DNS helper and the independent VM are stopped.
Lab qualification retired the preserved diagnostic disk, seed and ephemeral
transport, reclaiming 212,332,699,648 allocated bytes. Original warm caches and
the external CAS remain in place. See `recovery-verification.json`,
`sealed-verification.json`, `lab-qualification-result.json` and
`cleanup-verification.json` for the exact measured scope.

The completed source capture seals 96,214,541,992 compressed archive bytes,
207,964,101,223 regular payload bytes and 1,279,579 registered filesystem nodes.
The runtime dependency package is an additional 926,354-byte input. Source
capture passed and the original Builder/DNS helper were stopped before the
independent restore began. Independent qualification is recorded separately in
the result files described below.

| Group | Registered nodes | Archive bytes |
| --- | ---: | ---: |
| host-tools | 116849 | 1445855117 |
| native-runtime | 17180 | 2405943644 |
| aosp-prebuilts | 306298 | 22938429314 |
| download-cache | 3345 | 427220400 |
| repo-cache | 67307 | 35305361671 |
| build-cache | 768600 | 33691731846 |

The profile retains six separately sealed groups:

* `host-tools`: Ubuntu tools, runtime libraries, headers, alternatives, Java
  configuration, package identities and APT package archives.
* `native-runtime`: native Go/Rust installations, selected Rust musl wrappers,
  ABI emulation wrappers and their fixture/runtime dependency trees.
* `aosp-prebuilts`: the complete retained prebuilts directory, including native
  ARM64 Clang, cross/compiler sysroots, JDK/Go/Rust paths and Maven/SDK inputs.
* `download-cache`: retained Rust downloads, their extracted sources and the
  ordinary Go cache. Optional cache locations are included only when present.
* `repo-cache`: the complete retained `.repo` directory, with public object
  stores, project refs, shallow boundaries and manifest metadata.
* `build-cache`: Soong state, generated host tools, targeted Go caches, bootstrap
  state and selected top-level Ninja graphs/dependency logs. `out/target` is
  excluded. Environment captures, logs and sensitive inputs are filtered.

`portable.lock.json` records archive and independent member-manifest SHA-256
identities, sizes and original absolute paths. Large objects remain read-only
in the shared CAS at `/Volumes/SDV-Releases/pi-jetson-inputs/sha256`, outside Git.
The directory name is historical; AAOS objects have their own producer and
consumer dependency pins through the actual Lab artifact lifecycle.

Cargo's GnuTLS dependency is supplied by the exact public Ubuntu
`libgnutls30` 3.7.3-4ubuntu1.9 ARM64 package. Its download matches the SHA-256
in the retained APT metadata; the library's published package identity also
matches the source package metadata. Recovery verifies the package, extracts
only the required ELF library, and runs no installation scripts. The original
library payload was excluded by the certificate-data filter. This explicit
vendor input completes its runtime dependency without exporting the retained
library instance or depending on an unspecified base package version.

Member manifests retain type, SHA-256 for payloads, mode, numeric ownership,
link targets, hardlink relationships, nanosecond file modification times and
selected POSIX ACL/capability attributes. The profile keeps original tool and
cache paths under `/home/builder/aaos-rpi5` and `/home/builder/android17-probe`.
Parent-directory metadata is separately sealed so that synthetic extraction
parents retain the original builder ownership and permissions.

## Toolchain baseline

The source VM passed 41 version/search/help/import queries before export.
The same baseline is checked again after source export and before/after the
warm-cache capture. It covers:

* Ubuntu GCC/G++ 11.4, Clang/LLD 14, Rust/Cargo 1.75, OpenJDK 21.0.13.1,
  make, Ninja, CMake, ccache, Git, Python, zstd and qemu-x86_64.
* The selected AOSP ARM64 Clang/LLD 22.0.1 (`clang-r584948b`), LLVM archive
  and ELF readers, and native parser/build-tool versions.
* Native Go 1.25.4 and its effective GOROOT, native JDK selection, and Rust
  1.93.1 with its selected musl sysroot and loader wrappers.
* Help queries for all three ABI checkers through the existing explicit x86
  user-emulation bridge. The bridge keeps its pinned x86 binaries, libraries,
  resource directories and QEMU 6.2 runtime; no system-wide binfmt registration
  is introduced.
* Python SSL, SQLite, hashing and LZMA imports.

No query supplies a compiler source file, object output, Ninja target, Soong
entrypoint, source-sync operation or build task. Go toolchain/module downloading
is disabled for these queries. No Android SDK or JDK is installed on the Mac.

The configured ccache directory was absent, although ccache was installed.
It is recorded as empty/absent, not presented as a warm compiler cache.
The existing ordinary and targeted Go caches and Soong/host state are the warm
caches retained by this packet. Byte restoration does not establish a cache hit
on a later build.
The `downloads` tree contains six extracted Rust packages and six `.tar.xz`
archives, with zero Git object stores. A legacy inventory directory counter
called these directories mirrors; `cache-layout.json` derives the actual types
from the sealed member manifest.

The first independent attempt completed all byte/tool checks and stock fsck in
1,076 Git contexts, then stopped at an incorrect requirement for a Git store in
`downloads`. The exact failed receipt and executed sources are retained under
`recovery-attempt-1.json` and `attempt-1/`. The validation input was amended from
the sealed manifest, without changing any captured data objects. Continuation
uses the same stopped diagnostic disk and hardware UUID, repeats byte/tool
verification, and reuses its completed Git integrity checkpoints. It does not
replay archive extraction or start the original Builder again.

## Independent restoration scenario

The named scenario runs through the actual Lab qualification entry:

```sh
python3 -B outputs/pi-jetson-architecture/aaos-portable-20261129/lab_qualified.py \
  python3 -B outputs/pi-jetson-architecture/aaos-portable-20261129/run_recovery.py
```

An existing receipt prevents accidental replay. An intentional new
qualification needs a new packet/receipt owner. `--resume --verify-only` is
reserved for the exact retained disk of a classified failed qualification;
it repeats byte verification without replaying successful archive extraction.

`lab_qualified.py` isolates this packet's qualification owner under the
worktree's `.tmp` directory. The Lab volume preflight remains active. Its
automatic cleanup cannot see other tasks' qualification directories.
Original warm caches and deployed stages remain outside disposable scratch.

Recovery requires the original Builder SSH endpoint, QMP owner and disk handles
to be closed. An absent original disk is accepted. It boots a new sparse
512 GiB disk backed only by the previously sealed pristine Ubuntu 22.04 ARM64
cloud image. The original AAOS Builder disk and SSH key are not recovery inputs.
EDK2 and a small sealed ARM64 decoder runtime are reused from the previous
independent qualification; none requires a retained Builder VM to run.

The new VM uses QEMU 11.0/HVF on an ARM64 Mac, an owned hardware UUID and a fresh
ephemeral SSH identity authenticated against its local console. User networking
uses `restrict=on` and one loopback SSH forward, without a bridge or external
network access. No package update or installation is requested.

Archives are streamed into `/srv/aaos-portable`. Each incoming compressed
archive is checked against its sealed digest. Independent member manifests then
check every registered payload, type, mode, numeric owner and link relationship.
Tools execute in a chroot as UID/GID 1000, so the fresh VM's `/usr` cannot satisfy
missing dependencies in the restored profile. Only that VM's `/proc` is mounted
temporarily; it is unmounted before shutdown. Runtime control files live on the
executable root filesystem, outside `/run`.

The package registry must match the source. Full stock Git fsck runs in project
contexts that retain their refs and shallow boundaries, including shared object
databases. All 1,074 project HEADs are compared with the previously recorded
resolved manifest. Retained Rust download archives also receive decoder checks.
The ordinary Go cache, Soong/host cache locations and writable builder parents
are checked without executing a build or accessing the board.

`recovery-verification.json` and `sealed-verification.json` carry the measured
results, exact query output, cache checks, transferred digests and backing-chain
proof. The Lab result and cleanup receipt establish final shutdown and scratch
retirement. A passed capture alone is not a passed independent restoration.

## Scope and exclusions

The exporter prunes private directories and Git hooks/reflogs, excludes private
filename classes, reusable certificate stores and transient locks, and rejects
detected PEM/JWT payloads before hashing. Soong environment captures and raw
logs are excluded. Git configurations are generated from fixed safe values
without reading the owner's configuration. Public upstream Git objects and
refs are preserved for offline object/project verification.

Explicit omissions are recorded with paths and reasons, without retaining the
omitted payload or its digest. Some matches are public library/test material;
they remain filtered. Full source worktrees outside the selected tool paths are
not materialized in the new VM. Their Git inputs, prior source patches and the
earlier external kernel/prebuilt bindings remain separate provenance evidence.
There are 1,252 explicit omissions, in addition to pruned directory trees.

This public profile does not include live credentials, signing provisioning,
private root/state, mutable Android userdata, VM disk copies or device captures.
It does not qualify a fresh-checkout build, image rebuild, incremental build,
cache-hit rate, running-stand behavior or physical media. No compilation,
source fetch, flashing, deployment, reboot or service change on the stand is
part of this packet.

Authored research tooling follows the inventory's MIT license. Captured Lab and
controller sources preserve their original notices and licenses. Delivery is a
local research checkpoint; publication and DCO attestation remain separate.
