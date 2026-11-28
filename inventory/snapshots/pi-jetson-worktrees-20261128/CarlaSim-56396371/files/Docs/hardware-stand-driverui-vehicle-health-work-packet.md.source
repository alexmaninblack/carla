<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Vehicle Health in DriverUI work packet

**Planning only.** The proposed implementation branch is
`codex/driverui-vehicle-health` in `sdv-carplay`. On the physical Pi
cluster, DriverUI in DomA shows current Brake and Tire maintenance
recommendations alongside media or Apple Maps navigation. The Vehicle
Gateway owns the active decisions. HAR in DomM retains the cluster
instruments, safety overlay, and DriverUI fallback.
[Stand functional specification][health-spec] · [Google DriverUI reference][google-driverui]

## Status path and VSIDL contract

Brake and Tire run as independent managed services in Pi DomD. They
submit requests through local KUKSA and VDP to the Vehicle Gateway.
For the read path, reuse the private
vehicle-data link and qualify an OEM publisher in the DomM vehicle-data
service bundle. It projects the Gateway's current advisory state onto one
typed SDV Comms Data Tunnel topic. An authorized DomA subscriber supplies
the current snapshot to DriverUI. The existing DriverUI–HAR heartbeat and
document RPCs continue to govern cluster composition.
[Advisory contract][advisory-contract] · [Pi vehicle-data path][vehicle-data] · [Google VSIDL service architecture][google-vsidl]

Define a versioned protobuf snapshot and its VSIDL publisher and subscriber
declarations. Generate both bindings from the same contract. Each snapshot
carries two independently valid records, one for Brake and one for Tire.
Record the agreed message type, topic, expiry rules, and compatible reader
and writer versions before changing either guest.

| Snapshot data | Required behavior |
| --- | --- |
| Selection and ordering | Bind each snapshot to the authorized Unit and demo run. Define an ordered revision within a verified source generation so duplicates, older snapshots, and earlier runs cannot bring a cleared recommendation back. |
| Active decision | Carry the Gateway-confirmed recommendation, identity of the accepted decision and request, and Gateway application time. `GatewayStatus` can report a newer rejection alongside an earlier active recommendation. Qualify the proposed read-only `Advisory.ActiveDecision` projection before enabling the publisher. |
| Validity and expiry | Carry each record's source freshness and the effective Gateway `activeUntil` for an active recommendation. Distinguish a confirmed clear from unavailable or uninitialized data. Re-reading or republishing a snapshot cannot extend a decision's lease. Readiness remains independent of decision state. |

Grant the publisher and subscriber only the permissions for the exact
message and topic. Bind the publisher's upstream read to the selected
Gateway session and the Brake and Tire VISS `Advisory.ActiveDecision`
and `Advisory.Availability` endpoints. Verify the pinned DomA VM and
app authorization path. Supply the product policy and signed VM
permissions wherever the installed SDV Comms stack enforces them.
[Gateway readback and proposed contract][active-advisory] · [Availability and reset contract][advisory-reset] · [Google SDV communications authorization][google-comms-auth]

Publish complete current snapshots on change and at a bounded refresh
interval, including cleared state. Size the refresh interval and consumer
timeout against the Gateway freshness contract and record both in the
acceptance plan. On boot, reconnect, or Unit/run change, admit the first
snapshot confirmed current for the new attachment before displaying a
recommendation. A buffered frame alone cannot establish freshness.
Ignore duplicates and out-of-order revisions. Clear a record when its
source evidence becomes stale or its lease expires, even if updates
stop. Clear both records on selection change or loss of their shared
source validity.

## DomA changes and ownership

- **Cockpit team.** Add the generated subscriber through the binding
  supported by the pinned DomA build. If DriverUI cannot host that binding,
  use a narrow OEM reader in DomA and grant only DriverUI access to its
  local read interface. Qualify this boundary before wiring up the card.
- **Cockpit team.** Add a read-only Vehicle Health card to the existing
  DriverUI app on the Cluster2 display. Reuse the current transparent
  viewport. Show both valid recommendations if they overlap in time.
  Keep the card hidden when both records are clear or unavailable. Keep
  service readiness and operator Reset in the existing operator surfaces.
- **Cockpit team.** Keep the subscriber lifecycle independent of
  DriverUI's design load, first render, heartbeat, and HAR rediscovery.
  A slow or unavailable health feed must leave media and navigation usable.
  Include the reader, UI, and required policies in the signed DomA system
  image for the pinned product.
- **Gateway and vehicle-data owners.** Own the active-state projection,
  scoped ingress, VSIDL contract, and publisher integration. Coordinate
  the Gateway or DomM repository changes if the required interfaces are
  maintained there. Brake and Tire owners supply reproducible service
  inputs and independent Reset cases using the existing contracts.

| Gateway active recommendation | DriverUI text |
| --- | --- |
| Brake `INSPECTION_RECOMMENDED` | Brake inspection recommended |
| Tire `TIRE_INSPECTION_RECOMMENDED` | Tire inspection recommended |
| Tire `TIRE_REPLACEMENT_RECOMMENDED` | Tire replacement recommended |

Tire replacement supersedes Tire inspection for that record. It leaves
Brake unchanged. Keep the maintenance card visually distinct from
the brake and tire-pressure telltales. Reuse the existing Cluster2
startup and reconnect checks when qualifying the signed image.
[Pi DriverUI bring-up][driverui-bringup] · [Pi startup evidence][driverui-startup]

