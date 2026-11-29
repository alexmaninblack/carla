<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Runtime work list for the Test stand

The two shows use one enrolled Test Unit, Pi DomD as its Main Node, and
Jetson as its Secondary Node. Both boot their local SSD profiles.
Brake and Tire run in Pi DomD. VisionPilot runs on Jetson and receives
CARLA video over RTSP. The next show uses fixed AAOS and SDV Media OS builds. The
[Test release matrix][release-matrix] defines the required VDP and
Health releases and the optional HAR sequence. This work list covers
the delivery adapters, shared service runtimes, and bench gates that
make those releases installable and observable.
[Demo scenarios][scenarios] · [Runtime architecture][runtime-plan]

## Runtime inventory and work

| Delivery path | Starting point | Work and exit evidence | Owner |
| --- | --- | --- | --- |
| **VDP component · Pi DomD** | Existing OEM slot-based runtime and Safe Stop flow. VDP V2/V3 behavior is available in the reference demo. | Verify the actual Pi target and persistent slots on SSD. Qualify version-only delivery, V2 → V3, and a higher-version successor carrying V2 behavior. Capture native active slot and profile, fresh KUKSA/Gateway data, and matching AosCloud reports. Exercise interruption and readback before retry. | Vehicle platform maintainer and Lab |
| **Brake and Tire SOTA · Pi DomD** | Reuse the shared AosCore managed service runtime and local KUKSA/VDP. Both apps already have independent release and advisories contracts. | Bind both services to the Pi Main Node. Qualify the managed instance inputs, identity, and per-service grants. Deliver Brake V2/V3 and Tire V1 separately, verify VDP-profile readiness, and prove independent reset and Tire unassignment on Test. Confirm the expected running release and a correlated Gateway `CLEARED` for each required Reset before returning VDP to V2. | Brake and Tire owners with Pi platform |
| **HAR APEX · Pi DomM via DomD** | Existing AosCloud component delivery and native Google Update Manager proof on Pi. | Port and recheck the existing artifact handoff, transaction recovery, Safe Stop, and DomM-only restart on the Test SSD profile. Qualify the pinned DomA build with the starting, candidate, and baseline successor APEX releases before showing live delivery. Check the physical cluster, Safety Monitor, CarPlay continuity, native APEX version, and cloud report. If HAR is pinned for the show, qualify the fixed pair and its fallback. | Cockpit integration and display safety |
| **CarPlay APK · Pi DomA via DomD** | Qualified receiver behavior and a reusable DomD delivery pattern. APK verification and OEM component input preparation have started on `codex/carplay-ota`. | Register `carplay`, add an authorized DomA installer, and bind the signed APK to the installed package, signer, and version code. Journal the install session, handle Android consent and reboot or response loss, and authorize activation at Safe Stop. Prove candidate and higher-version baseline installs through AosCloud, including phone reconnect and Apple Maps on the physical cluster. | Cockpit and CarPlay maintainers. [Work packet][carplay] |
| **RTSP video ingress · Jetson** | CARLA-to-Jetson RTSP/TCP transport has bench evidence. | Integrate the RTSP reader into the selected Vision path. Qualify frame identity, calibration and controller context binding separately from video transport. Verify freshness, reconnect and cold boot on Jetson SSD with Pi telemetry active. | Vision and Jetson maintainers. [RTSP evidence][rtsp] |
| **Perception and Assessment SOTA · Jetson** | Reuse the Jetson managed container runtime and the independent Vision service contracts. | Qualify placement of both services on the Secondary. Allocate the GPU to Perception and qualify RTSP input access. Verify Assessment's CPU runtime and its authorized context and result exchange. Update Assessment alone and prove a fresh frame-matched result while Perception keeps its running release. | Vision and Jetson maintainers |
| **SDV Media system OTA · Pi DomM** | Reuse the proposed `sdv-media` binding pattern and the existing Google SDV updater client. Actual system OTA and slot-aware boot need engineering. | Register and verify the target binding, stage a signed full OTA through `SystemUpdatePayload`, and keep the input available through the qualified native read boundary. Implement slot-aware Xen boot with Boot Control and AVB. Prove native Commit, pre-Commit rollback with the applicable restart, and a higher-version baseline OTA through AosCloud. Keep HAR inventory independent. | Cockpit platform and Xen boot maintainers. [Work packet][media] |
| **AAOS system OTA · Pi DomA** | Deferred engineering. The next show preinstalls the signed DomA build with DriverUI and its reader. | When resumed, qualify the actual DomA `update_engine` and Boot Control path. Confirm the product's A/B mode, signed payload and boot artifacts, Verified Boot, and post-boot and recovery timing. Verify the booted AAOS build, DriverUI, VHAL, and CarPlay before accepting cloud completion. | AAOS and Xen boot maintainers. [Deferred scope][aaos] |

