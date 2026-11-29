<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AosEdge hardware stand functional specification

## Fully equipped vehicle

The target demonstration opens on a vehicle with the complete feature set
running.
The center display shows AAOS and wireless CarPlay. The instrument cluster
combines HAR instruments and telltales with DriverUI media or navigation
and maintenance recommendations. Brake Health and Tire Health in Pi DomD
assess the same simulated vehicle that VisionPilot on Jetson observes
through its front camera. The
operator can drive a route, start Apple Maps, show a VisionPilot result,
trigger both maintenance recommendations, and inspect the installed software
behind each result without changing the vehicle configuration.

One persistent AosCloud Test Unit represents the physical pair. The
before-SOP integration act and the after-SOP in-service rehearsal each
reach the complete configuration through AosEdge on Test. Each act uses
a compatible release set, with forward baseline restoration between
acts. Production rollout is deferred.
[Delivery scenarios][scenarios] · [Implementation plan][implementation-plan]

The software table describes the target architecture. The next show
uses pinned AAOS and SDV Media OS builds. The existing HAR APEX path is
available for a separately qualified HAR update. CarPlay APK or Camera
Access OTA can enter the show after hardware qualification. [Runtime plan][runtime-plan]

## Vehicle and operator views

| Surface or node | Behavior in the complete configuration |
| --- | --- |
| **Pi 5, DomA** | AAOS provides the native center-display experience and the CarPlay receiver. DriverUI renders media, navigation, and the OEM Vehicle Health card on the instrument cluster. |
| **Pi 5, DomM** | Google SDV Media receives vehicle signals. HAR renders the instruments and telltales and controls the transparency and fallback for the DriverUI viewport. Safety Monitor checks its configured safety-relevant elements. |
| **Pi 5, DomD** | AosCore Main Node receives software and reports inventory. VDP and KUKSA provide the vehicle-data contracts. Brake Health and Tire Health run as separate managed services. Component runtimes hand packages to the authorized owners in DomA and DomM. |
| **Jetson Orin Nano** | AosCore Secondary Node runs Vision Perception on the GPU and Vision Assessment on the CPU. Perception receives CARLA video over RTSP. Each service has its own release, readiness, and deployment history. |
| **M4 and Driving Control** | CARLA and the Vehicle Gateway supply motion, telemetry, and camera frames. Driving Control owns the operator's drive modes and Safe Stop. Its Vision view shows the frame and the matching assessment. |
| **Presenter and AosCloud** | Presenter shows the active Unit, both nodes, installed and target versions, dependencies, deployment progress, and functional evidence. AosCloud owns assignments, approval and delivery records, and reported software state. |

Both boards boot their Test profiles locally from NVMe. The Test Unit
and both Nodes retain their registrations and persistent state. CARLA
attaches a fresh run for each act. The operator can see Test and the run
that produced the observations.
[Cockpit architecture][cockpit-map] · [Jetson architecture][vision-topology]

## Vehicle operating transitions

| Trigger | System response |
| --- | --- |
| Test boots | Presenter shows both expected Nodes and startup progress. It marks the vehicle ready when both Nodes match Test, the required software is active, and a fresh CARLA run is attached. |
| The operator selects Manual or Autopilot | Control passes to the selected driver or CARLA controller. A free-drive handover can stay in place. Leaving a brake-event scene for free-drive Autopilot clears that scene and starts from the defined free-drive state. |
| The operator starts a Brake, Tire, or Vision scene | Driving Control sets up the selected scene and starts a new attempt. Captures, camera overlays, assessments, and recommendations are bound to their originating run. |
| The operator requests Safe Stop | The vehicle stops and the controller confirms the stable condition. The current scene and its results remain available. Driving resumes after an explicit mode selection. |
| The operator starts the next act or show | Clear required advisory state and restore the baseline on Test. Detach the prior CARLA source and attach a fresh run to the same Unit. Presenter tracks baseline readiness and the new run. |
| The Unit loses its AosCloud connection | Show the last cloud report with its age. Local features continue with valid in-vehicle inputs while their services remain eligible to run under the configured offline policy. Show unavailability when an applicable service offline TTL expires. Reconcile in-flight updates when the Unit reconnects. |

[Drive modes and scene resets][drive-control] · [Exclusive CARLA handover][source-handover] · [AosCore offline TTL][aos-offline-ttl]

## Cockpit and cluster transitions

