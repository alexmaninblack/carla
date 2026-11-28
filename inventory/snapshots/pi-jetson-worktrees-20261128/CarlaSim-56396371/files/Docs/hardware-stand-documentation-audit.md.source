<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Hardware stand documentation audit

22 November 2026

This review compared the stand documents with public platform references
and retained bench evidence. It originally assessed a two-Unit show with
Health services on Jetson. The decisions below replace that scope in
the rehearsal documents.

## Accepted decisions

- Run Brake Health and Tire Health as separate managed services in Pi
  DomD using local KUKSA and VDP. Jetson hosts VisionPilot and uses
  CARLA video over RTSP. [RTSP bench evidence][rtsp]
- Complete the Test-only advisory Reset while the services, VDP V3,
  and the current CARLA source are active. Confirm the correlated Gateway
  `CLEARED` results before restoring baseline software.
- Keep DomA pinned during the show. A live HAR update must work with
  the same DomA build at the starting, candidate, and restored versions.
  Prepare changes requiring a new DomA build as a matched pair before
  the show.
- Run both acts on one enrolled Test Unit and defer Production rollout.
  Check the exact Test-only recipients before uploading. Restore baseline
  behavior between acts and use approved higher-version releases when
  repeating an update on the same Unit.

[Current scenarios][scenarios] · [Current rehearsal plan][rehearsal]

## Original findings and their disposition

### Brake and Tire placement and data authority

The former Jetson placement conflicted with the Pi-based Presenter
prototype and left a cross-node broker and credential contract open.
The revised target keeps both services in Pi DomD. Qualification checks
the managed instance identity, local runtime inputs, trust, exact
read and own-service write grants, and authorized VDP-to-Gateway
delivery. DriverUI on the cluster is the selected display. The early
AAOS Home design remains historical.
[Target placement][functional] · [DriverUI packet][driverui] · [Early Health design][old-health] · [Presenter object model][presenter-flows] · [Service runtime inputs][runtime-inputs] · [AosCore placement][aos-placement]

### Reset order and Production scope

The previous repeat-show scenario removed Tire and restored the VDP V2 baseline
before resetting the scenario. The accepted **Reset Driver Advisory**
requires the active producer to poll a bound command and return a
correlated Gateway `CLEARED` result. The contract scopes the command
to Test. Gateway handover clears the active advisory view. It does not
prove that a service estimator or pending Reset command was cleared.

On Test, complete the service Reset and read back the matching
`CLEARED` while the affected release, VDP V3, and source are still
active. Reconcile pending commands, then remove Tire and restore the
baseline software before detaching the run. The revised rehearsal
applies this Test procedure between acts and shows. Keep SSD state,
effective desired and pending assignments, fresh installed reports,
and run-scoped service state in the restoration receipt.
[Reset scenario][scenarios] · [Rehearsal plan][rehearsal] · [Readiness and Reset contract][reset-contract] · [Exclusive source assignment][source-assignment] · [AosCore desired state][aos-desired]

### A fixed DomA build and optional live HAR update

The show pins DomA and can demonstrate a qualified HAR APEX activation.
Earlier descriptions allowed a HAR change that required a matched new DomA
design. Google Update Manager operates within a VM. A paired HAR and
relay APEX transaction in DomM offers no shared activation boundary
with DomA.

For the live step, qualify the pinned DomA build against the starting
HAR, candidate HAR, and higher-version baseline successor. Use compatible
design and data interfaces across the sequence. A change that requires
a different DomA build belongs in a pre-show paired baseline, or in a
separate later engineering track. Repeat the physical composition,
heartbeat fallback, safety pixel checks, and advisory freshness checks
after every applicable activation.
[Scenario and optional HAR update][scenarios] · [Runtime plan][runtime-plan] · [Pi paired APEX evidence][paired-apex] · [Google DriverUI][google-driverui] · [Google Update Manager][google-updater] · [SDV system update compatibility][google-ab]

### AosCloud verification and Test targeting