VDP, HAR, CarPlay, SDV Media, and AAOS are component
delivery paths. Brake and Tire share the Pi service runtime. Perception
and Assessment share the Jetson service runtime. Record component
codename, reported runtime ID and type, Node, architecture, and native
payload identity separately. Resolve those values from each actual
Test build before using them in package metadata.
[Pi component inventory][pi-inventory] · [AosCore delivery paths][aos-flows]

## Shared work and functional dependencies

1. **Pin the two SSD profiles.** Lab and platform owners verify cold boot
   without external TFTP or NFS, persistent stores and registrations,
   and both Node identities under Test. Check free space for the staged
   and recovery payloads. Qualify the Pi's existing internal read-only
   DomD-to-guest transfer where the native installer requires it.
2. **Reuse the proven delivery controls.** The platform owners qualify
   exact-target admission, signed artifact and digest checks,
   operation-bound Safe Stop for gated updates, and recovery by reading
   the native transaction after interruption. Keep the payload and
   state rules of each native installer. The OEM release manager
   authorizes exact Test recipients, including automatic verification,
   before upload. Presenter distinguishes the active native version from
   the matching AosCloud report and the outcome of functional checks.
3. **Prepare the signed DriverUI image and Health data path.** The
   cockpit and Gateway owners qualify the OEM VSIDL reader and the
   proposed authoritative active-decision projection, and install
   DriverUI before pinning DomA. Use the existing viewport if it fits.
   Prepare a new DomA/HAR design pair ahead of the show if required.
   The populated Gateway advisory check is deferred. Final Brake and
   Tire display acceptance requires this path to deliver and clear
   current decisions on the physical cluster.
   [DriverUI work packet][driverui] · [Gateway contract and readback][gateway]
4. **Prepare the release and reset ledger.** Reserve the package
   versions and native identifiers in the release matrix. Sign the
   candidates and forward baseline successors before rehearsal.
   Track the exact digest, active release, native outcome, expected
   Test inventory, run ID, and Reset evidence. Complete a verified
   baseline restoration with the same Unit and Nodes after each
   required act.
   [Test release matrix][release-matrix]

## Implementation and bench order

| Order | Work | Completion gate |
| --- | --- | --- |
| 1 | Freeze the Test inventory and work in parallel on Pi and Jetson SSD boot. Develop the CarPlay APK path, DriverUI image, and Jetson RTSP reader in their owning repositories and isolated fixtures. | Both local Test profiles boot and reconnect with their original identities. The pinned starting cluster composition and saved-phone reconnect pass. |
| 2 | Qualify VDP and both Health service deployments on Pi. In parallel, bring up RTSP and the managed Vision services on Jetson. | Pi completes a VDP feature and baseline cycle with the expected reports. Jetson produces a fresh frame-matched result and accepts an independent Assessment SOTA with Pi telemetry live. Finish the Health display check when the populated Gateway path is available. |
| 3 | Qualify any live HAR and CarPlay APK updates selected for the show. | Each selected path has a candidate and baseline restore receipt on Test SSD. HAR uses the same signed DomA build across the selected APEX sequence. |
| 4 | Run the two shows using the release matrix. | Every required reset and delivery converges on the same Test Unit, with the expected physical outputs, local active versions, and fresh cloud reports. |
| Engineering | Qualify SDV Media system OTA on a separate bench profile. Resume AAOS system OTA in its deferred milestone. | Each OS update has its own verified boot, recovery, and cloud reporting evidence before inclusion in a later show. |

[Repository and branch plan][branch-plan] · [SSD rehearsal plan][rehearsal] · [Release matrix][release-matrix]

[scenarios]: hardware-stand-demo-scenarios.md
[rehearsal]: hardware-stand-demo-implementation-plan.md
[release-matrix]: hardware-stand-test-release-matrix.md
[runtime-plan]: hardware-stand-update-runtime-plan.md
[branch-plan]: hardware-stand-test-branch-plan.md
[carplay]: hardware-stand-carplay-ota-work-packet.md
[rtsp]: rtsp_camera.md
[media]: hardware-stand-sdv-media-ota-work-packet.md
[aaos]: hardware-stand-update-runtime-plan.md#deferred-aaos-system-ota
[driverui]: hardware-stand-driverui-vehicle-health-work-packet.md
[gateway]: hardware-stand-gateway-active-advisory-contract.md
[pi-inventory]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-cockpit-component-inventory-20261118.md
[aos-flows]: https://docs.aosedge.tech/docs/aos-core/deployment-flows/
