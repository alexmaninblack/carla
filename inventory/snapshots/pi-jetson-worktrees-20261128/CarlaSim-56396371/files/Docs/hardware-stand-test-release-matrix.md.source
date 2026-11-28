<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Release matrix for two shows on one Test Unit

Both shows use the same enrolled AosCloud Test Unit and its Pi and Jetson
SSD profiles. Each show has a before-SOP integration act and an after-SOP
in-service rehearsal. Brake Health and Tire Health run in Pi DomD with
local KUKSA and VDP. The signed DomA build is fixed for the sequence.
[Demo scenarios][scenarios] · [Implementation plan][rehearsal]

## Ordered release matrix

Each row shows the expected **active software state after that step**.
`VDP-0`, `Brake-0`, `Tire-1`, and `HAR-0` are planning references
for exact packages in the release manifest. Allocate actual package
versions independently for each item. The V2, V3, and V1 labels in the
table are functional profiles.

| Step on Test | VDP component | Brake Health service | Tire Health service | HAR if live APEX delivery is selected for both acts |
| --- | --- | --- | --- | --- |
| Show 1 start · approved baseline | `VDP-0` · V2 | `Brake-0` · V2 | Unassigned | `HAR-0` · baseline design |
| Show 1 · before-SOP integration and acceptance | `VDP-1` · V3 | `Brake-1` · V3 | `Tire-1` · V1 | `HAR-1` · compatible candidate |
| Show 1 · restore SOP baseline before the second act | `VDP-2` · V2 | `Brake-2` · V2 | Unassigned | `HAR-2` · baseline behavior |
| Show 1 · after-SOP rollout rehearsal | `VDP-3` · V3 | `Brake-3` · V3 | `Tire-2` · V1 | `HAR-3` · compatible candidate |
| Between shows · restore baseline for Show 2 | `VDP-4` · V2 | `Brake-4` · V2 | Unassigned | `HAR-4` · baseline behavior |
| Show 2 · before-SOP integration and acceptance | `VDP-5` · V3 | `Brake-5` · V3 | `Tire-3` · V1 | `HAR-5` · compatible candidate |
| Show 2 · restore SOP baseline before the second act | `VDP-6` · V2 | `Brake-6` · V2 | Unassigned | `HAR-6` · baseline behavior |
| Show 2 · after-SOP rollout rehearsal | `VDP-7` · V3 | `Brake-7` · V3 | `Tire-4` · V1 | `HAR-7` · compatible candidate |
| Optional · leave Test ready for another show | `VDP-8` · V2 | `Brake-8` · V2 | Unassigned | `HAR-8` · baseline behavior |

The default is to hold the approved `HAR-0` package and its design
throughout both shows. The last column schedules the maximum case, with
one HAR activation and one forward restoration per act. For a smaller
HAR demonstration, carry the current HAR release forward through
every row without a HAR activation. Allocate new HAR versions only
for the selected live update and its baseline successor. Qualify the
same pinned DomA with each HAR package used during the sequence.
[HAR delivery and compatibility][runtime-plan]

## Apply and reset order

1. **Feature release.** Confirm the starting versions and current CARLA
   run. Deliver VDP V3 and any selected HAR candidate in the qualified
   order at Safe Stop. Verify the active VDP profile, compatible
   composition, and DriverUI reader. Then assign the listed Brake V3
   and Tire V1 packages independently. Record functional proof and
   fresh installed-status reports. Brake V2 is compatible with VDP V2
   and V3, so it can remain installed during the VDP transition.
   [Active VDP compatibility][compatibility]
2. **Restore baseline.** Keep both feature services, VDP V3, and the
   current CARLA source active until the required service resets have
   correlated Gateway `CLEARED` results. Reconcile pending reset
   commands. Remove the Tire assignment and verify that its instance
   stops. Install the Brake V2 baseline successor, then restore VDP V2
   at Safe Stop. Restore HAR as specified for that row. Verify local
   state and matching AosCloud installed, desired, and pending state
   before attaching a fresh CARLA run for the next act or show.
   [Test reset contract][reset-contract] · [Stand restoration sequence][stand-reset]

## Version reservation

| Item | Reserve for two shows | Version evidence |
| --- | --- | --- |
| VDP | Four V3 packages and three V2 baseline successors after the starting baseline. Reserve a fourth V2 successor for the optional final reset. | OEM component package version, verified VDP profile, and expected active slot and package identity. |
| Brake Health | Four V3 packages and three V2 baseline successors after the starting baseline. Reserve a fourth V2 successor for the optional final reset. | Service package version, functional profile, installed digest, and managed instance identity. |
| Tire Health | Four V1 packages, one for each feature act. Baseline rows require a verified unassignment and stopped instance. | Service package version, functional profile, installed digest, and managed instance identity when assigned. |
| HAR | One approved baseline package when pinned. For each optional live update, reserve a candidate and a newer baseline successor. | AosCloud component version and native APEX `versionCode` for each changed package, recorded separately with the design revision and pinned DomA build. |

The OEM demo release manager reserves the numbers after checking the
installed, published, and already reserved versions for each item.
Reuse the starting packages if the Test baseline already matches them
and they are eligible for the sequence. Component and service owners
increment and sign their own artifacts. Each forward restore carries
the earlier behavior at a newer version. Record the exact digest and
Test-only recipients for each delivery, including automatic verification
before upload.
[Release ownership][version-ownership] · [AosCloud deployable items][aos-items]

[scenarios]: hardware-stand-demo-scenarios.md
[rehearsal]: hardware-stand-demo-implementation-plan.md
[runtime-plan]: hardware-stand-update-runtime-plan.md#delivery-for-the-vehicle-health-card
[stand-reset]: hardware-stand-demo-scenarios.md#restore-test-between-acts-and-shows
[version-ownership]: hardware-stand-demo-scenarios.md#version-ownership
[compatibility]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/service-runtime-inputs/active-vdp-capability-amendment.md#compatibility-outcomes
[reset-contract]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md#reset-semantics
[aos-items]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
