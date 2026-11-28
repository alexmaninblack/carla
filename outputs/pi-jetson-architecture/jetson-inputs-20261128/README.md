<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Jetson installed-image lineage and external inputs

This checkpoint preserves the public inputs and traces the **last recorded
accepted Jetson NVMe system** through its source builds, installation and
later service/startup changes. It does not inspect or alter the running stand.
The accepted configuration is recorded by `sdv-carplay/v0.11`; present device
bytes are not independently attested by this inventory.

The [catalog](jetson-inputs.lock.json), [source fetch lock](source-fetch-lock.json),
[offline input verification](offline-sealed-verification.json) and
[payload lineage verification](lineage-verification.json) separate immutable
byte checks from historical installation observations.

## Preserved external inputs

There are **128 distinct external objects**, totaling **12,399,622,899 bytes**,
under `/Volumes/SDV-Releases/pi-jetson-inputs/sha256`. Git contains text evidence,
source snapshots and references, not these large payloads.

| Input group | Preserved scope |
| --- | --- |
| Saved image recipe closure | 372 source references from 365 recipe SPDX documents; all mapped |
| HTTP downloads | All 283 recipe references match the saved download SHA-256 values |
| Download archive | 619 regular files, approximately 5.4 GiB, with exact member names, sizes, modes and SHA-256 |
| Git source trees | 96 authenticated trees, 169451 entries: eight Yocto layers, recipe revisions and cached submodules |
| Two shallow inputs | Binutils and glibc retain their existing BitBake shallow archives; their exact commits and object stores were checked |
| Original images | Secondary ext4, its original Tegraflash archive/SBOM/test data/config and the original delivery disk/SBOM |
| Boot and migration | Seven NVMe boot files, three public GPT/boot segments, original NFS initrd and the nft_counter repair module |
| Vision | Exact signed Perception 0.2.5 and Assessment 0.1.4 bundles, three FP32 plans, three ONNX inputs and the original model runtime archive |
| Native Assessment | Exact compile input archive recovered from Git, source commit and original compilation receipts |
| Builder base | The pinned Ubuntu ARM64 cloud image; installed package/tool metadata remains in the preceding Builder inventory |

All saved payloads were checked at transfer boundaries. The final offline
scenario checks the external objects, reconstructs authentic Git tree IDs,
restores all 619 fetch files into new scratch, checks their bytes and POSIX
modes, checks the two shallow repositories, and removes its scratch.

The source lock derives from the **successful secondary image's SBOM**, not
from a fresh BitBake parse. No fetch, sync, clean, BitBake task, model conversion
or compilation was run. The download archive also contains unused warm-cache
files; it is not an assertion that every member was consumed by this image.

## Actual installed-image chain

```mermaid
flowchart TD
  U["Pinned layers, recipes and external sources"] --> B["Aos image build · 21 Nov 00:13"]
  B --> D["Delivery disk · 00:19"]
  U --> S["Secondary image · 04:33"]
  S --> N["Composed 16 GiB NFS root and repairs"]
  P["Perception 0.2.5 / Assessment 0.1.4"] --> N
  D -->|"Public GPT and boot seeds"| V["NVMe cutover · 22 Nov"]
  N -->|"Cold source migration"| V
  V --> K["Persistent boot kit · v0.11"]
```