| Trigger | Driver-visible result |
| --- | --- |
| Vehicle starts | AAOS Home becomes available. HAR shows the instruments as fresh vehicle data arrives. DriverUI adds its media region once the Android layer and HAR heartbeat are ready. |
| A saved iPhone connects | CarPlay opens on the center display after the session produces fresh frames. With media playing, the cluster shows the current DriverUI media view. Returning to AAOS Home keeps the active phone session available. The driver can reopen it from Home. |
| The driver selects a different saved phone | The cockpit confirms the selection, ends the old session, and opens the selected session after fresh frames arrive. The Android region follows the new media or navigation owner. |
| An Apple Maps route starts | DriverUI shows the admitted Apple Maps surface and keeps any valid maintenance card visible in its own area. The center display keeps the CarPlay session. HAR continues to render instruments and telltales. |
| The route ends or loses navigation focus | The navigation region returns to the DriverUI media view. If the projected session is lost, the center display returns to AAOS Home. A recovered eligible phone can reopen CarPlay once fresh frames return. |
| DriverUI pauses or loses its heartbeat | HAR makes the DriverUI region opaque and displays its fallback while continuing instruments and telltales. DriverUI content, including maintenance messages, returns after heartbeat recovery and fresh advisory status. |
| HAR or its display path stops | The cluster is marked unavailable and the walkthrough pauses. After recovery, current instruments and valid content return. |
| Vehicle data becomes unavailable | The affected readings follow their unavailable behavior. On recovery, current readings return. Safe Stop uses fresh controller evidence even when the cluster displays a stationary indication. |

The center display carries phone and infotainment interactions. An approved
AAOS navigation app can also occupy the DriverUI navigation region when it
owns navigation focus. The cluster keeps instruments, DriverUI content, and
maintenance recommendations in their assigned areas. A DriverUI media-to-map
transition leaves a valid Brake or Tire recommendation visible.
[DriverUI on Pi][driverui] · [CarPlay dual-display behavior][carplay] · [AAOS interaction design][cockpit-ux]

## Brake and Tire Health transitions

Brake and Tire run in Pi DomD. They consume the compatible VDP signal
profile, maintain independent assessments, and submit typed requests
through local KUKSA and VDP.
The Vehicle Gateway remains authoritative for the confirmed decision,
expiry, and clear. An OEM-owned, read-only projection delivers the
decision type, identity, source time, validity, and expiry to DriverUI
in DomA for the active Unit and run. Qualify a typed OEM interface over
the existing vehicle-data link. An authorized SDV Comms interface
defined in VSIDL is the preferred candidate. Keep the maintenance data
path distinct from DriverUI's heartbeat and document exchange with HAR.
[Typed advisory contract][health-contract] · [Google VSIDL overview][google-vsidl] · [SDV communications authorization][google-comms-auth]

DriverUI renders the approved labels in a dedicated area inside its
viewport, alongside media or navigation. This follows Google's reference
split for general and safety-relevant cluster content. Both decisions can
be visible when current. Keep the first card within the existing
transparent viewport and preserve one shared design revision for the
next show. If a layout change needs a different HAR transparency mask,
viewport, or fallback, prepare a matched DriverUI and HAR design.
For a live HAR update, qualify the pinned DomA with the starting,
candidate, and restoration HAR releases. A composition that requires
a new DomA build is prepared as a pair before the show. Check the
approved telltale pixels and regenerate or review Safety Monitor
artifacts if affected.
Validate the maintenance card separately on the physical cluster.
[Google DriverUI composition][google-driverui] · [Safety design toolchain][google-safety-design] · [Current shared design][driverui]

| Event | Cluster result | Operator evidence |
| --- | --- | --- |
| Both services become ready | The maintenance area starts clear. | Presenter shows each service's installed version and readiness. |
| The Brake maneuver produces a confirmed recommendation | **Brake inspection recommended** appears. | The Brake assessment, Gateway decision, and originating service release are correlated to the run. |
| The Tire maneuver produces a confirmed recommendation | **Tire inspection recommended** appears. An active Brake recommendation can remain alongside it. | Tire has its own assessment, Gateway decision, and release. |
| A subsequent Tire assessment recommends replacement | **Tire replacement recommended** replaces the Tire inspection message once the Gateway confirms the new decision. | Presenter shows the estimated condition band and the new decision for the same Tire service. |
| One decision is cleared or expires | Only the corresponding recommendation disappears. | Presenter distinguishes expiry from a confirmed service reset. |
| A service or its data source becomes unavailable | DriverUI removes the affected recommendation when its displayed status becomes stale or expires. | The affected service shows unavailable input or an unavailable result. The other service retains its own state. |
| The functional backend becomes unreachable | Local analysis and valid cluster recommendations continue while vehicle inputs and the local advisory path are available. | Presenter shows delayed backend evidence. Bounded retained results synchronize when connectivity returns. |

