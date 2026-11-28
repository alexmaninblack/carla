<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# DriverUI on Pi for the Vision Pilot cluster

**Target** · A platform-signed DriverUI system APK staged on the existing
DomA of the Test Unit, with its matching HAR release.

Build the cluster view in the existing Cluster2 DriverUI. Play the
annotated video from Vision Pilot on Jetson and keep the compact Now Playing
card and independent Brake and Tire recommendations visible. The revised
1920 × 720 composition, pixel geometry, and feed-loss behavior are defined
in the [cluster design](hardware-stand-har-vision-pilot-design.md).

## Implementation

1. Establish a buildable DriverUI source revision compatible with the
   selected DomA product, DesignCompose version, Cluster2 configuration,
   compositor, and existing media source. Carry over the qualified
   document-ready heartbeat and HAR rediscovery behavior. The retained
   ARM64 build currently consumes Google's `DriverUIPrebuilt` at
   `81661556075eb819fd30804b3cb351e9e8a5226c`, patches its heartbeat,
   injects the pinned DCF and uses the product's platform signer. A
   source-level successor needs a compatible build and qualification.
   The upstream `ub-automotive-master-20260720` tag aligns DriverUI
   `bfed6edcee3249285d967cef0081971d7e0a82ae` with Car/libs
   `e048f774859c14a7171b0d8100300b3c714cf9ae`. The matching Gradle
   project includes DriverUI and AppCard, pins DesignCompose 0.39.2,
   and consumes the Gateway SDK JARs present in the tagged app source.
   Establish the Gradle build and product compatibility on the retained
   ARM64 builder before treating this source as the successor to the
   June 2026 prebuilt.
   [Google DriverUI build instructions](https://source.android.com/docs/automotive/sdv/display-safety/get-started#build_the_driverui)
   [Retained build recipe](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/tools/integration/build-driverui-doma.sh>) · [Google DriverUI](https://source.android.com/docs/automotive/sdv/display-safety/driverui)
2. Bind the approved annotated-stream input in DomA to a bounded decoder
   surface at x 624, y 86, 672 × 378. Fit the frame to the surface and
   preserve its annotation geometry. Clear video and frame-derived values
   on expiry, mismatch, source change or disconnect. Resume on a fresh
   admitted frame. Keep the input lifecycle independent of media and HAR
   heartbeat. Use a fixture for this integration while the permanent
   Jetson-to-Pi output is qualified. The temporary live proof rendered the
   matched frame and trajectory in Driving Control on M4.
   [Live Vision evidence](</Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/nvme-preparation/20261122T035714Z-nvme-camera/cutover/vision-rtsp-live/live-pilot/README.md>)
3. Reuse current media metadata and follow the Vehicle Health work packet
   for the authorized VSIDL subscriber and Gateway-owned active decisions.
   Read the latest valid Brake and Tire records independently. Clear a
   card on expiry or a confirmed clear, even if the video is still live.
   Use a contract fixture until the installed active-decision projection
   and its authorization are qualified.
   [Vehicle Health work packet](hardware-stand-driverui-vehicle-health-work-packet.md) · [Gateway contract and readback](hardware-stand-gateway-active-advisory-contract.md)
4. Package the platform-signed `com.android.car.driverui` APK, matching
   DCF and design selection configuration with the product's existing
   Cluster2 setup. Verify the required guest and app permissions for the
   chosen readers. Build and sign the APK on the retained ARM64 builder.
   Record APK identity, version and signer, DCF ID and byte digest, the
   admitted DomA AVB digest and the matching HAR APEX identity.

## Delivery decision

The Test release targets the existing DomA through a staged system APK
update. The separate HAR APEX has its existing `har` delivery path.
DriverUI is a persistent platform system application with
`android.uid.cluster`. Ordinary Package Manager replacement was
rejected on Pi. The existing CarPlay updater is scoped to its own
package. A prior isolated experiment verified staged DriverUI 1 → 2
under Safe Stop and SELinux Enforcing. The test APK only incremented
the version.
[Isolated staged APK evidence](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui-staged-ota/docs/research/driverui-staged-apk.md>)
[Runtime plan](hardware-stand-update-runtime-plan.md#delivery-for-the-vehicle-health-card) · [Pi install result](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#driverui-service-rediscovery>) · [AOSP package install check](https://android.googlesource.com/platform/frameworks/base/+/main/services/core/java/com/android/server/pm/InstallPackageHelper.java)

A dedicated DomD `driverui` component is an open delivery decision. The
pinned Android framework revision `94b4c163b7dfe5ce3607f7bb8456f9573f7de57d`
makes an exception to the ordinary persistent-package restriction for
staged sessions and applies a separate installer-admission check.
Proving this option would require an admitted installer on DomA,
platform-signed APK compatibility, Safe Stop, DomA restart, installed
version readback, cluster and CarPlay recovery, and staged rollback on the
selected product. Component registration would follow that proof and a
separate delivery decision.
[AOSP staged installer checks](https://android.googlesource.com/platform/frameworks/base/+/master/services/core/java/com/android/server/pm/PackageInstallerService.java)

## Readiness and acceptance

The current integration inputs are the baseline APK and the shared DCF
layout candidate. The Vision DriverUI implementation, native mask binding,
admitted live output for Pi, and authorized live Health projection still
need to be produced and qualified. The controlled fixture can exercise playback, media, per-card
expiry and recovery during this work. Record fixture and live results
separately. Accept the signed package with its paired HAR APEX after
observing the physical cluster, stable heartbeat, current source binding,
stale-input clearing, and recovery of the existing Media and CarPlay
navigation view.
[Paired HAR update work packet](hardware-stand-har-vision-pilot-update-work-packet.md)
