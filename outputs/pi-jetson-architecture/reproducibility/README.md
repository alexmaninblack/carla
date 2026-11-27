# Restore the Pi and Jetson source inventory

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
