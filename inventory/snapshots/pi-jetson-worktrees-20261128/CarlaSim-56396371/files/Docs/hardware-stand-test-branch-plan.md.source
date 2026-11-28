<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Repository and branch plan for the first Test run

**Planning only.** The first complete run is Show 1 from the release
matrix. It includes before-SOP delivery, a return to the SOP baseline,
and the after-SOP rollout rehearsal on the same enrolled Test Unit.
Pi DomD hosts VDP, Brake, and Tire. Jetson runs VisionPilot with
CARLA video over RTSP. AAOS and SDV Media OS builds are fixed for the run.
[Runtime work list][work-list] · [Test release matrix][release-matrix]

## Start with the baseline and owner handoffs

1. The Lab lead records the expected Test Unit, both Node IDs, current
   signed Pi and Jetson builds, installed package versions, and the
   known-good SSD recovery inputs. Capture the exact accepted revisions
   from the active workstreams. Where a worktree contains active local
   work, its owner reviews and checkpoints the intended changes before
   those changes become build inputs.
2. The OEM release manager selects the live update paths and reserves
   Show 1 versions after checking the installed state and catalog.
   Allocate qualification and recovery releases ahead of Show 1 so
   the final starting baseline can install over the last bench release.
   Use pinned HAR by default. If HAR or CarPlay APK OTA is selected
   as a live step, include its candidate, restoration
   release, and bench receipt in the integration input.
3. The integration owner pins the interfaces that cross repositories.
   Cover the Pi VDP profiles and service inputs, Jetson RTSP and
   Vision resource names, the selected Source and Safe
   Stop path, and the proposed Gateway-to-DriverUI contract. Agree
   each new contract with its owner before consuming it in a
   shared image. The populated Gateway advisory check remains deferred.
   [Repository boundaries][sdv-owners] · [Gateway contract][gateway-contract]

## Repository and branch assignments

| Repository | Branch plan | First-run responsibility and handoff |
| --- | --- | --- |
| `sdv-carplay` | Existing `codex/driverui` | Finish the Pi startup and cluster recovery work already in progress. Hand off a reviewed startup checkpoint plus its signed DomA and compatible DomM/HAR inputs. Use the recorded `codex/aosedge-domd-platform` HAR delivery checkpoint as an evidence and reuse source. |
| `sdv-carplay` | Existing `codex/pi5-nvme` | Prepare the physical Pi SSD Test profile. Integrate the signed DomD boot path and persistent guest and AosCore state. Verify local cold boot, internal guest artifact transfer, and the pinned HAR composition. If HAR OTA is selected, qualify the candidate and restoration APEX on this profile without changing DomA during the show. |
| `aos-vehicle-platform` | Pin the verified VDP source. Proposed `codex/pi-vdp-test` if Pi-specific source or packaging changes are needed. | Own the VDP slot runtime and Pi-compatible V2 and V3 packages, exact KUKSA and IAM setup, and expected native readback. Hand the source pin and signed version-only, feature, and baseline packages to Pi integration. |
| `brake-health-service` and `tire-health-service` | Pin each qualified producer. Proposed `codex/pi-health-test` in the owning repo only if a change is needed. | Supply the independent Pi-compatible Brake V2/V3 and Tire V1 releases and their requirements. Run owner tests for exact service identity, local KUKSA input, advisory writes, and reset reconciliation. Keep backend deployment in each existing owner. |
| `sdv-carplay` | Existing `codex/jetson-nvme-camera` | Own Jetson Yocto image integration, NVMe layout, decoder dependencies, GPU policy, and board qualification. Pin the platform revision required by the selected context and result exchange. Hand over a cold-booted Test Secondary and its verified build manifest. |
| `vision-pilot-services` | Existing `codex/vision-pilot-single-node` as source reference. Proposed `codex/jetson-test-services` if application or packaging changes are needed. | Qualify RTSP input and frame/context binding for Perception with the existing TensorRT path. Keep Perception and Assessment independently versioned and prove current, matched results. |
| `carla-ego-runtime` | Pin the qualified M4 Gateway. Proposed `codex/test-stand-gateway` if needed. | Keep Pi telemetry and the selected run's controller context valid alongside the RTSP publisher. Qualify authorized result exchange. Add the proposed active-decision read endpoint only after contract acceptance and resuming Gateway work. |
| `CarlaSim` | Pin the accepted RTSP example and bench profile. | Supply CARLA video on the lab link. Verify that the chosen association for frame IDs and calibration survives reconnect and run changes. [RTSP evidence][rtsp] |
| `sdv-carplay` | Proposed `codex/driverui-vehicle-health` | Build the OEM VSIDL consumer and DriverUI card against the reviewed contract. Use a contract fixture while Gateway work is deferred. Hand over the authorized reader and signed DomA build with a compatible HAR design. Qualify the physical cluster from the live Gateway before full Health acceptance. |
| `aosedge-sdv-demo` | Proposed `codex/hardware-stand-test` | Own cross-component contract selection, the Source assignment for the retained Test Unit, Presenter, the show sequence, immutable source and release pins, and integrated evidence. Call the existing physical Lab lifecycle in `sdv-carplay`. Keep package and camera credential lifecycle with their existing owners. |

[Cockpit source boundaries][cockpit-owners] · [SDV repository ownership][sdv-owners] · [Vision source ownership][vision-owners] · [Jetson image source][jetson-builder] · [Jetson service replay evidence][jetson-replay]

Existing branch names identify working lines. Pin the reviewed commit
and each resulting artifact digest in the integration manifest. Keep
one responsible writer per repository, coordinate the handoff of any
shared packaging or policy files, and review each change under its
owning repository's process. Keep images, keys, and writable vehicle
state with their runtime owners.

