<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AosEdge hardware stand demo scenarios

The demonstration follows one vehicle architecture through development before
start of production (SOP) and software delivery after SOP. During development,
OEM teams, contractors, and suppliers deliver their builds through AosEdge to
integration and test environments. The after-SOP act rehearses delivery to
a simulated in-service vehicle from its SOP baseline. Both acts and all
rehearsals use one enrolled AosCloud **Test** Unit, the same Node identities,
and the same Test SSD profiles. Production Unit rollout is deferred.
[AosCloud Unit lifecycle][aos-unit]

## Stand configuration

The OEM has fixed the node topology, deployment targets, interfaces, and
ownership. One Raspberry Pi 5 and one Jetson Orin Nano represent the active
vehicle. The Pi's DomD is the AosCore Main Node. The Jetson is the Secondary Node
of the same Unit. CARLA and the Vehicle Gateway run on the Mac M4. Presenter
shows deployment and functional evidence. Driving Control runs the maneuvers and
requests Safe Stop. The physical instrument cluster displays Brake and Tire
recommendations.

| Target | AosEdge delivery path | Evidence and work for the stand |
| --- | --- | --- |
| **Pi DomA · AAOS and DriverUI** | DriverUI ships in the signed AAOS image and renders the Vehicle Health card. A later system release uses the `aaos` component. | DriverUI and HAR composition ran on the Pi. Prepare the signed DomA build with the card and its authorized reader before freezing the SSD profiles. |
| **Pi DomA · CarPlay receiver** | Component `carplay` hands the signed APK to a DomA installer using Android Package Manager. | Apple Maps ran on the IVI and physical cluster on the same route. Qualify the AosEdge APK installer and confirm receiver recovery and the installed APK version. |
| **Pi DomM · Google SDV Media and HAR** | Component `sdv-media` delivers a Media OS update. Component `har` delivers signed APEX payloads through Google SDV Update Manager. | Cloud delivery of HAR, including a paired renderer and DomM service APEX, ran on the Pi. Qualify the system OTA path for Media separately. |
| **Pi DomD · Vehicle Data Provider (VDP)** | The VDP component uses the existing slot-based runtime and Safe Stop. | The reference workflow has versioned VDP profiles. Qualify their update and baseline restoration on the physical Pi. |
| **Pi DomD · Brake Health and Tire Health** | Each is an independent managed SOTA service. Both use the Pi's local KUKSA and VDP. | Qualify the two independent service bindings, advisory delivery, and Reset on Test. |
| **Jetson · Vision Perception and Vision Assessment** | Each is an independent managed SOTA service. Perception uses the GPU and receives CARLA video over RTSP. | RTSP/TCP transport and managed inference have bench evidence. Qualify their integrated live, frame-matched path on SSD. |

[Cockpit guest update paths][guest-updates] · [Paired HAR delivery and CarPlay on the Pi][cockpit-evidence] · [RTSP bench evidence][rtsp] · [Vision service qualification][vision-evidence] · [Jetson GPU smoke test][jetson-gpu]

The next show keeps the prepared AAOS and SDV Media OS builds pinned.
Keep one signed DomA build across both acts. For a live HAR update,
qualify that exact build with the starting, candidate, and restoration
HAR APEX releases. Prepare a compatible pair before the show if the
composition needs a new DomA build. Use CarPlay OTA after its bench
qualification. The two guest system OTA paths
have their own engineering milestones. [Runtime plan][runtime-plan]

In the target stand, each board boots its Test profile from local NVMe.
Keep the Pi guest disks, AosCore registration and credentials, update
transactions, and Jetson service data in the Test profile's persistent
state. The existing HAR updater can serve the APEX
from the Pi's SSD to DomM over its internal read-only NFS link. The Pi and Jetson
boot without an external NFS server. Qualify local boot and recovery on
the Test Unit before a live run. [HAR artifact transport][guest-updates]

## Integration and acceptance before SOP

1. **Publish to integration.** The OEM platform team builds the provider
   release, the cockpit contractor prepares DriverUI and any HAR composition
   changes, and each Health supplier builds its service against the agreed
   contract. Authorized release
   owners sign and publish the packages to AosCloud using OEM identities for
   components and Service Provider identities for services. Verify the
   effective automatic verification recipients and service assignments before
   publication. Use the development VM for compatible engineering checks.
   Deliver the demo release to the exact enrolled Test Unit through the
   applicable verification step or a scoped explicit assignment.
   On the physical stand, record one installation per release and use it
   for both integration and formal acceptance checks.
2. **Validate the cockpit on Test.** Verify the prepared DriverUI build,
   matched HAR design, and the Media-to-navigation transition. Exercise a
   short DriverUI pause to show the HAR instruments and opaque fallback.
   If the show includes a HAR candidate, observe that release's one
   installation on Test. Show preparation, Safe Stop, the DomM restart,
   first valid cluster frame, Safety Monitor health, and the AosCloud
   confirmation. Keep the IVI and CarPlay session visible.
