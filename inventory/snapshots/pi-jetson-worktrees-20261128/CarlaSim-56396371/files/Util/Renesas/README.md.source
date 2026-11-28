# Renesas development VMs on Apple Silicon

The latest parked state and lab deployment context are recorded in
[SESSION-STATE.txt](SESSION-STATE.txt). Read it before resuming work.

Shared board-farm work is maintained in
[Lab Infrastructure](</Volumes/SDV-Lab/Lab Infrastructure/README.md>) on the
external SSD. Its [labgrid pilot plan](</Volumes/SDV-Lab/Lab Infrastructure/docs/labgrid-pilot.md>)
records the inspected Ironhide lab commands, proposed integration, pilot stages
and acceptance criteria for shared manual and CI access. Pilot execution has
not started. The VM automation scripts remain in this directory.

Keep the setup sources together: `prepare-macos-x5h.sh`, `host-dns.py`,
`vm-progress.py`, `installer-progress.py` and `vm-control.py`.
Run setup from a native macOS terminal.

```bash
# Automatic ARM64 Ubuntu installation, package transfer, verification and SSH login:
bash /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/prepare-macos-x5h.sh arm

# Existing x86 environment (also the default when architecture is omitted):
bash /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/prepare-macos-x5h.sh x86
```

| Selection | Guest | Acceleration | Default VM directory | SSH / DNS ports |
|---|---|---|---|---|
| `arm` | Ubuntu 22.04.5 ARM64 | Apple Hypervisor Framework | `/Volumes/SDV-Lab/renesas-x5h-arm64-vm` | 2226 / 53536 |
| `x86` | Ubuntu 22.04.5 AMD64 | QEMU TCG emulation | `/Volumes/SDV-Lab/renesas-x5h-vm` | 2225 / 53535 |

The two environments have separate disks, keys, firmware and installation state.
Selecting ARM does not modify or stop the x86 VM. An existing directory cannot be
reused for the other architecture. Legacy VM directories are recognized as x86.
Each VM defaults to 20 GiB RAM, 4 CPUs and a 160 GiB sparse disk.

`arm64` / `aarch64`, `amd64` / `x86_64`, and `--arch arm|x86` are also accepted.
The architecture argument can appear before or after the command.

```bash
bash /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/prepare-macos-x5h.sh arm status
bash /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/prepare-macos-x5h.sh arm ssh
bash /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/prepare-macos-x5h.sh arm stop
```

Run the architecture's setup command again to start and reconnect to an installed
VM. Existing disks are preserved; installation runs only on an empty managed disk.
Each VM directory contains one self-contained `manage.command`, which remembers
the architecture and custom settings and includes the DNS adapter. Double-click
it to open the Start / Stop / Status / Ubuntu console menu, or use:

```bash
/Volumes/SDV-Lab/renesas-x5h-arm64-vm/manage.command start
/Volumes/SDV-Lab/renesas-x5h-arm64-vm/manage.command stop
/Volumes/SDV-Lab/renesas-x5h-arm64-vm/manage.command status
/Volumes/SDV-Lab/renesas-x5h-arm64-vm/manage.command console
```

Use `renesas-x5h-vm` in the path for the x86 VM. The controller does not depend on
the setup source directory. Console opens a normal SSH terminal; `exit` disconnects
without shutting down Ubuntu. Repeated setup removes old numbered launchers and
redundant helper copies after successful verification.

Use `--help` for other commands and options, including `--no-shell`.

Downloads, checksum reads and transfers report measured byte progress. Installation
shows actual Subiquity phases and target-package events, including the time since
the last package change. Waiting operations show elapsed time without an invented
percentage. Step numbers describe the workflow; they are not an overall progress bar.

After successful guest checks and transfer verification, setup removes installation
media, extracted boot files, seed data and the guest package cache. Failures preserve
the disk and diagnostic files. The original Renesas package directory is preserved.

The supplied Renesas installer is copied to `~/renesas-packages`, not executed.
An ARM Ubuntu host does not make bundled x86 tools compatible: BSP recipes and any
required vendor binaries still need qualification. This VM is a Linux build host,
not an emulation of an R-Car board.

