<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AosEdge hardware stand implementation plan

The acceptance run consists of two consecutive shows on one enrolled
AosCloud **Test** Unit. Each show includes before-SOP integration and
acceptance, then an after-SOP in-service rehearsal on the same Unit.
The Pi and Jetson boot their Test profiles from local NVMe and keep both
Node registrations. Between acts and shows, AosEdge restores baseline
behavior through prepared releases. Production rollout is deferred.
[Demo scenarios and operating model][scenarios]

## Starting evidence

| Area | Ready to reuse | Remaining work |
| --- | --- | --- |
| Pi cockpit and HAR | DriverUI and HAR rendered together on the physical cluster. Pi Test received HAR through AosCloud, waited for Safe Stop, and restarted only DomM. A later run delivered a renderer and a DomM service APEX in one HAR release. The EU v11 → US v12 → EU v13 run restored the previous behavior with a newer version on the same Unit. [Safe Stop result][har-safe-stop] · [Paired APEX result][paired-apex] | Boot this cockpit from local NVMe. Verify DriverUI recovery, CarPlay, and actual cluster output after each update on that profile. |
| Pi and Jetson storage | Pi Lab has persistent guest and Factory disks. Jetson has preserved its Secondary registration across an NFS-root reboot. A Jetson NVMe image passed static validation. [Pi Factory storage][pi-factory] · [Jetson reboot][jetson-reboot] · [Jetson NVMe image][jetson-nvme] | Prove local NVMe boot and persistence on both Test profiles. |
| VDP and Vehicle Health | The reference demo delivers VDP and the Brake and Tire services through AosEdge. It has repeatable CARLA maneuvers and a typed, expiring Vehicle Gateway advisory status. [Reference workflow][reference-workflow] · [Advisory contract][advisory] | Qualify VDP and both managed Health services in Pi DomD. Show confirmed status through DriverUI in DomA on the physical cluster. |
| RTSP and VisionPilot | RTSP/TCP carried CARLA frames to Jetson. Independent Perception and Assessment updates ran in the Vision VM. [RTSP evidence][rtsp] · [Vision VM results][vision-vm] · [Jetson GPU smoke test][jetson-smoke] | Integrate and qualify RTSP input, selected-run frame binding, and GPU Perception with frame-matched results before and after an Assessment update on SSD. |
| AosCloud repeatability | The current Test workflow provides release preparation, scoped delivery, and installed-state reporting. [Reference workflow][reference-workflow] | Qualify targeted delivery and baseline restoration on the same Test Unit, including service version selection and automatic verification scope. |

## 1. Freeze the demo baseline and release sequence

**Owners** · OEM demo release manager and Lab lead.

- Record the Test Unit ID, expected Pi and Jetson Node IDs, and approved
  Test recipient scope. Complete any missing one-time enrollment before
  locking those identities for the two-show run.
- Record the starting software for each role. Use the base HAR design, VDP
  functional profile V2, and Brake Health functional profile V2 for the SOP
  baseline. Start with Tire Health absent. Record the installed AAOS,
  DriverUI, SDV Media OS, CarPlay, and Vision versions and the approved
  RTSP profile.
  Prepare DriverUI with the Vehicle Health card, then pin both guest OS
  builds and compatible cluster layout for the next show. If a HAR update
  runs live, qualify the same DomA build with every HAR release in the sequence.
  Include CarPlay OTA only after its bench qualification.
  [Runtime plan][runtime-plan]
- Plan the ordered release sets for each show. Start with the approved
  baseline, deliver the before-SOP candidate, restore SOP baseline behavior,
  and deliver the after-SOP rehearsal candidate. Restore baseline behavior
  again before show two. Allocate higher release and native versions for
  every repeated live update that requires them. Reuse the approved
  behavior and prepare only the payloads that change in each act.
  [Test release matrix][release-matrix]
- Reserve actual versions above the relevant installed, published, and
  reserved versions. Component owners increment the AosCloud package
  version and the native version where applicable. Service owners increment
  their own package versions. The release manager owns the manifest and
  publication order. Record the exact approved digest for each Test
  delivery as well as the functional profile that it demonstrates.
- Allocate bring-up and reset rehearsal versions ahead of the two-show
  release sequence. After those checks, confirm that the starting baseline
  is eligible to install over the last engineering release on Test.

**Exit evidence** · One manifest records target identities, initial and
expected versions, native versions, functional profiles, design revisions,
artifact digests, and assignment order. Record each digest after the
corresponding build and verify it before assignment.

## 2. Boot both Test nodes from local NVMe

**Owners** · Pi cockpit, Jetson platform, and Lab maintainers.

