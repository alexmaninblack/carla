<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Restore the Pi and Jetson source inventory

## Additional worktree source recovery, 28 November

The six original source/inventory tags are installed in their owner
repositories. The supplemental `worktree-source-snapshots.json` records
seven local `pi-jetson-worktree-sources-20261128` tags and 491 source entries
from 19 worktrees. Each archive adds data under `inventory/snapshots` on a
separate local branch; it does not apply the variants to executable source.
The owner branches and indexes remain unchanged. Base tags retain the
original worktree commits independently of their development branch names.

The `.source` suffix keeps archived Python tests and other code out of
ordinary discovery. Recovery restores their original paths and modes.
The capture excludes ignored files, generated CARLA `outputs/` deliverables,
Python bytecode and Finder metadata. This inventory package is versioned
separately. Original source notices are retained byte for byte; the archive
does not change their licensing. No credentials, model files, vendor SDKs,
image payloads or runtime state were imported.

From a source checkout, run the complete read-only verification:

```sh
python3 -B outputs/pi-jetson-architecture/reproducibility/verify_release_lock.py
```

The additional verifier checks owner tag identities, bundle digests,
per-file SHA-256 and the complete reconstructed Git tree for every worktree.
It uses disposable object stores with the owner's prerequisite history as
an alternate. Bundles are incremental: preserve the owner history at each
manifest's `prerequisite`, not just these transfer files. Lightweight base
refs already covered by that prerequisite may be omitted by Git from the
bundle header; the verifier proves their ancestry before recreating them
inside its disposable repository.

To inspect available recovery names and restore one source tree:

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
p = Path('outputs/pi-jetson-architecture/reproducibility')
for owner in json.loads((p / 'worktree-source-snapshots.json').read_text())['owners']:
    for item in owner['checkpoints']:
        print(owner['name'] + ':' + item['id'])
PY
python3 -B outputs/pi-jetson-architecture/reproducibility/source_checkpoints.py \
  --restore 'OWNER:CHECKPOINT' --destination /absolute/path/to/new-directory
```

The destination must not exist; its parent must exist. This produces source
files, not a provisioned build environment or another running lab owner.
Use `--repository OWNER=PATH` when an owner object store has moved.
This option belongs to `source_checkpoints.py`; the full release verifier
uses the owner locations recorded in this local inventory for these archives.
`--scratch PATH` selects disposable verification storage. The default is
the invoking workspace's `.tmp`; temporary repositories are removed on exit.
The source archive unit scenario is:

```sh
python3 -B -m unittest discover \
  -s outputs/pi-jetson-architecture/reproducibility \
  -p test_source_checkpoints.py -v
```

`external-inputs-audit.json` pins seven Git input manifests and six retained
metadata files. It records presence and recorded digests for two large
external images without rehashing them. The G011 image attempt ended in
`FAILED` after interruption, despite its earlier native/policy checks.
The deployed NVMe lineage uses an earlier retained base and secondary boot
archive. Complete Pi/Jetson build dependencies, evolved Builder toolchains,
models, restricted inputs and clean image rebuilds remain open.

The seven recovery commits and their tags are local and unsubmitted. Their
author is the operator's configured EPAM identity. No DCO attestation was
added; obtain the signer's confirmation before submission. Existing archive
tags and their historical mechanical authorship were preserved. The dated
`capture_worktrees_20261128.py.source` is the exact capture recipe retained
for provenance, not a new executable deployment entrypoint.

## Original transfer checkpoint, 27 November

The local transfer bundle carries the annotated inventory tag `pi-jetson-inventory-20261127` based on the CARLA fork. The transfer file `pi-jetson-inventory-20261127.bundle` requires CARLA commit `86e5a2cb85726194c6cb25f396e9b1ea9c48653a` (the `sdv-demo-2026-11-25` release). This checkpoint records engineering source and release evidence. The physical boards have a separate release and qualification history.

To restore the entire inventory without changing the lab repositories, run the following in a directory with the transfer file. The temporary clone reads the existing CARLA object store and receives the inventory commit from the bundle.

```sh
bundle="$PWD/pi-jetson-inventory-20261127.bundle"
scratch="$(mktemp -d)"
git clone --quiet --shared --no-checkout /Users/alexagizim/OpenAI/CarlaSim "$scratch/carla"
git -C "$scratch/carla" bundle verify "$bundle"
git -C "$scratch/carla" fetch --no-tags "$bundle" refs/tags/pi-jetson-inventory-20261127:refs/tags/pi-jetson-inventory-20261127
git -C "$scratch/carla" archive pi-jetson-inventory-20261127 outputs/pi-jetson-architecture | tar -x -C "$scratch"
python3 -B "$scratch/outputs/pi-jetson-architecture/reproducibility/verify_release_lock.py" --carla "$scratch/carla"
```

The verifier uses Python 3 and Git. It reads the release artifacts under `/Volumes/SDV-Lab`, the code under `/Volumes/SDV-Dev/sdv` and CARLA. Set `--lab`, `--dev` and `--carla` when those roots have moved. Use `--sources-only` to verify the tag index and restore the source snapshots using the owner Git histories and the packaged sources, independently of the qualification-run directories. The default also verifies the local release packages, G011 archive and boot kit against the release lock. Both modes write temporary Git refs only in disposable verification repositories.

| Owner | Source tag carried by the inventory | Base commit | Contents |
| --- | --- | --- | --- |
| sdv-carplay | `pi-jetson-source/g011-20261127` | `f20c467a14715a142d856c9e0436c46538047bc3` | 51 retained files from the G011 archive |
| aos-vehicle-platform | `pi-jetson-source/g011-20261127` | `b4aaac446ff420a56c6111d23fb95719e20c804d` | 81 retained G011 platform files |
| vision-pilot-services | Existing commit `a10c6f354866e5d3e839ee59a18344bb7cad96df` | Same commit | G011 launcher |
| sdv-carplay | `pi-jetson-source/nvme-builder-20261127` | `f20c467a14715a142d856c9e0436c46538047bc3` | 99 untracked source, documentation and test files plus 3 tracked files with Jetson cleanup changes |
| sdv-carplay | `pi-jetson-source/tensorrt-20261127` | `f20c467a14715a142d856c9e0436c46538047bc3` | 8 files from the root integration worktree |
| CARLA | `pi-jetson-rtsp-source-snapshot-20261127` | `86e5a2cb85726194c6cb25f396e9b1ea9c48653a` | Separate RTSP bench example from the previous inventory session |

The archive packer normalized the G011 file modes. The G011 snapshots preserve the base Git mode for paths already tracked and use the archive's regular-file mode for new paths. The working-tree snapshots preserve executable bits.

The release lock identifies the retained source, signed artifacts and qualified hardware records. The scope of the new tags ends at source recovery. An image rebuild requires the exact build environments, external inputs and access provisioning for the board. The test for an old tag's identity alone covers neither the availability of its complete build inputs nor a clean rebuild.