3. **Validate both Health suppliers.** Confirm VDP profile V3, the live
   projection to DriverUI, and the compatible HAR design before assigning
   Brake Health V3 and Tire Health V1 separately. Run
   `BRAKE MANEUVER` and `TIRE MANEUVER` and show **Brake inspection
   recommended** and **Tire inspection recommended** in DriverUI on the
   physical cluster.
   Repeat with one recommendation expiring or clearing and verify the peer
   recommendation follows its own state. Record the observed versions, package
   digests, and the physical display result as evidence for OEM acceptance.
4. **Show independent VisionPilot delivery.** Confirm fresh RTSP video with
   matching vehicle context on the active Jetson. Update Assessment
   while retaining the accepted Perception version. Repeat the CARLA scene with
   a lead vehicle and inspect the fresh result matched to its camera frame in
   Driving Control. CARLA or the driver retains control of the vehicle. Use the
   VM for a preliminary run while Jetson qualification proceeds.

DriverUI draws non-safety maintenance recommendations in its transparent
cluster viewport. HAR retains the safety overlay, telltales, and opaque
fallback when DriverUI loses its heartbeat. Start with the existing
viewport. A geometry or fallback change that needs a new DomA build
is prepared as a matched design before the show. The release manifest
records compatible pairs and Safety Monitor evidence. Verify the card's pixels
separately from the monitor's checks.

Each Health service submits typed requests through KUKSA and VDP. The
Vehicle Gateway confirms the decision. An OEM-owned read-only projection
provides current decisions to DriverUI in DomA. If the selected
projection requires a DomM service APEX change, qualify its relation to
the HAR package and any shared transaction before rollout. Validate both
services, independent clear and expiry, and the DriverUI fallback on the
physical cluster.
[Functional specification][functional-spec] · [Brake and Tire advisory contract][advisory] · [Google Display Safety composition][google-driverui] · [Safety design toolchain][google-safety-design]

## Rehearse in-service rollout after SOP on Test

1. Restore SOP baseline behavior on the same Test Unit using the reset
   sequence below. Presenter confirms the Test Unit, both Node identities,
   the SOP baseline, and the fresh CARLA run. The example uses
   the base HAR design, VDP functional profile V2, and Brake Health functional
   profile V2. Tire Health starts unassigned.
2. The OEM authorizes the accepted in-service rehearsal release for
   Test. Reserve a separate higher-version release for any update repeated
   after baseline restoration. Complete its engineering checks and record its
   digest before assignment. Show the VDP update prepared while the
   simulated vehicle is moving.
   At Safe Stop, complete the required VDP update and any selected HAR update
   in the order accepted on Test. Verify the provider profile, DriverUI
   reader and build, compatible HAR design, physical cluster, and fresh
   AosCloud reports. Confirm the RTSP input and frame binding before
   starting a dependent Vision release.
3. Assign Brake Health V3 and Tire Health V1 after the platform and cluster
   prerequisites are confirmed. Run the two maneuvers and show the two
   recommendations in DriverUI on the cluster. Presenter records each service
   version and the DriverUI and HAR revisions used in the display check.
   A separate Vision Assessment
   rollout can follow once that scene is qualified on the physical stand.

[AosCloud deployment lifecycle][aos-items] · [CARLA source handover][source-handover] · [Pi HAR Safe Stop qualification][har-safe-stop]

## Restore Test between acts and shows

Keep the Test Unit ID, both Node registrations, credentials, and
SSD profiles. Restore the required baseline **behavior** through ordinary AosEdge
delivery. For a committed component update, prepare a signed successor that
implements the baseline behavior and satisfies the native version rules. Both
the SSD and the AosCloud installed-version record then advance to that successor.
The show uses successively higher release numbers. The release catalog and
the Test Unit retain their deployment history.
[AosCore rollback and recovery][aos-rollback] · [Google SDV Update Manager Commit][google-commit]

| Optional HAR cycle on Test | Starting baseline | Feature release | Baseline successor |
| --- | --- | --- | --- |
| Before-SOP act | v20 with the approved composition | v21 with a compatible HAR change | v22 with baseline behavior for the after-SOP act |
| After-SOP act | v22 with the approved composition | v23 with the compatible feature behavior | v24 with baseline behavior for the next show |

The HAR numbers illustrate forward restoration when HAR is updated during
the show. Every example requires compatibility with the prepared DriverUI.
The forward-update principle was verified on one provisioned Pi through
AosCloud with EU v11, US v12, and EU v13.
[Same-Unit HAR qualification][har-safe-stop]