## Prepare the ARM64 build host

After the ARM VM is installed and running, run on macOS:

```bash
python3 /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/install-arm64-build-host.py \
  --log-dir "$HOME/renesas-arm64-setup-$(date +%Y%m%d-%H%M%S)"
```

This runs `install-arm64-build-host.sh` inside the existing managed ARM guest.
It verifies the guest identity and architecture, installs native Ubuntu build
prerequisites, runs the supplied Renesas installer with optional components
disabled, and installs the official ARM64 build of CMake 3.21.0 with SHA-256
verification. It compiles and runs C and C++ checks, checks package state and
records the SDK's ELF architectures without executing vendor binaries.

Output appears in the invoking terminal and at the printed `LIVE_OUTPUT_URL`.
The local page only displays this run's output; it cannot run commands. Add
`--wait-for-viewer` to wait for that page to open before installation begins.
The viewer server exits after completion. A permanent `report.html`, `setup.log`
and `result.json` remain in the chosen log directory. Guest logs and the installed
package manifest are saved under `~/Renesas/logs`.

In Ubuntu, use `source ~/Renesas/env-arm64.sh` to select CMake 3.21.0 and set
`RCAR_SDK_ROOT` to `~/Renesas/rcar-xos/v4.39.0`. This is a native host environment,
not a target toolchain or BSP build environment. Setup does not change the x86 VM
or add scripts to either VM's macOS runtime directory.

**The installer does not download the separate release packages.** The additional
v4.39.0 packages are available in
`/Volumes/SDV-Lab/Renesas - Gen5/inputs/v4.39.0/delivery-001`.
Verified local builds are stored separately under
`/Volumes/SDV-Lab/Renesas - Gen5/builds/<version>/<board>/<UTC timestamp>`.
The library's root `README.md` links to its input inventory, build provenance
and hardware boot instructions.
The `linux_bsp` archive contains prebuilt images. The documentation archive
contains `build_yocto.sh` and the three firmware files needed for a source build;
the script identifies the five pinned source repositories. The supplied Poky
SDK runs on x86-64 and is not needed for Yocto to build its own cross compiler.
SDK2 and SDK3 are QNX-containing variants, not missing parts of SDK1.

