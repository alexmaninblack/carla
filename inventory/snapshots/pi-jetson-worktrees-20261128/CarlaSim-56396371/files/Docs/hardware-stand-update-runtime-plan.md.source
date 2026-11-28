<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AosEdge update runtime implementation and bench plan

Both demo acts use the same enrolled Test Unit and its SSD profiles.
The next demo keeps the AAOS and Google SDV Media OS builds fixed. CarPlay
APK delivery can enter the show after its bench checks pass. Jetson
uses RTSP for VisionPilot video. HAR APEX delivery continues through the existing
`har` runtime. Plan and qualify `sdv-media` system OTA as an engineering
track. Defer `aaos` implementation and bench work to a later OS update
milestone. [Target vehicle and release paths][functional-spec]

Develop in the respective component branches alongside SSD boot
optimization and Jetson platform work. Keep the Pi
and Jetson changes in their owning repositories.
[Runtime work list][work-list] ·
[CarPlay work packet][carplay-packet] · [RTSP bench evidence][rtsp] · [Media OTA work packet][media-packet]

## Reusable delivery foundations

| Existing capability | Reuse in the new paths |
| --- | --- |
| **Pi HAR delivery through AosCloud** | Reuse the component registration and reporting pattern, scoped artifact handoff from DomD, authenticated guest control, persistent transaction tracking, Safe Stop check, and actual-version readback. Keep each target's native update rules in its adapter. |
| **DomM guest updater** | Reuse the Google SDV Update Manager client, native status reporting, and Xen guest lifecycle owner. A system OTA uses a different payload and boot-slot flow from the qualified HAR APEX. |
| **CarPlay receiver APK 21** | Use the qualified receiver and its pinned package and signer as the starting point. The retained bench receipt covers route end, return to Media, and continuous playback. |
| **RTSP and Jetson managed GPU execution** | Reuse the enrolled Secondary and GPU allocation findings. RTSP/TCP carried CARLA video to the board. The combined RTSP-to-Vision path still needs SSD-based qualification. |

[HAR and DomM delivery][har-delivery] · [CarPlay APK 21][carplay-21] · [RTSP evidence][rtsp] · [Jetson GPU smoke result][jetson-gpu]

The short names `aaos`, `sdv-media`, `har`, and `carplay` identify
OEM component targets in this design. Record the component codename,
reported runtime type and architecture, and native payload identity
separately. Resolve the actual binding on the target. The Pi uses
component runtimes integrated with its Service Manager. Jetson uses
its shared container runtime for application SOTA. The native Android installer owns guest
installation.

For every release, record the exact Test Unit, Node, runtime and native
payload identity, immutable digest, operation identity, native result,
and AosCloud installed report. Check effective publication and
assignment scope, including automatic verification. After an
interruption, reconcile the existing operation with the native installer
before retrying. Catalog readiness and target installation are separate
observations. [AosCore runtime registration][launcher] · [AosCloud delivery lifecycle][aos-items]

## Delivery for the Vehicle Health card

DriverUI in DomA owns the Brake and Tire card. Prepare the card and its
authorized advisory reader in the signed DomA image before freezing the
Test cockpit profile. The pinned DriverUI is a persistent system app. A later
in-service DriverUI update is part of an `aaos` system release. CarPlay
continues to have its own receiver APK delivery. [DriverUI package evidence][driverui-package]

HAR in DomM owns the safety overlay and DriverUI transparency and fallback.
Reuse the existing viewport for the first card. A live HAR change
requires the pinned DomA build to be compatible with the starting,
candidate, and baseline restoration APEX releases. Prepare any geometry
or fallback change that requires a new DomA build as a matched pair
before the show. Record these pairings in the release manifest. Use the
`har` runtime and Google
`ServiceBundleUpdatePayload` at Safe Stop for an approved HAR composition
update. If the status relay also changes in a compatible DomM service APEX,
the qualified paired-APEX route can deliver both declared APEX files in
one DomM transaction. The prepared DomA image and any guest update each
have their own activation and verification. [Reference composition][google-driverui] · [HAR and paired APEX delivery][har-delivery]