## Parallel work and optional delivery

| Workstream | Can start with | Waits for before Test integration |
| --- | --- | --- |
| Pi startup and SSD | Continue startup and recovery on the current DriverUI worktree. Prepare the SSD proof with the retained accepted cockpit inputs. | Reviewed startup checkpoint before final Pi image assembly. Recheck cluster, HAR fallback, and CarPlay after integrating the Health-ready DomA image. |
| Pi VDP and Health services | The platform owner can qualify VDP packages while the Brake and Tire teams prepare independently in their repositories. | Pin the Pi runtime and VDP profile map before packaging the final compatible services. Confirm VDP V3 is active before assigning Brake V3 or Tire V1. |
| Jetson OS and Vision | Qualify NVMe while the Vision owners validate RTSP ingest, selected-run metadata, and models in replay. | Pin decoder dependencies, resource policy, and ABI before final image assembly. Verify a selected CARLA stream, fresh frame/context matches, and current service results for integrated acceptance. |
| DriverUI and Gateway contracts | Develop the card and VSIDL reader with fixtures and review the contract in parallel with Pi and Jetson work. | Accepted Gateway projection, authorized reader, and populated live Brake/Tire decisions before qualifying the full Health display. |
| CarPlay APK OTA | `codex/carplay-ota` in `sdv-carplay` starts with verified APK component inputs. Implement the DomD handoff and installer against isolated fixtures. | If selected for the show, include the installer and permissions before freezing the signed DomA image. Qualify both APK deployments on the SSD Test profile. |
| SDV Media and AAOS system OTA | Proposed `codex/sdv-media-ota` in `sdv-carplay` for the isolated DomM engineering track. Retain the AAOS OTA design for its deferred milestone. | The first Test run uses pinned guest OS builds. Later OS-update qualification has its own boot and recovery evidence. |

The Jetson's managed GPU Perception and CPU Assessment produced accepted
results on a recorded CARLA input. Use this as a replay baseline. The
first Test run still needs the live selected-source result and a cold
boot of the integrated NVMe image.
[Jetson replay evidence][jetson-replay] · [CarPlay packet][carplay] · [RTSP evidence][rtsp] · [DriverUI packet][driverui] · [Media OTA packet][media]

## Assembly and first Test run

1. **Freeze contracts and package inputs.** The integration owner
   records compatible revisions and release identities from the service,
   platform, Gateway, and cockpit owners. Keep package versions,
   functional profiles, native versions, and digests distinct. Resolve
   any shared SDK or policy change before sealing the final images.
2. **Assemble the two signed SSD profiles.** Build the Pi with the
   reviewed DomD startup and VDP integration plus the signed
   DriverUI/HAR combination. Build the Jetson Secondary image with the
   RTSP decode path, GPU and local exchange
   resources. Pin the selected M4 Gateway and the approved service
   package artifacts in the integration manifest.
3. **Prove the baseline on the enrolled pair.** Cold-boot both boards
   locally and reconcile Test Unit and Node IDs and native/cloud
   inventory. Confirm the Pi cluster and CarPlay, local KUKSA/VDP and
   service identities, and live Jetson camera and Vision output while
   Pi telemetry is active. Qualify populated Health on VDP V3 and any
   selected live update path with engineering releases. Then verify the
   final VDP V2 and Brake V2 baseline, Tire unassigned, and the approved
   HAR design with a clear maintenance area before the complete run.
4. **Deliver the before-SOP set.** Verify Test-only automatic
   verification and explicit recipients before upload. Apply VDP V3
   and any selected HAR release under their confirmed Safe Stop flow.
   Check the active provider and cluster before assigning Brake V3
   and Tire V1. Record both cluster recommendations and the independent
   Assessment update with a fresh, matched Vision result. Record
   exact artifact identities and the native and cloud observations.
5. **Restore and rehearse the after-SOP set.** With the old CARLA source,
   producers, and VDP V3 still active, obtain each required correlated
   `CLEARED`. Remove Tire, restore Brake V2 then VDP V2, and restore
   any changed optional component. Reconcile local versions and Test
   desired, pending, and installed state. Attach a fresh CARLA run and
   deliver the separately approved after-SOP releases from the same
   matrix. The complete receipt covers both acts on the same Unit and
   both Node registrations.

If the populated advisory check is still deferred when the rest of the
pair is ready, run the SSD, update, and Vision checks as an integration
preflight. Complete the first full rehearsal once the required Health
display and reset evidence is available.
[Rehearsal plan][rehearsal] · [Reset order][reset]

[work-list]: hardware-stand-runtime-work-list.md
[release-matrix]: hardware-stand-test-release-matrix.md
[rehearsal]: hardware-stand-demo-implementation-plan.md
[reset]: hardware-stand-demo-scenarios.md#restore-test-between-acts-and-shows
[gateway-contract]: hardware-stand-gateway-active-advisory-contract.md
[carplay]: hardware-stand-carplay-ota-work-packet.md
[rtsp]: rtsp_camera.md
[driverui]: hardware-stand-driverui-vehicle-health-work-packet.md
[media]: hardware-stand-sdv-media-ota-work-packet.md
[cockpit-owners]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/repository-boundaries.md
[sdv-owners]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/repository-boundaries.md
[vision-owners]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/architecture/decisions/0019-vision-pilot-single-node-lab.md#repository-and-branch-ownership
[jetson-builder]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/jetson-nvme-camera/docs/jetson-orin-nano-builder.md#source-and-runtime-ownership
[jetson-replay]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/jetson-nvme-camera/docs/research/vision-pilot-jetson-tensorrt-replay-20261122.md#replay-at-recorded-carla-cadence