The scenario already calls for checking effective recipients and
preserving exact digests. The manual assignment language can still
imply that upload is inert. The documented pipeline can send desired
state to verification Unit Sets before manual campaign approval. A
Unit can act on desired state after it reconnects. The interface for
choosing a specific prior SOTA release is still a deployed-tenant check.

Verify that Test is the only effective recipient before each upload and
record whether the verification step or an explicit scoped assignment
delivers to Test. When integration and acceptance share one physical
Test Unit, count one install and two acceptance checks. Keep the next
act's feature releases out of Test desired and pending state until
their scheduled step. Treat provider-first ordering
and the service-to-VDP profile requirement as OEM release checks and
native readiness evidence until the deployed tenant proves native
admission for that relationship.
[Scenario release steps][scenarios] · [AosCloud verification and campaigns][aos-deploy] · [Active VDP compatibility contract][active-vdp]

## Terminology and evidence corrections

| Area | Finding and correction |
| --- | --- |
| AosEdge runtimes and firmware terminology | AosCloud classifies VDP and the prepared guest delivery adapters as OEM component targets in this design. Brake, Tire, Perception and Assessment are managed OCI services. The Pi proof uses its pinned Service Manager component-runtime registration and native readback. Identify this as the stand's implementation. The public general FOTA flow uses registered Update Managers, and the Google guest updater is a separate native owner. Record component codename, node target, runtime ID/type, and native payload separately. [Runtime plan][runtime-plan] · [Pi component inventory][pi-inventory] · [AosCore deployment flows][aos-flows] |
| SDV Media and AAOS inventory | The runtime plan says to reuse the `sdv-media` identity. The retained Pi records exercise the HAR mapping, while the Media and AAOS codenames describe intended component bindings. State that the registration pattern is reused and verify each actual codename and runtime mapping. Keep the next show's OS images pinned, with Media OTA as an engineering track and AAOS OTA deferred. Treat AAOS A/B mode as product-specific in the older Presenter map. [Runtime plan][runtime-plan] · [Pi inventory evidence][pi-inventory] · [Pi guest update constraints][guest-constraints] · [Media packet][media] · [Presenter map][presenter-map] |
| Media recovery and Android versions | The proposed Media `SystemUpdatePayload`, boot-slot integration, and pre-Commit verification follow Google. Make the post-activation recovery check explicit. After native Rollback at `ACTIVATE_POST_REBOOT_COMPLETE`, restart DomM again and verify `READY`, the restored slot, and the cluster before releasing the hold or confirming recovery. For a committed baseline-behavior successor, qualify OTA metadata and AVB rollback indices along with the AosCloud version. The installed product's Verified Boot and SELinux evidence are relevant to any production claim. [Media packet][media] · [Google Update Manager rollback][google-rollback] · [Android Verified Boot][google-avb] · [Pi guest update constraints][guest-constraints] |
| CarPlay installer | The proposed normal APK `PackageInstaller` session follows the Android app update mechanism. CarPlay version 21 demonstrates receiver behavior and its retained installation path. Keep the AosCloud-to-DomA installer and unattended installation as bench gates. If Android requests consent after Commit, explicitly validate wait, expiration, or supported cancellation and reconciliation before releasing the operation's hold or allowing motion. An OEM Safe Stop does not provide Android installation authority. [CarPlay packet][carplay] · [Package Installer policy][android-installer] · [Pi receiver evidence][carplay-evidence] |
| Presenter evidence age | The November 19 mockups correctly label their interactions as simulated, but the maps also describe HAR activation as open. That statement belongs to the November 18 read-only evidence. Later Pi runs demonstrated HAR cloud activation and a paired APEX update. Mark evidence by date and profile. Treat the mockup interactions and dependency editor as simulated until the native path is qualified. [Presenter map][presenter-map] · [Presenter flows][presenter-flows] · [Usability review][presenter-review] · [Early action plan][old-action] · [Pi paired APEX evidence][paired-apex] |

## Aligned boundaries and open bench evidence