Brake Health and Tire Health run as independent managed services in Pi
DomD and use its local KUKSA and VDP. The OEM supplies the VDP release
and qualified read-only projection to DomA. Verify the actual VDP V3
profile, compatible composition, and
availability of the authorized reader before assigning Brake Health and
Tire Health separately through SOTA. Live recommendations appear when
DriverUI receives current confirmed decisions. Restore baseline behavior
using VDP and service assignments, plus a compatible HAR successor if
HAR was updated. Verify each required service Reset on Test before
removing a service or restoring VDP V2.
[Vehicle Health behavior and data contract][health-display] · [Test restoration sequence][test-reset]

## CarPlay APK delivery on the Pi

**Owner** · Cockpit and CarPlay maintainers.

Keep the `carplay` component independent of `aaos` and `har`. Add a DomD
runtime binding and a narrow install client in DomA. Use Android
`PackageInstaller` for an ordinary APK update session. Read the
effective installed package, signer, and `versionCode` on the active
profile, including any update in the data partition. Bind the permitted
package to that identity and map the AosEdge component version to the
installed APK version.

Use the existing signed artifact handoff where it fits the APK installer.
The DomA client opens the approved input, stages it in a native install
session, and reports its status. Verify the required privilege on the
pinned AAOS baseline. If the client or privilege needs a base image
change, qualify the prepared Test profile before showing
CarPlay OTA. Use the installed APK 21 for the cockpit walkthrough until
those profiles are ready. Activate the APK at Safe Stop since replacement
restarts the receiver. Confirm the actual package version, receiver
readiness, and saved-phone reconnect before reporting success to AosCloud.

Test the native path on a disposable guest first. Exercise a valid update,
rejection of an incompatible package or signer and a lower version, and
reconciliation of the same request after an interrupted install session.
Then use the Pi Test profile and target it through AosCloud. Stage while
moving, confirm that installation waits, and activate at Safe Stop.
Verify IVI video, Wi-Fi audio, touch, the driver's saved phone, Apple Maps
on the cluster, and return to Media.
Confirm that DomM and HAR keep their active versions. Repeat with a
higher-version APK that restores baseline behavior. Qualify native APK
rollback separately if it becomes a required recovery path.
[CarPlay delivery design][carplay-delivery] · [Android install sessions][android-apk]

**Exit evidence** · The same Pi Unit reports the candidate and baseline
successor versions through AosCloud. The corresponding APK versions and
receiver checks are recorded on DomA after each install.

## RTSP video and VisionPilot on Jetson

**Owner** · Vision platform and Jetson maintainers.

Pin the RTSP decoder and resource policy for the Jetson SSD build.
Qualify the selected CARLA video stream, calibration and exact-frame
context association, and recovery after a reconnect or fresh run.
Grant the GPU to the managed Perception instance. Keep the authorized
context and result exchange and CPU allocation for Assessment.
Verify an Assessment-only SOTA update and a fresh matched result
while Pi telemetry remains active on the same Test Unit.
[RTSP evidence][rtsp] · [Jetson topology and NVMe plan][jetson-topology]

**Exit evidence** · The enrolled Jetson receives fresh RTSP frames on
SSD and returns a matching Vision result before and after the
Assessment update. Record the service releases and resource bindings.

## SDV Media system OTA

**Owner** · Cockpit platform and Xen boot maintainers.

Reuse the component registration pattern, DomM updater client, and
DomD artifact transport. Verify the actual binding for the intended
`sdv-media` target. Add the `SystemUpdatePayload` path for a signed
full Media OTA ZIP. Keep the input available until the native updater
finishes reading it across preparation and activation. Validate the end
of that read on the selected build. Measure staging and recovery space
using the actual DomM disk layout.

Implement and qualify slot-aware Xen startup on an isolated DomM profile.
The recorded configuration forces slot A and uses fixed boot artifacts.
The new path must honor Boot Control state, load the selected slot's
authenticated kernel, ramdisk, and verified partitions, and handle boot
attempts and recovery. Read back the running Media build fingerprint and
slot. Verify HAR compatibility with both Media builds and retain the
native Commit and Rollback lifecycle.

On the engineering profile, run Prepare, confirm Safe Stop, Activate,
restart only DomM, and verify Media, live vehicle data, HAR, Safety
Monitor, and DriverUI recovery before Commit. Observe that DomA and the
CarPlay session continue. Run a separate pre-commit rollback and a
post-commit higher-version restoration to the baseline behavior. Only
after the native tests pass, repeat the successful path through AosCloud
on a scheduled Pi bench slot.
[Pi guest update design and boot constraints][guest-updates] · [Google SDV Update Manager][google-updater]

