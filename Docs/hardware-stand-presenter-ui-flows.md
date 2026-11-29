<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AosEdge SDV Lab flow and attribute specification

Discussion draft, 19 November 2026

Presenter opens on **System map** within **AosEdge SDV Lab**. All selectable software components, platform layers, boards and backend containers use the same component panel, with available releases and dependencies in place and details/progress in modal windows. The topology's **Demo vehicle** boundary contains **Cockpit Computer** and **ADAS/AD Computer**. The Cockpit tile shows only its name and **AosEdge Node**; hardware and VDP attributes belong in its internal architecture or details. The [Cockpit Computer system map](hardware-stand-presenter-raspberry-pi.md) shows Xen domains, installed components and update paths. The **ADAS/AD Computer** map shows the planned architecture on Tegra. The **Health backends** group opens separate dashboards for Brake Health and Tire Health.

The detailed flows cover VDP, Brake Health and Tire Health, their backends and the advisory paths. The attribute inventory covers the Cockpit Computer platform, Xen domains, AAOS/CarPlay, Media/HAR and DomD infrastructure, together with the planned ADAS/AD Computer interfaces. The object model and attribute dictionary bind each visible state to its owner and describe the evidence needed for operator actions. ADAS/AD fields and flows retain their proposed status until their source contracts and physical integration are qualified.

## Screen structure

The current component-panel interaction supersedes the previous Operate entry point and cross-screen component inspection. The broader view inventory below retains the earlier planning context. Dependency authoring, maneuvers, backend result records and the optional catalog remain separate tools.

| View | What the operator sees | What the operator does |
| --- | --- | --- |
| **Operate** | Active scenario and current step, readiness with concrete blockers, Pi and Tegra status, simulator connection and the outcome relevant to this run | Select a scenario, run or stop it, open the relevant node or operation |
| **AosEdge SDV Lab** | An OEM cloud boundary containing AosCloud, a vehicle Unit with Vehicle Gateway and two onboard Nodes, CARLA and the external Health backends | Open a computer's system map or the dashboard for either health backend. |
| **Software** | Versions grouped by selected computer. Show desired or selected, cloud-reported and locally running versions independently. Show delivery state and any Safe Stop wait for the addressed update. | Inspect or invoke a qualified release operation for an explicit recipient and version. |
| **Health dashboard** | The latest received assessment, backend receipt time and per-function history | Select a record to inspect its source, receipt and result. |
| **Activity** | Scenario steps, run results and operations in time order with owner, target and confirmation state | Open a receipt, diagnose a blocker or check an uncertain result |

The top bar carries vehicle and session context across views. On Operate, put the scenario and its primary action above the fold. Place the two computer rows and the current result underneath. Keep node logs and release history in their detail views so an operator can follow the current step at a glance. Use English for screen labels. AAOS and HAR remain the vehicle's displays.

### Component panels on the system map

Select **Cockpit Computer** on the topology to open its architecture. Selecting any component updates an expanded panel on the same map. The panel contains a short description, recorded or confirmed installed release, available releases, dependencies and the applicable **Update** or **Install** action. A release option binds package version and functional profile where applicable, for example `1.3.0 · Profile V3`; the profile is not an independent setting. Components without a functional-profile concept show their own package version or build label.

The same composition covers all 14 cockpit software rows, Xen and the board, the four planned ADAS/AD blocks and its board, and the two external backend containers. Availability remains specific to the object and release:

| Object or release state | Panel behavior |
| --- | --- |
| VDP and health-service sample releases | Keep the eligible picker, dependency checks and existing modal update/install simulation |
| AAOS Next build | Show the Draft candidate and unconfirmed target; keep Update unavailable |
| HAR Code 2 | Show the In validation candidate, Media OS placement and recorded qualification limits; keep Update unavailable |
| CarPlay receiver/radio, Media OS, DomD rootfs and backend containers | Show No published releases instead of an empty picker; explain the unavailable Update action |
| VHAL, Publisher/Data Tunnel, AosCore and KUKSA | Show the owning update unit: AAOS, Media OS or DomD rootfs. Select that owner on the same map with a return action to the child; omit an independent package action |
| Zephyr and Xen | Show the Boot profile update unit and platform attributes; omit an independent package action |
| Planned Tegra components | Show Not reported inventory, unknown requirements and pending update integration; keep Update unavailable |
| Physical boards | Show hardware identity and Details, without a software release picker or Update action |

This extends the interaction model without inventing published packages or qualifying additional update paths. A planned architecture is not an installed inventory report. A component with no declared requirement is labeled accordingly; that empty declaration is not evidence of full compatibility.

Each available picker retains a separate selection for its component. Before selection, the update/install action is unavailable. A selected release immediately reevaluates the saved dependency rules and reverse dependencies. Missing requirements remain visible beside the picker. Installed and pending versions remain separate until their existing observation owners confirm completion. Fixed bundle and placement relationships remain inventory facts; the dependency editor continues to author Requires rules.

For Tire Health V1, **Select VDP** selects the provider on the same map and chooses a compatible sample release. **Back to Tire Health** restores Tire's selected release. Local VDP installation alone does not satisfy the requirement: the matching Cloud report is still required. A version-only V1 successor leaves the V3 dependency unmet. An attempted VDP downgrade also remains blocked when an installed consumer requires V3.

| Action | Modal behavior | Underlying map behavior |
| --- | --- | --- |
| Details | Show the selected release or its absence, dependencies, update unit and expandable original runtime/package attributes | Keep the same component, location and picker selection |
| Update VDP | Start the exact eligible selection and open progress at Waiting for Safe Stop | Show the pending operation and allow progress to be reopened |
| Simulate Safe Stop | Advance the VDP operation through Installing, local-slot confirmation and independent Cloud confirmation | Keep the last confirmed installed release until the matching report |
| Install Tire Health | Start the eligible service release and follow Installing, Starting and Installed and Running | Show service lifecycle and the installed release on the Tire component |
| Hide progress or Escape | Close the window without canceling or resubmitting the operation | Preserve state and expose View progress for the same operation |
| Close after completion | Return to the selected component | Keep its new installed version and a result action for the completed operation |

These actions submit through the existing mock eligibility checks. Clicking **Update** or **Install** is the submission action; there is no second catalog page or confirmation wizard in this map path. Details is read-only. The modal uses native dialog behavior, returns focus on close and preserves open-window state through host snapshots when available. Earlier snapshots migrate to System map while retaining inventory, operations, dependency definitions and result history.

Component panels no longer require **View releases** or **Dependencies** navigation to inspect an object. The shared Update Catalog remains available as a computer tab, and dependency authoring remains a workspace tool. Planned ADAS components use the same panel and Details dialog. Each backend dashboard adds **Backend container** to inspect its container in the right panel. Selecting a received record restores the record inspector and preserves the container's release choice and all result history. A container's Details identifies its external location rather than a cockpit domain. Maneuvers and backend records keep their existing interactions.

**Map interaction validation, 19 November 2026:** one browser scenario passed at widths of 320, 450, 768 and 1,024 pixels, including dark appearance. It covered the System map entry, minimal Cockpit tile, both inline pickers, missing and reverse dependencies, provider selection and return, native Details and progress dialogs, expanded attributes, hide/reopen/Escape, Safe Stop, separate local/Cloud confirmation, Installing/Starting/Running, version-only V1 rejection, state restoration and prior-workspace migration. The retained Tire maneuver/backend, full Brake catalog/FOTA/SOTA/maneuver path, AAOS inspector, HAR update-path review and ADAS catalog also passed. No script errors or horizontal overflow were observed, and dialogs fitted the tested frames. Panel, progress, details and narrow completion views were inspected visually. All checks used local simulated state.

#### Brake Health releases and modal installation

Brake Health uses this same panel and native dialog behavior. Its picker exposes `1.0.0 · Profile V1` and `3.0.0 · Profile V3`. V1 accepts VDP V1, V2 or V3, while V3 requires VDP V3. The panel evaluates the selected release rather than assuming the requirement of the currently installed one. The Dependencies editor also opens the rule for the selected candidate.

With V1 installed, selecting V3 retains V1 as the installed release and shows the missing provider requirement. **Select VDP** stays on the map and supplies **Back to Brake Health**, preserving the selected Brake release independently of Tire's choice. V3 remains unavailable until the matching VDP V3 Cloud report arrives.

An absent service uses **Install**. A different release of an installed service uses **Update**, while selecting its current release shows **Installed**. The progress modal names Brake Health and shows the exact old/new versions and profiles. During Installing, the panel retains the previous installed release. At Starting, the new package version becomes visible; completion still waits for Running. Hiding the modal, Escape and snapshot restoration retain the same operation. A completed Brake V3 installation blocks an incompatible VDP downgrade through the existing reverse check.

The System shortcut **Brake Health V3 walkthrough** now selects Brake on the map with V3 preselected. The manual catalog remains available. Brake maneuver eligibility and backend records retain their existing functional-profile and original producer bindings.

**Brake modal validation, 19 November 2026:** one browser scenario passed at widths of 320, 450, 768 and 1,024 pixels, including dark appearance. It covered V1 installation with VDP V1, V3 blocking, independent component selections, the VDP dependency detour and return, Safe Stop and separate Cloud confirmation, a V1-to-V3 service update, old/new release and profile display, Details attributes, hide/reopen/Escape, saved dependency rules, native dialog restoration, migration from snapshots without a Brake picker and the VDP downgrade guard. Brake and Tire maneuvers/backend provenance, Tire installation, AAOS inspection, HAR review and planned ADAS catalog checks also passed. No script errors or horizontal overflow were observed; dialogs fitted the tested frames. The Brake panel, upgrade progress and light/dark completion windows were inspected visually. All operations and results remained simulated.

**All-component validation, 19 November 2026:** one browser scenario passed at 320, 450, 768 and 1,024 pixels, including dark appearance. It inspected all 23 selectable software/platform/hardware/container objects and their native Details dialogs, including expanded attributes and nonempty values. It covered bundle-owner navigation and return, HAR placement navigation, independent release choices, Draft/validation/unpublished/planned restrictions, selected ADAS and container restoration, in-progress Brake restoration and snapshots missing the new fields. The retained VDP Safe Stop/local/Cloud path, Brake V1-to-V3 update, Tire installation, reverse-dependency guard, both maneuvers and correlated backend records also passed. No runtime errors or horizontal overflow were observed, dialogs fitted their frames, and the saved snapshot stayed below 16 KiB. HAR, bundled KUKSA, the dark AAOS Draft dialog, a narrow planned ADAS dialog and the external container panel were inspected visually. These checks exercise the local mock only; no new physical update path or backend deployment was qualified.

### Previous Operate Tire prototype

The following records the prior iteration. It is no longer the default entry point or the visible VDP/Tire map flow.

Operate is the default workspace. The application name remains visible above the current view title. Persistent **Operate** and **System** navigation keeps task execution separate from architecture exploration. **Dependencies** remains a secondary configuration entry; its editor and saved-rule checks are preserved. The System topology retains the Brake walkthrough entry. Its Tire entry now opens Operate.

Operate shows one Tire Health goal, the explicit target **Cockpit Computer / DomD**, a five-stage sequence and one primary action for the current stage. The goal and target remain the same while the underlying VDP and SOTA operations advance.

| Stage | Main information and action | Completion evidence |
| --- | --- | --- |
| Preparation | Show the missing requirement once, alongside installed VDP. **Review preparation** names the exact provider release and Tire Health release. **Confirm VDP update** starts the reviewed provider operation | The saved rule set, target match and reverse dependencies still permit the exact candidate at submission |
| VDP update | Wait for **Simulate Safe Stop**, then show Installing and Confirming VDP with AosCloud in the same workspace | Separate local-slot installation and matching Cloud report. Local success alone does not enable service installation |
| Installation | **Review installation** shows Tire Health 1.0.0, the DomD target and confirmed VDP. **Confirm installation** follows Installing, Starting and Running without leaving Operate | The exact service release reaches Running; all applicable sample input and dependency checks remain satisfied before the maneuver |
| Maneuver | **Run TIRE MANEUVER** follows collection, assessment and Gateway application while retaining pending backend receipt | The sample run's three correlated records are received independently of the Gateway outcome |
| Result | Lead with **Replacement recommended**, condition score, valid sample count, Gateway outcome and backend receipt. **View result details** opens the Tire backend | Records retain the original run and service/VDP release provenance. Gateway application is not native vehicle-display confirmation |

The preparation plan selects an eligible VDP package bound to the required functional profile. A version-only V1 successor does not satisfy the default V3 rule. An already compatible VDP is shown as satisfied, and **Continue to installation** skips the provider update. No compatible candidate, or another unmet installation requirement, leaves the journey in Preparation with a compatibility-details action.

Review and confirmation retain a binding to the consumer release, installed Cloud VDP and dependency revision. If that configuration changes while exploring details, the stale plan cannot submit; the operator reviews preparation again. Canceling review does not start an operation. Each mutation still reevaluates its applicable eligibility checks.

**System map** and **Update Catalog** detail actions preserve the Tire goal and show a compact current-step ribbon with **Return to Tire Health demo**. The result backend uses the same return path. Operations continue to advance in these detail views. Operate replaces the old parallel update and maneuver strips with one current-step surface; completed preparation is available under **Completed steps and release details**.

Host state preserves the workspace, reviewed plan and underlying operations when available. Earlier snapshots open on Operate while retaining installed software, in-progress operations, saved dependencies and result history. The fixture still represents one maneuver per service. All operations, Safe Stop events and results are simulated; physical owners and native display integration retain their existing qualification status.

**Operate validation, 19 November 2026:** one browser scenario passed at widths of 320, 450, 768 and 1,024 pixels, including dark appearance. It covered the default workspace, preparation review/cancel, compatible VDP candidate selection, Safe Stop, independent local/Cloud evidence, service Installing/Starting/Running, maneuver/assessment/Gateway/backend phases, result links, exploration and return, stale-plan invalidation after dependency edits, skipping an already compatible provider, in-progress restoration and legacy workspace migration. Brake's manual walkthrough and the reverse-dependency downgrade guard also passed. No script errors or horizontal overflow were observed. The default desktop primary action was within the initial 768-pixel height.

## AosEdge SDV Lab and computer navigation