1. **Clear both service decisions on Test.** Save the previous result and
   keep its CARLA source attached. While the services and VDP V3 are still
   active, issue each required **Reset Driver Advisory** and verify its
   correlated Gateway `CLEARED` result. Reconcile open Reset commands
   before changing service assignments. Record the reset alongside the
   outcomes for the previous run. [Test Reset contract][health-reset]
2. **Restore baseline software.** The release manager reconciles unfinished
   campaigns and pending updates. Confirm that verification and assignment
   reach only Test before publishing or assigning a baseline or candidate.
   Verify the Test Unit and both Nodes. Remove the Tire assignment and
   return Brake to baseline behavior before returning VDP to its baseline
   profile. Assign a specific
   baseline SOTA release where the tenant supports version selection. Otherwise
   deliver a higher-version SOTA build with baseline behavior through a targeted
   assignment. Restore VDP and any changed HAR release at Safe Stop. Use a
   HAR successor compatible with the prepared DriverUI. Restore CarPlay
   or Vision services if changed during the show, using
   their respective delivery methods. Confirm actual
   installation on each board and the corresponding AosCloud report.
3. **Prepare a fresh run.** Detach the previous CARLA source and start a new
   run with the fixed route, starting actor state, and condition stimuli.
   Scope backend and Presenter observations to that run. Verify that the
   DriverUI maintenance area
   starts clear on the compatible layout and that CarPlay can reconnect.
4. **Check readiness on Test.** Confirm the required baseline on both boards
   and in AosCloud. Check that Test has no pending feature update. Prepare
   and sign the next candidates ahead of time. Publish only when effective
   verification and service scopes match the intended step. If publication is
   staged in advance, prove that it cannot assign the feature early. Keep
   the Test profiles loaded.

A byte-for-byte restore to the same historical versions would require a
separately qualified reconciliation of SSD snapshots and AosCloud desired
state. The repeat-show procedure above uses the existing update path.

## Version ownership

The **OEM demo release manager** owns the version plan for each show. That
person reserves the package versions in a shared release manifest before
builds, checks them against the highest installed, published, and reserved
versions relevant to Test, and authorizes its exact cloud targets. The
component and service owners perform the increments in their build pipelines
and provide the signed artifacts. The demo operator selects the approved
releases and verifies the result.

| Owner | Version responsibility |
| --- | --- |
| **Cockpit component maintainer** | Increment the AosEdge `har` component version and the native APEX `versionCode` for each changed package. Record the design revision and digest. Allocate the native signed AAOS or Media build identity and the corresponding AosEdge version for a system OTA. |
| **CarPlay receiver maintainer** | Increment the `carplay` component version and the receiver APK `versionCode`. Record the mapping between them. |
| **OEM vehicle platform maintainer** | Increment the VDP package version. Record the functional profile independently. A newer baseline package can carry VDP V2 behavior. |
| **Brake, Tire, and Vision service owners** | Increment their own service package versions. Declare the required data and runtime profiles. Prepare a baseline-behavior successor when a new package is needed for reset. |

The release manifest records each component or service identity, role, package
version, native version where applicable, functional profile, artifact digest,
and permitted targets. It also identifies the baseline, feature, and reset
packages. Reserve AosCloud SemVer and native `versionCode` separately for
Android packages. Each changed package gets a distinct version. The
release manager verifies the exact approved artifact for each Test delivery.

## Qualification before a live show

Run two complete shows in succession with the same Test Unit. Cold-boot
both boards without external NFS and measure the time from the Lab
boot request to the first valid cluster frame and both Nodes being ready. Verify the
baseline and feature versions against AosCloud on each run, demonstrate both
recommendations on the physical cluster, and confirm that the second show
starts with no pending feature assignment. Qualify optional update paths
separately before adding them to the live sequence.

[guest-updates]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md>
[cockpit-evidence]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#paired-release-on-pi>
[vision-evidence]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-services-native-delivery.md#current-implementation-checkpoint
[advisory]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/README.md
[functional-spec]: hardware-stand-functional-specification.md#brake-and-tire-health-transitions
[source-handover]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-scenario-architecture-flows.md#af-x-source
[har-safe-stop]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-safe-stop.md>
[aos-rollback]: https://docs.aosedge.tech/docs/aos-core/deployment-flows/rollback-and-recovery
[google-commit]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager#commit
[runtime-plan]: hardware-stand-update-runtime-plan.md
[rtsp]: rtsp_camera.md
[jetson-gpu]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/tensorrt-cloud-smoke/result.json>
[aos-unit]: https://docs.aosedge.tech/docs/aos-cloud/entities/unit
[aos-items]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
[google-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[google-safety-design]: https://source.android.com/docs/automotive/sdv/display-safety/toolchain
[health-reset]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md
