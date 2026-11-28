<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# CarPlay APK OTA work packet for the Pi cockpit

**Implementation started.** The `codex/carplay-ota` branch in
`sdv-carplay` verifies signed receiver APKs on the ARM64 builder and
prepares unsigned AosCloud component inputs. The branch will deliver a signed CarPlay
receiver APK from AosCloud to the existing Pi Test Unit, install it in DomA
at Safe Stop, and verify package version and receiver health. A second
deployment returns the receiver to baseline behavior through a newer APK.
The bench uses the pinned AAOS, Google SDV Media, and HAR builds.
[Runtime plan][runtime-plan] · [Cockpit repository ownership][repo-boundaries] · [Package preparation][package-preparation]

## Android update contract

| Area | Requirement for this work |
| --- | --- |
| Native update type | Treat the receiver as an Android **APK app update**. DomA uses an ordinary, non-staged Android `PackageInstaller` session. AosCloud represents the OEM delivery as the `carplay` component. Google SDV Update Manager's `ServiceBundleUpdatePayload` remains the APEX path for HAR in DomM. |
| Package identity | Confirm the effective application ID and signer on the active DomA build and the demo user, including any installed data-partition update. The recorded receiver ID is `com.sdv.lab.bluetoothprobe`. Android accepts the same application ID and signing certificate or a supported signing lineage. This work uses the existing signer. |
| Versions | Android allows an equal or higher version code under its normal update rules. Reserve a strictly higher `versionCode` for each new demo release. Keep the AosCloud component version and Android version code as separate fields in the release manifest. |
| Install authority | Establish the installer authority on the pinned Android build with the actual user, package target SDK, and applicable installer and update ownership. If an OEM privileged installer is required, qualify its narrowly scoped provisioning and same-partition permission allowlist on a prepared image with the existing AAOS baseline. |
| Native consent and verification | Respect Package Installer's result and Android's verification policy. Treat `STATUS_PENDING_USER_ACTION` as pending and pass any required confirmation through the native flow when permitted. A request for unattended installation is subject to Android policy. |
| Vehicle and UI gates | Safe Stop is the OEM gate for committing this APK update. Android decides whether user action is needed. If Android presents an activity or prompts for confirmation, follow AAOS UX restrictions for that display. |

[Android app update rules][android-updates] · [Install sessions and consent][android-session] · [Installer session policy][android-params] · [Privileged permission allowlist][android-allowlist] · [AAOS UX restrictions][aaos-ux] · [Google SDV update payloads][google-sdv]

The bench proof is specific to the pinned AAOS configuration and the
documented Android interfaces it exercises. Any formal Google qualification
uses its applicable platform validation program.

## What to reuse from HAR

| Reuse | Adaptation for CarPlay |
| --- | --- |
| DomD component registration and reporting | Register a distinct `carplay` runtime binding and capability on the Pi Main Node. Report the effective installed APK identity and version after a fresh native readback. |
| Signed delivery and immutable artifact handoff | Reuse verified envelope and digest handling. Deliver a single approved APK from DomD storage to an authenticated DomA client. Qualify the existing read-only guest-transfer pattern on DomA and prove that the installer can read it under its actual policy. |
| Durable operation tracking | Reuse the pattern for recording target, artifact identity, progress, and outcome. Store the Android install session ID and correlate it with the AosCloud operation. Preserve the existing HAR transaction ownership. |
| Safe Stop reader and controller hold | Reuse the enrolled vehicle-state source, freshness checks, and hold lifecycle. Add the exact CarPlay operation binding where the current path is HAR-specific. Keep HAR's existing checks and reject another Unit's evidence or hold. |

The HAR-specific APEX client, DomM restart, and Google updater transaction
remain in the HAR path. CarPlay uses Package Installer session results and
receiver readiness as its native completion evidence.
[Qualified HAR delivery][har-delivery] · [HAR Safe Stop authority][har-safe-stop]

## DomD implementation

**Owner** · Pi platform and AosEdge integration maintainers.

1. Register the OEM `carplay` component against the actual Pi Node Type.
   Record the codename and reported runtime type separately. Map the
   approved single-APK release to its application ID, signer, version code,
   artifact digest, and size.
   Reject an incompatible target before opening a guest transfer.
2. Adapt the existing authenticated coordinator to route only the admitted
   artifact to the selected DomA guest. Bind control and payload transfer to
   the current Unit, Node, and operation. Keep the APK in the local artifact
   store until DomA confirms it has staged and released the input.
3. Allow download and session preparation while CARLA is moving. Acquire
   the existing controller hold and recheck fresh Safe Stop evidence
   immediately before authorizing the native session commit. Retain the
   hold until the local outcome and receiver readiness or recovery have
   been reconciled. Report cloud confirmation as a separate observation.
4. Report the awaited Safe Stop, native install progress or user action,
   actual installed package version, and terminal outcome. After a restart
   or dropped response, query the existing DomA operation and native package
   state before deciding how to proceed. Keep the previous installed version
   visible until fresh readback proves the new one. Report component success
   after native identity and receiver readiness are verified. If installation
   succeeds but the receiver fails to start, report the actual Android version
   and the health failure.

## DomA implementation

**Owner** · AAOS integration and CarPlay receiver maintainers.