**OEM cloud** is the manufacturer's management environment. It contains **AosCloud** for Unit management and software delivery. The separate vehicle boundary represents one **Aos Unit**. Cockpit Computer represents the enrolled Main Node, whose AosCore runtime is in DomD. ADAS/AD Computer represents the planned Secondary Node on Tegra. The cloud connection terminates at the Main Node. The two computers are expected to communicate over a high-speed in-vehicle network, shown as a dashed connection inside the vehicle boundary. The network technology and link rate are to be determined. [AosCore multi-Node operation](https://docs.aosedge.tech/docs/aos-core/multi-node/), [current cockpit inventory](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-cloud-inventory-plan.md).

Place CARLA outside the logical vehicle boundary. Show Vehicle Gateway inside it, with a separate VISS branch to each computer's VDP. The cockpit VISS path has bench evidence. The Tegra VDP and its direct VISS path are planned. Camera, LiDAR and radar follow a separate planned path from CARLA to the Sensor Interface and ADAS/AD on Tegra. Bench hosting is recorded separately from logical placement. [Bench signal path](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-carla-viss-persistence-20261118.md).

Show the return path from ADAS/AD Computer through Vehicle Control Interface to Vehicle Gateway as **Motion control · Planned**. Give it separate connections from the inbound VISS paths. The mockup represents the planned interfaces and direction of commands.