| Stage | Evidence and source relationship |
| --- | --- |
| Original Aos build | `20261121T001342Z-7328f0ad`, recorded `PASS`; original source snapshot is retained under `evidence/` |
| Delivery | `20261121T001913Z-6f3d0e70`; its static validation explicitly names the 00:13 source build. Disk SHA-256: `33d90aea8673f7822a8ccff7ceb28d73229cc6543c693ceeb0f807f9d6a0e450` |
| Secondary build | `20261121T043318Z-166b709f`; Tegraflash SHA-256: `3e65e3355dd8ae75da8a1224f72ddad49b0707041e4fb5fe91a491ff97d756c6`; ext4 SHA-256: `821a7f3fc97fabec84963f725094bb356632398a3c033f2fb5f5f942c68dc0a2` |
| Composition | Original ext4 resized to 16 GiB, loop/NFS initramfs setup, network/protocol/storage repairs, private state initialized separately. Four original composition calls and retained preparation/repair sources are preserved |
| Service updates | Signed Perception 0.2.5 and Assessment 0.1.4 packages were added independently of the image build. Prepared package hashes and embedded manifests/models/native library are checked |
| NVMe migration | `20261122T035714Z-nvme-camera`; receipt records 86,973,087,744 compared migration bytes, local NVMe root, no NFS mounts, preserved identity and SELinux Enforcing |
| Persistent startup | The previously verified 19-file boot kit and enablement symlink are bound by `v0.11` and source commit `5cd2ce475bac7d3031b26edcc3f0b795f3f9ab6b` |

The delivery disk supplied Tegra partition layout and public boot seeds.
**Its original APP was superseded by the composed secondary root.** The
installed system therefore cannot be described as a fresh flash of that disk,
or by a single source checkout without the later configuration/service layers.

`lineage-verification.json` checks that the Tegraflash archive contains the
exact separately retained secondary ext4 and matching DTB. All seven retained
NVMe boot files match the migration receipt. Each public seed segment matches
both its compressed transfer digest and its decompressed byte count/digest.
The kernel Image digest also agrees with the original delivery export record;
not every boot container inside Tegraflash is byte-identical to the later
standalone boot files.

The eight layer revisions match the saved build lock. This image uses Linux
source `e6b364044e43...` and the Aos Core C++ recipe revision
`9eecb80c4994937b5c8cbe0464970f81e8ad4c2d`; the distinct SM/CM bases from the
other Builder must not be substituted. L4T/JetPack declarations are 36.5.2
and 6.2.3. The installed QSPI version is a separately recorded precondition.

## Vision source and binary bindings

The FP32 plan digests are:

| Model | ONNX SHA-256 | TensorRT plan SHA-256 |
| --- | --- | --- |
| `autodrive` | `196a82289ba7d96f574cc4dfa8815dadb9f104397c7c2bec7c98333e5ee8762d` | `16d0d4b5c60963f2f02f986aa4860cc0450c77969c1db2e36d9d7d0130c33b14` |
| `autosteer` | `770d26f431467bbcc7fe3e794411cac36d8dfbd1658e4eb4a37d48342db7cbf6` | `c02afc884daf8f0bbfc581ffbff9ba4bca99920553d6aa35776aa4fc9698f894` |
| `autospeed` | `adff7dd9fa9c2d306d9228a87edcf2ae256edbdc9e4b9541fd471880aa5c1451` | `57fd990ce4d86e04d129e5482c72524e3395b31af7192129a4a3c9ec27609725` |

The original model runtime archive has SHA-256
`96de1b49b4efb1e733f30fcde65d7e22d3848a3895ef3662e04dc2af35d193f0` and
upstream VisionPilot revision `e7e5c614832f175f1f9f10a0d0c0df2559ff2c38`.
The three standalone ONNX inputs match the recorded engine inputs. Package
source, notices, Python configuration and the signed service payloads remain
separate from the model archive and vendor CUDA/TensorRT downloads.

Assessment's `libvision_assessment.so` digest is
`51be95bb9ea68f8f4f8ed494e156b844c2b954092f9cb7f8c44a8507a3c56d66`.
The original native compile receipt identifies source commit
`cd924e2120dcd3578274829f68995366a7e042d1` and source archive digest
`3d3903c3d9ebc11faa22d11be77400f5e5b7884b3f48929b2926179418f7cc46`.
A `git archive --format=tar` of that commit reproduces the **exact recorded
archive**. That archive and the compilation receipts are preserved in
[native-assessment-binding.json](native-assessment-binding.json), and the
library matches the delivered 0.1.4 package. This check does not compile it.

The TensorRT adapter sources are retained in the earlier source checkpoint,
with the original build command and exact delivered library bytes in the
service bundle. That build receipt does not pin an exact source archive;
this source-to-binary edge remains documentary, rather than a newly verified
recompilation claim.