A Brake or Tire reset is scoped to one service on Test. The operator
sees completion after the correlated Gateway clear while the services,
VDP V3, and current source are active. Complete the required resets
before restoring the baseline. An earlier run's recommendation cannot
appear in a new run.
[Readiness and reset contract][health-reset] · [Offline behavior][offline]

## VisionPilot transitions

Jetson receives the selected CARLA front-camera video over RTSP. The
Pi retains its telemetry binding for the same Unit and run. Qualify
frame identity, calibration, and controller-context mapping separately
from RTSP video timestamps.
Perception runs on the Jetson GPU. Assessment consumes the matching perception
and vehicle context and returns a result for the same source generation and
frame. Driving Control shows the camera, predicted vehicle path, lead-vehicle
distance and relative speed, and shadow steering and acceleration estimates
when the corresponding outputs are valid. A deterministic lead-vehicle scene
makes the change in output visible.

| Event | Result |
| --- | --- |
| Source connects and both services are ready | Show the live, frame-matched VisionPilot result with the active Perception and Assessment versions. |
| The leading vehicle approaches or changes position | The annotations and assessment change on the corresponding frames. |
| Assessment is replaced through AosEdge | The view indicates that a fresh result is pending. Perception retains its running version. Matched results resume after the new Assessment is ready. |
| Frames, context, or results become stale or mismatched | Clear affected annotations and show the unavailable state. Resume with the first valid matched result from the active source. |

VisionPilot operates in shadow mode. Driving commands come from the operator
or the selected CARLA scenario. The target tracks the active model and runtime
identities with Perception. The separately considered VisionPilot capabilities
are independent model and runtime layer delivery, closed-loop driving in
CARLA, and radar fusion. Those capabilities need a scope decision for this
demonstration. [Vision display contract][vision-display] · [Vision service boundary][vision-services] · [Vision roadmap][vision-roadmap] · [RTSP transport][rtsp]

## Software delivery and visible state

The OEM owns the vehicle architecture, compatible release set, and rollout
authorization. OEM teams and cockpit contractors prepare component packages.
Service Providers publish independent Brake, Tire, and Vision releases.
The operator can select each component in Presenter and see the target
node, locally installed version, cloud-reported version, available release,
and required platform or runtime profile. Presenter shows local activation
and cloud confirmation as distinct observations. Functional acceptance
follows the driver-visible or service result.

| Software item | Native installation and visible check |
| --- | --- |
| **AAOS and DriverUI** | The `aaos` component installs a signed system OTA in DomA. Verify the booted build, center display, and DriverUI composition. |
| **CarPlay** | The `carplay` component installs a signed APK in DomA. Verify the package version, receiver readiness, and session reconnection. |
| **SDV Media** | The `sdv-media` component installs a system update in DomM. Verify the booted Media build, vehicle-data path, and cluster. |
| **HAR and design** | The `har` component installs its signed APEX through Google SDV Update Manager. A compatible DomM service APEX can travel in the same transaction. Verify the active native versions, design, Safety Monitor, and first valid cluster frame. |
| **VDP** | Its component runtime activates the signed provider package at Safe Stop. Verify its active slot and functional profile with fresh vehicle data. |
| **Brake and Tire** | AosCore Service Manager installs each service independently in Pi DomD. Verify local KUKSA and VDP access, running version, readiness, and fresh functional output. |
| **Perception and Assessment** | AosCore Service Manager installs each service independently on Jetson. Verify placement, running version, readiness, and frame-matched output. |

For the next show, prepare the signed DomA build with the Vehicle Health
card and its authorized reader before freezing the Test cockpit profile. A
future DriverUI system release follows the `aaos` path. HAR APEX delivery
updates the composition where needed and can carry an approved companion
DomM service APEX in the same guest transaction. The card becomes visible
when the prepared DriverUI build receives a current confirmed decision.
Confirm that build, the compatible HAR design, and the live projection
with VDP V3 before showing results from the separately delivered Health services.