- DriverUI in DomA draws general maintenance content. HAR and Safety
  Monitor in DomM keep their configured safety roles. The proposal uses
  an OEM VSIDL protobuf message and Data Tunnel topic with exact publisher
  and subscriber permissions. The current Pi evidence establishes the
  reference composition and an existing vehicle-data route. The OEM
  Health topic, pinned DomA binding, and safe rendering are separate
  bench gates. [DriverUI packet][driverui] · [Google DriverUI][google-driverui] · [Google VSIDL architecture][google-vsidl] · [Google SDV permissions][google-comms] · [Safety design toolchain][google-safety]
- Gateway owns the confirmed lease. A v1 status can carry an earlier
  active recommendation alongside a newer request event. The proposed
  read-only projection supplies active identity and application time in
  one value without changing the strict v1 dashboard schema. Live
  readback confirmed empty fields in the installed stand's starting
  state. The populated recommendation check remains deferred.
  [Gateway contract and readback][gateway]
- RTSP replaces the earlier Jetson Camera Access proposal. Perception and
  Assessment remain independent managed services. Local Jetson SSD boot
  and the integrated link among RTSP frames, controller context, and
  matched results still require hardware evidence.
  [RTSP bench evidence][rtsp] · [Historical Camera Access packet][camera] · [AosCore shared-resource placement][aos-placement]
- The repeat-show design preserves one Test Unit and both Node identities and
  advances committed component versions to recover baseline behavior.
  Native pre-commit rollback, a higher-version restoration, and cloud
  convergence are distinct observable operations. The current documents
  describe target acceptance, with no receipt yet for two consecutive
  shows from the same SSD profiles. [Scenario and baseline procedure][scenarios] · [Rehearsal plan][rehearsal] · [AosCore rollback and recovery][aos-recovery]

[scenarios]: hardware-stand-demo-scenarios.md
[rehearsal]: hardware-stand-demo-implementation-plan.md
[functional]: hardware-stand-functional-specification.md
[runtime-plan]: hardware-stand-update-runtime-plan.md
[carplay]: hardware-stand-carplay-ota-work-packet.md
[camera]: hardware-stand-camera-access-jetson-work-packet.md
[rtsp]: rtsp_camera.md
[media]: hardware-stand-sdv-media-ota-work-packet.md
[driverui]: hardware-stand-driverui-vehicle-health-work-packet.md
[gateway]: hardware-stand-gateway-active-advisory-contract.md
[presenter-map]: hardware-stand-presenter-raspberry-pi.md
[presenter-flows]: hardware-stand-presenter-ui-flows.md#object-model
[presenter-review]: hardware-stand-presenter-usability-review.md
[old-health]: hardware-stand-vdp-health-design.md
[old-action]: hardware-stand-vdp-health-action-plan.md
[runtime-inputs]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-control-service-inputs.md
[active-vdp]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/service-runtime-inputs/active-vdp-capability-amendment.md
[reset-contract]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md#fixed-backend-command-protocol
[source-assignment]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/exclusive-live-source-assignment/README.md
[pi-inventory]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-cockpit-component-inventory-20261118.md
[paired-apex]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#paired-release-on-pi
[guest-constraints]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/google-sdv-guest-updates-20261118.md
[carplay-evidence]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/carplay-driverui-release.md
[aos-placement]: https://docs.aosedge.tech/docs/aos-core/service-lifecycle/scheduling-and-placement#stage-3-shared-resource-availability
[aos-desired]: https://docs.aosedge.tech/docs/aos-core/service-lifecycle/desired-state-model
[aos-deploy]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
[aos-flows]: https://docs.aosedge.tech/docs/aos-core/deployment-flows/
[aos-recovery]: https://docs.aosedge.tech/docs/aos-core/deployment-flows/rollback-and-recovery
[google-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[google-updater]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
[google-rollback]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager#rollback
[google-ab]: https://source.android.com/docs/automotive/sdv/workstreams/core/system-updates
[google-avb]: https://source.android.com/docs/security/features/verifiedboot/boot-flow#flow_for_ab_devices
[android-installer]: https://developer.android.com/reference/android/content/pm/PackageInstaller.SessionParams#setRequireUserAction(int)
[google-vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/define-service-arch
[google-comms]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
[google-safety]: https://source.android.com/docs/automotive/sdv/display-safety/toolchain