The native prerequisite baseline follows the
[Yocto host package requirements](https://docs.yoctoproject.org/4.0.34/ref-manual/system-requirements.html#required-packages-for-the-build-host),
with additional common kernel/U-Boot build tools. The exact Renesas BSP may add
requirements; its Yocto version is not inferred from this baseline.

Successful setup removes only its own temporary extraction and smoke-test files.
It preserves the original Renesas installer, installed SDK, logs and build caches.
An existing unmarked SDK directory is never overwritten; failed setup retains
its temporary directory for diagnosis.

## Prepare the X5H Yocto workspace on ARM64

`prepare-arm64-yocto.sh ironhide` prepares the physical Ironhide configuration
from Renesas v4.39.0; `perceptor` selects the other physical board. It verifies
the release attachments, installs the additional host prerequisites, retrieves
the exact five vendor revisions from official project mirrors, copies firmware,
checks the image dependency graph, and builds a native ARM64 library through
BitBake. These checks do not qualify the full image or the board hardware.

The guest workspace is `~/Renesas/yocto-v4.39.0`. Downloads and shared-state
caches are persistent; resource settings use four build workers and stop new
tasks below 60 GiB free guest storage. Existing repository revisions and tracked
edits are checked before reuse. Failed runs retain evidence and caches.

The host runner supports `--script`, repeated `--script-arg`, `--release-docs`,
`--assets-dir`,
`--title`, `--description`, and `--success-message` for this scenario. Assets
are the four files from the documentation archive's
`user_manual/current/linux_bsp/_attachments/` directory, with `SHA256SUMS`.
They are copied beside the guest script to `prepare-arm64-yocto-assets` and
verified before use. The original vendor script is preserved for comparison.
The live page displays actual Git, package manager, and BitBake output.

Run on macOS while the ARM VM is running:

```bash
python3 /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/install-arm64-build-host.py \
  --script /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/prepare-arm64-yocto.sh \
  --script-arg ironhide \
  --release-docs '/Volumes/SDV-Lab/Renesas - Gen5/inputs/v4.39.0/delivery-001/rcar-xos_sdk-document_v4.39.0_release.tar.gz' \
  --title 'Renesas X5H Ironhide - Yocto preparation' \
  --description 'Pinned sources, firmware, dependency checks, and native ARM64 build.' \
  --success-message 'Ironhide Yocto preparation checks passed; full image build pending.' \
  --log-dir "$HOME/renesas-yocto-$(date +%Y%m%d-%H%M%S)"
```

`--release-docs` extracts only those four attachments, generates a transfer
manifest, and removes its own temporary macOS extraction directory at exit.
The original release archive is preserved. Add `--wait-for-viewer` to require
opening the printed live URL before guest setup begins.

After successful preparation, enter the build environment in Ubuntu:

```bash
source ~/Renesas/yocto-v4.39.0/openembedded-core/oe-init-build-env \
  ~/Renesas/yocto-v4.39.0/build-ironhide-adas
bitbake rcar-image-adas
```

To fetch all image sources separately, use `bitbake rcar-image-adas --runall=fetch`
in that environment, or run the preparation scenario with `ironhide fetch`.
The full image build is separate from the default preparation checks. Renesas
documents an x86-64 build host; ARM64 remains an experimental host until the
complete image build and hardware tests pass.

## Run the full Ironhide image build with measured progress

After preparation, run on macOS:

```bash
python3 /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/install-arm64-build-host.py \
  --script /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/build-arm64-yocto.sh \
  --assets-dir /Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/yocto-live-assets \
  --structured-progress \
  --title 'Renesas X5H Ironhide - Full Linux image build' \
  --description 'Live BitBake task counts, active work, downloads, and free space.' \
  --success-message 'Ironhide Linux image built and artifacts verified.' \
  --log-dir "$HOME/renesas-ironhide-image-$(date +%Y%m%d-%H%M%S)"
```

Open the printed live URL. The progress bar uses BitBake's completed task count,
including tasks reused from the cache. Individual task progress and download
rates are displayed only when BitBake provides measurements. This is a task
completion percentage, not a duration forecast. The observer executes the
original BitBake entry point and does not modify vendor recipes.

The guest worker is detached from SSH and holds the shared Yocto operation lock.
Closing the page or disconnecting the viewer does not stop the build. Evidence,
the immutable script snapshot, `progress.json`, and the final `result.json`
are stored in the guest directory recorded in
`~/Renesas/logs/ironhide-image-latest.txt`. Success additionally requires kernel,
Ironhide device tree, and root filesystem artifacts; their SHA-256 manifest is
saved as `artifacts.json`. Hardware testing remains separate.

The first image run exposed `SOURCE_DATE_EPOCH=-1` in the native unzip compile
environment. A targeted compile with a valid numeric timestamp passed. The
launcher now creates `conf/build-epoch.conf` once and includes it after the
vendor configuration. Both source and root filesystem timestamps retain that
value across resumptions. The original failure and proof logs are retained.

To reconnect a viewer without starting another build, use the same host command
with `--script-arg=--watch` and a new `--log-dir`; `--assets-dir` is unnecessary
when watching. Do not launch a second build while the first is active. After a
diagnosed failure is corrected, a normal invocation resumes from the existing
workspace, downloads, and shared-state cache.

## Validation

`verify-macos-x5h.py --arch arm` (or `x86`) runs bounded mocked controller checks,
real terminal progress checks, native DNS tests and paused QEMU initialization.
It uses temporary disks and cleans up its owned processes and fixtures.

`verify-vm-control.py` verifies the standalone controller with real paused QEMU
processes for both architectures, real DNS helpers, a simulated SSH guest, live
legacy migration, menu input, ownership guards and cleanup. It never operates
on an existing user VM.

`--arch arm --fresh-install --sdk-dir '/Volumes/SDV-Lab/Renesas - Rox'` additionally
runs a real isolated fresh-install scenario: download, Ubuntu installation,
transfer, cold restart and cleanup. It requires network access and free space on
SDV-Lab. Failed test disks and logs are preserved for diagnosis.
