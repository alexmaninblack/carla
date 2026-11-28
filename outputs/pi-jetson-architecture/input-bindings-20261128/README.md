<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AAOS external inputs and native overlay source bindings

This research checkpoint pins 98 retained AAOS kernel/firmware files and binds
all 14 manager overlay directories to authentic upstream commits, retained
working source and canonical replayable patches. It performs no compilation,
source sync, deployment or physical-stand access.

The [machine-readable catalog](bindings.lock.json) identifies every external
object, artifact member, base tree, source layer and canonical patch. The
[final offline receipt](offline-verification-sealed.json) records restoration
of all artifacts and exact Git-tree replay. Local completion is archival
research completion; no PR, publication or merge is implied.

## Exact external objects

Payloads remain outside Git, under
`/Volumes/SDV-Releases/pi-jetson-inputs`. Each object uses the relative path
and digest in `externalObjects`; `--external-root` supports a relocated copy.
The archive and bundles have read-only host permissions. Retained VM files,
Git indexes, refs, object-alternate files and warm caches were not changed.

| Object | Bytes | SHA-256 |
| --- | ---: | --- |
| `aaos-prebuilts` | 28,748,321 | `33d74362dc40ee95dc89d13ccadfc12667b0623b512d03ddbfaefa649a25f15f` |
| `kernel-source` | 263,572,308 | `2c2c0515d24afbf8ef721c2711d988be57836da39d8287efdda9e6aa3c4a0a5e` |
| `aos-core-cpp` | 3,784,652 | `61b2c12c4dd09118eca17e7635fd9e43612d42252a3ce68b9311c15b1e67f14a` |
| `aos-core-lib-cpp` | 4,418,995 | `8f87d76338bdaca0811e8378c2aefebef7478551d263cb4f8f5b960eebf7f863` |

The AAOS artifact archive contains one `Image`, 95 `.ko` modules and two
Broadcom firmware inputs, with exact relative paths, bytes, POSIX modes and
fresh digests. All 98 members were checked after transfer and again after
restoration into a new temporary directory.

The older registry recorded **baseline** hashes. Its 96 kernel entries differ
from the current retained files; the two firmware entries match. These are
changes relative to a baseline, not evidence of a damaged backup. Both the
[original registry](provenance/external-binary-baseline.json) and the fresh
member hashes are preserved. [Firmware license](provenance/LICENCE.cypress)
accompanies the externally retained firmware.

## Kernel provenance and its limits

The source archive is pinned to Raspberry Vanilla commit
`1bc0869a3e521e36b5802396b193e9012a8a0015` and its original archive digest.
The [current three-file patch](patches/kernel-current-three-files.patch)
replays against the original archive members and reproduces the captured
`cfg80211.c`, `cyw/core.c` and `fwvid.h` bytes. Source locks, baseline config,
Rust/tool-source locks and the three current files are retained in
[AAOS source evidence](aaos-arm64-source-assets.json).

The earlier [source audit](provenance/kernel-source-previous.json) and
[patch](provenance/kernel-previous.patch) described an older `cfg80211.c`.
The current file has an additional change. No new build was run to establish
that the current source patch produced the saved Image. Its scope is the
three known modifications; the whole unchanged kernel tree was not audited
again. Compiler/tool-source locks are provenance metadata, not backups of
every compiler binary or a completed reproducible-build qualification.

The delivered Image identifies `6.18.33-v8-netboot-g1bc0869a3e52`; all 95
modules have the same release in `vermagic`. The [embedded config](kernel/image.config)
exactly matches the previously retained `delivered.config` and has
`CONFIG_NFS_FS=y` and `CONFIG_NFS_V3=y`. Its SHA-256 is
`353ab1984b454a22cdfa72c9228d8b5ce9a1f83c365f4ed4f862070d466fac52`.
Module-signing private material is excluded. The archive preserves the
already signed module bytes for exact restoration.

## Authenticated native bases

Both SM and CM source roots identify Aos Core C++ commit
`9d613a46df3c7f550062e2f19ae3406c57715694`; their Core Lib source identifies
`5560291ba6914e36a5b841ade4d8fc54134a9e91`. Full authentic Git histories
reachable from those commits are saved in the two external bundles.

The retained worktrees had alternates pointing at an unmounted temporary
`download-view`. The actual objects survived in the corresponding
`factory-wrynose-build/download-upper/git2` mirrors. Read-process-only
alternates resolved these objects. Owner Git configuration and indexes were
left untouched. Export refs were created only in disposable bare repositories.

Upstream HEAD alone does not describe the retained source. Separate canonical
patches preserve the SM and CM working changes, their Core Lib variants and
the SM slot component:

| Package | Component | Canonical base patch |
| --- | --- | --- |
| `aos-servicemanager` | `aos-servicemanager-git` | [patch](patches/base--aos-servicemanager--aos-servicemanager-git.patch) |
| `aos-servicemanager` | `service-update-deps/aos_core_lib_cpp` | [patch](patches/base--aos-servicemanager--service-update-deps--aos_core_lib_cpp.patch) |
| `aos-servicemanager` | `systemd-slot-component` | [patch](patches/base--aos-servicemanager--systemd-slot-component.patch) |
| `aos-communicationmanager` | `aos-communicationmanager-git` | [patch](patches/base--aos-communicationmanager--aos-communicationmanager-git.patch) |
| `aos-communicationmanager` | `service-update-deps/aos_core_lib_cpp` | [patch](patches/base--aos-communicationmanager--service-update-deps--aos_core_lib_cpp.patch) |

The source snapshots retain source-side quilt records, symlinks and `.orig`
backups as evidence. Build directories, runtime private state and credentials
are excluded. Unchanged upstream files omitted by the sensitive-content
filter remain authenticated upstream blobs; every changed Git path is
represented by captured public source. Exact POSIX modes remain in the
captures; Git trees encode regular-file executable status and symlink type.
Empty-directory modes and overlay origin/impure attributes are recorded,
but are not represented by a Git tree or needed for source patch replay.

The slot component has no independent `.git` directory. Its complete captured
public tree is retained rather than assigning it invented upstream history.
The [owner comparison](provenance/slot-owner-comparison.json) links 18 source
files to `aos-vehicle-platform` commit
`81d098e5a958710d8c12a6bfdb86c7c493274920`: 17 match directly and the transport
file matches after the original
[Yocto HTTPS-session patch](provenance/slot-poco-https-session.patch).
The [owner binding](provenance/slot-owner-binding.json) pins the original Git
blob and verifies that patch. Seven additional text files are quilt state;
the source snapshot also retains its symlink.

## Fourteen overlay directories

The root prefix is
`/srv/sdv/workspaces/aosedge-domd-platform/20261112T200533Z/`.
Each listed manager directory lies at
`<stage>/sources/upper/<aos-servicemanager|aos-communicationmanager>-git`.
The patches cover the **whole source upper**, including sibling Core Lib and
slot-component edits. This avoids incorrectly assigning those edits to the
manager repository.

Lower layers below are ordered from the working source base towards the
upper layer. A lowerdir contributes its own files only; its earlier mount's
lower layers are not recursively inherited. Three additional parent uppers
are captured, making 17 source layers in total. No whiteouts, opaque,
metacopy or redirect attributes were observed; the verifier rejects them.

| Stage | Base | Additional lower uppers, low to high | Canonical patch |
| --- | --- | --- | --- |
| `har-status-20261119T060027Z` | SM | `inventory-node-LogPX4/native` | [patch](patches/layer--har-status-20261119T060027Z.patch) |
| `har-inventory-20261118` | SM | `inventory-node-LogPX4/native` | [patch](patches/layer--har-inventory-20261118.patch) |
| `har-delivery-20261118` | SM | `inventory-node-LogPX4/native` | [patch](patches/layer--har-delivery-20261118.patch) |
| `har-cloud-sm-20261120T001843Z` | SM | `inventory-node-LogPX4/native` | [patch](patches/layer--har-cloud-sm-20261120T001843Z.patch) |
| `har-cloud-ids-afdVgP8A` | SM | `inventory-node-LogPX4/native` | [patch](patches/layer--har-cloud-ids-afdVgP8A.patch) |
| `har-cloud-ids-aBwlDb4H` | SM | `inventory-node-LogPX4/native` | [patch](patches/layer--har-cloud-ids-aBwlDb4H.patch) |
| `carplay-ota-nvme-driverui-1GgBg4aQ` | SM | `har-cloud-ids-afdVgP8A` | [patch](patches/layer--carplay-ota-nvme-driverui-1GgBg4aQ.patch) |
| `carplay-ota-nvme-driverui-18kWDMBD` | SM | `har-cloud-ids-afdVgP8A` | [patch](patches/layer--carplay-ota-nvme-driverui-18kWDMBD.patch) |
| `carplay-ota-nvme-capacity-g62MxeBz` | SM | `har-cloud-ids-afdVgP8A` | [patch](patches/layer--carplay-ota-nvme-capacity-g62MxeBz.patch) |
| `carplay-ota-nvme-SM6btikb` | SM | `har-cloud-ids-afdVgP8A` | [patch](patches/layer--carplay-ota-nvme-SM6btikb.patch) |
| `carplay-ota-cm-inventory-sljwbFf0` | CM | `har-cm-final-u5LApcRc`, `carplay-ota-cm-capacity-9uwLdKFy` | [patch](patches/layer--carplay-ota-cm-inventory-sljwbFf0.patch) |
| `carplay-ota-cm-inventory-6e5hvEkK` | CM | Unrecorded; canonical delta against working base | [patch](patches/layer--carplay-ota-cm-inventory-6e5hvEkK.patch) |
| `carplay-ota-cm-driverui-cHBts54q` | CM | `har-cm-final-u5LApcRc` | [patch](patches/layer--carplay-ota-cm-driverui-cHBts54q.patch) |
| `carplay-ota-cm-driverui-0rgrPk4z` | CM | `har-cm-final-u5LApcRc` | [patch](patches/layer--carplay-ota-cm-driverui-0rgrPk4z.patch) |