1. Add a narrow OEM install client using the standard `PackageInstaller`
   session API. Give the client an authenticated request and status path
   for the admitted CarPlay package. Use the supported installer identity
   and permission configuration for the selected build and user. Qualify
   the path with SELinux enforcing and verified boot in effect.
2. Write the APK to the installation session, close the input streams, and
   persist the correlation between the session and the DomD operation.
   Call `Session.commit(IntentSender)` after DomD authorizes activation.
   Process the native result callback, including pending user action and
   failure. Keep the
   operation pending when Android requires user action. Present its native
   confirmation only while the hold is valid and AAOS permits it on that
   display. Leave package signature and install verification with Android.
3. After native success, query the installed package and confirm its
   application ID, signer, and long version code for the demo user. Confirm
   the receiver starts and that the saved iPhone can reconnect with its
   existing pairing. Keep native install status, installed identity, and
   receiver readiness observable independently.

[Package Installer session API][android-session] · [Package Installer results][android-results]

## Bench sequence and evidence

**Owner** · Lab operator runs the named end-to-end qualification. The OEM
release manager reserves versions and authorizes exact recipients. The
receiver maintainer builds and signs the candidate APKs.

| Order | Check | Evidence to retain |
| --- | --- | --- |
| 1. Capture the baseline | Read the active Pi Test Unit and Main Node, DomA build and user, effective receiver package and signer, current APK version, HAR version, and SSD profile. Use APK 21 as the qualified behavior reference and reserve candidate numbers from live readback and the catalog. | Baseline manifest with fingerprints, versions, package identities and digests. [CarPlay APK 21 evidence][carplay-21] |
| 2. Prove native installation in an isolated DomA guest | Verify the candidate APK with `apksigner` and the recorded installed identity. Run the intended install client. Cover a valid update, wrong package or signer, a lower version, native failure or consent, and an interrupted response. Reconcile the same session on retry. | Android result and readback for each case. A blocked or pending result remains distinct from installed. [Android signing tool][apksigner] |
| 3. Qualify the DomD handoff and gate | Use the prepared Pi Test profile. Verify target binding and read-only input access. Check a moving vehicle, a stationary Manual interval, stale evidence, and a valid explicit Safe Stop. Regression-test the existing HAR delivery and hold logic on the same platform build. | Candidate stays prepared in the blocked cases. The correct operation and live hold permit the install at Safe Stop. |
| 4. Deliver the APK through AosCloud | Publish and assign one signed `carplay` component package to the exact Pi Test Unit. Check the effective recipients, including automatic verification, before publication. Stage in motion, request Safe Stop, and observe Package Installer and receiver recovery. | Same Unit and Node, selected release and digest, native session result, effective APK version, and fresh AosCloud installed report. DomA and DomM boot identities and the HAR version match the baseline. |
| 5. Verify the receiver and restore baseline behavior | Verify saved-phone reconnect, IVI video, Wi-Fi audio, touch, Apple Maps in DriverUI, and return to Media. Deliver a higher-version APK with baseline behavior through the same path. Check each version while it is active. Cold-boot the SSD profile after the second install and recheck its version and behavior. | Two complete cloud delivery receipts under the same Unit, receiver observations after both installs, and the restored baseline behavior after cold boot. |

Time the interval from Safe Stop to receiver readiness and the interval
from native success to the cloud report. Use the trace to choose the
appropriate presentation pause. The physical acceptance pass uses the
normal AosCloud and Package Installer path with ADB stopped.

**Completion criterion** · The same Pi Test Unit receives, installs, and
reports two ordered CarPlay APK releases through AosCloud. The first
demonstrates an update and the second restores the baseline behavior at a
higher version. Both pass the receiver and display checks. The signed
release manifest, supported Android installation policy, and the exact
scope of verified recovery accompany the bench receipt.

Develop and test the guest installer and DomD adapter in isolation while
the boot optimization and Jetson work use the stand. Schedule the physical
test on a pinned Pi build after coordinating with those streams. Recheck
the affected baseline if the paired build changes.

[runtime-plan]: hardware-stand-update-runtime-plan.md
[package-preparation]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/carplay-ota/docs/carplay-driverui-release.md#prepare-carplay-ota-component-inputs
[repo-boundaries]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/repository-boundaries.md>
[har-delivery]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md#paired-release-on-pi>
[har-safe-stop]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-safe-stop.md>
[carplay-21]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/carplay-driverui-release.md>
[android-updates]: https://developer.android.com/google/play/app-updates#how-android-handles-app-updates
[android-session]: https://developer.android.com/reference/android/content/pm/PackageInstaller.Session
[android-params]: https://developer.android.com/reference/android/content/pm/PackageInstaller.SessionParams#setRequireUserAction(int)
[android-results]: https://developer.android.com/reference/android/content/pm/PackageInstaller#STATUS_PENDING_USER_ACTION
[android-allowlist]: https://source.android.com/docs/core/permissions/perms-allowlist
[aaos-ux]: https://source.android.com/docs/automotive/driver_distraction/consume#caruxrestrictionsmanager
[google-sdv]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager#service-bundle-update-payload
[apksigner]: https://developer.android.com/tools/apksigner#options-verify