1. Bring up the Test profile on each board from NVMe. On the Pi, move the signed
   DomD boot path, Factory storage, and both Xen guest disks to local storage.
   On Jetson, verify the SSD image with the board firmware, AosCore state, and
   GPU libraries. Preserve the known-good boot profiles while qualifying
   cold boot with the external TFTP and NFS servers disabled. HAR APEX
   transfer can use the existing read-only link inside the Pi.
2. Verify that each Test profile mounts its expected writable storage and
   that both boards report under Test. Check local free space for the
   largest staged update and its recovery path.
3. Exercise cold boot and restart through Lab. Reattach CARLA after both
   Node identities and the Test Unit match. Measure from boot request to
   the first valid cluster frame and both Nodes being ready. Exercise a
   late Jetson and verify that the combined walkthrough waits for it.

**Exit evidence** · A cold-boot receipt for each Test profile, working
cluster and CarPlay, and the expected persistent SSD and AosCloud state
for both Nodes. Use measured boot and recovery times to set the show pause.

## 3. Prove targeted updates and baseline restoration on Test

**Owners** · OEM release manager, AosCloud integration owner, and VDP and
cockpit maintainers. Start on the qualified SSD Test profile from step 2.

1. Reuse the working HAR delivery and Safe Stop path. Run a native update and
   a higher-version baseline successor on the same enrolled Test Unit.
   Confirm each APEX version, DomM restart, cluster health, and final installed
   version in AosCloud. Verify that the Pi Main Node and AAOS guest retain
   their sessions during the HAR restart. Check DriverUI rediscovery and live
   CarPlay with the installed configuration.
2. Prove a VDP version-only update on the Pi. Then prove a move to functional
   V3 and a higher-package-version return to V2 behavior. Check the active VDP
   slot, fresh Gateway inputs, and cloud-reported version at each step.
3. Verify the SOTA controls in the actual demo tenant. Establish exact recipient
   scoping for first assignment, update, removal, and return to baseline.
   Capture whether the tenant can explicitly select an earlier service version.
   Use a signed baseline-behavior successor where selection is unavailable.
   Prove the effective recipients before publication. For the release
   used in the show, both verification batches and explicit assignments
   must target only Test. Confirm that no feature release becomes
   effective before its scheduled step. [AosCloud delivery rules][aos-items]

**Exit evidence** · Keep the Test Unit and Node IDs across the entire
update and reset cycle. Record local and cloud versions, the effective
recipients, and a clean end state with no pending feature assignment.

## 4. Complete the Health cluster and VisionPilot paths

**Owners** · OEM vehicle platform team, cockpit maintainer, Brake and Tire
suppliers, and Vision and Jetson maintainers. Develop the Health display and
Vision payloads in parallel with steps 2 and 3. Use the qualified SSD and
AosCloud paths for final acceptance.

### Vehicle Health

1. Bring up each Health service independently in Pi DomD. Verify the
   managed runtime inputs and exact local KUKSA, VDP, and backend access.
   Using VDP V3 on the Pi, trace the Brake
   and Tire maneuvers through the service and Vehicle Gateway. Correlate each
   assessment and confirmed advisory with its service release and CARLA run.
2. Implement the OEM-owned, read-only projection of the confirmed advisory
   into DomA. Carry the recommendation type, decision identity, source
   freshness, and expiry for the active Unit and run. Start with an
   authorized OEM VSIDL interface on the existing vehicle-data link.
   Qualify any DomM relay, authorization changes, and packaging on the
   selected image. Keep this interface separate from the HAR heartbeat.
3. Add the card to DriverUI before freezing the signed DomA build. Fit it
   inside the existing transparent viewport alongside Media or navigation.
   If the design needs new HAR geometry or fallback, prepare a matched
   DomA design and signed HAR APEX before the show. Validate protected
   telltale regions and Safety Monitor configuration against the pinned
   DomA build and each live HAR release, including baseline restoration.
   A live AAOS OTA has its own milestone.
   [Google cluster composition][google-driverui] · [Safety design toolchain][google-safety-design]
4. On physical Test, observe both **Brake inspection recommended** and
   **Tire inspection recommended** in DriverUI. Verify concurrent
   Media or navigation, independent expiry and clear, and a new run with
   no stale recommendation. Interrupt DriverUI and verify HAR instruments
   and fallback with the card hidden. On recovery, show fresh valid
   recommendations. Verify Safety Monitor health separately and check
   CarPlay continuity if HAR delivery is part of the run.

### VisionPilot

