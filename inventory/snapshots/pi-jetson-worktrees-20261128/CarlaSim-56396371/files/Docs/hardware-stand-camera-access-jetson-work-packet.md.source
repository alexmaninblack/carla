<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Camera Access OTA work packet for Jetson

**Historical.** The current Test stand uses CARLA video over RTSP on
Jetson. This packet records the earlier Camera Access OTA proposal.
[Current scenarios](hardware-stand-demo-scenarios.md) · [RTSP evidence](rtsp_camera.md)

**Planning only.** Continue Camera Access work on
`codex/jetson-camera-nvme` in `aos-vehicle-platform`. The Jetson
image owner pins that source revision on `codex/jetson-nvme-camera`
in `sdv-carplay`. The bench goal is to update Camera Access through
AosCloud on an NVMe-booted Jetson, restore its baseline behavior with a
higher-version release, and verify both on the same Test Unit. The Pi
remains the Main Node. CARLA and the Vehicle Gateway remain on the M4.
[Runtime plan][runtime-plan] · [Repository and branch plan][branch-plan] · [Jetson topology][jetson-topology]

The Vision VM has evidence for native Camera Access delivery, authenticated
camera ingress, resource access and revocation, and retained cold boot. A
cloud-managed TensorRT smoke service passed on the physical Jetson. The
recorded Jetson NVMe candidate passed static validation. Physical NVMe
boot, the Jetson Camera Access component update, and the complete managed
Vision path are separate bench checks.
[Vision VM acceptance][vm-acceptance] · [Jetson GPU receipt][jetson-gpu] · [NVMe candidate][jetson-nvme]

## What to reuse from the Vision VM

| Reuse | Jetson adaptation |
| --- | --- |
| The `camera-access-v1` profile of `systemd-slot-component` | Reuse the profile's component lifecycle, A/B transaction, health adapter, and recovery rules. Register a Camera Access component target on the Jetson Secondary for the actual Node Type and architecture. Retain its own native unit and component store. |
| The dedicated persistent Camera Access store | Reuse the accepted store backend and SELinux isolation. Map it to the active role's SSD-backed AosCore state. Create and validate the store for this role and verify the mount and backing identity on cold boot. |
| Authenticated Gateway ingress and local Vision exchange | Reuse the existing Source owner and frame, epoch, and calibration contracts. Adapt the selected-node binding so the Jetson can receive the camera stream while the Pi continues to receive VDP telemetry for the same Unit. The internal OEM adapter remains part of the Camera Access package. |
| Native Aos resources for Vision services | Reuse `vision-camera-read` and the existing local exchange contracts. Verify that the managed Perception instance gets the intended read resource. Assessment uses its existing context and result interfaces. Allocate the GPU only to Perception. |
| Native Safe Stop and observed installation | Reuse the OEM update gate and its actual vehicle-state evidence. Verify the gate in the Pi Main and Jetson Secondary topology before authorizing activation. |

[Camera Access allocation and lifecycle][camera-access] · [Ingress contract][ingress] · [Native service contracts][native-vision]

## Changes on Jetson and at the Source boundary

### Jetson platform image

**Owner** · Jetson platform maintainer.

1. Pin a Secondary build with the intended NVMe boot layout, compatible
   AosCore, and working NVIDIA runtime. Use the existing provisioning
   path for the selected Test role. Record the hardware and image
   identity, the Pi Main and Jetson Secondary binding, and the NVMe
   backing for root and persistent AosCore state.
2. Bring in the Camera Access platform recipe and component runtime
   profile. Add the service account and group, native unit, security
   policy, component store setup, and resource declarations required by
   that profile. Verify the store mounts before Service Manager attempts
   to run or update Camera Access. Size it for the active, incoming,
   and recovery payloads using the measured package sizes. The measured
   OTA campaign switches Camera Access payload slots on a fixed Jetson
   system build.
3. Resolve the component codename, architecture, and reported runtime
   type from the target. Record `camera-access-v1` as the native profile
   in the release manifest. Read back the installed component and
   active slot from the native owner. Confirm
   that AosCloud reports the component under the expected Secondary of
   the Test Unit. Use that SSD profile for both demo acts.

Use the normal initial Camera Access install on an empty store, including
Safe Stop. Confirm the initial release in the local slot and AosCloud
before assigning the update candidate.

[Jetson boot reference][nvidia-nvme] · [AosCore placement][placement]

### Camera Access component and vehicle integration

**Owners** · OEM Vision platform maintainer and the Source, Gateway, and
vehicle-control owners.

1. Build the Jetson-targeted OEM Camera Access package from the pinned
   Vision source. Keep the stream parsing, source and frame validation,
   and bounded buffering rules from the VM. Give the release its own
   component version and bind it to its compatible Camera Access profile.
2. Adapt the existing Source authorization for the two nodes. The Pi
   retains its VDP telemetry binding. The selected Jetson gets its own
   scoped camera binding for the same active Test Unit and CARLA run.
   Use the established Source credential projection and require an
   explicit camera-read grant for the selected Jetson identity. The Pi's
   VISS telemetry permission and the update runtime's Safe Stop evidence
   have their own scopes. If the current contract binds all access to
   one node, review the narrow cross-node
   change with its owners before compiling the integrated candidate.
   Confirm that detaching the current Source revokes the media binding.