The transitions below are Presenter descriptions. Native AosCloud and
guest installer states remain visible in their own evidence. The OEM
checks the effective scope before publication, including automatic
verification. OEM release checks enforce provider-first ordering for
the Health services, and service readiness requires the expected active
VDP profile. Native service-to-VDP component admission in AosCloud
remains a qualification item for the deployed release.
[AosCloud deployment lifecycle][aos-items] · [Health release dependencies][health-dependencies]

| Delivery transition | What the operator sees |
| --- | --- |
| Published → assigned | The release is in the catalog. After authorization, the assignment shows the exact recipient Unit and target artifact. |
| Assigned → preparing or blocked | Presenter shows preparation from the onboard updater or the applicable compatibility or release check that is blocking progress. |
| Prepared → waiting for Safe Stop | A gated update waits while CARLA is moving. The current installed release remains visible. |
| Safe Stop confirmed → activating | The native installer activates the candidate. During a HAR activation, DomM restarts while DomA continues the CarPlay session. |
| Activated → confirmed | The native health checks pass and the actual running release is read back. Presenter shows the cloud confirmation when its matching report arrives. |
| Health check fails before Google Update Manager Commit | For HAR or SDV Media, the native transaction follows its supported rollback path. Presenter reports the outcome and active version. Other update paths report recovery according to their own native lifecycle. |

[Guest updater paths][guest-updates] · [HAR Safe Stop on Pi][har-safe-stop]

## Demonstration journeys

| Journey | Entry, action, and result |
| --- | --- |
| **Complete vehicle walkthrough** | Start on Test with the complete accepted release set. Drive with CarPlay on the center display, start a route to show the cluster navigation transition, show the VisionPilot result, then run the Brake and Tire maneuvers. Clear one recommendation and confirm the other remains if it is still active. Presenter ties each result to the running release. |
| **Before SOP** | Deliver the compatible cockpit, platform, and supplier artifacts through AosEdge on Test. Perform integration and acceptance checks on each installed release. Observe the update gates and accept the exact versions and digests that passed. |
| **After SOP** | Restore the SOP baseline on Test and attach a fresh CARLA run. The OEM assigns the approved in-service rehearsal releases to the same Test Unit. Confirm the provider and cluster prerequisites before activating dependent services. Repeat the walkthrough on Test. |
| **Ready for the next act or show** | Confirm required service clears on the active VDP V3 configuration, then restore starting behavior on Test through AosEdge. Use signed higher-version successors for changed committed components. Verify the Test SSD state, cloud assignments and reports, and the new run. |

In the walkthrough, installed versions remain stable while driver-facing
states change. In both delivery journeys, Test reaches the complete
functional configuration through an independently observed deployment.
Acceptance requires
the center display and cluster to work together, both maintenance services
to display their own valid result, and VisionPilot to return a fresh result
from the same vehicle run. [Repeat-show operating model][scenarios]

[scenarios]: hardware-stand-demo-scenarios.md
[implementation-plan]: hardware-stand-demo-implementation-plan.md
[cockpit-map]: hardware-stand-presenter-raspberry-pi.md
[vision-topology]: </Volumes/SDV-Lab/VisionPilot - AosEdge/visionpilot-pi5-m4-orin-nano-architecture.md>
[drive-control]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-scenario-architecture-flows.md#af-x-drive
[driverui]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-bringup.md#raspberry-pi-validation>
[carplay]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md>
[cockpit-ux]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/design/demo-stand-ux-brief.md#core-journeys-and-state-presentation>
[health-contract]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/README.md
[health-reset]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md
[offline]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-scenario-architecture-flows.md#af-x-offline
[vision-display]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-driving-control.md
[vision-services]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-services-native-delivery.md
[vision-roadmap]: </Volumes/SDV-Lab/VisionPilot - AosEdge/visionpilot-evolving-workload-on-aosedge.md#evolution-storyline-for-the-demo>
[guest-updates]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md>
[har-safe-stop]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-safe-stop.md>
[source-handover]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-scenario-architecture-flows.md#af-x-source
[runtime-plan]: hardware-stand-update-runtime-plan.md
[rtsp]: rtsp_camera.md
[aos-items]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
[aos-offline-ttl]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher#offline-ttl
[health-dependencies]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-scenario-architecture-flows.md
[google-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[google-safety-design]: https://source.android.com/docs/automotive/sdv/display-safety/toolchain
[google-vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl
[google-comms-auth]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