The Camera Access 0.1.3 candidate is explicitly
`BLOCKED_BEFORE_PUBLICATION` in its saved source preflight. Candidate and
signed-file existence do not prove installation. Its evidence records native
Camera Access 0.1.2. No candidate was installed by this inventory.

## Source archive verification details

The eight layer checkouts are shallow. The 96 archives preserve exact source
content and the authentic revision/commit/tree object metadata, **not all Git
ancestry**. A saved revision may name an annotated tag, as in e2fsprogs; the
verifier distinguishes that tag object from its resolved commit.

`git archive` applies tracked checkout attributes. Four archives contain CRLF
or similar checkout conversions. The verifier uses Git's clean conversion
inside isolated scratch, then compares the reconstructed root with the
authentic commit tree. All 169451 source entries pass. The original export
bytes remain unchanged, and reversed paths are recorded in the receipt.

One uncached gitlink remains: `shared-mime-info/xdgmime`. Its recipe uses plain
`git`, not recursive `gitsm`; upstream Meson probes the helper with
`required: false` and skips its tests when unavailable. Its exact gitlink
revision is retained, but this optional test source payload is absent. All
372 SBOM fetch references, including recursive sources required by `gitsm`,
are mapped to saved content.

## Retained evidence and limits

`host-capture.json` indexes original build source snapshots, migration scripts,
installation receipts, application source/notices and public payloads.
`supplemental-source-capture.json` adds preparation sources and four exact
historical composition calls. These are archival source, not executable
instructions to change the stand. Private identity, signing material and
encrypted runtime state were not read or copied.

The initial source-export campaign stopped at the annotated-tag distinction.
Its 34 completed objects were retained and verified; the subsequent campaign
resumed from those objects. It reports `PARTIAL` for the optional uncached test
submodule. The final offline input checks report `PASS` for the declared
image-recipe/source and public artifact scope. All four owned Builder cycles
were shut down and their listeners/processes checked.

These boundaries remain explicit:

- Installation state is based on retained acceptance records. There was no
  fresh SSH/API read from either physical board or AosCloud.
- The provisioned 16 GiB root and private identity/encrypted store have no
  byte-complete backup in this packet. Historical migration comparison is
  preserved; an exact current APP image is not asserted.
- QSPI `36.4.7-gcid-42132812` is recorded, without a firmware byte dump or source
  attestation. The older optional NVIDIA SD 36.4.4 recovery ZIP is absent;
  its URL and recorded digest survive in `host-firmware-reference.json`.
- Source-tree restoration is verified. Drop-in BitBake Git-cache restoration,
  complete Git history, evolved compiler/host-package byte closure and clean
  offline image rebuilds are not qualified by these archives. The retained
  builders and previous tool/package inventories remain references.
- No engine regeneration, signature requalification, image rebuild or physical
  deployment was performed. G011 failed its image phase and is excluded from
  the installed-image lineage.

## Recheck without a VM

Run from this directory, with Git, Python 3.9 or newer and `zstd`:

```sh
python3 -B -m unittest -v test_jetson.py
python3 -B verify_jetson.py --restore-proof --report /path/to/new-proof.json
```

The report path must be new. `--external-root` permits relocation of the
content-addressed objects. `--restore-fetch-to /path/to/new-downloads` keeps
a restored copy instead of using disposable `--restore-proof` scratch.
Existing destinations, traversal, unexpected members, links in the fetch
archive, corrupt content and invalid source root IDs are rejected. A restored
source/download copy is not a build or deployment.

`verify_lineage.py` checks the saved public payload relationships and writes a
new receipt; its existing receipt is deliberately protected from replacement.
The VM capture/export scripts are not prerequisites for these offline checks.
Archived shell/Python/JavaScript sources were not executed as build or target
commands during this task.

Authored tooling/prose uses the repository's MIT license. Captured source,
patches, models and vendor packages retain their notices and respective
licenses. Payloads remain local; no publication, push, DCO attestation or merge
was performed.