## HAR coordination and AosEdge delivery

Keep the current shared design if the card fits the approved viewport.
For live HAR delivery, qualify the same pinned DomA build with the
starting, candidate, and restoration HAR APEX releases. If a change
to the viewport, transparency mask, or fallback requires a different
DomA build, prepare and qualify the matched pair before the show.
Review the protected pixels and regenerate the Safety Monitor artifacts
when their configured expectations change. On heartbeat loss, HAR must
cover the DriverUI region with its opaque fallback while its instruments
remain visible. After recovery, the region reopens and the card shows
only recommendations that still pass the source freshness and expiry checks.
[Google DriverUI composition][google-driverui] · [Safety design toolchain][google-safety]

Prepare the signed DomA image on the Test SSD profile ahead of the show.
The demo pins that AAOS build. A future in-service DriverUI update
belongs to the `aaos` system release. If DomM needs a new publisher or
HAR package, prepare it before the show or qualify the applicable signed
DomM APEX delivery through AosCloud at Safe Stop. A paired
`ServiceBundleUpdatePayload` is available for a qualified combination
of DomM service APEX files. DomA has its own release and activation.
[Runtime plan][runtime-plan] · [Pinned DriverUI packaging and Pi APEX evidence][pi-releases] · [Google SDV Update Manager][google-update]

In the Test Unit, establish the VDP V3 functional profile and confirm
the reader and physical cluster are ready before assigning the
independent Brake Health V3 and Tire Health V1 functional releases.
Record the signed DomA build, shared design ID and digest, native HAR
and publisher versions, VSIDL revision, VDP and service versions, and
artifact digests with the Test Unit and expected Node identities. Use
the approved Test release sequence for both acts.
[Stand demo scenarios][demo-scenarios]

## Qualification order on the Pi SSD Test profile

| Step | Action and pass condition |
| --- | --- |
| 1. Contract and authorization | Use a controlled fixture to verify both generated bindings and the exact publisher and subscriber grants. Check denied publisher and reader identities, unknown values, missing records, duplicate and out-of-order snapshots, expiry without messages, and data from a previous run. A rejected request leaves the earlier displayed decision unchanged while it remains valid. |
| 2. Signed image and baseline composition | Boot the pinned DomA and compatible DomM from the SSD Test profile. With the iPhone connected and bench ADB forwarding off, capture the composed physical cluster. Verify the media card and Apple Maps route in their respective states, live HAR instruments and telltales, and an empty maintenance region. Check sustained heartbeats and the Safety Monitor independently. |
| 3. Real service results | Use the approved Brake and Tire maneuvers in the same selected CARLA run. Correlate accepted Gateway decisions to the typed snapshot and the physical cluster. Show Brake inspection, Tire inspection, and both together. Verify Tire replacement supersedes Tire inspection in the approved replacement case. Obtain evidence alongside active navigation and after returning to media. |
| 4. Clear, expiry, and data recovery | Reset Brake while Tire remains valid, and repeat with Tire while Brake remains valid. Let a decision expire and disconnect the advisory feed long enough to reach its freshness limit. Confirm the expected row or card disappears. Reconnect and demonstrate recovery from a fresh snapshot. Change the run and confirm old content stays absent. |
| 5. HAR fallback and recovery | With a visible card, interrupt DriverUI's composition heartbeat using the existing bounded bench method. Verify the opaque HAR fallback, protected telltales, and hidden card on the physical display. Recover DriverUI and verify valid content returns. Repeat with the decision expired during fallback and confirm it stays hidden. Compare startup and recovery timings with the pinned baseline. |
| 6. Delivery and repeatability | If a changed DomM APEX is delivered live, verify its native installed version, DomM-only restart, continued DomA and CarPlay operation, and physical cluster recovery before accepting the deployment. Confirm the required Reset results through active VDP V3 before removing Tire or restoring VDP V2. Restore baseline behavior on Test and confirm the new run has a clear maintenance area. |

Retain a time-correlated trace for each result with Unit and run
identity, active Gateway decision, received VSIDL state, HAR heartbeat
and monitor status, and a physical cluster photo or composed scanout
capture. Record gateway-to-display, stale-to-hidden, and fallback
recovery timings against the agreed bench limits. Close the work packet
when the signed build, permission checks, and physical evidence are
reviewed together. Guest-only captures support diagnosis.
[Pi physical cluster qualification][driverui-bringup] · [SSD rehearsal plan][ssd-plan]

[health-spec]: hardware-stand-functional-specification.md#brake-and-tire-health-transitions
[runtime-plan]: hardware-stand-update-runtime-plan.md#delivery-for-the-vehicle-health-card
[demo-scenarios]: hardware-stand-demo-scenarios.md
[ssd-plan]: hardware-stand-demo-implementation-plan.md
[advisory-contract]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/README.md
[active-advisory]: hardware-stand-gateway-active-advisory-contract.md
[advisory-reset]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md
[vehicle-data]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/media-vehicle-data-plan.md
[driverui-bringup]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-bringup.md
[driverui-startup]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-boot-driverui-and-aos-dns-20261122.md
[pi-releases]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md
[google-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[google-vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/define-service-arch
[google-comms-auth]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
[google-safety]: https://source.android.com/docs/automotive/sdv/display-safety/toolchain
[google-update]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
