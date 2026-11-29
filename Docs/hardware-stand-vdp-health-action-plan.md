# Physical stand action plan for VDP and Brake and Tire Health

Historical action plan for the AAOS Home proposal. The
[current implementation plan](hardware-stand-demo-implementation-plan.md)
defines DriverUI on the cluster and the reset and rehearsal sequence on Test.

Planning draft, 18 November 2026

Use the existing enrolled Pi, CARLA on the M4 and the retained AAOS, HAR and CarPlay build. Deliver the first physical-Unit VDP update before changing the vehicle-data contract. Then add the Brake and Tire flows and demonstrate a maintenance recommendation on native AAOS Home. The [design rationale](hardware-stand-vdp-health-design.md) describes the deployment and UI decisions.

## 1. Reconcile the current Pi and prepare the update target

Start with an inventory from one active Lab session. Record the active profile and boot, DomD's Unit and Node, VDP component identity, running slot and version, Service Manager health and KUKSA readiness. Match that sample to a fresh report for the same Unit and Node in the intended production AosCloud tenant. Record the installed version, pending updates, relevant catalog versions and current recipient memberships. If Cloud and DomD disagree, reconcile report freshness and the component and slot identities before selecting a successor.

Capture a short baseline with CARLA active at the retained 10 Hz setting. Record speed, RPM and gear where available, and verify the physical cluster, IVI touch and CarPlay audio. Record the known-good Lab activation and VDP slot to use for recovery. Confirm the signed candidate's intended ABI, architecture spelling, runtime selector and Factory subject. Review both explicit assignment and automatic verification scope for the proposed Pi-targeted update.

**Exit evidence** — One timestamped baseline record with matching Pi and Cloud identities, the observed local and reported VDP versions, a known-good recovery target and a verified path to target the Pi alone. [Pi inventory and earlier recovery](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-component-inventory.md).

## 2. Qualify the first signed VDP update

Prepare a Pi-native candidate with the same V1 signal behavior and a higher package version selected from the actual installed and catalog versions. Verify the OEM signing role, the exact artifact digest, compatible `arm64` / `aarch64` handling and rejection of an incompatible architecture. Publish and assign one release to the verified Pi scope when the update stage starts. Record catalog readiness, the addressed update request and installation separately.

While CARLA is moving, check that the update remains pending and the active slot and cockpit telemetry stay live. Request Safe Stop through native Driving Control. Check the actual slot change, provider health, fresh installed-version readback, cockpit telemetry and CarPlay after installation and after restart. Exercise the supported return to the known-good VDP slot and verify that vehicle data recovers. Use the fresh Driving Control state as the Safe Stop evidence. HAR's displayed gear can default to P when its input is missing.

**Exit evidence** — A receipt covering pending while moving, activation after Safe Stop, matching local and cloud installation evidence, restart and verified rollback. [Pi OTA qualification plan](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-cloud-inventory-plan.md).

## 3. Qualify the M4 backends and the Presenter hardware profile

These two work items can proceed alongside VDP candidate preparation once the Pi baseline is captured.

| Work item | Actions | Exit evidence |
| --- | --- | --- |
| Health backends | Prepare the pinned Brake and Tire Linux/ARM64 images and separate stores. Qualify the private Pi-to-M4 route using the actual service clients. Keep the backend admin interfaces private and test that clients outside the agreed scope cannot reach ingestion. Run both containers alongside CARLA and compare vehicle-data freshness, physical displays and CarPlay audio to the baseline. | Independent readiness and receipt persistence after restart, verified network isolation, and a recorded CARLA and cockpit comparison. Move both backends to the isolated ARM64 Linux fallback if the M4 cannot satisfy the route or load check. |
| Presenter | Prototype **Computers** with the **Cockpit Computer** system map first. Bind its four domain observations and show the update path beside each component. Review links in both directions between the map and **Update Catalog** before designing the Tegra view and continuing scenario controls. | The Cockpit Computer view displays all four recorded domains, identifies separately versioned targets and shows the source and maturity of each update route. Opening a component or browsing the catalog performs no operation. |

[Local hosting contract](/Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/local-demo-hosting/README.md), [Presenter baseline](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/planning/active/presenter-layered-streamlining.md), [Cockpit Computer system map](hardware-stand-presenter-raspberry-pi.md).

## 4. Deliver VDP V2 and Brake Health

Install the Pi-qualified VDP V2 through the proven update path. Preserve the V1 signals and verify all eight wheel-speed paths and the twelve Brake V2 inputs against the selected CARLA vehicle. Check names, units, freshness and coherent frame times in KUKSA. Deploy Brake V2 as its own service using the Brake Service Provider role. Run the known **BRAKE MANEUVER** and correlate input, service result and durable backend receipt. Use Brake V1 capture beforehand only if the presentation needs that intermediate step.

**Exit evidence** — One repeatable Brake V2 assessment from live simulated input, backend receipt and a degraded-input case followed by recovery. A VDP rollback leaves the cockpit signals available and the V2-dependent service explicitly unavailable.

## 5. Deliver VDP V3, Brake V3 and Tire V1

Use the same VDP update flow for V3. Qualify Brake V3 first. Trace the typed request from the service through KUKSA and VDP to the M4 Vehicle Gateway, then correlate the Gateway result with the service and backend. Add Tire V1 separately through its own Service Provider role. Verify its fifteen inputs, then run the known **TIRE MANEUVER** and trace its result. Exercise duplicates, expiry, service restart, backend outage and recovery, and a service-scoped clear. Keep CARLA live when testing WAN and backend outages so each failure can be attributed.

**Exit evidence** — Independent Brake and Tire records for request, applied state and expiry or clear. Verify that neither service can write to the peer's advisory path and that backend receipt recovery preserves event provenance. [Advisory contract](/Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/README.md), [readiness and independent Reset](/Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md).

## 6. Deliver the first AAOS surface and rehearse the demo

Design the Vehicle Health card and details with the states **Monitoring**, **Waiting for service**, **Unavailable** and **Inspection recommended**. Mock up those states during the VDP work. Wire the UI only after validating the read-only projection of Gateway-confirmed status, freshness, expiry and decision identity into AAOS. Use the platform's UX restrictions for details. Demonstrate with CarPlay music playing and HAR running. Trigger a recommendation through a defined CARLA maneuver, return to native Home, open the details when permitted and match the on-screen state to Presenter and Gateway evidence. Repeat with source loss and advisory expiry.

**Exit evidence** — A single run records both physical displays, advisory appearance and expiry, CarPlay continuity and the correlated Gateway and backend observations. [Stand UX brief](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/design/demo-stand-ux-brief.md).
