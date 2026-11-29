<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# SDV Media system OTA work packet for the Pi cockpit

**Planning only.** The proposed implementation branch is
`codex/sdv-media-ota` in `sdv-carplay`. The goal is to deliver a signed
Google SDV Media system OTA through AosCloud to DomM on the existing
Pi Test Unit. DomM must boot the selected A/B slot, pass the physical
cluster checks, and confirm the installed Media build. A second release
restores baseline behavior with a higher version. This is a separate
engineering qualification. The next demo uses the pinned Media OS
build and the existing HAR APEX update path.
[Runtime plan][runtime-plan] · [Cockpit repository ownership][repo-boundaries]

## Google system update contract

| Area | Requirement for this work |
| --- | --- |
| Update type | Use Google SDV Update Manager's `SystemUpdatePayload` in DomM. AosCloud represents the delivery as the `sdv-media` component. The `har` component retains its own version and `ServiceBundleUpdatePayload` path. |
| Package and partition layout | Start with a signed full OTA ZIP built from the selected Pi Media product's target files using the Android release tools. Use the non-virtual A/B layout documented for SDV and verify the actual product's A/B partition list, metadata, and capacity. |
| Slot and verification authority | Use Android Boot Control and the native updater lifecycle. The Xen boot path honors the same persistent boot state and authenticates the selected slot's boot artifacts. Preserve AVB, dm-verity, and rollback protection. |
| Activation | Google Update Manager prepares the inactive slot while the source slot runs. The OEM Safe Stop gate authorizes activation and the DomM restart. The native updater owns post-boot verification, Commit, and Rollback. |
| Success and recovery | Confirm the expected slot and build and complete the cockpit checks before Commit. Prove when the selected native build marks the slot successful and that recovery works within its pre-commit window. After a committed update, use a signed higher-version OTA to restore baseline behavior for repeat shows. |

[Google SDV Update Manager][google-updater] · [SDV A/B system updates][sdv-ab] · [Android OTA packages][android-ota] · [Android A/B boot requirements][boot-control] · [Verified Boot and rollback protection][avb]

## What to reuse from HAR

| Reuse | Adaptation for Media OTA |
| --- | --- |
| Signed component admission and reporting in DomD | Use the existing component registration pattern for `sdv-media`. Bind the manifest to the Media product, exact Pi Main Node, signed OTA digest, and expected Media release. Report the actual guest build and slot. |
| Read-only transfer from the DomD artifact store and the authenticated DomM client | Qualify the Pi's internal read-only NFS transfer for the full OTA ZIP. Reuse the authorized VSIDL status path. Verify the native updater's path and read access from its actual mount namespace and SELinux context. |
| Transaction journal and native status reconciliation | Extend the coordinator for system payload identity and source and target slots. Query `GetStatus` after an interrupted action. Serialize HAR and Media operations through the same DomM updater owner. |
| Safe Stop evidence and DomM-only restart | Reuse the existing controller authority and Xen guest lifecycle. Extend any HAR-specific hold binding to the exact Media operation. Preserve the existing HAR behavior and verify the Pi Main and DomA remain active while DomM restarts. |

HAR can release the input APEX after `PREPARE_COMPLETE` and confirmed
closure. The pinned Media system updater can read the ZIP again during
Activate. Keep the read-only export available through
`ACTIVATE_PRE_REBOOT_COMPLETE` and until the last native input handle
is confirmed closed. Qualify that boundary on the pinned updater.
Preserve its writable local update state and verify the space needed
for staging and recovery on the actual DomM disk layout.
[Pi guest update transport][guest-updates] · [Qualified HAR delivery][har-delivery] · [Safe Stop authority][har-safe-stop]

## DomM A/B boot work

**Owners** · Cockpit platform and Xen boot maintainers.

The recorded Pi configuration passes `androidboot.slot_suffix=_a` and
loads fixed kernel and ramdisk files from DomD. Some of the inspected B
boot partitions had empty headers. Recheck the active engineering
profile and prove that a signed full OTA produces a bootable target
slot. [Recorded Pi boot constraints][guest-updates]

1. Inventory the Media product, current A/B disk layout, payload partition
   list, `misc` and Boot Control metadata, and verified boot inputs. Bind
   the guest Boot Control HAL and the Xen launcher to one persistent
   boot state. Coordinate disk access through the existing guest owner
   so host boot selection and the running guest cannot write competing
   metadata. Verify consistent reads across restart and cold boot.
2. Implement slot-aware startup under the existing DomM lifecycle owner.
   The launcher selects the bootable slot according to native metadata,
   authenticates the matching boot artifacts using the selected slot's
   Verified Boot chain, and passes that slot's suffix to Android.
   Preserve guest dm-verity checks. Read back the selected slot both
   from the launcher and from the booted guest.
3. Qualify retry count, successful and unbootable state, and fallback to
   the last successful authorized slot. Observe the exact boot-success
   point in the pinned Android build and confirm that the native update
   can revert before Commit. Keep rollback protection consistent with
   that success boundary. Resolve any early closure of the rollback
   window through the supported platform integration before cloud testing.
4. Use a disposable DomM disk to exercise a mismatched signed boot set,
   a failed target boot, exhaustion of target boot attempts, and recovery
   after interruption. Verify that the previous authorized slot then
   boots with the expected Media build and preserved guest state.