3. Connect the native Camera Access gate on Jetson to fresh Safe Stop
   evidence from the existing vehicle controller. Prove Unit, node,
   and source association, including loss of the Pi or controller path.
   Wait for an explicit controller-confirmed Safe Stop before activating
   the update. Use the native transaction owner for recovery and
   reconcile its operation before retrying after an interruption.
4. Verify actual managed identities, mounts, and permissions with
   SELinux enforcing. A compatible Perception instance can read the
   approved camera resource and execute on the GPU. Assessment remains
   on the CPU with its existing exchange. The camera source and model
   output retain their frame and calibration identities.

[Vision platform ownership][vision-ownership] · [Camera ingress and access policy][ingress]

## Bench order for AosCloud on SSD

**Owners** · Lab operator runs one named qualification. The OEM release
manager reserves package versions and authorizes exact recipients. The
Vision platform owner supplies the signed candidate and baseline successor.

| Order | Check | Evidence to retain |
| --- | --- | --- |
| 1. Reuse the reference tests | Run the inherited Camera Access component, frame admission, and resource tests on the selected source revision. Exercise interrupted native transaction recovery in an isolated fixture. | The same native profile, source contracts, and recovery behavior pass before Pi and Jetson bench work. |
| 2. Prove the SSD baseline | Cold-boot Jetson from NVMe with external boot services disabled and the normal CARLA and AosCloud network available. Bring it online as the expected Secondary of the same Pi Test Unit. Verify the role-specific Camera store, initial package and slot, and measured free capacity. | Boot source, store identity and mount, baseline component version, both Node bindings, and current AosCloud inventory. |
| 3. Prove live data and permissions | Start an authenticated CARLA source through the existing Gateway. Show fresh frames and one matched Vision result from managed Perception and Assessment. Exercise a wrong node or source, an unauthorized reader, and loss of the camera feed. Verify that Pi telemetry remains live. | Native resource allocation, GPU use by Perception, frame and result association, stale output clearing, and fresh recovery on the approved Source. |
| 4. Qualify Safe Stop and recovery | Check moving, stationary Manual, stale or unavailable controller state, and explicit Safe Stop. Rehearse the supported pre-commit failure and recovery path on the Test fixture. | The active slot stays unchanged before Safe Stop. The recorded native recovery returns to the previous healthy slot and fresh frames. |
| 5. Deliver through AosCloud | Authorize one signed Camera Access candidate for the exact Test Unit and Jetson component target. Check explicit assignment and automatic verification recipients before publication. Observe delivery while moving, activation at Safe Stop, the active slot and version, and resumed Vision output. | One correlated record with target identity, artifact digest, native transaction and slot, fresh Core status, and the matching AosCloud installed report. |
| 6. Restore and cold-boot | Deliver the signed higher-version baseline successor through the same path. Cold-boot the SSD Test profile, reattach the same Unit and Nodes, and establish a fresh Source session. | A second delivery record and persistent store identity. The installed successor remains active after boot, with fresh camera frames and a matched result. |

On each measured rollout, record the time from Safe Stop to native
activation, to the first accepted frame, and to the first matched Vision
result. Confirm the cloud report independently. The Perception and
Assessment release identities used for comparison stay fixed across the
Camera Access update.

**Completion criterion** · The same SSD-booted Jetson Secondary receives
and reports both Camera Access releases through AosCloud on the same Pi
Test Unit. The component's active slot, running version, and persistent
store agree with the expected state. The Pi keeps its cockpit functions,
and the live camera result recovers after each update and after cold
boot. Complete the applicable physical qualification before adding
Camera Access OTA to the Test rehearsal.

Develop the component and Source integration in isolated environments
while Jetson SSD bring-up, boot optimization, and CarPlay OTA proceed.
Use the scheduled hardware handover to pin one Pi build, one Jetson
build, and the matching Gateway and Vision artifacts for the
qualification. Recheck the relevant evidence after a platform change.
[Full SSD rehearsal plan][ssd-plan]

[runtime-plan]: hardware-stand-update-runtime-plan.md
[branch-plan]: hardware-stand-test-branch-plan.md
[ssd-plan]: hardware-stand-demo-implementation-plan.md
[jetson-topology]: </Volumes/SDV-Lab/VisionPilot - AosEdge/visionpilot-pi5-m4-orin-nano-architecture.md>
[vm-acceptance]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-ingress-permanent-delivery.md#permanent-ingress-acceptance-result
[jetson-gpu]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/tensorrt-cloud-smoke/result.json>
[jetson-nvme]: </Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/builds/nfs-development-direction.json>
[camera-access]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/requirements/components/camera-access.md
[ingress]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/contracts/vision-vm/camera-ingress.v1.json
[native-vision]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-services-native-delivery.md
[vision-ownership]: /Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/architecture/decisions/0019-vision-pilot-single-node-lab.md
[placement]: https://docs.aosedge.tech/docs/aos-core/service-lifecycle/scheduling-and-placement
[nvidia-nvme]: https://docs.nvidia.com/jetson/archives/r36.5/DeveloperGuide/IN/QuickStart.html