1. Qualify RTSP video and the exact-frame association on Jetson.
   Prove the selected CARLA feed on the Jetson Secondary while the
   Pi maintains telemetry for the same Unit. Verify placement and GPU
   execution under the actual Perception identity, with Assessment on the
   CPU. [RTSP bench and metadata boundaries][rtsp]
2. Use the repeatable lead-vehicle scene to prove that the camera frame and
   displayed result match. Update Assessment through AosEdge and verify that
   Perception retains its release and that fresh matched output returns.
   Record the start/recovery time and GPU execution evidence.

**Exit evidence** · Physical cluster captures tied to both Health maneuvers,
their producing releases, and the DriverUI and HAR design pair. A second
receipt shows independent Vision delivery and fresh output on SSD-booted Jetson. VM runs
remain useful for development. CarPlay OTA can enter the next show
after its qualification. Media OS OTA is an
engineering track. AAOS OTA is deferred. [Runtime plan][runtime-plan]

## 5. Prepare and rehearse the Test reset

**Owners** · Lab and demo operators, with OEM release authority and functional
service owners.

Reconcile the Test rollout and keep the CARLA source attached. While
both services and VDP V3 are active, issue each required service Reset,
observe its correlated Gateway `CLEARED`, and reconcile pending Reset
commands. Then remove Tire's assignment and restore Brake baseline
behavior before returning VDP to functional V2. Install the newer VDP
baseline at Safe Stop and restore any changed HAR release with a
successor compatible with the prepared DriverUI. Restore any CarPlay
or Vision Assessment baseline behavior changed in the
act. Detach the old CARLA source, attach a fresh run to the same Test
Unit, and scope Presenter and backend results to that run. Confirm
initial behavior and actual versions in local readback and AosCloud.
Keep the next feature releases out of effective
assignments until their show steps. Include the automatic verification
trigger when deciding when to publish.
[Test Reset contract][health-reset]

**Exit evidence** · A Test reset receipt lists the confirmed service
clears, prior and new CARLA run identities, unchanged Unit and Node
registrations, baseline versions, and desired, pending, and installed
state. The cluster shows the compatible composition with a clear DriverUI
maintenance area. Rehearse the procedure on engineering releases,
then repeat it between the two acts and between shows.

## 6. Run both shows back to back

**Owners** · Demo operator runs the sequence. OEM release manager authorizes
the targets. Lab records the results.

| Pass | Required result |
| --- | --- |
| Show 1 · Before SOP on Test | Boot the starting baseline from SSD. Observe scoped AosEdge delivery and record integration and acceptance results against one installation. Validate Brake and Tire on the cluster and independent Vision Assessment delivery. |
| Show 1 · After SOP on Test | Execute step 5 and confirm the SOP baseline. Assign the approved rehearsal releases to Test. Observe Safe Stop, installation, and both cluster recommendations. |
| Between shows | Execute step 5. Verify the next baseline on SSD and in AosCloud and confirm the Test Unit and both Node registrations. |
| Show 2 · Both acts on Test | Repeat both acts with the next ordered releases. Rerun the same maneuvers on fresh CARLA runs and collect independent evidence. |

Execute the acceptance sequence as one Lab rehearsal with an explicit
reset on Test between acts and an OEM release decision at each delivery step. Record
Unit and Node IDs, observed versions and design revisions, artifact digests,
cloud assignment and installation receipts, boot and recovery times, and
cluster captures for each maneuver. Pause the sequence on an unexpected
identity, baseline mismatch, or unresolved update. A pass requires both
shows to complete, both Test profiles to boot locally throughout, and
every reset to converge on the approved baseline for the same Test Unit.

[scenarios]: hardware-stand-demo-scenarios.md
[release-matrix]: hardware-stand-test-release-matrix.md
[har-safe-stop]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-safe-stop.md#pi-5-d0-result-on-2026-11-20>
[paired-apex]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#paired-release-on-pi>
[pi-factory]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/aosedge-domd-factory-preprovision.md>
[jetson-reboot]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/aos-secondary/20261121T043318Z-166b709f/boot-unit-fix/result.json>
[jetson-nvme]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/builds/nfs-development-direction.json>
[reference-workflow]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/operations/current-demo-workflow.md
[advisory]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/README.md
[health-reset]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md
[vision-vm]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-services-native-delivery.md#completed-native-gates-on-the-retained-m4-vision-vm
[jetson-smoke]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/tensorrt-cloud-smoke/result.json>
[runtime-plan]: hardware-stand-update-runtime-plan.md
[rtsp]: rtsp_camera.md
[aos-items]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
[google-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[google-safety-design]: https://source.android.com/docs/automotive/sdv/display-safety/toolchain
