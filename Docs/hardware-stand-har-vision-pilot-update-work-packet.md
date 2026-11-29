<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# HAR update for the Vision Pilot cluster

**Target** · Signed `com.google.display_safety.har` APEX for Pi DomM and
its signed AosEdge `har` component bundle for the Test Unit.

## Design and build

1. Prepare the common 1920 × 720 DriverUI/HAR DCF using the retained EU v13
   design, its native HAR render configuration, and the revised center
   geometry. Keep protected indicators in their existing positions.
   With the matched DriverUI document and fresh heartbeat, expose
   x 624, y 46, 672 × 556. During fallback, cover that same area with
   the opaque general-content placeholder. The Vision composition
   reserves the center for DriverUI. Weather stays in the existing
   composition and HAR Notification retains its position below the window.
   [Cluster layout](hardware-stand-har-vision-pilot-design.md#layout) · [Google composition](https://source.android.com/docs/automotive/sdv/display-safety/driverui)
2. Use the shared DCF bytes and revision in the HAR package and DriverUI
   build. Review protected pixels and generate the applicable Safety Monitor
   assets using the current toolchain. On the pinned baseline document,
   the previous viewport crossed the right blinker at x 1293, y 636.
   The revised viewport ends at y 602 and a static bounds check passed
   for all 13 named `#telltale/` nodes and the unchanged notification
   and instrument needle bounds. Verify the compiled composition and
   actual monitor output on the target.
   [Baseline HAR designs and build](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-regional-profiles-20261119.md>) · [Google safety design toolchain](https://source.android.com/docs/automotive/sdv/display-safety/toolchain)
3. Build and sign the native APEX on the retained ARM64 builder. Allocate
   a native versionCode above the admitted Test baseline and a matching
   AosEdge component release version using the release ledger. Use the
   existing `har` packaging and signing recipe. Record both version
   identities, APEX digest, DCF ID and digest, monitor artifacts, and
   the compatible signed DomA build. Preserve the native update receipt
   separately from the AosEdge bundle receipt.
   [HAR packaging tool](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/tools/integration/package_har_cloud.py>) · [Verified Pi delivery](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-har-cloud-delivery-20261120.md>)

## Activation and acceptance

Prepare a compatible pair before the show. For a live HAR update, first
verify the pinned DomA can run with the starting, candidate, and
restoration HAR designs. Close the full-size viewport if the expected
DriverUI design or heartbeat is unavailable.

Use the existing DomD `har` runtime and DomM's Google SDV Update Manager.
Prepare the signed APEX as a `ServiceBundleUpdatePayload`, apply only
under the approved Safe Stop flow, and restart DomM. Confirm the active
APEX, expected shared design, restored DriverUI composition and Safety
Monitor before native Commit and AosEdge completion. Exercise native
rollback and confirm recovery to the admitted baseline on Test.
[Qualified guest path](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md#guest-updater-and-nfs-contract>) · [Google Update Manager](https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager)

Test the full cluster output with video and media active, both advisories
visible, an active right blinker, Vision loss with DriverUI healthy, and
DriverUI loss followed by recovery. Capture the composed scanout and the
monitor result. Keep physically observed readiness separate from package
admission and remote component status.

The baseline DCF, additive layout candidate and tooling are available.
The runtime binding of the mask, matching DriverUI build and regenerated
or reviewed monitor output are release inputs still to be qualified.
The browser layout and static geometry check are design evidence.
[DriverUI work packet](hardware-stand-driverui-vision-pilot-work-packet.md)
