<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Cockpit Computer system map for Presenter

Discussion draft, 19 November 2026

This draft records the prototype and its baseline evidence. The current
demo keeps both Health services in Pi DomD and rehearses both acts on
one Test Unit. See the [current stand scenarios](hardware-stand-demo-scenarios.md)
for the DriverUI display and HAR delivery scope.

Selecting **Cockpit Computer** opens its system map. Four domain blocks sit above a single **Xen hypervisor** layer. The hardware layer below it is labeled **Raspberry 5**. Dom0 is a compact block for Zephyr. Selecting a component opens its version evidence and update path in place.

The mockup opens on **System map**. Its Cockpit Computer tile shows only **Cockpit Computer** and **AosEdge Node**. Selecting it opens the architecture below. All component rows and the Xen/board layers use the expanded component panel, with available releases and dependencies in place and Details in a modal. Eligible simulated updates open progress in the same modal system. [Map interaction](hardware-stand-presenter-ui-flows.md#component-panels-on-the-system-map).

## Hardware and cockpit profile

The current board model is Raspberry Pi 5. The retained Lab record at 17:06 JST on 18 November lists `Domain-0`, `DomD`, `DomA` and `DomM` in the `media-har` profile. The matching boot record confirms that both Android guests and CarPlay started. DomD is the enrolled Aos node. DomA and DomM are Xen guests on the same physical computer. [Current Lab snapshot](</Volumes/SDV-Lab/Raspberry Pi 5 - SDV Cockpit/results/Lab/current.json>), [matching activation record](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-carla-viss-persistence-20261118.md), [component inventory](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-cloud-inventory-plan.md).

| Layer or domain | Installed software | Update presentation |
| --- | --- | --- |
| **DomA · Infotainment** | AAOS, CarPlay receiver and radio, and the vehicle Gateway/VHAL integration | **AAOS** is an Android A/B target. Qualify Xen boot confirmation and rollback. **CarPlay receiver** and **radio** have signed local APK update evidence from the retained checkpoint. The **VHAL/Gateway** ships with the AAOS build. |
| **DomM · Instrument cluster** | Google SDV Media OS, Vehicle Data Publisher and Data Tunnel, and HAR | **Media OS** and **HAR** get separate rows. Media OS is a system target. The active HAR package was recorded at factory `versionCode 1`. The Pi has read-only evidence of stock Update Manager readiness and HAR APEX transfer. Activation, commit and rollback remain open. The Publisher and Data Tunnel are part of the Media build in this map. |
| **DomD · Linux and Aos node** | Linux platform, AosCore, KUKSA Databroker and Vehicle Data Provider | **VDP** is a separately signed Aos component. The documented Factory baseline `1.1.0` matched the cloud inventory and catalog during recovery. Show the running slot and reported version independently with their own evidence times. The first signed successor install and rollback on the Pi remain a qualification step. **DomD rootfs** is a reported baseline with no deployable package in the recorded inventory. AosCore and KUKSA ship with the current platform. |
| **Dom0 · Xen control domain** | Zephyr, listed as `Domain-0` | Show the platform release. It has no separately qualified OTA target in this profile. |
| **Shared platform** | Xen hypervisor, Raspberry Pi 5 board, firmware and U-Boot | Show **Xen hypervisor** above **Raspberry 5**. Keep firmware and bootloader details in the platform manifest. |

[Boot and domain evidence](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-domd-boot-qualification.md), [CarPlay APK checkpoint](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/releases/v0.7.md), [HAR v1 bench checks](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-har-v1-pi-qualification-20261118.md), [Pi OTA targets](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-component-inventory.md#proposed-update-targets).

## Component card behavior

- **System map** always shows the installed stack and all four domain boundaries. Each component row names its update path, such as **AosCloud · FOTA** for VDP or **APEX** for HAR. Components shipped with a parent name the parent, such as **Bundled with DomD** for KUKSA.
- Mark proposed paths as **planned** on the map and show qualification evidence in the component details. The update path, an available release and permission to deploy are independent facts.
- In details, give the local installed version, cloud-reported version and pending target separate fields when the source can establish them. Associate every value with its source and sample time. A recorded baseline must remain identifiable as a historical observation. Enable Update only for an eligible release with a qualified operation. Explain unavailable actions beside the release choice.
- Show Brake Health and Tire Health as separate **AosCloud · SOTA** rows under **Aos services** in DomD. Each row shows its own deployment state and observed installed version. The software rows above represent the recorded platform baseline. Tegra can use the same hardware, domain and component hierarchy when its topology is known.

## Update catalog

**System map** shows what has been observed on the Cockpit Computer. **Update Catalog** remains an optional separate tab for comparing releases, including installed releases, releases for other hardware or runtimes, and candidates awaiting validation. Routine selection uses the component panel on the map. **Show on system map** returns from the catalog to the same component and domain. Each panel preserves its own release choice.

Show three independent facts in a candidate's details. **Catalog state** describes release processing. **Target compatibility** describes the hardware, runtime and component identity match. **Deployment state** describes a specific assignment, including pending, prerequisite, installed or failed where reported. Availability to deploy also depends on target authorization and qualification. Mark sample releases as illustrative in the mockup. The inventory values come from the retained bench records above.

For HAR review, show the active factory version code, proposed APEX version code, and the guest verification and restart boundary. The catalog can be explored without assigning a release.

### Component release and dependency panels

Select any component to open its expanded panel beside the architecture. **Available release** selects one exact package and, where applicable, its functional profile. Dependencies are evaluated immediately for that selection. **Details** opens the object's read-only attributes in a modal. **Install** starts a service's first installation; **Update** changes an installed service or VDP to the eligible selected release and opens its progress modal directly.

AAOS retains its Draft build, HAR retains its In validation candidate, and their Update actions stay unavailable. Components without candidates show **No published releases** rather than an empty picker. Bundled components show their owner instead of an independent release action: VHAL selects AAOS, Publisher selects Media OS, and AosCore/KUKSA select DomD rootfs. Each owner selection keeps a return action to the child on the same map. Zephyr and Xen identify the Boot profile; physical boards expose hardware attributes without a software update action.

Tire's **Select VDP** dependency action selects the provider on the same map and preselects a compatible release. **Back to Tire Health** retains Tire's release choice. The VDP modal waits for **Simulate Safe Stop**, then follows installation and separate Cloud confirmation. The Tire action stays blocked until that confirmed profile satisfies its requirement. An installed dependent service also blocks an incompatible VDP downgrade.

**Hide progress** and Escape keep the operation running. **View progress** reopens it, and completion updates the installed version on the map and panel. The runnable sample operations remain VDP and both health services. Planned Tegra components and external backend containers use the same panel/Details composition with their actual readiness limitations. The shared catalog, dependency authoring and health backend result walkthroughs remain available.

### VDP update walkthrough

This retained catalog walkthrough uses the recorded `1.1.0` baseline and the illustrative `1.1.1` release. The new panel/modal path above is the primary VDP interaction. All assignment, driving and installation events in either path are simulated.

| Step | Presenter behavior |
| --- | --- |
| Select and review | In **Update Catalog**, select the sample VDP `1.1.1` release and choose **Review update**. The confirmation names **Cockpit Computer / DomD**, the version change and the Safe Stop prerequisite. |
| Confirm and wait | **Confirm update** opens the system map with VDP selected. The map shows `1.1.0` in slot A and `1.1.1` as the pending target. The update stays **Waiting for Safe Stop** while the simulated vehicle is moving. |
| Observe Safe Stop | **Simulate Safe Stop** supplies the mock Driving Control event. The stage changes to **Installing** while slot A remains the last confirmed active slot. |
| Verify installation | The local confirmation changes the VDP row to `1.1.1`, slot B, with an **Installed** label. The inspector shows the prior AosCloud report until a second simulated event confirms the new version in the cloud inventory. Switching views preserves the current update state. |

### Brake and Tire service installation walkthrough

Both health services use the inline picker and modal path above. The shared catalog still lists their SOTA releases alongside system and firmware releases. It shows the package version, service profile and required VDP profile separately. **Package details** holds the container format and image digest when available.

- **Brake Health V1** is the installable example for the recorded VDP V1 profile. Select its release in the map panel and choose **Install**. The modal names Brake Health, its exact release/profile and target **Cockpit Computer / DomD**, then follows **Installing**, **Starting** and **Installed and Running**. The mock records the installed version at **Starting** and confirms Running after the simulated AosCore start event.
- **Brake Health V3** and **Tire Health V1** are ready sample releases that require VDP V3. Under the current VDP V1 profile, their deployment state reads **Blocked · Requires VDP V3**. The inspector shows both profiles and links to VDP on the system map. The catalog's compatibility filter excludes those releases while the requirement is unmet.

The sample VDP `1.1.1` update preserves functional profile V1. This walkthrough simulates the service assignment and lifecycle. [Prior Brake and Tire workflow](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/operations/current-demo-workflow.md).

### Linked Brake V3 walkthrough

Select Brake Health on the Cockpit Computer map and choose V3, or use **Brake Health V3 walkthrough** on System to preselect it. The initial dependency check reports **Requires VDP V3 · Installed VDP V1**. **Select VDP** retains the selected Brake release while selecting the provider on the same map. The sample VDP `1.3.0` provides functional profile V3.

Choose **Update** and supply **Simulate Safe Stop** in the progress modal. The map retains the installed Cloud release during application and while the local slot is awaiting its Cloud report. After the matching report, the map shows VDP `1.3.0` with profile V3. **Back to Brake Health** restores the original service candidate with its dependency satisfied.

Choose **Install**, or **Update** if Brake V1 is already installed, and follow its progress modal until Running. The change line shows exact releases and profiles. **Run BRAKE MANEUVER** advances the simulated capture, synthetic assessment, Gateway application and backend delivery as separate observations. **Open Brake backend** shows three correlated records after delivery. Their details link the capture, assessment and advisory and expose the original run and release provenance. The backend has no records before this sample run. Every update and result in the walkthrough is simulated. [Detailed flow](hardware-stand-presenter-ui-flows.md#brake-walkthrough-starting-state).

### Linked Tire V1 walkthrough and dependency editing

Open Cockpit Computer from **System map**, select Tire Health and choose its release in the panel. Resolve the default VDP V3 requirement by selecting VDP on the same map and updating through its progress modal. Return to Tire and select **Install**. Its modal follows Installing, Starting and Running. The existing **Run TIRE MANEUVER** and **Open Tire backend** actions generate and inspect the synthetic assessment, band transition and Gateway advisory. Tire starts with an empty record list and preserves Brake's independent results.

Open **Dependencies** for an interactive map of the selected component or backend container, its consumers and its requirements. Select a node to navigate, or a requirement on a connection to edit it. **Choose component or container** includes unconnected objects. **Add requirement** starts a link from the selected consumer; choose the required object, consumer release and accepted VDP profiles where applicable. Placement follows the object binding. The first editor authors only Requires, with no generic relationship/scope selector or separate image nodes. **Save dependency** activates the sample rule revision used by the catalog and operation checks; Cancel preserves the saved rule. [Authoring and parameter review](hardware-stand-presenter-ui-flows.md#authoring-dependencies-in-lab).

## Reference designs

| Reference | Pattern | Application to Presenter |
| --- | --- | --- |
| [QNX Hypervisor for Automotive, Figure 3](https://blackberry.qnx.com/content/dam/qnx/products/hypervisor/hypervisorAutomotive-ProductBrief.pdf) | The architecture drawing puts the cluster and infotainment guests above a shared hypervisor and hardware. | Use a visible hardware boundary, four domain blocks, and a shared Xen layer above the board. Keep domain roles legible before showing individual packages. |
| [Proxmox VE resource tree](https://github.com/proxmox/pve-docs/blob/master/pve-gui.adoc#resource-tree) | A persistent host and guest tree selects the object shown in the content area. | Use the computer selection as navigation. The Pi and later Tegra each get their own composition. |
| [Red Hat OpenShift Topology screenshots](https://developers.redhat.com/blog/2019/10/16/openshift-developer-perspective#topology-view) | A visual group encloses related components. Selecting a component opens a side panel while the group remains visible. | Place AAOS and CarPlay inside DomA, and Media OS and HAR inside DomM. Show component evidence and update state alongside the map. |
| [Mender system architecture](https://docs.mender.io/orchestrate-updates/overview#concepts) and [inventory screenshot](https://docs.mender.io/overview/inventory#usage) | Its reference architecture describes the system and each independently updated component. Inventory reports the observed component values. | Show separately versioned VDP and HAR as selectable entries with their own update routes and observed versions. Show the selected target and delivery state only when the relevant update owner supplies them. |

Use the layered map for the first screen and the side panel for component details. If a later demo needs data-flow relationships, use a separate view for those lines so the containment layout stays readable.