Thirteen historical lowerdir sequences are supported by saved stage scripts.
For `carplay-ota-cm-inventory-sljwbFf0`, the retained host
[creation command](provenance/cm-inventory-command.py.source),
[capacity selection](provenance/capacity-stages.json) and
[stage receipt](provenance/cm-inventory-stage.txt) identify the extra capacity
layer. That layer was read in one additional owned VM cycle.

For `carplay-ota-cm-inventory-6e5hvEkK`, no surviving command or receipt binds
its historical lowerdir. Its full upper, original patch and a canonical delta
against the authenticated CM working base are preserved and replay-checked.
The catalog marks `historicalLowerdirVerified: false`; it does not assert an
exact historical merged view or a source-to-binary relationship for this stage.

Original stage inputs are exposed under [stage-inputs](stage-inputs).
The catalog records their source paths, hashes, retained copies and target
components. In particular, `cm-launcher-monitoring.patch` and
`cm-late-preinstalled-components.patch` target Core Lib;
`slot-*.patch` target `systemd-slot-component`. Canonical patches reproduce
captured bytes independently of assumptions about earlier patch application.
Archived build scripts are evidence and were not executed by this task.

## Status-path correction and capture history

The preceding inventory trimmed Git stdout before slicing porcelain status.
For the first unstaged entry that removed a status space and then the first
path character. The new collector uses untrimmed porcelain `-z` and preserves
rename ordering, spaces and newlines. Supplemental AAOS reads correct:

| Previous truncated path | Correct path |
| --- | --- |
| `oardConfig.mk` | `BoardConfig.mk` |
| `mage` | `Image` |
| `pi5/...` | `rpi5/...` |
| `ore/clang/config.mk` | `core/clang/config.mk` |
| `ndroid/paths.go` | `android/paths.go` |

Earlier commits and tags remain unchanged. The new evidence adds the missing
source text and exact binary members rather than rewriting that checkpoint.

`capture.json` records a successful AAOS capture and an initial SDV read
failure caused by the unavailable alternate path. `overlay-readback.json`
records the subsequent metadata read; `source-context.json` records the
successful source read through the real mirrors. `immutable-source-inputs.json`
records the archive/bundle exports; `cm-capacity-context.json` records the
additional parent read. All cycles stopped their owned VM and checked closed
SSH listeners. Exact collector snapshots exist for the last two campaigns;
the earlier receipts record collector hashes without retaining that exact
intermediate script version. Raw captures and final source/patch replay are
independently digest-checked.

## Offline verification and restoration

Run from this directory with Git and Python 3.9 or newer:

```sh
python3 -B -m unittest -v test_bindings.py
python3 -B verify_bindings.py
```

The verifier checks four external objects, restores all 98 artifact files into
owned temporary storage, verifies modes/digests, checks embedded configuration
and module versions, imports the authentic bundles into a disposable bare
repository, replays all base/layer/kernel patches and runs Git object checks.
Temporary storage is removed on exit. It never starts a VM or build command.
To retain a restored copy, use a **new** destination:

```sh
python3 -B verify_bindings.py --external-root /path/to/pi-jetson-inputs \
  --restore-aaos-to /path/to/new-aaos-input-copy
```

Existing destinations, unexpected archive members, symlinks in the binary
archive, traversal, changed payloads and unsupported overlay semantics are
rejected. Restoration is not deployment or source selection for the stand.
`seal_bindings.py` regenerates the catalog from retained captures and external
objects; it also only writes owned packet/scratch files. `run_bindings.py`
is the explicitly authorized sequential VM capture entry, not a prerequisite
for offline verification.

Authored tools and prose use the repository's MIT license. Captured upstream
source, original patches and their notices retain their respective ownership
and licenses; no blanket relicensing applies to these materials. Nothing
was pushed, signed off, sent for review, installed or merged.