[Android Boot Control and slot arguments][boot-control] · [Verified Boot fallback][avb]

## DomD and DomM delivery integration

**Owners** · Pi AosEdge integration maintainer and DomM updater client
maintainer.

1. Enable the `sdv-media` runtime binding for the exact Pi Test target.
   Record the source and target Media builds, expected fingerprint and
   slot, package digest, and compatible HAR version. Use the installed
   firmware state and native updater status to preflight delivery.
2. In DomM, submit the staged ZIP through `Prepare(SystemUpdatePayload)`.
   Keep the running source release visible through `PREPARE_COMPLETE`.
   At fresh, controller-confirmed Safe Stop, call Activate. When the
   updater confirms the pre-reboot state and releases its input, restart
   DomM through the slot-aware path. Revalidate the operation-bound hold
   before restart and Commit. Release it after the native outcome and
   cockpit health are known. Reconcile uncertain outcomes through the
   pending native operation before retrying.
3. At `ACTIVATE_POST_REBOOT_COMPLETE`, verify the running build, actual
   slot, Verified Boot status, live vehicle data, HAR rendering, Safety
   Monitor, and DriverUI recovery. Verify that DomA and its CarPlay
   session continued through the restart. Commit only after those checks
   pass. On a failed pre-commit health check, use the native Rollback and
   verify the restored slot and cockpit.
4. After Commit, require native `READY` and matching installed-build
   readback. Report that version to AosCloud and verify a fresh matching
   cloud report for the same Unit. Preserve the separate HAR inventory
   and verify its active package against the compatible version recorded
   in the release manifest.

## Bench sequence and acceptance

**Owners** · Lab runs the named Pi qualification. The OEM release
manager reserves versions and authorizes exact recipients. The Media
maintainer supplies signed candidate and baseline-successor packages.

| Order | Check | Evidence to retain |
| --- | --- | --- |
| 1. Capture the engineering baseline | Pin the Pi SSD profile and exact Test Unit, DomD and DomA builds, DomM product and disk layout, current slot and Media fingerprint, and HAR version. Retain a known-good engineering recovery profile. | Baseline manifest, available disk space, verified boot inputs, and observed cockpit state. |
| 2. Qualify the slot-aware boot path | Run A/B selection, verified boot, retry and fallback cases on a disposable DomM profile. Use the actual Pi/Xen boot path for hardware acceptance. | Launcher choice, guest slot readback, authenticated boot inputs, retry behavior, and return to the known-good Media build. |
| 3. Run native system OTA and recovery | On the engineering Pi profile, use the signed full OTA and the normal DomM client. Confirm input availability through Activate. Exercise waiting while moving and in stationary Manual, explicit Safe Stop, DomM-only restart, native Commit, and a separate pre-commit Rollback case. Recheck the existing HAR APEX route on the same platform build. | Native status transitions, actual slot and build, input release, and both successful and rolled-back cockpit health checks. |
| 4. Deliver through AosCloud | Verify explicit and automatic verification recipients. Publish and assign the signed `sdv-media` artifact to the Pi Test Unit. Follow preparation, Safe Stop, slot switch, cockpit health, Commit, and installed confirmation. | Exact cloud and native operation, same Unit and Node, payload digest, running slot and fingerprint, matching cloud report, and separate HAR readback. DomA and DomD boot identities and the CarPlay session continue across the DomM restart. |
| 5. Restore baseline behavior and cold-boot | Install the signed higher-version baseline successor through the same cloud path. Power-cycle the SSD profile with external boot services disabled. Verify the expected slot, build, cluster, and fresh AosCloud report on the same Unit. | Second delivery record, persistence after cold boot, and measured time from Safe Stop to the first valid cluster frame and to cloud confirmation. |

**Completion criterion** · The same Pi Test Unit installs two ordered
Media system releases through AosCloud. Only DomM restarts during each
OTA activation. Native slot and build readback match the installed cloud
release. The engineering receipt includes tested pre-commit recovery and
the higher-version baseline restoration after Commit. Physical checks
cover speed, gear, RPM, Safety Monitor, DriverUI recovery, and CarPlay.

Do the boot and transport work in the engineering profile while the demo
profile serves CarPlay OTA, Jetson, and boot optimization. Schedule the
physical Media OTA slot and pin one paired cockpit build for the run.
Recheck affected boot and update evidence after integrating changes.
[Full SSD rehearsal plan][ssd-plan]

[runtime-plan]: hardware-stand-update-runtime-plan.md
[ssd-plan]: hardware-stand-demo-implementation-plan.md
[repo-boundaries]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/repository-boundaries.md>
[guest-updates]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/google-sdv-guest-updates-20261118.md>
[har-delivery]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#paired-release-on-pi>
[har-safe-stop]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-safe-stop.md>
[google-updater]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
[sdv-ab]: https://source.android.com/docs/automotive/sdv/workstreams/core/system-updates
[android-ota]: https://source.android.com/docs/core/ota/tools
[boot-control]: https://source.android.com/docs/core/ota/ab/ab_implement
[avb]: https://source.android.com/docs/security/features/verifiedboot/boot-flow#flow_for_ab_devices