Place **Health backends** below Cockpit Computer, outside the vehicle boundary. Group the external **Brake Health** and **Tire Health** backends in that panel. A single vertical **Health results** arrow represents both service result flows. The two backends retain their separate interfaces and stores. OEM cloud is a separate boundary for Unit management and software delivery. [Backend placement and contracts](hardware-stand-vdp-health-design.md#placement-of-the-health-components).

Select Cockpit Computer to open its internal architecture; other node navigation retains its existing tab behavior. **System map** returns to the topology and focuses the originating node. The previous Operate entry is hidden in the current map prototype.

Within the computer, **System map** and **Update Catalog** use its own component and release scope. Returning to Cockpit Computer restores its selected component or release and shows the current VDP operation. The Tegra catalog stays empty until target components and update paths are defined.

On the Cockpit Computer map, Brake Health and Tire Health appear under **Aos services** in DomD. Each row shows its deployment state and opens its release/dependency panel in place. Installed versions come from the service inventory. [SOTA installation walkthrough](hardware-stand-presenter-raspberry-pi.md#brake-and-tire-service-installation-walkthrough), [health component placement](hardware-stand-vdp-health-design.md#placement-of-the-health-components).

### ADAS/AD Computer system map

Lay out two independent input paths above the ADAS/AD workload. **Vehicle Data Platform** receives vehicle state directly from Vehicle Gateway over VISS. **Sensor Interface** receives sensor streams from CARLA. Start the workload integration with RGB camera frames and ego state. Treat VisionPilot as the first candidate for the workload. LiDAR and radar transport and the interfaces for those feeds remain open. [VisionPilot and Tegra research](visionpilot-jetson-orin-research.md).

Put **Motion control · Planned** below the workload and show its route through Vehicle Control Interface to Vehicle Gateway. Keep Tegra as the hardware base and label the computer **Aos Secondary Node · Planned**. Selecting a block shows its source or destination and open integration decisions. Add runtime and version details when the first observed inventory is available.

### Brake Health and Tire Health dashboards

Select either backend under **Health backends**. Each dashboard shows the latest assessment received for the selected Unit and the latest durable receipt timestamp. The record history uses source time. Selecting a record shows source time, backend receipt time, delivery state and function-specific data. Returning to topology focuses the originating backend. The mockup uses a dated synthetic sample run.

| Dashboard | Summary | Records and drill-down |
| --- | --- | --- |
| **Brake Health** | Assessment band and synthetic condition score | Brake capture with received sample and phase counts. Assessment with peak deceleration, active braking time and speed reduction. Advisory fact with recommendation, gateway state and expiry. A capture-only release can populate capture history before any assessment or advisory exists. |
| **Tire Health** | Accepted condition band and sample-based confidence | Assessment with condition score, confidence, valid sample count and source time. Condition band transition with previous and new band. Advisory fact with recommendation, gateway state and expiry. |

Use the backend's receipt to establish durable ingestion. Read advisory publication from its exact correlated record and driver-display confirmation from native Driver Advisory. Lifecycle and installed release come from AosCloud and runtime inventory. With no assessment received, show **No assessment received** in place of a condition band. Keep the most recent record's source time visible if new records stop arriving. [Brake Cloud query contract](/Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/brake-cloud-api/README.md), [Tire Cloud query contract](/Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/tire-cloud-api/README.md), [current demo workflow](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/operations/current-demo-workflow.md).

## Vehicle, nodes and readiness

The Presenter vehicle binds local node identities to one CARLA session. Store cockpit and ADAS/AD roles independently of networking and display names. AAOS and Media/HAR appear as Xen guests under the Cockpit Computer. Tegra is **Planned** until configured in the Unit. A configured Tegra with stale telemetry becomes **Stale**, or **Unreachable** once its owner can establish loss. The UI also supports a locally connected Tegra before cloud registration. Vehicle Gateway appears as a vehicle function. The onboard computer list contains the two node roles.

Define readiness per scenario. **Cockpit walkthrough** needs the Pi and the required simulator and display observations. **Brake Health** and **Tire Health** add their respective VDP capabilities, service readiness and the observations required by the chosen story. **ADAS/AD walkthrough** requires an integrated Tegra workload and an active input feed. A missing Tegra therefore leaves cockpit and health scenarios available, assuming their own prerequisites are ready. If one node loses telemetry during a run, identify the affected step and owner and preserve fresh observations from its peers. [Current Pi inventory](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-cloud-inventory-plan.md).

## Operator flows

| Flow | Operator sequence | Confirmation and exception |
| --- | --- | --- |
| **Open and prepare** | Open Operate, confirm the selected vehicle and choose a scenario. Read the prerequisite checklist. Open the responsible tool when a required dependency needs preparation. | Opening the view reads current state. Missing data shows the affected dependency and leaves Run unavailable only for scenarios that need it. |
| **Run and observe** | Select **Run scenario**. See the current step, node status and result on Operate. Open the relevant node or receipt without losing the run context. | Show **Starting** after submission and **Running** once the owner confirms. For health scenarios, distinguish a service result, Gateway-confirmed advisory and backend receipt. |
| **Stop and run again** | Select **Stop scenario** and observe the outcome. Start a new run explicitly when the scenario is ready again. | Show **Stopping** until the owner confirms. The stop applies to the selected scenario and its owned actions. If the outcome is uncertain, reconcile with the owner before retrying. |
| **Update VDP** | Open Cockpit Computer, then Update Catalog, and choose the exact VDP release. Review the target and requested effect. Follow the addressed operation and use native Driving Control for Safe Stop. | Show publication, assignment, pending, Safe Stop wait and installed readback as separate states. Native Driving Control and the existing runtime gate own Safe Stop. AosCloud supplies installed-release confirmation. Additional local observations retain their own source and time. |
| **Use Tegra when it joins** | Open Computers and verify the observed workload and feed. Choose an ADAS/AD scenario that declares both the workload and the input source it requires. Watch both nodes while it runs. | The Tegra adapter must establish workload readiness. Present separate node outcomes if a coordinated scenario is partly applied or loses one node. |

Use existing scenario, release and Lab operation owners behind Presenter. Each action carries its scenario run or exact target and reports its own observed result. Start with Run and Stop for one supported Pi-only scenario. Keep raw driving input in native Driving Control. Add an ADAS/AD workload action only once its owner, eligible scenarios and observed result are defined. [Existing Demo Control ownership and reconciliation](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/demo-control.md), [layered Presenter behavior](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/planning/active/presenter-layered-streamlining.md).

## Review cases

1. **Pi-only stand.** Open Presenter and run one supported scenario using the same screen for the action, active step and result. Tegra reads **Planned**. Selecting the ADAS/AD scenario identifies the unavailable prerequisite.
2. **Two-node profile.** Both node rows show fresh, independent observations. Lose the Tegra feed while Pi remains live. Only the Tegra-dependent scenario gets a readiness blocker.
3. **Uncertain action.** Lose the response after Run or Stop. Reopen Presenter, find the operation in Activity and reconcile it with the owning tool before issuing a new action.
4. **VDP update in progress.** Observe Pi's pending target in Software while the running version remains visible. After a confirmed Safe Stop and slot switch, verify local runtime and cloud readback independently.

## Object model

Containment describes the vehicle and its hardware, domains and software. Execution relationships connect a service definition to its running instance. Release, operation and result records refer to those objects through explicit identities. The logical backend boundary remains external to Demo vehicle even when a backend shares a physical bench host with the simulator.

| Object | Identity and relationships | Purpose in this flow |
| --- | --- | --- |
| Vehicle | Presenter vehicle reference bound privately to the exact AosCloud environment, Unit and system UID | Scope software, operations, source attachment and backend queries |
| Computer | Stable computer reference, vehicle role and the associated Aos Node reference | Place Cockpit Computer and the planned ADAS/AD Computer |
| Domain | Computer reference plus the domain identity from Lab inventory | Place DomD and the other Xen guests |
| Component | Native component identity within the selected Unit, plus its displayed placement | Identify VDP independently of any release |
| Service | Native service identity and Subject assignment | Identify Brake Health independently of its current instance |
| Runtime instance | Exact native service, Subject, instance index and instance ID, joined to its hosting Node | Correlate lifecycle, function observations and products |
| Package release | Exact native release identity and immutable package metadata | Associate a version with its functional profile, architecture and update path |
| Backend | Logical product identity, configured current-Unit scope and hosting reference | Locate Brake ingestion and query interfaces |
| Backend container | Deployment reference and observed host container identity | Inspect the backend process, image and persistence |
| Operation | Existing owner operation reference, recipient and selected release or scenario | Follow an update or scenario through uncertain responses and recovery |
| Product record | Original window, assessment, event or advisory identity and provenance | Show functional results and their causal relationships |
| Receipt | Original durable receipt identity and canonical message key | Confirm storage of one exact message |

The first containment path is **Demo vehicle → Cockpit Computer → DomD → VDP and Brake Health**. DomD contains the AosCore runtime for the Main Node. DomA and DomM retain their Xen guest identities within Cockpit Computer. Map each native Aos Node to its physical computer and execution environment explicitly.

The Brake execution path is **Brake Health service → native runtime instance on DomD**. Its product path ends at **Brake Health backend → backend container → persistent store**. The advisory path is **Brake Health → KUKSA → VDP → Vehicle Gateway**, with Gateway status returning along the qualified interface. A release can be referenced by several operations and instances while each result retains its original producer binding. [Native runtime provenance][runtime-provenance], [backend authority][brake-api].

## Attribute dictionary conventions

The names in this dictionary describe Presenter concepts. Existing wire fields and read-model paths are included where established. Implementations should reuse those representations and their selectors. Hardware mappings marked **Open** require an agreed adapter or source mapping before the associated live UI claim can be made.

| Evidence classification | Meaning |
| --- | --- |
| Reference implemented | Present in the accepted contract and current reference implementation. Qualification is scoped by its recorded baseline. |
| Bench recorded | Established by a dated physical stand observation. The recorded value remains historical until refreshed. |
| Proposed presentation | A display or composition decision for this physical stand specification |
| Open | An unresolved source mapping, qualification or product decision |

A property can have an implemented reference representation and an open physical adapter. The existing mockup's sample values carry sample provenance throughout the view. [Contract implementation scope][contract-status], [observation read model][observation-model].

### Observation metadata

Each changing value uses the existing observation model or an explicit mapping to it. Static manifest values retain their artifact identity and verification source.

| Attribute | Type and meaning | Source and update rule | Use |
| --- | --- | --- | --- |
| `value` | Typed value or null | Owner response or a documented derived selector | Render the actual value with the evidence state |
| `source` | Owner, interface and fixture provenance | Adapter mapping for the field | Identify who establishes the displayed fact |
| `sourceTimestamp` | Source timestamp or null | Preserve the original source time when reported | Show event or observation age |
| `readCompletedAt` | UTC timestamp of the completed read | Presenter adapter | Describe when the read completed |
| `state` | Existing observation state | Preserve `CURRENT`, `STALE`, `UNKNOWN`, `INCOMPLETE`, `REDACTED` and `NOT_APPLICABLE` semantics | Explain availability and whether a decision can use the value |
| `transport` and `reason` | Classified read outcome and bounded explanation | Existing adapter classifications | Explain denied, unavailable or invalid reads |
| Object binding | Opaque references to the current vehicle, computer, component, service and release as applicable | Exact private identity match before projection | Keep results from other instances or releases in history |

The current platform wrapper also exposes `UNAVAILABLE` for a Cloud read. Preserve that wrapper's classification when composing the view. Use the source policy for freshness. A successful refresh retains the source timestamp supplied by the source. Zero, an empty complete inventory, unavailable inventory and a field outside the component's capabilities each have their own meaning. [Observation states][observation-model], [platform model][platform-model].

Browser identity fields use the existing opaque Presenter references. Private adapters perform exact Unit, service, Subject and instance matching. The retained v2 native product identity includes `serviceId`, `subjectId`, `instanceIndex` and `instanceId`. Queue retries retain the original package release and identity. [Native runtime provenance][runtime-provenance], [correlation and audience projection][correlation].

### Vehicle and execution placement

| Attribute | Type and meaning | Authority and availability | Presentation and flow |
| --- | --- | --- | --- |
| Vehicle label and reference | Display name and stable Presenter reference | Existing selection model, physical binding Open | Header and operation recipient |
| Cloud environment | Configured environment reference | Existing selected Cloud context | Confirmation and source details |
| Vehicle role | Exact selected Unit role | Native binding. Role mapping for the physical Pi Open | Select the applicable operation and runtime policies |
| Computer role | Cockpit or ADAS/AD | Proposed topology configuration | Node title and navigation |
| Node reference and connection | Native Node binding and reported connection state | Cloud inventory. Physical mapping Open | Reachability and hosting details |
| Hardware and domain placement | Manifest strings and stable placement references | Bench recorded for Cockpit Computer, planned for Tegra | System map and release target matching |

Cloud environment and vehicle role are independent attributes. The effective Safe Stop policy follows the qualified role and runtime policy. The readiness of a particular component or function has its own evidence. [Safe Stop policy][safe-stop], [current operator workflow][workflow].

### VDP component and release

| Attribute | Type and meaning | Authority and refresh | Presentation and flow |
| --- | --- | --- | --- |
| Component identity | Native component ID, type and displayed title | Cloud component inventory and manifest. Bench recorded Pi codename `vehicle-data-provider` | Select the exact target and find its releases |
| Installed release | Native release reference and version string | `installed_component.id` and `.version` in the Cloud projection | Installed software on the map and update comparison |
| Installed functional profile | `VDP_V1`, `VDP_V2`, `VDP_V3`, or unconfirmed | Existing `installedProfile` binding of Cloud installation to exact package metadata | Evaluate service compatibility |
| Profile evidence | Current, stale or unknown with release binding | Existing `confirmedInstalledProfile` selector | Explain unresolved profile or old installation evidence |
| Pending release and status | Nullable target version and reported update status | `pending_component`, `pending_component_status` and `pending_component_error` | Show the update independently of the installed release |
| Candidate compatibility | Architecture, component identity and runtime requirements | Selected release metadata and verified target mapping | Explain eligible target and unresolved requirements |
| Update method | FOTA through AosCloud and the OEM component runtime | Qualified package and runtime path | Component row and confirmation |
| Safe Stop observation | Runtime wait or qualified control-state observation with its source | Existing runtime and Driving Control owners. Physical Presenter mapping Open | Explain the wait and subsequent progress |
| Local slot or provider observation | Optional version, slot and provider result | Dated Lab record or an explicitly qualified hardware source | Supplementary component details |

AosCloud establishes Cloud-confirmed installation. The exact installed release and verified package metadata establish the functional profile. Supplemental slot evidence carries its own timestamp. The local provider's current processing state needs functional observations from its qualified owner. The current Cloud projection explicitly reports `NOT_REPORTED_BY_CLOUD` for VDP process state and data readiness. [Cloud profile binding][active-vdp], [platform model][platform-model], [Pi component inventory][pi-components].

Package release numbers, VDP functional profiles and contract document versions are distinct identities. The VDP compatibility family document is version `1.0.1`. A package with a higher release number can retain profile V1. The mockup's `1.1.0 → 1.1.1` example preserves V1. The advisory walkthrough requires an exact release bound to V3. [VDP compatibility][vdp-compatibility], [mockup release example](hardware-stand-presenter-raspberry-pi.md#vdp-update-walkthrough).

### Brake service and runtime container

| Attribute | Type and meaning | Authority and refresh | Presentation and flow |
| --- | --- | --- | --- |
| Service reference and title | Service identity with the selected Subject | Cloud inventory `service` and `subject` | Component row and operation recipient |
| Installed package release | Exact immutable package version | Cloud `service_versions.installed_service_version` | Map, catalog comparison and current producer matching |
| Functional profile | Brake V1, V2 or V3 | Verified package metadata. Reported `serviceProfile` remains producer provenance | Explain capture, analytics or advisory capability |
| Required VDP profile | Profile requirement from the accepted matrix | Existing `installedCompatibility` selector | Requirement guidance and scenario readiness |
| Pending release and error | Nullable pending target, status and error | Cloud service version and instance error fields | Update progress and actionable failure |
| Runtime instance reference | Exact native binding, projected as opaque references | Cloud instance inventory matched privately to producer provenance | Select the current instance and its resources |
| Hosting Node | Instance placement reference | Cloud instance `node_id`, mapped to DomD | Show where this instance executes |
| Process state | Reported run state and bounded Aos or exit errors | Cloud instance `run_state` and error fields | Show Starting, Running or the reported issue |
| Package image details | Format, architecture and image digest when available | Immutable package manifest and delivery inventory | Package details and compatibility diagnostics |
| Declared resources | CPU quota in DMIPS and memory/storage limits in bytes | Immutable native package configuration | Detail view when investigating resource limits |
| Observed resources | Consumption samples for the exact Node or service instance | Native Cloud resource observations | Optional diagnostics using source time and units |

For a service to read **Running**, reuse the current-instance and exact-release checks in the existing `serviceRunning` selector. Process state, compatibility and the function's input/activity/advisory observations remain separately inspectable. Native AosCore owns service execution and resource accounting. Image metadata stays in package details, while current product messages use native identity and release provenance. [Software state selectors][software-selectors], [Brake runtime][brake-runtime], [native runtime provenance][runtime-provenance].

### Compatibility and function observations

| Brake profile | Accepted installed VDP profiles | Functional result | Advisory support |
| --- | --- | --- | --- |
| V1 | V1, V2, V3 | Finite capture window | Not supported |
| V2 | V2, V3 | Window and synthetic assessment | Not supported |
| V3 | V3 | Assessment with retained model state | Supported through the typed advisory chain |

**Requires VDP V3** is evaluated by the Lab dependency check before a Lab-managed installation or update in the first physical stand release. The operator decision of 19 November 2026 introduces this temporary application preflight while native platform dependency enforcement is pending. Lab uses the accepted compatibility matrix and exact Cloud/package evidence, then submits an eligible operation through the existing native owner. Service-local input validation and scenario readiness continue to use their own observations. [VDP compatibility rules][vdp-compatibility], [Cloud and local evidence ownership][active-vdp].

### Dependency definitions and enforcement

The first Lab release has a versioned dependency registry shared by the map, Update Catalog, dependency view and command preflight. It defines requirements for component and service releases and their verified functional profiles. Installed inventory supplies the observed providers. The existing VDP compatibility contract is the initial source for the Brake and Tire rules.

Dependency enforcement in Lab is an operator decision. The registry structure, dedicated view and evaluation behavior below are proposed design details. The operator expects an upcoming AosEdge platform release to provide native dependency checks. Its exact release, metadata format and result interface remain Open.

| Definition attribute | Meaning |
| --- | --- |
| Registry revision | Version of the Lab rule set used for an evaluation |
| Consumer binding | Component or service identity and the exact release or verified functional profile to which the requirement applies |
| Provider binding | Required component or service identity |
| Accepted profiles and capabilities | Explicit accepted provider profiles and required capabilities, with contract identity where applicable |
| Release constraint | A package version constraint when explicitly required by the originating metadata |
| Placement scope | Same runtime environment, same Node, same vehicle or an explicitly bound external endpoint |
| Applicable operation | Installation, update or provider removal/replacement as appropriate for the rule |
| Relationship kind | Package composition, execution placement, declared installation compatibility or an operational data connection |
| Rule provenance | Package/manifest reference or accepted contract identity and revision |
| Display description | Human-readable requirement and a link to the provider's releases or details |

Verified package metadata supplies requirements when it declares them. The initial registry imports or references the accepted VDP matrix and binds it to exact release metadata for packages that need that mapping. The Lab Dependencies editor authors the configuration and creates a saved revision used by the views and command checks. The native metadata mapping will be specified when its contract is available.

| Consumer profile | Provider and scope | Accepted profiles |
| --- | --- | --- |
| Brake Health V1 | VDP in the service's DomD execution environment | VDP V1, V2 or V3 |
| Brake Health V2 | VDP in the service's DomD execution environment | VDP V2 or V3 |
| Brake Health V3 | VDP in the service's DomD execution environment | VDP V3 |
| Tire Health V1 | VDP in the service's DomD execution environment | VDP V3 |

Each row retains the required capabilities and contract provenance from the accepted matrix. Profile V3 is resolved through verified package binding. A VDP installed on a peer computer satisfies a dependency only when the rule explicitly permits that placement. A pending provider update remains pending until its installation is confirmed. [Compatibility matrix][vdp-compatibility], [installed-profile evidence][active-vdp].

| Evaluation attribute | Meaning and use |
| --- | --- |
| Result | Satisfied, unsatisfied or unknown |
| Required and observed provider | Show the selected requirement alongside the exact installed provider evidence |
| Missing requirements | List the unmet profiles, capabilities or required provider binding |
| Evidence state and time | Preserve current, stale, unavailable or incomplete source evidence |
| Evaluation binding | Consumer release, recipient, operation type and registry revision |
| Checked by | Lab preflight or native platform enforcement, recorded with the operation |
| Next action | Open the provider's releases, refresh the relevant source or inspect the blocking dependency |

Satisfied dependencies allow the operation to proceed through its remaining native checks. Unsatisfied dependencies block submission and show the missing requirement. Unknown dependency evidence shows **Cannot verify dependencies** and blocks submission until the relevant source can establish the result. A same-release repair uses the rule and installed-state evidence applicable to that operation.

Evaluate requirements when reviewing a candidate and again immediately before submitting a Lab-managed operation. Presenter and Lab command entry points use the same command-layer evaluator. Record the recipient, consumer release, registry revision and evidence references with the existing operation result. An operation whose outcome is uncertain follows the existing reconciliation path.

Provider replacement, downgrade and removal also evaluate reverse dependencies against the intended resulting configuration. For example, a proposed VDP V3 to V2 change identifies an installed Brake V3 or Tire V1 consumer as a blocker. The operator can inspect the affected consumers and their compatible release options before submitting a revised operation. The first check covers Lab-managed operations. Independent changes made through other owners are reflected by refreshed inventory and functional observations.

### Dependency presentation

Open **Dependencies** from AosEdge SDV Lab to inspect an interactive map centered on the selected component or backend container. Consumers appear on the left, the selected object in the center and its required components on the right. Arrows point from consumer to required component. The narrow layout stacks these groups and retains orthogonal connectors. Only the selected object's neighborhood is drawn, avoiding unrelated crossing paths.

Select a node to recenter the map, or a requirement attached to a link to edit it. **Choose component or container** opens the grouped object inventory, including objects without dependencies. Multiple releases of one consumer share a node but retain separate requirement buttons. The map shows both outgoing requirements and incoming dependents. Update Catalog and confirmation continue to use the same saved rules as mockup command preflight.

### Authoring dependencies in Lab

The operator decision requires dependency authoring within Lab. Open **Dependencies** from AosEdge SDV Lab or the selected component/release. Select the consumer node, choose **Add requirement**, then select the component or container it requires. The map previews the draft link. Select an existing requirement to change its required component or accepted profiles. The current mockup uses saved rules in the Brake and Tire installation checks.

| Editor field or action | Meaning and current mockup behavior |
| --- | --- |
| Consumer | The component or container selected on the map; displayed as context rather than a second picker |
| For release | Select the exact consumer release when several are known. A single release is shown as text. Objects without a catalog release use their component/container identity |
| Requires | Select the required component or container on the grouped map picker |
| Accepted VDP profiles | For a VDP requirement, choose the accepted functional profiles. This distinguishes a compatible contract from a package version increment |
| Save dependency | Validate the object/binding fields and activate a new saved mockup revision |
| Delete | Remove the selected relationship and activate a new saved mockup revision |
| Cancel | Discard the draft and retain the last saved requirement |

Edits remain draft until Save. The editor validates known object references, distinct consumer/provider, profile selection, duplicate bindings and circular requirements. The catalog, confirmation and command checks use the last saved revision. A changed requirement immediately reevaluates eligible actions and reverse dependencies. The mockup preserves saved rules, map focus and the editor draft through host widget state when available.

### Dependency parameter review

The first editor focuses on one explicit meaning: **this consumer release requires this installed component**, with accepted functional profiles where the current compatibility matrix defines them. Other relationship types retain their existing system meaning without becoming editable installation requirements.

| Parameter or concept | Current decision and reason |
| --- | --- |
| Consumer identity | Keep. It identifies the component or container whose installation is being checked |
| Consumer release | Keep when known. Brake V1 and Brake V3 have different VDP requirements |
| Required component identity | Keep. It identifies the actual supplier rather than an abstract class of software |
| Accepted VDP profile set | Keep for VDP. V1/V2/V3 represent functional compatibility, separately from package versions |
| Installed provider evidence | Show read-only. The operator must see what is being checked against the requirement |
| Generic relationship selector | Remove from this editor. Only Requires is authored here |
| Manual placement scope | Remove from input. Resolve placement from the chosen objects. VDP stays bound to the consumer's domain; it cannot be relaxed to a peer Node through this editor |
| All releases versus functional-profile versus exact-release modes | Replace with one consumer release binding, or component identity when a release is unavailable. Avoid overlapping ways to express the same rule |
| Exact provider package release | Defer. None of the current Brake/Tire compatibility requirements needs an exact VDP package pin |
| Separate container and image nodes | Keep the container as the dependency object. Its image belongs in deployment/release details; an image-to-container reference adds no compatibility condition here |
| Bundled with, runs on and consumes data from | Keep as inventory composition, placement and runtime-input facts. They are not editable installation dependencies in this first view |
| Rule ID, revision and provenance | Keep rule ID and revision internally, with the saved revision displayed. Source provenance stays with the accepted definitions and planned native mapping; none is an operator field |

The existing fixed inventory relationships still supply bundled-component update labels and runtime input prerequisites. Received results keep their original run and release provenance independently of dependency edits. Backend containers begin without invented installation dependencies on their producers; a service-to-backend data path is not itself an installation requirement. Container requirement editing is demonstrated with local sample definitions only; backend deployment operations are not implemented by this mockup.

### Proposed dependency model storage

Use a versioned Lab model with stable object references, a relationship registry and release bindings. The object inventory is populated from the existing topology, package catalog and native runtime adapters. The editor writes consumer release, required component and accepted profiles. Placement is resolved from the object binding and originating contract. Dynamic installed versions, process state and observations are resolved at evaluation time.

The proposed implementation location is `contracts/lab-dependencies/` in the Lab application project. A closed `dependencies.schema.json` defines the model and `dependencies.v1.json` supplies the initial definitions imported from accepted contracts. The Lab configuration owner persists edited revisions through the existing application configuration mechanism. Each saved revision records its origin and can be associated with an operation's preflight result. The exact persistence adapter remains a design decision.

A proposed normalized rule has this shape.

```json
{
  "id": "tire-v1-requires-vdp-v3",
  "consumerRef": "tire-health",
  "consumerReleaseRef": "tire-health-v1-package",
  "relationship": "requires",
  "providerRef": "vehicle-data-provider",
  "acceptedProfiles": ["VDP_V3"],
  "scope": "sameExecutionEnvironment",
  "origin": "labConfiguration"
}
```

The normalized model resolves native IDs privately and retains their manifest/contract provenance. Native package requirements retain their exact release binding when imported. Model versioning, import reconciliation and the future platform dependency interface will be defined with that integration. In the current mockup, authored rules and object identities are sample data held in widget state.

For Brake V3 with VDP V1 installed, show **Requires VDP V3 · Installed VDP V1** and **View VDP releases**. After a confirmed compatible VDP installation, the requirement becomes satisfied and the install action becomes available when its other conditions are met. The operator flow remains consistent as enforcement moves into the platform.

### Transition to native dependency enforcement

Qualify the platform's dependency support for the addressed Unit/runtime and applicable operation. Match its native metadata and results to the Lab dependency model. Transfer the covered enforcement to the native owner and use the platform's outcome for the existing Lab UI. The Lab retains dependency inspection and displays the native requirement and blocking reason.

Retire the corresponding Lab checks after equivalent accepted, rejected and unknown-evidence cases have been demonstrated through the native path, including provider changes with dependent consumers. A native rejection or failed check retains its native outcome. Each operation records which owner performed the check. The native feature contract and physical upgrade candidate remain Open.

Function observations use the existing v3 message and exact current-instance/release selector. The displayed axes are refreshed from the backend query. On the reference protocol, unchanged observations are emitted every 30 seconds and state changes are coalesced with a five-second minimum interval. Observations older than 90 seconds or future-dated become last-known. Matching source ordering and bindings take precedence over later receipt time. Physical transport qualification remains Open. [Function observation contract][function-observation].

| Attribute | Exact contract values or type | Presentation and flow |
| --- | --- | --- |
| `observedAt`, `generation`, `sequence` | Source time and the independent observation ordering identity | Identify freshness and newer state within the correct binding |
| `content.connection` | `STARTING`, `CONNECTED`, `REAUTHENTICATING`, `DISCONNECTED`, `ACCESS_DENIED` | Explain the service's input connection |
| `content.input` | State and reason. States include `WAITING`, `RECEIVING`, `STALE`, `DISCONNECTED`, `ACCESS_DENIED`, `INVALID` | Explain current valid input and readiness blockers |
| `content.activity` | State, reason and nullable episode ID. States include `WAITING`, `PRE`, `ACTIVE`, `POST`, `COMPLETED`, `SKIPPED` | Show capture or episode progress |
| `content.delivery` | State, queued message count and nullable last receipt time | Show service-reported pending delivery alongside backend receipts |
| `content.advisory` | State and nullable request ID. States include `NOT_SUPPORTED`, `WAITING`, `CONFIRMED`, `UNAVAILABLE`, `REAUTHENTICATING` | Explain advisory capability and producer-observed confirmation |
| `content.lastResult` | Original product reference or null | Open the matching result while retaining its source and release |
| Query evidence | `authority`, `stale`, `clockSkew`, `deliveryState`, `backendReceivedAt` | Qualify the reported observation before using it as current |

The complete wire enums and bounded reasons remain defined by the closed schema. No initial qualifying episode yields **Waiting for a qualifying brake event**. An absent current-instance match yields **Function status not reported**. A stale observation retains its last-known values with source age. Backend loss leaves local analytics governed by the service's existing input checks. [Function schema][function-schema], [Brake runtime][brake-runtime].

On a Brake V2 to V3 update, retain the model and the original last-assessment provenance. First V3 activation can request an advisory for an already active inspection condition using that assessment's decision identity. The assessment keeps its original source time and release, while the new advisory carries its own request and release provenance. [Retained-model activation][brake-policy].

### Brake backend and its container

| Attribute | Type and meaning | Authority and refresh | Presentation and flow |
| --- | --- | --- | --- |
| Backend product and scope | Brake backend identity and configured current-Unit binding | Existing backend context provider | Scope queries and label the dashboard |
| Process and storage readiness | Classified backend health response | `/health/live` and `/health/ready` | Backend details and read availability |
| Current context readiness | Valid selected-Unit context or its error | `/health/context` | Distinguish unavailable context from an empty result list |
| Container instance and state | Host deployment reference and observed process state | Hosting owner. Physical Presenter adapter Open | Container details |
| Image reference | Exact deployed image identity and architecture | Pinned deployment configuration and hosting observation | Backend release details |
| Persistent store binding | Deployment reference and persistence verification status | Hosting configuration and restart evidence. Physical adapter Open | Explain whether history survives an ordinary restart |
| Function observation | Matching source-ordered head and its freshness metadata | Bounded function-observation GET | Explain the service's last reported function state |
| Product collections | Windows, assessments, events and advisory facts | Current-Unit, bounded REST queries | History and result drill-down |
| Backend receipt | Original receipt identity, message key, state and received time | Durable ACK or corresponding validated query projection | Confirm storage of the selected product |

Backend SSE announces a change and triggers an authoritative REST reread. On reconnect or backend restart, reread the selected scope. A complete empty response shows **No records received**. Invalid or missing context keeps its explicit error. An old producer's queued result retains its history placement and original provenance. Backend container delivery uses the hosting deployment path, whose physical integration remains Open. [Backend queries and context][brake-api], [function observation contract][function-observation].

### Capture and assessment records

| Attribute | Type and meaning | Source | Presentation and flow |
| --- | --- | --- | --- |
| Record identity and provenance | Window/event/assessment reference, original Unit, native instance, package release and wire revision | Original validated product and query projection | Join related results and preserve historical scope |
| Source window | Original start/end timestamps, phase counts, received sample count and completion state | Window query and detail | Inspect a complete or incomplete capture |
| Decision time | Original `assessedAt` | Assessment | Show when local analysis completed |
| Band transition | `previousBand`, `currentBand` | Assessment and exactly correlated event | Summary and condition history |
| Condition score | Integer `conditionScore`, 0 through 100 | Synthetic Brake assessment | Detail with synthetic-model provenance |
| Physical features | Peak deceleration in m/s², active duration in seconds, speed reduction in km/h, mean brake effort in percent and wheel dispersion ratio | Assessment `content.features` | Explain the episode behind the assessment |
| Model provenance | Model ID/version, configuration digest and `DEMO_SYNTHETIC` provenance | Assessment | Inspect reproducibility and model identity |
| VDP contract provenance | Original `vdpContractVersion` and `vdpContractSha256` | Original product or its exact accepted correlation | Inspect the originating contract binding |
| Backend receipt time | Original `backendReceivedAt` | Backend query | Compare source history and delivery history |

Brake V1 has capture records. V2 and V3 add assessments. Show **No assessment received** when no applicable assessment exists. The v2 wire schema and its retained legacy decoder preserve their original fields. The native product revision uses `serviceInstance` and `serviceVersion`. The event projection's unresolved VDP provenance remains **Pending assessment correlation** until the exact matching assessment is available. [Brake model and schema][brake-model], [assessment schema][assessment-schema], [backend correlation][brake-api].

### Advisory and vehicle presentation

| Attribute | Type and meaning | Authority | Presentation and flow |
| --- | --- | --- | --- |
| Decision and request references | `decisionId` and `requestId` | Original request and correlated status | Trace the recommendation to its assessment or accepted reset cause |
| Producer ordering | `producerEpoch` and strictly increasing `sequence` | Existing advisory protocol | Reject obsolete producer state and preserve retry semantics |
| Requested recommendation | Typed operation, recommendation, reason, `issuedAt` and `expiresAt` | Service request | Explain the requested maintenance indication |
| Gateway outcome | `RECEIVED`, `APPLIED`, `CLEARED`, `REJECTED`, `EXPIRED`, `FAILED` and its reason | Exact correlated Gateway status | Show command progress or outcome |
| Gateway active indication | `activeRecommendation`, `activeReasonCode`, `gatewayObservedAt`, nullable `activeUntil` | Current Gateway/VISS state | Establish the current valid recommendation |
| Readiness projection | `supported`, `ready`, `everReady`, `gatewayObservedAt`, `expiresAt` | Gateway readiness projection | Derive native vehicle display availability |
| Backend advisory fact | Original recorded outcome with receipt time and provenance | Brake backend query | Inspect the history of received confirmations |
| Vehicle display observation | Displayed recommendation or availability state with decision reference and source time when provided | Native Driver Advisory. Physical AAOS projection Open | Confirm what the driver-facing screen actually presents |

Native display states follow the accepted readiness projection. **Not available** means no live VDP advisory support. **Waiting for service** means live support awaiting a confirmed compatible producer. **Monitoring** requires fresh readiness and no active warning. **Unavailable** reports readiness lost after establishment. A currently valid Gateway-confirmed recommendation supplies the warning state. [Readiness and display contract][advisory-readiness].

Readiness observations use their existing five-second heartbeat and 15-second freshness limits. Brake V3 uses its existing 30-second advisory lease and 20-second refresh. Current indication is evaluated through the Gateway's validity rules. Backend history retains the recorded outcome after its lease has expired. A service observation marked `CONFIRMED` remains qualified by its request binding and freshness. [Advisory policy][brake-policy], [typed Gateway status][advisory-status].

### Tire Health service and container attributes

Tire Health uses the common service identity, package release, native runtime instance, hosting Node, process state and resource observations defined for Brake Health. It is a separate service in Cockpit Computer's DomD with its own Subject/instance binding, SOTA release and persistent state. Tire Health has one functional profile, V1. Its exact package release is independently allocated. [Tire product contract][tire-model], [native runtime provenance][runtime-provenance].

| Attribute | Type and meaning | Authority and presentation |
| --- | --- | --- |
| Functional profile | Tire V1 bound to the exact release | Verified package metadata, displayed alongside the installed release |
| Required VDP | VDP V3 in the service's DomD execution environment | Shared dependency registry and current Cloud/package binding |
| Required capabilities | `INBOUND_BASE_DYNAMICS`, `INBOUND_WHEEL_SPEEDS`, `INBOUND_WHEEL_SLIP`, `OUTBOUND_TIRE_HEALTH_ADVISORY` | Accepted compatibility matrix and referenced 15-path input subset |
| Input observation | Current valid input or its waiting, stale, disconnected, denied or invalid state | `TIRE_FUNCTION_OBSERVATION` v3, subject to the common instance/release and freshness checks |
| Episode observation | Activity state, bounded reason and nullable episode reference | The common v3 activity axis. Detailed maneuver identity comes from the correlated product |
| Model state availability | Established state, no accepted assessment or reported state problem | Accepted result plus available service observations. State-reset confirmation has its own owner |
| Delivery observation | Reported queue count/state and last receipt time | Common v3 delivery axis, independently correlated with product receipts |
| Advisory observation | Producer-observed capability and request confirmation | Common v3 advisory axis plus exact Gateway request/status |
| Resource configuration | Requested native quotas and exact-instance consumption | Package configuration and AosCloud resource observations, shown in details |

The accepted input freshness limit is 250 ms and applies to the service's validated sample set. The backend observation's 90-second freshness limit describes the last function report. Display each according to its own source policy. Local input validation recovers when valid inputs return. The first Lab release checks installed-profile dependencies before submitting installation or update. [Tire input contract][tire-model], [function observation contract][function-observation].

The dependency registry contains **Tire Health V1 → VDP V3** with the capabilities above. Brake Health is a peer consumer of VDP. Each service's process, function and delivery observations keep their own scope. A VDP downgrade or removal evaluates both services as reverse dependencies. [Compatibility matrix][vdp-compatibility].

### Tire assessment and condition attributes

The current model produces one vehicle-level synthetic tire condition result. The detail view explains the dynamics episode and model inputs behind that result. Per-wheel dynamics contribute to the model through its accepted aggregate features. [Tire model and estimator][tire-model], [product profile][tire-profile].

| Attribute | Exact type or values | Authority and use |
| --- | --- | --- |
| Assessment identity | `assessmentId` and `sourceExerciseId` | Original `TIRE_HEALTH_ASSESSMENT`, linking the result to its maneuver |
| Source time | Original `sourceEventTime` | Assessment and event history, preserved across delayed delivery |
| Producer provenance | Native `serviceInstance`, immutable `serviceVersion`, Unit role and wire revision | Match current producer and retain the history of earlier producers |
| Accepted condition band | `GOOD`, `INSPECTION_RECOMMENDED`, `REPLACEMENT_RECOMMENDED` | `content.currentBand`, used for the condition summary |
| Previous condition band | The accepted bands above or `NOT_EVALUATED` | `content.previousBand`, used in the transition detail |
| Condition score | Integer `content.conditionScore`, 0 through 100 | Synthetic assessment detail with model provenance |
| Confidence | Integer `content.confidencePercent`, 0 through 100 | Assessment detail and summary, explained as a valid-sample-count measure |
| Valid active samples | Integer `content.validActiveSamples`, 20 through 120 | Explain the eligible episode and confidence calculation |
| Normalized features | `longitudinalSlipBps`, `lateralSlipBps`, `wheelDispersionBps`, `slipPersistenceBps`, each an integer from 0 through 10000 | `content.features`, shown as normalized model inputs in details |
| Load | Integer `content.loadBps`, 0 through 10000 | Model detail using the accepted basis-point representation |
| Model provenance | `content.modelId`, `content.provenance` and `modelConfigSha256` | Identify `tire-condition-demo-v1` and `DEMO_SYNTHETIC` |
| VDP contract provenance | Original `vdpContractVersion` and `vdpContractSha256` | Inspect the originating contract binding |
| Band-change event | `eventId`, `assessmentId`, original source time and previous/current band | Exact `TIRE_CONDITION_BAND_CHANGED` record linked to its assessment |

Confidence is the valid active sample count multiplied by 100 and divided by 40, rounded half up and capped at 100. Show **Confidence** with the explanation **Based on valid episode samples**, and expose the sample count in details. At 40 valid samples the result is 100 percent. [Confidence definition][tire-profile], [assessment schema][tire-assessment].

Use the reported accepted band in the summary. The estimator applies worsening immediately and requires three consecutive eligible episodes naming the same better band before improvement is accepted. Scores can change while the accepted band is retained. Invalid evidence preserves accepted state. An owner-confirmed initial or reset model state shows **Not evaluated**, with historical records separately accessible. An empty backend assessment collection shows **No assessment received**. Each label retains its source-qualified meaning. [Model persistence and hysteresis][tire-model].

Each eligible episode is assessed locally. Backend publication of assessments within the same band is limited to one per 30 seconds, while a band change may be emitted immediately. A completed maneuver can therefore leave the latest backend assessment unchanged. Keep its original source time visible and use the available activity/delivery observations to explain the current run. [Reporting rules][tire-model].

### Tire backend and advisory attributes

Tire Health backend uses its own namespace, container, immutable image, SQLite store and persistent volume. Reuse the backend attribute categories above with Tire-specific hosting references and exact current-Unit queries. Process/storage readiness, current context, received function reports, product records and durable receipts each retain their own meaning. The physical Pi route, selected Unit role and hosting adapter remain Open. [Tire backend contract][tire-api].

| Attribute | Type and meaning | Authority and use |
| --- | --- | --- |
| Backend product collections | Assessments, condition-band events and advisory facts | Bounded Tire REST queries for the selected Unit |
| Current function observation | `TIRE_FUNCTION_OBSERVATION`, schema 3, functional `serviceProfile` v1 | Match the native current instance/release and preserve source ordering |
| Retained function status | `TIRE_FUNCTION_STATUS`, original schema revision and reported reason | Show as Function Team-reported status using its explicit decoder and source age |
| Receipt | Original durable receipt ID, message key, accepted digest and received time | Validated Tire ACK or corresponding query projection |
| Request and assessment link | `requestId` and original advisory `content.assessmentId` | Correlate the Tire advisory with its accepted assessment or typed reset cause |
| Requested indication | `TIRE_INSPECTION_RECOMMENDED` or `TIRE_REPLACEMENT_RECOMMENDED`, typed operation and expiry | Original Tire request and backend fact |
| Gateway outcome | Common Gateway state/reason, request, epoch and sequence | Confirm application, clear, rejection, expiry or failure |
| Current indication | Active recommendation, Gateway observation time and active-until | Current native Gateway/VISS state |
| Vehicle display observation | Driver-visible readiness or Tire recommendation where qualified | Existing native display source. Physical AAOS projection Open |

Retain legacy Tire status as reported history and diagnostics. Its `requiredVdpContractVersion` field and any reported missing inputs pass through their original decoder. Current installed-profile compatibility comes from exact Cloud/package evidence and the dependency registry. [Tire status compatibility][tire-api], [active VDP evidence][active-vdp].

Inspection and replacement bands issue the corresponding typed Tire recommendation. Accepted improvement to GOOD issues CLEAR after the existing hysteresis. Tire uses the accepted 30-second advisory lease and 20-second refresh. A persisted non-good state can re-establish its indication after restart using the original assessment. The native display follows the current valid Gateway state, while backend facts remain receipt-qualified history. [Tire advisory policy][tire-profile], [readiness and display][advisory-readiness].

Where the existing selected-Test owner offers **Reset Driver Advisory**, show its pending result and require the matching Gateway CLEAR for completion. The model becomes NOT_EVALUATED, and history, outbox and producer ordering are retained. The selected vehicle role and command binding determine eligibility for that existing action. [Reset scope and completion][advisory-readiness].

### Cockpit platform and domain attributes

Cockpit Computer is the physical computer. Its map contains the four Xen domains above the shared hypervisor and Raspberry 5 hardware layers. The domain reference remains stable across activation, while Xen domain IDs and guest boot IDs identify particular executions. Aos Node binding is recorded independently for the DomD runtime. [Cockpit map](hardware-stand-presenter-raspberry-pi.md), [Lab profile][cockpit-profile].

| Object | Attributes and meaning | Authority and update presentation |
| --- | --- | --- |
| Raspberry 5 | Board model/revision, architecture, physical memory, selected Lab profile and activation reference | Qualified hardware/activation manifest. Map label and target matching, with firmware details on selection |
| Firmware and U-Boot | Manifest revision, artifact reference/digest and boot configuration | Sealed platform manifest and activation evidence. Platform details and qualification of the boot delivery |
| Xen | Hypervisor release/build, boot artifact binding, architecture and observed domain inventory | Platform manifest and qualified Lab/Xen observation. Shared platform layer |
| Domain | Stable name/role, computer reference, execution domain ID, guest boot identity and reported lifecycle state | Lab/Xen and qualified guest observation with independent sample times |
| Domain resource allocation | Configured vCPU/memory allocation and observed allocation/free-memory evidence | Xen configuration/readback. Details retain the distinction between configured capacity and sampled usage |
| Dom0 / Zephyr | Zephyr artifact identity, platform release binding and observed domain state | Sealed activation and Lab/Xen observation. Compact domain block with platform-managed update scope |

Firmware, U-Boot, Xen and Zephyr are currently described by the qualified platform activation. Their independently deliverable update paths remain Open. Inventory identifies the installed baseline and its activation scope. Package delivery and recovery qualification establish eligibility for a later separate update operation. [Retained platform checkpoint][cockpit-checkpoint], [Lab profile][cockpit-profile].

### Update ownership and capability attributes

All Cockpit Computer software records use the common observation metadata. Each record additionally identifies the package or deployment unit that owns its installed content. Multiple version namespaces remain bound to the same exact artifact through their source metadata.

| Attribute | Meaning and use |
| --- | --- |
| Native software identity | Component codename, Android package/product or platform artifact identity, according to the object's owner |
| Displayed version | Source-specific release, build fingerprint or package version code with its namespace |
| Inventory mapping | Explicit mapping between a native software identity and any OEM inventory version |
| Owning deployment unit | Independently delivered package or the parent platform/OS image containing the component |
| Update method and owner | Qualified Aos component runtime, Android updater, SDV Update Manager, local signed APK path or Lab activation |
| Update capability | Supported reporting/install/activation/confirmation/recovery operations, their qualification state and source |
| Update attempt | Existing owner attempt reference and observed native phase, where an installer is qualified |
| Activation and recovery scope | APEX session, Android slot, guest restart or platform activation, including the qualified recovery observation |

Identity, build and artifact references retain the native validated string representation. Package version codes preserve native integer precision. Resource values retain explicit units, with memory stored as bytes and displayed in readable binary units. Domain/boot identities and runtime states carry their original source and sample time. Each updater operation has supported, unsupported or unknown evidence plus its qualification scope.

The HAR inventory plugin establishes installed reporting for its sealed baseline and idempotent descriptor replay. Its current qualification rejects a different artifact and guest mutation requests. Catalog display retains the candidate's processing state while its action availability follows the actual updater capability. AAOS and Media inventory registrations in the same design retain their proposed status until their own Cloud and guest evidence is recorded. [Inventory runtime design and HAR activation][cockpit-inventory].

### AAOS and CarPlay attributes

| Object | Attributes and meaning | Authority and use |
| --- | --- | --- |
| AAOS in DomA | Product identity, build fingerprint, AVB binding, active slot/boot identity and native boot-completion observation | Sealed product manifest and qualified guest readback. Map build identity and Android system-update matching |
| AAOS update target | Exact source/target product, signed payload identity, native updater support and boot selection/confirmation capability | Guest update metadata and qualified updater integration. Android A/B behavior on the Xen boot path remains Open |
| CarPlay receiver | Android package ID, active version name/code, signing identity reference, active APK artifact and containing AAOS build | Package inventory and retained APK checkpoint. Local signed APK update path |
| CarPlay radio | Its own package identity, active version name/code, signing identity reference and APK artifact | Package inventory and retained APK checkpoint, independent of the receiver's version |
| Projection session | Selected phone alias, connection/session state, frame reception and audio-path observations when available | Qualified CarPlay/phone observation owners. Scenario readiness and continuity checks |
| IVI Gateway / VHAL adapter | Containing AAOS build, interface/configuration revision, supported property mappings and source-qualified data availability | Product manifest and qualified IVI observation. Bundled with AAOS in the current map |

The retained CarPlay checkpoint records receiver version code 10 and radio version code 38 as active data updates. Record their active APK identities alongside their system-image baselines. Each observation remains tied to its checkpoint or refreshed guest evidence. Package installation, receiver process state and actual projection/audio have separate confirmations. [CarPlay checkpoint][cockpit-checkpoint].

The DomA **IVI Gateway / VHAL adapter** consumes the Google Data Tunnel path and supplies AAOS CarService/VHAL properties. The topology's **Vehicle Gateway** owns the external simulator-to-vehicle signal boundary and VISS. Give each object its own identity, source and dependency edges. Record exact topic/property mappings and units in details. Vehicle state used for an update gate follows the qualified runtime/control source. [Cockpit signal path][cockpit-signals], [Safe Stop owner][safe-stop].

### Media and HAR attributes

| Object | Attributes and meaning | Authority and use |
| --- | --- | --- |
| Media OS in DomM | Product identity, build fingerprint, AVB digest, active slot/boot identity and containing activation | Sealed Media manifest and qualified guest evidence. System image row and exact OTA target matching |
| Vehicle Data Publisher | Containing Media build, native service/interface revision, accepted topic mapping and source-qualified publication observation | Manifest and qualified Publisher observation. Bundled component details |
| Data Tunnel | Containing Media build, contract/configuration revision, consumer bindings and observed connection/message flow | Manifest and qualified tunnel/consumer observations. Explain the path to HAR and IVI |
| HAR package | `com.google.display_safety.har`, active APEX version code, signing identity reference and exact artifact | Active APEX readback and sealed baseline. Independent software row within DomM |
| HAR OEM inventory | Exact Cloud component/release and its mapping to the active APEX identity | Recorded HAR plugin/Cloud binding. Separate source/time from guest observation |
| Renderer observation | HAR process state, receiver connection and reported frame-processing observation | Qualified HAR readback. Identify which display/runtime facts have been observed |
| Safety Monitor observation | Process state, connection to HAR, observed frame analysis and scoped verification outcome | Qualified Safety Monitor source. Keep display processing and telltale qualification individually inspectable |
| Guest updater | Native Update Manager readiness, authorized client path, attempt/session and actual native phase | Qualified guest updater source. Updater availability and completed activation have distinct evidence |

On 18 November 2026, the retained HAR-only activation reported Cloud component `har` at OEM SemVer `1.0.0` and the active factory APEX at version code 1. The current package identity remains `com.google.display_safety.har`. The proposed inventory codenames `aaos` and `sdv-media` require their own registration and readback. HAR's installed inventory evidence is scoped to its sealed activation and subsequent qualified observations. [HAR inventory activation][cockpit-inventory].

The read-only HAR qualification recorded Update Manager READY, active HAR/Safety Monitor processes and a successful read-only artifact transfer in the updater namespace. Native Prepare, Activate, guest restart, verification and Commit/Rollback through the DomD OEM client require their own integration qualification. The frame-processing recheck also recorded telltale color mismatches. Its detailed result retains that qualification status. [HAR Pi qualification][har-qualification], [guest update design][guest-updates].

For HAR, the intended update unit is the signed APEX. Its package ID and signing identities must match the qualified upgrade path, and its version code must advance. Media OS has a separate full system OTA identity. Each update needs its own target, native attempt and observed result. The qualified guest updater retains ownership of its transaction. [Guest update ownership][guest-updates].

### DomD infrastructure attributes

| Object | Attributes and meaning | Authority and use |
| --- | --- | --- |
| DomD Linux platform | Reported rootfs release, exact image/activation identity, kernel release, architecture and boot identity | Sealed DomD manifest, Lab observation and native Cloud rootfs report where available |
| AosCore | Component/build identities of Communication Manager, Service Manager and IAM, native configuration/runtime capabilities and relevant connection/process observations | Platform manifest, native Aos owners and qualified Lab observations |
| KUKSA Databroker | Build identity, containing DomD image, schema/catalog reference, configured interface identity and observed broker/subscription state | Manifest and qualified broker/input observations |
| Guest execution infrastructure | Pinned virtual-machine backend, kernel/modules and guest configuration references | DomD/platform manifest, shown in details of the containing deployment |
| VDP | Exact component identity, installed/pending release, functional profile and update operation | Existing VDP dictionary and Cloud/package binding |

The current map treats AosCore and KUKSA as part of the DomD platform deployment. Their own version/build details remain inspectable. A future independently updatable package gains an explicit artifact, updater owner and qualified capability. The reported rootfs baseline retains its distinction from an available deliverable release. [Pi component inventory][pi-components], [Cockpit map](hardware-stand-presenter-raspberry-pi.md).

KUKSA catalog/configuration identity describes the broker's schema. Current valid sample reception, authorization and source age describe the data path. The installed VDP profile follows its Cloud/package binding. Keep these observations in their respective fields and source policies. [Cockpit signal inventory][cockpit-signals], [active VDP evidence][active-vdp].

### Cockpit dependency relationships

| Relationship | Cockpit example | Use in Lab |
| --- | --- | --- |
| Package composition | KUKSA belongs to the current DomD image, VHAL belongs to AAOS | Identify the owning update unit and show its releases |
| Execution placement | HAR runs in DomM on the qualified Xen/Media configuration | Check target placement, hardware/runtime compatibility and boot scope |
| Declared package compatibility | HAR APEX identity/signing and its allowed Media/interface configuration | Apply known release requirements and explain unresolved compatibility |
| Cross-domain interface compatibility | Publisher/Data Tunnel topics are consumed by HAR and the DomA IVI Gateway | Validate declared contract compatibility for the proposed resulting configuration |
| Operational data connection | Current vehicle data traverses VDP/KUKSA, Publisher and Data Tunnel | Evaluate scenario readiness from source-qualified observations |

Registry entries retain their originating manifest/contract and explicit scope. Until an exact compatibility range is qualified, show **Compatibility unconfirmed**. The paired checkpoint establishes a specific known configuration, and later candidates require matching manifest evidence or their own qualification. Operational input/connection state remains a scenario observation. [Cockpit signal path][cockpit-signals], [guest compatibility design][guest-updates].

For a coordinated Media/HAR/AAOS change, describe the allowed intermediate configurations, update order, guest restart scope, verification and recovery in the release plan. Evaluate reverse dependencies against that plan. Record each native attempt and its outcome so the overall view can represent partial completion. Physical system-OTA coordination and slot-aware Xen boot remain Open. [Guest coordination and confirmation][guest-updates].

### ADAS computer and execution attributes

ADAS/AD Computer remains a planned Secondary Node within the same vehicle Unit as Cockpit Computer. Tegra is the platform label. The exact board, boot/OS configuration, AosCore integration, workload packaging and hardware acceleration are Open. Its execution layout will follow the selected platform inventory. The shared observation and updater-capability conventions apply to each identified component.

| Attribute | Type and meaning | Planned authority and use |
| --- | --- | --- |
| Computer and Node binding | Stable computer/vehicle references, Secondary Node role and native Node reference | Lab topology and native Cloud enrollment/inventory, qualified against this vehicle |
| Hardware identity | Board SKU, SoC/GPU identity, architecture and physical memory | Hardware manifest and qualified hardware readout |
| Platform release | OS/kernel build, boot identity, driver and accelerator runtime identities | Selected platform manifest and native runtime observations |
| Execution environment | OS/domain/container placement and package format for each component | Selected deployment definition and observed inventory |
| Aos runtime capability | Qualified Node capabilities, service/component runtime types and update operations | Native AosCore/Cloud and the physical integration adapter |
| Workload execution | Exact current process/container instance, hosting Node, reported state and error | Runtime owner, matched to the installed package |
| Resource configuration | Declared CPU/memory/accelerator requirements and target compatibility | Selected release metadata |
| Observed resources | CPU/memory and GPU observations with their owner, units and time window | Native Cloud resources and a separately qualified GPU observation adapter |

A release's declared accelerator/runtime requirement is evaluated against the exact target configuration. Performance observations retain the actual hardware, model, precision and measurement scope. The first workload candidate is VisionPilot, whose package pin and GPU build on the selected Tegra remain Open. [Prior Tegra research](visionpilot-jetson-orin-research.md).

### ADAS VDP and source binding attributes

The planned ADAS VDP receives vehicle state directly from Vehicle Gateway and supplies the local workload. Its installed profile is resolved through exact Cloud/package evidence, using the workload's declared capability requirements. The initial ego-state input includes vehicle speed. Additional paths and their freshness requirements belong to the selected workload contract.

| Attribute | Type and meaning | Planned authority and use |
| --- | --- | --- |
| VDP identity and version | Exact component/release, functional profile and hosting Node | Native installation plus verified package metadata |
| Required vehicle inputs | Path, semantic type, unit and accepted source contract for each input | Selected workload requirement and Gateway/VDP mapping |
| Gateway source binding | Current Unit/source reference, connection identity and selected assignment generation | Existing source owner with the multi-node extension described below |
| Received vehicle state | Valid sample, source time, available frame/generation reference and classified input state | Qualified local VDP/workload input observation |
| Workload mapping | Conversion/configuration revision between the VDP output and workload input | Verified adapter configuration, retained with the workload release |

The existing selected-Unit VISS contract permits one connection for its Platform Unit role and a separate connection for the update-runtime role. Direct VDP connections from both computers require a versioned multi-node extension defining separate Node bindings, authenticated identities and permitted reads within the same selected Unit. Keep this as an Open contract change with its owner and acceptance cases. Its acceptance must establish simultaneous operation and independent Node reconnect while preserving the selected vehicle/source binding. [Current VISS trust contract][viss-trust], [source exclusivity][source-assignment].

### Sensor Interface attributes

CARLA sends the planned sensor stream directly to the ADAS Sensor Interface. The first integration candidate uses RGB camera input alongside VDP ego state. VisionPilot documents a monocular image input, including a ROS 2 `sensor_msgs/Image` option, and a separate ego-speed input. The selected transport, topic names, encodings and time correlation on this stand remain Open. LiDAR and radar have their own later integration requirements. [VisionPilot architecture][visionpilot-architecture].

| Attribute | Type and meaning | Planned authority and use |
| --- | --- | --- |
| Sensor identity and role | Stable sensor reference, kind and selected source vehicle/session | CARLA configuration and qualified adapter binding |
| Payload contract | Transport, message/schema revision and encoding | Selected sensor adapter and workload interface |
| Source context | Native frame reference, simulation timestamp and source generation/session | Original CARLA sensor data plus the qualified source-context mapping |
| Geometry and calibration | Sensor pose, coordinate frame, camera calibration or relevant sensor configuration reference | Verified sensor/calibration manifest bound to the workload |
| Camera configuration | Positive integer image dimensions, pixel encoding and field of view in degrees | Source configuration and received image metadata |
| LiDAR configuration | Point-field schema, coordinate frame, relevant scan configuration and received point count | Selected LiDAR adapter contract, Planned |
| Radar configuration | Detection schema, range/angle/velocity units and coordinate frame | Selected radar adapter contract, Planned |
| Stream observation | Connection/input state, last source/receipt time and observed frame/sample counts over a defined interval | Qualified Sensor Interface observation adapter |
| Requiredness | Required or optional for the selected workload/scenario | Release and scenario requirements |

CARLA's native sensor data includes frame, simulation time and sensor transform. Its sensor coordinates use the Unreal convention, so the adapter records any conversion into the workload's expected frame. The camera adapter also records the pixel conversion between CARLA's image encoding and the selected consumer. These source fields and conversion rules must be checked against the pinned CARLA version used by the stand. [CARLA sensor definitions][carla-sensors].

Clock domains remain explicit. Simulation time, source wall time and local receipt time each retain their meaning. Define alignment and age limits in the selected input contract before evaluating frame/ego-state consistency. An actor replacement or source generation change invalidates the corresponding prior binding and requires reestablishing current input observations. [Simulator source context][simulator-context].

### ADAS workload and model attributes

| Attribute | Type and meaning | Planned authority and use |
| --- | --- | --- |
| Workload identity | Native component/service reference, exact package release and configured execution role | Selected delivery manifest and current inventory |
| Functional scope | Declared perception/planning functions and supported input/output interfaces | Qualified workload configuration |
| Model set | Model IDs, exact versions/artifact references and input/output signatures | Verified model manifest retained with the release |
| Inference configuration | Execution backend, numeric precision, engine/cache compatibility and runtime requirements | Selected package/runtime configuration and actual initialization outcome |
| Calibration/configuration | Exact camera and vehicle-geometry configuration references | Versioned workload manifest and qualified configuration binding |
| Input acceptance | Required camera and vehicle-state observations, matching source and declared freshness | Qualified workload input adapter |
| Initialization | Loaded package/model configuration and reported initialization state | Actual workload owner observation |
| Functional output | Typed result/plan reference, original source frame and output time | Workload result contract, Open |
| Measured execution | Defined counters/rates or inference duration with the measured hardware/model/precision scope | Qualified workload observation adapter, Open |

The first walkthrough is an inference/perception scenario with its own required input set and observable result. Model artifacts can be bundled with the workload or independently delivered where a release defines that update unit. The registry links the selected workload to its model set, calibration, required interfaces and target runtime. Exact accepted versions and model-update compatibility remain Open.

Use the common Presenter observation envelope for source, binding, freshness and unavailable states. ADAS function observations and result payloads require an explicit producer/read adapter and schema. The current Brake/Tire function-observation contract retains its own service-specific message kinds. Updater support is qualified per component or model update unit.

### Motion control attributes and ownership

The topology retains **Motion control · Planned** from ADAS/AD Computer through Vehicle Control Interface to Vehicle Gateway. The future control contract defines its commands, ownership, limits, acknowledgement and recovery. The existing QM maintenance-advisory contract has its own endpoints and authority. Motion control requires its own accepted interface. [Existing advisory boundary][advisory-readiness], [current simulator control owner][simulator-context].

| Semantic attribute | Requirement for the future contract |
| --- | --- |
| Producer and recipient | Exact workload instance, current vehicle/source and selected controller binding |
| Interface and mode | Command schema/version and the observed control-ownership/mode state |
| Command identity | Correlation and ordering identity bound to this producer and source generation |
| Requested quantities | Explicit command semantics, types, units, coordinate conventions and accepted ranges |
| Validity | Source frame/time, permitted age and expiry defined by the control owner |
| Gateway outcome | Correlated receipt, acceptance/rejection and application observation with source time |
| Observed effect | Corresponding vehicle/control-state observation, keeping request and applied state inspectable |
| Loss and handover behavior | Defined response to stale input, lost workload/channel, source reset, cancellation and controller handover |

An inference result can complete the first perception walkthrough while motion control remains Planned. A later closed-loop scenario requires its control contract, qualified owner handover and application evidence. Its update/activation policy will be defined for the selected workload and control owner.

### ADAS dependency relationships

| Consumer | Provider or compatibility requirement | Registry and readiness use |
| --- | --- | --- |
| ADAS VDP | Multi-node Gateway/VISS binding and supported vehicle-state interface | Qualified runtime/interface requirement, then current connection/input observation |
| Sensor Interface | Selected CARLA sensor/source and the declared transport/schema | Interface compatibility plus current bound stream observation |
| ADAS workload | Required camera and ego-state inputs | Declared capability/interface requirements plus scenario input readiness |
| Model set | Workload input/output signatures and target execution backend | Package/model compatibility and accelerator/runtime mapping |
| Workload configuration | Exact camera/vehicle calibration and model set | Versioned configuration compatibility |
| Motion control scenario | Accepted Vehicle Control Interface and current control owner | Planned contract plus later scenario-specific ownership/application observations |

Evaluate ADAS deployment dependencies through the shared Lab preflight once their target/release rules are defined. Scenario readiness uses the declared required streams. LiDAR/radar remain Planned for scenarios that have no qualified consumer requirement. The high-speed network's physical technology, capacity and sensor-stream qualification remain Open.

### Operation attributes

| Attribute | Type and meaning | Authority and use |
| --- | --- | --- |
| Operation reference | Existing opaque owner operation reference | Link the command, journal and Activity result |
| Requested effect | Typed action and exact release or scenario reference | Existing command owner, displayed before submission |
| Recipient binding | Selected vehicle, component or service/Subject and instance when applicable | Private owner validation with sanitized confirmation |
| Reported phase and outcome | Owner-reported progress, terminal result or unresolved outcome | Existing operation journal and Presenter stage model |
| Blocking reason | Bounded prerequisite or reported failure | Explain the affected step and available owner action |
| Dependency evaluation | Result, consumer/provider bindings, rule revision, evidence references and enforcement owner | Explain why the selected operation can proceed or is blocked |
| Operation times | Original submission, progress and completion times when reported | Owner journal. Distinguish these from installed-software and product times |
| Completion observations | References to installation, runtime or functional evidence required by the step | Existing owner selectors, independently fresh and correctly bound |

The existing Presenter stage model includes waiting, submitting, uncertain, reconciling and failed states. An uncertain submission retains its owner reference for reconciliation. Display the owner's supported recovery action once its current outcome is established. [Demo Control ownership][demo-control], [Presenter stage model][presenter-model].

## Brake flow and attribute use

| Step | Operator action and visible state | Required attributes and evidence | Completion and recovery |
| --- | --- | --- | --- |
| Open the vehicle | Open AosEdge SDV Lab and Cockpit Computer | Selected vehicle, environment and Node binding, independent source states | Scope established, or identify the unresolved binding |
| Inspect the baseline | Select VDP and Brake Health on the map | Installed release/profile, exact service instance and source age | Distinguish observed installation, function status and historical results |
| Select Brake capability | Open Update Catalog and choose a functional profile | Candidate release/profile and accepted VDP requirement | Show compatible, incompatible or unconfirmed evidence with its source |
| Select VDP V3 | Follow the VDP requirement to its releases and review a candidate | Exact recipient/release, architecture mapping, verified V3 package binding | Review the intended change, or explain unresolved target compatibility |
| Submit the update | Confirm through the existing update owner | Existing operation reference, recipient and target release | Track that operation. Reconcile a lost response with its owner |
| Wait for Safe Stop | Observe the wait and use native Driving Control | Runtime wait, qualified control source and selected policy | Runtime owns gate evaluation. Unavailable evidence leaves the wait or reported error visible |
| Verify VDP installation | Inspect Cloud installation and profile evidence | Exact installed release and package binding, current evidence state | Installation confirmed independently of current input processing |
| Assign or update Brake | Review the exact Brake release, pass Lab dependency preflight and submit through the native SOTA owner | Subject assignment, package release, current provider evidence, dependency result and current instance | Block unmet or unknown dependencies. After submission, follow installed and running observations and independent function readiness |
| Run the brake scenario | Start the existing scenario and observe the episode | Valid input, activity/episode reference and current scenario identity | Complete a capture/assessment or show the bounded skip/failure reason |
| Inspect advisory and delivery | Open the corresponding native display and Brake backend | Correlated Gateway outcome, current indication, original product and durable receipt | Show each confirmation as it arrives, preserving source order and validity |
| Finish the walkthrough | Return to AosEdge SDV Lab | Current versions and function observations with links to this run's results | Preserve the latest observed state and expose unresolved outcomes |

Publication is a separate existing owner operation when the selected candidate needs it. A catalog entry's processing state, target compatibility and assignment have independent evidence. The first Lab release checks dependencies before managed installation/update submission. Native FOTA also applies its Safe Stop gate. Readiness and operation history remain scoped to the exact selected vehicle. [Current operator workflow][workflow], [Safe Stop owner][safe-stop].

### Brake walkthrough starting state

Use a clearly labeled demonstration starting state for the first UI walkthrough. Cockpit Computer has a confirmed VDP V1 release, Brake Health is available in the catalog and has no current assignment, and CARLA/Gateway are attached to the selected vehicle. The vehicle is moving before the VDP update. The intended consumer is an exact Brake Health release with functional profile V3. A compatible, qualified VDP V3 candidate is available for that same target. Release numbers are read from the selected catalog records.

This starting state is a proposed walkthrough fixture. A physical rehearsal uses a fresh source-qualified baseline and records the actual current installations, role, assignment, source and model state. The selected cloud environment is displayed independently of the vehicle role. A missing candidate or unqualified update path produces an explicit preparation requirement through its existing owner.

The walkthrough objective comprises VDP V3 installation, Brake V3 installation/running evidence, an eligible Brake assessment, a correlated Gateway-applied inspection recommendation, actual native display observation and durable backend records. Each objective has its own confirmation. The native AAOS display projection and Pi update/source adapters remain subject to the Open physical stand decisions.

### Catalog selection and dependency detour

| Screen and operator action | Fields and exact proposed labels | Action state and transition |
| --- | --- | --- |
| AosEdge SDV Lab → Cockpit Computer | Selected vehicle/computer, Node source state and source age | Open the System map with its current observations |
| System map → Brake Health → View releases | Current assignment/installed release, functional status or its absence, update method **AosCloud · SOTA** | Open Update Catalog filtered to Brake Health |
| Select the intended Brake V3 release | Exact package version, functional profile **V3**, catalog processing state, recipient **Cockpit Computer / DomD** | Preserve this exact consumer selection for the walkthrough |
| Inspect its dependency | **Requires VDP V3 · Installed VDP V1**, current provider evidence and placement scope | **Review installation** remains unavailable while the dependency is unsatisfied |
| Choose View VDP releases | VDP candidate list with target compatibility, verified functional profiles and processing state | Retain a return link **Back to Brake Health release** |
| Select a VDP V3 candidate | Current/target release, verified target profile **V3**, package/architecture identity and update capability | Offer **Review update** when the candidate and owner action are eligible |

If installed-profile evidence is unresolved or stale, use **Cannot verify dependencies** with the affected source and available refresh action. If the selected release changes or becomes unavailable during the detour, retain its reference and show the changed catalog outcome when returning. Selection context contains the intended release and recipient. Submission happens through the explicit confirmation for that operation.

The compatibility filter and **View VDP releases** use the shared registry and exact package-profile binding. Returning to the component's map preserves the same selected target. [Dependency evidence][active-vdp], [compatibility matrix][vdp-compatibility].

### VDP review and application

**Review update** opens a confirmation showing the vehicle/environment, **Cockpit Computer / DomD**, exact component identity, current and selected release, verified functional profile change, **AosCloud · FOTA**, dependency/reverse-dependency result and the Safe Stop activation requirement. The review also identifies the qualified activation/recovery scope from the selected release. **Cancel** closes this unsubmitted review and restores the release selection.

**Confirm update** runs the shared command-layer preflight against current evidence and submits once through the existing owner. The system map returns with VDP selected. It shows the installed release/profile, pending target and **View operation**. The operation reference and recipient remain available across navigation and a later reopen through the owner's journal.

| Observed condition | Proposed map/progress text | Evidence required for the transition |
| --- | --- | --- |
| Submission awaiting a known owner result | **Submitting update** | Existing command/operation submission state |
| Target submitted and pending | **Update pending** with the exact target release | Current operation and native pending installation evidence |
| Qualified runtime is waiting and fresh Gateway state establishes Safe Stop has not been reached | **Waiting for Safe Stop** | Runtime/control observation binding for this operation and selected vehicle |
| Update progress is known but the wait reason cannot be established | **Update in progress · Reason unavailable** | Current native update state with its source limitations |
| Runtime reports application progress | **Applying update** | Native owner progress for this exact operation |
| Exact selected release and V3 profile are confirmed | **Installed · VDP V3** with the actual package version and **Reported by AosCloud** | Current Cloud installation and verified package binding |
| Source read or operation outcome becomes uncertain | Last-known installed/pending values plus **Update state unavailable** or **Reconciling update** | Classified source outcome and the original owner operation |

While waiting, the replacement runtime retains the qualified healthy predecessor under its existing policy. The installed-version field follows its own observation source. Supplemental slot/provider observations retain their own identity and time. The audience label **Waiting for Safe Stop** requires the qualified combination above. Native `ACTIVATING` remains visible in operation details with its own meaning. [Safe Stop waiting and native lifecycle][safe-stop], [installed-profile binding][active-vdp].

The operator opens native Driving Control and selects **Safe Stop**. The existing control/runtime owners establish the physical state and admit activation under the selected policy. Progress follows their observations. An owner-reported timeout or failed activation exposes its reason and supported recovery path.

After confirmed VDP V3 installation, show **Back to Brake Health release**. The current provider evidence is refreshed and the saved Brake candidate is reevaluated. The operator reviews that service operation separately.

### Brake installation and function readiness

| Screen and operator action | Visible attributes/state | Confirmation and next state |
| --- | --- | --- |
| Return to the Brake candidate | Exact saved release, target profile **V3**, **Requires VDP V3 · Satisfied** and current evidence time | Enable **Review installation** when remaining owner conditions are met |
| Review installation | Vehicle/environment, **Cockpit Computer / DomD**, native service/Subject, package version, functional **V3**, **AosCloud · SOTA** and dependency result | **Confirm installation** performs the final preflight and submits through the existing service owner |
| Observe submission/install | Operation reference, installed/pending release and native error or progress | Show **Installing** or the exact reported issue |
| Observe process start | Installed release, current instance/version and reported run state | Show **Starting**, then **Running** once the existing exact-release/current-instance selector confirms it |
| Inspect function state | Matched connection/input/activity/advisory observations and source age | Show **Waiting for input**, its reported reason, or **Waiting for a qualifying brake event** as appropriate |
| Source is unavailable | Current process evidence alongside classified function-read availability | Show **Function status unavailable** with the last source time where available |

First assignment is explicit. Updating an already assigned service follows its existing assignment and native operation semantics. The service's independent SOTA policy applies. Process Running and current valid input are separately confirmed. Coalesced function reports can skip intermediate states, so render observed state without inventing a fixed timed sequence. [Native service workflow][workflow], [running-release selector][software-selectors], [bounded function observations][function-observation].

### Brake episode and backend result

Once the selected scenario's prerequisites are established, the operator starts the existing **BRAKE MANEUVER** through its control/scenario owner. The Presenter view shows the run/step reference and any received capture activity. The operator can open Brake Health backend directly from its topology block or a contextual **Open Brake backend** action associated with the selected service/run.

The backend dashboard opens with the same vehicle and the selected result/run context. Show the last matching assessment with its source time, original producer/release, condition band and synthetic score. Record details link the assessment to its source capture and expose received sample/phase counts and accepted physical features. The received records list distinguishes product source order from backend receipt time.

An eligible **GOOD** or **MONITOR** assessment is a functional result. The inspection-warning objective remains pending until an accepted inspection condition and correlated application are observed. A skipped episode shows its bounded reason and leaves the last accepted result identifiable by its original time. Repeating a completed scenario follows the existing owner's available action and actual model state. [Brake model and original product records][brake-model], [backend query and correlation][brake-api].

For an upgrade from an already running Brake V2, inspect the retained model state separately. V3 can issue its first advisory from the original inspection assessment. The existing assessment retains its source time and release, and the new advisory has its own request and producer provenance. [Retained-model activation][brake-policy].

### Advisory application and driver display

| Observation | Proposed UI treatment | What completes the corresponding objective |
| --- | --- | --- |
| Service creates a typed SET request | Advisory detail shows recommendation, request/decision reference and source time | Request publication observed from its actual owner |
| Correlated Gateway APPLIED | **Gateway applied** with its observation time and valid-until | Exact request/epoch/sequence match in Gateway status |
| Current native vehicle indication | **Brake inspection recommended** while currently valid | Native Driver Advisory observation or qualified AAOS projection with matching source/decision context |
| Backend accepts the assessment | **Assessment received** with durable receipt time | Validated durable storage of the exact assessment |
| Backend receives the advisory fact | Advisory history row with recorded Gateway outcome and its durable receipt | Exact advisory fact and original message provenance |
| Recommendation expires or clears | Current indication follows the live Gateway state, history retains the prior outcome | Gateway expiry/CLEAR and display availability follow their own current observations |

Assessment, Gateway application, native display and backend delivery are tracked independently in the run result. They can arrive in different display order. Each link opens its own source-qualified detail. An unavailable backend retains its last received source times while the native advisory follows its local owner. [Advisory application and lease][brake-policy], [driver display source][advisory-readiness], [durable backend authority][brake-api].

### Completion and recovery for the Brake walkthrough

The walkthrough result lists the exact VDP and Brake releases, confirmed profile/instance bindings, selected assessment and its source, Gateway application, native display observation and backend receipts. A requirement remains pending or unavailable until its corresponding evidence is obtained. A source-confirmed recommendation that later expires remains part of the timed run history while the current indication reflects its present state.

| Branch | Visible outcome and supported continuation |
| --- | --- |
| Dependency unmet or evidence unknown | Keep the selected Brake release, show the missing provider/source and offer its releases or refresh |
| Provider evidence changes after review | Reevaluate before submission and show the current decision |
| VDP candidate is version-only V1 | Show the retained V1 profile and the still-unmet V3 requirement |
| Safe Stop source becomes stale or unavailable | Retain actual update state and source reason. The runtime owns gate evaluation |
| Owner reports update failure/timeout | Show the exact operation result and supported recovery action. Rematch installed/profile evidence after recovery |
| Submission response is lost | Preserve selection/recipient and reconcile the original owner operation before further submission |
| Brake is Running with no matching function report | Show process state and **Function status not reported** or classified source unavailability |
| Capture completes without an inspection band | Show the actual accepted assessment and the still-pending warning objective |
| Backend is disconnected | Preserve native observations and last received result times. Complete delivery objectives on their exact durable receipts after recovery |
| Gateway rejects or expires the request | Show the correlated outcome/reason and current indication, linked to the original request |
| Physical AAOS display observation is unresolved | Show the Gateway objective and the separate display objective with its actual availability |
| Operator leaves the view or reopens Presenter | Restore the selected context where available and reconcile active operations/results with their existing owners |

The interactive mockup implements the Brake V3 dependency detour with a sample VDP release `1.3.0` bound to profile V3. **Brake Health V3 walkthrough** selects Brake on the System map with V3 preselected. The operator selects VDP from the dependency row, starts its modal update, supplies **Simulate Safe Stop**, waits for separate local-slot and Cloud-report events, then returns to the saved Brake release and starts installation or update through its own progress modal. The version-only `1.1.1` V1 candidate remains available for comparison.

After the simulated service reaches Running, **Run BRAKE MANEUVER** creates a capture and assessment, followed by a correlated Gateway outcome and backend delivery. Brake backend starts empty and receives three related records only after that run's delivery event. Capture, assessment and advisory details link to one another and retain the sampled run, episode and release provenance. The simulated capture uses 80 samples with PRE/ACTIVE/POST counts of 30/30/20. Tire Health uses its own independent interactive maneuver and backend records.

The mockup preserves operation and selection state across its views and uses host widget state when available to restore an in-progress walkthrough. Release numbers, lifecycle events and result records in this flow are explicitly simulated fixtures. Physical adapter qualification and native AAOS display evidence retain their Open integration status.

## Tire flow and attribute use

| Step | Operator action and visible state | Required attributes and evidence | Completion and recovery |
| --- | --- | --- | --- |
| Select Tire | Open Tire Health in Cockpit Computer, then its releases | Exact vehicle/service binding, candidate release and functional V1 profile | Show installation, compatibility and received function state independently |
| Check dependencies | Review the selected release | Current VDP V3 binding, required capabilities, placement and registry revision | Proceed when satisfied. Unmet or unknown requirements retain the shared dependency guidance |
| Update VDP when required | Follow the provider link and complete the common FOTA flow | Exact release, provider evidence, runtime Safe Stop and reverse-dependency evaluation | Confirm VDP V3 before the Tire installation preflight passes |
| Install or update Tire | Confirm the selected SOTA operation | Native owner operation, Subject assignment, exact package release and instance state | Follow installation and process start with separate function observations |
| Establish valid input | Observe the service's connection/input/activity axes | Matched current-instance report and local input status | Show waiting, invalid/stale input or readiness for an eligible dynamics episode |
| Exercise the vehicle | Use the existing TIRE MANEUVER scenario | Scenario/episode references and original source times | Observe reported activity and the eligible assessment when published |
| Inspect Tire results | Open Tire Health backend | Source exercise, accepted band, score, confidence/sample count and durable receipt | Relate the result to its source. Preserve prior result age when reporting limits produce no new row |
| Inspect the recommendation | Follow the correlated Tire advisory | Exact request and Gateway status, current lease and native display observation | Show inspection/replacement or current availability, independently of backend delivery |
| Observe improvement or reset | Continue the selected scenario or use an eligible existing reset action | Accepted band transitions or the exact reset/Gateway CLEAR binding | Improvement follows model hysteresis. Confirmed reset shows Not evaluated and preserves history |
| Return to Lab | Open AosEdge SDV Lab | Current versions, source-qualified service states and links to this run's results | Preserve independent Brake and Tire observations |

Local estimation and advisory continue under their existing policies during backend disconnection. A walkthrough step that requires a new backend record completes on the corresponding durable receipt. Reconnection preserves the original event time, producer identity and release, and duplicate delivery retains the original receipt. [Tire offline behavior][tire-model], [Tire durable delivery][tire-api].

### Interactive Tire walkthrough

Start on **System map**, open Cockpit Computer and select Tire Health. Choose its release in the panel. The default saved rule reports **Requires VDP V3 · Installed VDP V1** on the initial sample configuration. Select VDP in place, update the selected compatible release through its progress modal and supply **Simulate Safe Stop**. Return to Tire after the matching Cloud report. A configuration already reporting a compatible VDP permits installation directly.

Choose **Install** in the Tire panel and follow the SOTA progress modal until Running. The existing **Run TIRE MANEUVER** and **Open Tire backend** controls retain their behavior. Collection, synthetic assessment, Gateway application and backend delivery remain separate observations. Tire backend starts empty and shows three linked records after delivery: an assessment, a condition-band change and an advisory fact.

The sample assessment has score 34, confidence 100 percent and 40 valid active samples. Its initial accepted transition is **Not evaluated → Replacement recommended**. Record links preserve the same sample run/exercise, request and immutable service/VDP release provenance. Brake Health keeps its independent run, records and selection. The default Tire V1 requirement remains VDP V3, and the dependency editor can revise the sample model to demonstrate how authoring changes the shared checks.

Both sample maneuvers and saved dependency definitions restore through host widget state when available. Earlier Brake-only snapshots retain their recorded Brake run while Tire starts with an empty result set. These operations and records are explicitly simulated.

**Mockup validation, 19 November 2026:** a single browser scenario passed at widths of 320, 450, 768 and 1,024 pixels, including a dark appearance. It covered map navigation and reverse links, component/container requirement creation, editing and deletion, draft/save/cancel behavior, the simplified field set, self-reference prevention, duplicate/cycle/profile validation, saved-rule catalog checks, the Tire VDP/FOTA/SOTA/maneuver path, correlated backend records, the Brake regression path, reverse-dependency blocking, in-progress restoration and legacy state migration. Connector geometry was checked for orthogonality and absence of node crossings on the initial map. No browser script errors or horizontal overflow were observed in those scenarios. Dependency map and editing views were inspected visually in light and dark appearances, including the stacked narrow layout. Physical installation, native dependency enforcement and live backend delivery were not exercised.

## Planned ADAS flow and attribute use

| Step | Operator action and visible state | Required evidence | Completion and recovery |
| --- | --- | --- | --- |
| Open the computer | Select ADAS/AD Computer | Planned architecture or current source-qualified hardware/Node inventory | Preserve Planned until its corresponding observation owner establishes integration |
| Inspect input requirements | Select VDP, Sensor Interface and the workload | Required vehicle paths, required sensor set and declared input contracts | Show unresolved interface/profile requirements with their exact scope |
| Review a workload candidate | Open its release details when an update unit is defined | Exact recipient, hardware/runtime/model/configuration requirements and Lab dependency result | Expose a qualified owner action or the outstanding requirement |
| Establish input | Inspect the direct Gateway path and camera stream | Same selected vehicle/source, correct Node bindings, calibration and fresh accepted input | Show the affected input and source reason when incomplete |
| Run perception walkthrough | Start an eligible scenario through its existing owner | Initialized workload and required current inputs | Observe the qualified inference/result contract with source-frame correlation |
| Inspect the result | Select the workload/result | Output identity, source frame/time, actual runtime and model set | Show the result independently of motion-control readiness |
| Review future control readiness | Open Motion control details | Accepted command contract and qualified current owner/handover | Remain Planned until those integration requirements are established |
| Return to Lab | Open AosEdge SDV Lab | Independent Cockpit/ADAS observations and relevant operation/result links | Preserve each Node's current or last-known evidence |

## Proposed information on each surface

| Surface | Information visible by default | Details available on selection |
| --- | --- | --- |
| VDP map row | Installed release, confirmed functional profile and pending update marker | Source/time, package binding, update operation and any supplementary local observation |
| Brake service row | Installed release, functional profile, process state and current input/activity or its absence | Compatibility, exact-instance evidence, delivery/advisory axes and resource diagnostics |
| Tire service row | Installed release, functional V1 profile, process state and current input/activity or its absence | VDP V3 requirement, exact-instance evidence, delivery/advisory axes and resource diagnostics |
| Update Catalog | Candidate release/profile, processing state and target/prerequisite guidance | Package format/architecture, provenance, recipient and conditions for the existing owner action |
| Dependencies | Selected component's dependency map and requirement results | Edit consumer release, required component and accepted VDP profiles. Placement and installed evidence are read-only |
| Brake backend summary | Latest applicable result with source time and last durable product receipt | Function observations, individual product records and full correlation details |
| Tire backend summary | Accepted condition band, source time, sample-based confidence and last durable product receipt | Score, valid sample count, normalized features, band events and advisory facts |
| Platform/domain details | Manifest release, activation binding and observed domain state | Hardware, configured/observed allocation, boot identity and platform-owned update scope |
| AAOS / Media rows | Source-qualified build identity and update path/qualification | Native product, slot, AVB binding and containing activation |
| APK / HAR rows | Active package version and qualified update capability | Native package/signing identity, OEM inventory mapping and actual updater attempt |
| ADAS VDP row | Planned or observed installed identity and vehicle-input state | Direct Gateway binding, Node scope and workload requirements |
| Sensor Interface row | Required sensor streams and their reported input state | Encoding, geometry/calibration, source context and observed cadence |
| ADAS workload row | Exact release/model identity and observed initialization/output state | Runtime/accelerator compatibility, input contracts and correlated results |
| Motion control row | Planned status or later qualified control-ownership state | Command contract, current recipient and correlated application evidence |
| Backend container details | Container/image identity and process/storage/context observations | Hosting and persistence evidence |
| Native vehicle display | Current readiness state or valid maintenance recommendation | Driver-appropriate advisory details through the qualified AAOS interface |

This layout is a proposed presentation choice. It keeps package digests, model configuration and resource limits in details while preserving the version, readiness and pending work needed to operate the demo.

## Attribute and recovery review cases

| Case | Required visible behavior |
| --- | --- |
| Service running, input waiting | Show both reported process state and **Waiting for input** |
| Cloud profile unknown | Show **VDP profile unconfirmed** and retain independently observed local function facts |
| Service installed before suitable VDP | Show the proved profile requirement or unconfirmed compatibility alongside the native installation and input state |
| Lab install with an unmet dependency | Block submission, name the required and installed provider, and link to compatible provider releases |
| Lab install with unknown or stale dependency evidence | Show **Cannot verify dependencies** and the affected source |
| VDP downgrade with dependent services | Block the incompatible proposed result and list affected Brake/Tire consumers |
| Dependency evidence changes after review | Reevaluate immediately before submission and present the current result |
| Native dependency enforcement becomes available | Reuse the existing UI with the native decision and record the enforcement owner |
| Compatible profile, invalid or stale input | Show the reported input reason and affected scenario prerequisite |
| Fresh function status, no qualifying episode | Show waiting activity and an empty result state |
| Backend unavailable | Preserve the last received source time and classify the backend read. Native vehicle indication follows its own live source |
| Old queued observation arrives late | Keep its original generation, sequence, instance, release and source time. Preserve newer current state |
| Brake V2 to V3 retains an inspection condition | Show the original assessment and independently correlated new advisory without creating another assessment row |
| Gateway applied, backend receipt pending | Present the correlated Gateway outcome and pending delivery independently |
| Backend stores an expired advisory | Show its historical outcome and expiry while current indication follows Gateway |
| Update response lost | Reconcile the original owner operation and installation evidence |
| Source clock ahead | Apply the relevant source contract's clock classification and freshness rule |
| Ordinary service restart | Rematch the current instance and release. Preserve advisory epoch/sequence and independently ordered function observations according to their contracts |
| Tire backend has no assessment | Show **No assessment received**. Model state follows its own owner-confirmed initial, reset or reported state |
| Tire score improves before hysteresis accepts the band | Show the reported accepted band and current score, retaining the actual band-change history |
| Completed Tire maneuver produces no new same-band record | Retain the latest result and its source time. Use available activity/delivery observations and the reporting rule to explain the state |
| Tire backend is unavailable | Qualify its last received observations. Continue displaying independently observed Brake results and native vehicle state |
| Confirmed Tire reset | Show **Not evaluated** after exact reset/Gateway completion, with prior records retained as history |
| HAR inventory is installed while its installer is unqualified | Show the installed OEM/APEX mapping and updater qualification independently |
| A component is bundled with an OS/platform image | Open the owning deployment unit and its candidate releases |
| A guest restarts with a new domain or boot identity | Rematch its observations to the stable domain and current execution |
| CarPlay package is installed but projection is absent | Retain package inventory and show the actual session/frame/audio observation |
| HAR processes frames with an unresolved telltale check | Show the source-qualified processing result and scoped verification issue |
| Coordinated guest update completes partly | Retain each native attempt and show the resulting configuration, affected consumers and available owner recovery |
| ADAS Node is still Planned | Show planned architecture and the affected ADAS scenario prerequisite while retaining Cockpit observations |
| Second direct VDP connection is unsupported by the current VISS contract | Keep the multi-node interface requirement Open and identify the affected input path |
| ADAS receives camera data with stale or differently bound ego state | Show each input observation and the failed declared alignment/binding requirement |
| LiDAR/radar are Planned for a camera-based scenario | Evaluate readiness against that scenario's declared required input set |
| A model/configuration targets a different accelerator/runtime | Show the exact unresolved or incompatible dependency and target evidence |
| CARLA actor/source generation changes | Reestablish current sensor and vehicle-state bindings before using subsequent results |
| Inference produces output while motion remains Planned | Record the perception result and retain the independent control-contract status |

## Open physical stand decisions

| Question | Proposed treatment and completion evidence |
| --- | --- |
| Which Pi Node and package fields bind Cockpit Computer and its exact VDP profile? | Reuse native Cloud inventory and verified package binding. Record the allowlisted field mapping against the selected physical Unit |
| How does Presenter receive runtime Safe Stop waiting on the physical Pi? | Reuse the qualified runtime/control owner and expose its available observation. Confirm the adapter and unavailable-state behavior |
| How are backend queries bound to the physical Unit and its actual vehicle role? | Qualify the existing context and private network route against that exact binding. Keep tenant selection independent of vehicle role |
| How are backend container/image and persistence details read? | Map the hosting owner's existing observations. Keep these attributes Open until the physical adapter is qualified |
| Which physical AAOS surface displays the advisory? | Qualify the read-only Gateway projection and actual display observation for Home and Vehicle Health details |
| Which exact candidate supplies VDP V3 on the Pi? | Allocate and qualify a real successor through the existing release owner. Keep the version-only V1 sample explicitly scoped |
| Which map summary should be approved? | Proposed default is release/profile plus process and function state for services. Review the waiting, stale, pending-update and unavailable examples |
| What is the dependency registry schema and authoritative package mapping? | Specify versioned Lab configuration using the existing matrix, then agree the native metadata mapping when its contract is available |
| Which platform release supplies equivalent native dependency enforcement? | Confirm the feature contract, target runtime and covered operation types before retiring the corresponding Lab checks |
| How are the Tire input, persistence and backend route qualified on the Pi? | Verify the accepted 15 input paths, the selected package state handling, current-Unit queries and independent delivery on the physical stand |
| How should the Tire summary explain confidence? | Proposed label is Confidence with **Based on valid episode samples**. Confirm this wording alongside the source time and accepted condition band |
| How are AAOS, Media, APK and domain observations read by Presenter? | Map the existing qualified Lab/guest observation owners, source times and exact activation/boot bindings |
| When are AAOS and Media visible as native Cloud components? | Qualify their proposed inventory registrations independently of the already recorded HAR component |
| Which HAR and system OTA operations are eligible on the physical cockpit? | Qualify the authenticated guest client, native phases, guest lifecycle, boot selection and recovery for each update unit |
| Which exact cross-domain contract versions and intermediate configurations are accepted? | Bind each release to the relevant Publisher/Data Tunnel/HAR/VHAL mappings and coordinated-release evidence |
| Which Tegra board and software/runtime configuration is selected? | Record its physical inventory, Node mapping, accelerator stack and exact candidate qualification |
| How do both VDPs connect directly to the same vehicle Gateway? | Agree and qualify the versioned multi-node VISS binding/authorization extension with simultaneous connection and independent reconnect cases |
| What are the first ADAS sensor transport and input contracts? | Pin the camera/ego-state adapters, calibration, coordinate/encoding conversions, source correlation and freshness rules |
| Which exact workload and model set are deliverable on Tegra? | Pin package/model/configuration artifacts, native update owner, accepted target requirements and the first functional result |
| What defines the Vehicle Control Interface? | Specify command semantics, authority/handover, validity, application evidence and recovery before qualifying a closed-loop scenario |

The inventory pass covers both computers and the health backends. The next review follows the operator flows against these attributes, resolves the proposed map/inspector fields and dependency presentation, and records the source mappings required for implementation.

[runtime-provenance]: ../../aosedge-sdv-demo/contracts/service-runtime-inputs/product-message-migration.md
[brake-api]: ../../aosedge-sdv-demo/contracts/brake-cloud-api/README.md
[contract-status]: ../../aosedge-sdv-demo/contracts/implementation-status.md
[observation-model]: ../../aosedge-sdv-demo/apps/presenter-ui/src/domain/sourceObservation.ts
[platform-model]: ../../aosedge-sdv-demo/apps/presenter-ui/src/domain/platformObservation.ts
[correlation]: ../../aosedge-sdv-demo/contracts/shared-evidence-correlation/README.md
[safe-stop]: ../../aosedge-sdv-demo/contracts/platform-fota-safe-stop/README.md
[workflow]: ../../aosedge-sdv-demo/docs/operations/current-demo-workflow.md
[active-vdp]: ../../aosedge-sdv-demo/contracts/service-runtime-inputs/active-vdp-capability-amendment.md
[pi-components]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-component-inventory.md
[vdp-compatibility]: ../../aosedge-sdv-demo/contracts/vdp-compatibility-profile/README.md
[software-selectors]: ../../aosedge-sdv-demo/apps/presenter-ui/src/domain/softwareObservation.ts
[brake-runtime]: ../../aosedge-sdv-demo/contracts/brake-health-runtime/README.md
[function-observation]: ../../aosedge-sdv-demo/contracts/service-function-observation/v3-contract.md
[function-schema]: ../../aosedge-sdv-demo/contracts/service-function-observation/function-observation.v3.schema.json
[brake-model]: ../../aosedge-sdv-demo/contracts/brake-health-model/README.md
[assessment-schema]: ../../aosedge-sdv-demo/contracts/brake-health-model/brake-health-assessment.v2.schema.json
[advisory-readiness]: ../../aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md
[brake-policy]: ../../aosedge-sdv-demo/contracts/brake-health-advisory-policy/README.md
[advisory-status]: ../../aosedge-sdv-demo/contracts/qm-advisory-profile/qm-advisory-status.schema.json
[demo-control]: ../../aosedge-sdv-demo/docs/architecture/demo-control.md
[presenter-model]: ../../aosedge-sdv-demo/apps/presenter-ui/src/domain/model.ts
[tire-model]: ../../aosedge-sdv-demo/contracts/tire-health-model/README.md
[tire-profile]: ../../aosedge-sdv-demo/contracts/tire-health-model/tire-health-product-profile.v1.json
[tire-assessment]: ../../aosedge-sdv-demo/contracts/tire-health-model/tire-health-assessment.v2.schema.json
[tire-api]: ../../aosedge-sdv-demo/contracts/tire-cloud-api/README.md
[cockpit-profile]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/lab-media-har-profile.md
[cockpit-checkpoint]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/releases/v0.7.md
[cockpit-signals]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-cockpit-signal-inventory.md
[cockpit-inventory]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-cockpit-component-inventory-20261118.md
[har-qualification]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-har-v1-pi-qualification-20261118.md
[guest-updates]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md
[viss-trust]: ../../aosedge-sdv-demo/contracts/viss-trust-telemetry-profile/README.md
[source-assignment]: ../../aosedge-sdv-demo/contracts/exclusive-live-source-assignment/README.md
[simulator-context]: ../../aosedge-sdv-demo/contracts/simulator-control-context/README.md
[visionpilot-architecture]: https://autowarefoundation.github.io/vision_pilot/docs/architecture/
[carla-sensors]: https://carla.readthedocs.io/en/latest/ref_sensors/
