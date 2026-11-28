<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Retained Builder input inventory, 28 November 2026

The operator authorized sequential startup of the four retained Builder VMs
for input inventory, with no builds and no changes to the running stand.
All four were inspected and returned to STOPPED. The campaign used the
existing controllers, disks, SSH identities and host-key checks. It did not
run prepare, bootstrap, fetch/sync, package installation or build targets.
Normal boot and shutdown changed guest journals and host lifecycle records.

| Builder | Debian package records | Resolved standalone Git HEADs | Repo project HEADs | Metadata files |
| --- | ---: | ---: | ---: | ---: |
| Jetson ARM64 | 744 | 8 | 0 | 8 |
| AAOS ARM64 | 824 | 0 | 1074 | 31 |
| Factory / Aos Yocto | 839 | 26 | 0 | 224 |
| Shared SDV ARM64 | 827 | 24 | 1180 | 301 |

These are checkout observations, not counts of unique upstream components.
An additional Factory toolchain probe resolved the clean Moulin checkout.
Read [summary.json](summary.json) for comparisons and remaining work.

## Confirmed inputs

- All 1074 AAOS project HEADs match the resolved manifest frozen at
  `sdv-carplay/v0.11`. Matching HEADs do not include working-tree changes.
- All eight Jetson upstream layers match the retained G011 revision list
  and are clean. G011 itself remains an interrupted image candidate.
- The earlier secondary tegraflash archive exists in the Jetson Builder
  at the recorded path and is 1,131,002,240 bytes, matching its receipt.
  The guest SHA256SUMS file is absent. The recorded digest was retained;
  no multi-gigabyte payload was rehashed.
- 564 metadata-file observations cover manifests, package lists and local
  build configurations. Installed Debian and Python versions are recorded.
  Factory pipx environments separately confirm Conan 2.31.2, CMake 3.31.10,
  Moulin 0.21, gpt-image 0.8.1 and Pydantic 2.10.6. The clean Moulin source
  is `cbecc1c748a8c5649e9a319b29167bf27dc4fc3a`.
- 204 records retain exact UTF-8 source text, SHA-256 and file modes where
  readable: selected AAOS changes, Xen/Zephyr and Yocto variants, the guest
  Jetson layer, and 25 files from the retained successful secondary source
  directory on the host. Repeated variants are counted separately.
- Download and sstate locations remain intact. The Jetson download cache
  has 1,236 regular top-level files; the Factory cache has 2,112. Counts and
  presence are observations, not proofs of complete recipe fetch closure.

Source text is archival data inside JSON, not an applied product change.
Original source notices are preserved. The licenses on the collector and
this documentation do not relicense captured upstream source. Binary and
restricted inputs remain external; keys and certificate contents are excluded.

## Remaining inputs and limits

Five of the 20 selected AAOS source-lock projects have local changes. The
kernel-prebuilt project alone has 96 changed paths. Text changes have been
retained where readable; kernel and other binary payloads need exact external
artifact references and corresponding source recipes. Only the 20 selected
projects received a working-tree status check, not all 1074 AOSP projects.

Fourteen SDV overlay upper directories do not resolve a HEAD independently
in their retained layout. Bind relevant upper trees to their backing source
and ordered patches using the build receipts; this inventory did not mount
or modify overlays. Protected catalog and retirement directories were
reported as unreadable under the existing Builder user, without changing
permissions or reading private runtime state.

Installed tool/package versions describe the evolved environment, but exact
package and wheel recovery, custom AAOS host tools, build-specific activation,
models/GPU plans, vendor inputs and the complete recipe fetch closure still
need release-specific bindings. The successful Jetson secondary source is
separate from G011; base image, secondary root, boot kit and migration deltas
must remain one explicit lineage. No image rebuild or hardware qualification
was performed, as requested.

## Evidence and verification

The main `*-arm64.json` / `aos-yocto.json` files contain broad inventories;
`*-inputs.json` records targeted source/cache reads; `*-toolchains.json`
records custom tools. `retained-secondary-source.json` preserves the host
source snapshot. `post-stop.json` records the final process/listener checks.

The first campaign stopped at protected directories in three collectors.
This was a collector error. The permissions were retained, the collector was
fixed and covered by a regression test, and only the affected broad reads
were repeated. Subsequent targeted passes resolved cache paths, source
variants and pipx tools. All 13 startup/read/shutdown cycles were sequential;
every cycle's SSH listener was closed before the next VM started. Earlier
partial evidence is retained rather than replaced.

`readback-2-guest.py.source`, `targeted-inputs-guest.py.source` and
`toolchain-inputs-guest.py.source` match their campaign's input-script digest.
These files are provenance, not additional executable entrypoints.
The first campaign predates input-script digest recording; that limitation
is retained in its original evidence. The later campaign script digests
are checked against the archived source files.

From the source checkout, verify the packet and run collector unit tests:

```sh
python3 -B outputs/pi-jetson-architecture/builder-inputs-20261128/verify_inventory.py
python3 -B -m unittest discover \
  -s outputs/pi-jetson-architecture/builder-inputs-20261128 -p 'test_*.py' -v
```

Verification is offline: it checks archived evidence and source text, without
starting VMs or assuming their present state still matches this dated read.
`run_inventory.py` is the lifecycle-owning scenario. It refuses an existing
campaign filename. Any future use must remain within operator authorization;
the recorded campaign is not a request to start a new run.