**Exit evidence** · Native slot, build fingerprint, verified boot and
updated Media version agree with the AosCloud report. Record the
independent HAR version and the observed recovery behavior.

## Deferred AAOS system OTA

**Owner** · AAOS and Xen boot maintainers when the OS update track resumes.

Retain the `aaos` inventory and the agreed direction of a signed system
OTA through DomA `update_engine`. Reuse the verified guest handoff and
the slot-aware boot lessons from Media. Verify the target product's
actual A/B layout, Boot Control HAL, artifact and AVB chain, and native
boot-confirmation timing. Qualify DriverUI, VHAL and CarPlay after the
first OTA boot. Establish any OEM-controlled health window on the
selected image before relying on it. A persistent DriverUI change that
requires an AAOS OTA belongs to this later track.
[Pi AAOS updater design][guest-updates] · [Android A/B updates][android-ab]

## Bench order and parallel work

| Order | Where | Check and handover |
| --- | --- | --- |
| 1 | Existing Pi and Jetson records | Record the active builds, real package and runtime identities, release versions, and expected Test Unit and Nodes. Preserve the working profiles. Run the existing HAR and cockpit smoke checks on the profile selected for integration. |
| 2 | Isolated Pi guest and Jetson engineering profile | Develop and exercise CarPlay APK staging in parallel with Jetson RTSP, storage and GPU work. Prepare iPhone and CARLA checks against the pinned builds. SSD optimization supplies measured boot and restart results. |
| 3 | Pi SSD Test | Qualify CarPlay updated and restored through AosCloud at Safe Stop. Recheck HAR delivery on the same profile to catch changes in the reused DomD path. |
| 4 | Jetson SSD Test with the same Pi Main | Qualify RTSP source and recovery, Vision service readiness, and a matched result after Assessment SOTA. Join the two work streams once both boards report to the expected Test Unit on SSD. |
| 5 | Two-act Test rehearsal | Run the full feature configuration on Test. Exercise the selected live updates before SOP, restore the SOP baseline, and rehearse the approved in-service releases on the same Unit. Restore baseline behavior with higher-version component releases and verify the persistent Test Unit and both Node identities. |
| 6 | Scheduled Media engineering slot | Complete the DomM system OTA boot and rollback checks and cloud proof. Keep this work independent of the next demo's acceptance. Resume `aaos` in its later OS update milestone. |

Parallel work can proceed in isolated guests and build environments.
Start Media transport and slot tests in an isolated DomM fixture while
the physical stand is in use. On the shared stand, coordinate the Pi and
Jetson bench windows and test one recorded pair of platform builds at a
time. After a boot or Jetson image change, repeat the affected runtime
checks against the new paired build before using it in a demo rehearsal.
The OEM release manager reserves versions. Each component owner produces
the signed artifact and records its native version and digest.
[Full SSD rehearsal plan][ssd-plan]

[functional-spec]: hardware-stand-functional-specification.md
[work-list]: hardware-stand-runtime-work-list.md
[ssd-plan]: hardware-stand-demo-implementation-plan.md
[har-delivery]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#paired-release-on-pi>
[carplay-21]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/carplay-driverui-release.md>
[carplay-delivery]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#aosedge-delivery>
[jetson-gpu]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/tensorrt-cloud-smoke/result.json>
[jetson-topology]: </Volumes/SDV-Lab/VisionPilot - AosEdge/visionpilot-pi5-m4-orin-nano-architecture.md>
[guest-updates]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/google-sdv-guest-updates-20261118.md>
[launcher]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher
[android-apk]: https://developer.android.com/reference/android/content/pm/PackageInstaller.Session
[google-updater]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
[android-ab]: https://source.android.com/docs/core/ota/ab
[aos-items]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
[carplay-packet]: hardware-stand-carplay-ota-work-packet.md
[rtsp]: rtsp_camera.md
[media-packet]: hardware-stand-sdv-media-ota-work-packet.md
[driverui-package]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#driverui-service-rediscovery>
[google-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[health-display]: hardware-stand-functional-specification.md#brake-and-tire-health-transitions
[test-reset]: hardware-stand-demo-scenarios.md#restore-test-between-acts-and-shows
