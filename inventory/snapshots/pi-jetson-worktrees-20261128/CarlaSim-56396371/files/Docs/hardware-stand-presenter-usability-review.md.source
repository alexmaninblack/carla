<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AosEdge SDV Lab mockup usability review

19 November 2026

The current mockup makes the operator assemble a demo from architecture,
catalog, update, service and backend views. The largest usability problem is
the missing task context across those views. Reducing the dependency editor
to three meaningful choices has helped that editor, but the complete journey
still requires the operator to remember its goal and choose each next tool.

This is an expert review of the current mockup and its complete Tire Health
walkthrough. The topology, Cockpit Computer map, blocked catalog candidate,
Safe Stop, installed service, backend results and dependency editor were
inspected. The observations describe interface behavior; they are not results
from a study with first-time operators. The findings describe the mockup before
the Operate revision recorded below.

## Main findings

| Priority | Observed interface | Effect on understanding | Recommended direction |
| --- | --- | --- | --- |
| First | The home page puts Brake and Tire walkthrough buttons and Dependencies above the architecture diagram. It has no scenario readiness or active task summary | The operator sees many system parts before learning what can be done now and where to start | Implement the already specified Operate workspace, with a selected goal, readiness, current step and one primary action |
| First | Tire installation leaves its candidate for VDP releases, moves to the system map for Safe Stop, returns to the Tire candidate, then moves to the map and backend | The operator must remember that the VDP operation belongs to the Tire demo and reconstruct the next step after each transition | Keep one preparation plan and task context across the existing operations |
| First | The blocked Tire candidate repeats the VDP requirement in compatibility, deployment, requirements and dependency check fields. The useful provider action follows a long inspector | One missing prerequisite appears to be several problems. The remedy has less visual priority than its supporting metadata | Show one blocking explanation and the next action first, then expand compatibility and package details on demand |
| Next | The header changes between computer, Dependencies and backend, with a general return to AosEdge SDV Lab. Main navigation is local to the computer | The operator cannot use a stable navigation structure to understand the current task, target and return path | Preserve the vehicle, selected computer and active task in application context. Make detail exploration return to that task |
| Next | The service becomes Running on the computer map. Its maneuver is a separate strip, and the final result opens as a backend record dashboard | Successful installation, functional readiness and the demo outcome require separate interpretation | Present these as separate steps of one visible journey, ending with a plain outcome and links to exact evidence |
| Next | Dependency nodes, release requirement buttons and the editor are separate click targets. Choosing a required object replaces the graph with an inventory picker | The meaning of a click changes between navigation, release selection and relationship editing | Make the selected object and editing action explicit, preserve the graph context during object choice, and summarize a requirement as a readable statement |
| Later | Detailed package paths, domain names, delivery mechanisms, profiles and future ADAS links have strong visibility | A first-time operator must learn the implementation vocabulary while choosing an action | Keep the full architecture under System and retain technical fields in details. Use task and result language on Operate |

## Tire walkthrough observations

The inspected path starts from the initial VDP V1 configuration and the Tire
Health V1 candidate. It uses these controls in order:

1. Tire Health V1 walkthrough.
2. View VDP releases.
3. Review update.
4. Confirm update.
5. Simulate Safe Stop.
6. Back to Tire Health release.
7. Review installation.
8. Confirm installation.
9. Run TIRE MANEUVER.
10. Open Tire backend.

The ten activations include legitimate review and control steps. The main
problem is their distribution across different views and changing contexts.
The walkthrough shortcut already chooses a Tire release, yet the operator
still has to interpret the catalog and discover a prerequisite update path.

The blocked release inspector shows ten main attribute rows before its
actions. Catalog state Ready sits beside the unsatisfied target requirement.
These facts describe different things, but their similar prominence makes the
result harder to read. The primary conclusion should be that the selected
Tire release needs VDP V3 and the installed profile is V1. Catalog processing,
delivery owner and rule revision can remain accessible in details.

After Tire starts, the completed VDP update still occupies a progress strip
above the maneuver, while the system map and service inspector repeat parts
of the installed state. Completed preparation should become compact history
within the active task. The current step should dominate.

The result dashboard correctly separates assessment, condition-band event and
advisory fact, with source and receipt information. Its first interpretation
should be the Tire condition and recommendation, followed by the independent
Gateway application and backend receipt outcomes. Detailed product records
are evidence for that result. Gateway application must remain distinct from
an observed indication on a native vehicle display.

## Dependency map observations

The present editor has a sensible core: consumer release, required object and
accepted VDP profiles. The remaining confusion is in navigation and visual
meaning rather than a need for more fields.

The map opens around VDP, with Brake and Tire on the incoming side. A blank
outgoing side says No requirements defined. This is true of VDP's own
requirements, but can be read as a conclusion about the whole graph even
while consumers have unmet requirements. Use explicit headings such as
Required by and Requires, and qualify empty states with the selected object.

Selecting a node recenters the map, while selecting a smaller release panel
opens an editor without recentering. The editor can therefore describe Tire
while VDP remains the central node. Both behaviors are useful, but the
selection needs one clear identity and visible distinction between Explore
component and Edit requirement. A stable object breadcrumb or navigation
history would make returning to the previous focus easier.

Describe the edited requirement in one statement, for example:
**Tire Health 1.0.0 requires VDP profile V3 on Cockpit Computer in DomD.**
Use the existing fields to change the parts of that statement. Keep the map
available for inspecting consumers and selecting a required component. A
container remains an object in this configuration view; its image identity
stays in release or deployment details.

Dependency authoring remains available under Setup and through component
details. Ordinary demo execution uses the saved definitions and explains
blockers without asking the operator to edit compatibility rules. Installing
a required VDP release and changing the requirement itself need visibly
different entry points.

## Proposed workspace structure

The [flow specification](hardware-stand-presenter-ui-flows.md#screen-structure)
already describes Operate with scenario readiness, current step, relevant
node state and a primary action. The current mockup has walkthrough shortcuts
but no Operate workspace. The first simplification should implement that
existing concept.

| Surface | Primary purpose | Information kept in details |
| --- | --- | --- |
| Operate | Select a demo, review its preparation, follow the current step and inspect its result | Native operations, individual receipts and component diagnostics |
| System | Explore the vehicle topology, computers, domains and installed software | Detailed interfaces, ownership, hardware identity and planned integration |
| Update Catalog | Select an exact release for an explicit computer/component, then join the same operation or preparation journey | Full compatibility evidence, delivery metadata and package identity |
| Setup | Author dependency definitions and other explicit Lab configuration | Schema identifiers and integration metadata |

These are purposes within one Lab application. They do not require separate
operator and presentation applications. Keep the selected vehicle, computer
and active task available when opening System, Catalog or result details.
The full topology remains available, with OEM cloud and health backends
outside the vehicle and the accepted signal and sensor paths preserved.

Within Operate, show the chosen demo, its current readiness explanation and
one next action. A compact system view can show which computer and service
are involved. Expanding a computer opens the existing detailed map.

## Proposed Tire preparation journey

Keep the goal visible as Tire Health demo while the operator proceeds through
these stages:

| Stage | Operator sees | Relevant next action |
| --- | --- | --- |
| Review preparation | Tire Health 1.0.0 selected. VDP V3 required; current VDP V1. Proposed compatible provider release and target shown | Review the exact VDP update |
| Update VDP | The reviewed provider operation, its Safe Stop wait, local installation and matching Cloud report | Supply Safe Stop through its existing control owner when needed, then wait for confirmed completion |
| Install Tire | Confirmed VDP prerequisite and exact Tire release | Review and confirm the service installation |
| Exercise | Service process and required functional readiness reported separately | Run the Tire maneuver |
| Inspect outcome | Condition, recommendation, Gateway outcome and backend receipt for this run | Open detailed evidence or return to the demo |

The workspace follows the existing release, runtime and scenario owners. It
does not introduce a new updater or automatically run a maneuver after
installation. Preserve exact release review, current dependency preflight,
native Safe Stop and the independent completion evidence. Unknown or unmet
evidence keeps its specific blocker. A version-only VDP V1 successor cannot
satisfy the V3 requirement.

## First revision scope

Start with one Tire journey in the mockup. Add persistent task context and a
single active step. Move the blocking explanation and primary action above
the long release details. Keep System, Catalog and backend evidence reachable
without losing the current goal. Put dependency authoring under Setup while
retaining component entry points.

Then apply the same composition to Brake. Revisit labels, empty states,
planned integrations and the dependency map selection behavior after the
main journey reads clearly. A subsequent iteration should define an explicit
repeat-run action that preserves installed software; the current fixture
hides its maneuver control after one run.

## Review questions for the next mockup

Use the simplified Tire path with an operator who has not followed the design
discussion. Ask them to perform ordinary tasks without explaining the
architecture first:

- Identify what can run now and the reason Tire is not ready initially.
- Start preparation and name the exact computer and software being changed.
- Explain what Safe Stop is waiting for and what action is currently needed.
- Find the next step after the VDP update without being directed to a view.
- Distinguish service installation, a completed maneuver and received results.
- Find dependency editing when explicitly asked to configure a requirement.

Record wrong turns, requests for explanation and loss of task context. Those
observations can establish whether the simpler journey is understandable;
successful automated execution alone cannot establish that.

## Operate revision

The subsequent mockup revision makes Operate the default view and implements
the Tire preparation, VDP update, installation, maneuver and result stages in
one workspace. System, Catalog and backend detail exploration preserve the
goal through a current-step ribbon and explicit return action. One primary
action leads each stage, with exact release review and independent completion
evidence retained. Completed preparation is collapsed into history.

The dependency editor and manual Brake path remain available. The broader
label/layout findings and a fresh-operator usability session remain separate
review items. The next revision below supersedes this entry point.

## System map revision for VDP and Tire Health

The operator selected a map-based interaction for these two components.
System map is now the entry point. Cockpit Computer opens its architecture,
and component selection opens a wider panel containing release selection and
dependencies. Details and update progress use modal windows, preserving the
selected object and release rather than requiring catalog navigation.

Tire's unmet VDP requirement selects that provider on the same map, with a
return action retaining the Tire release. Hiding progress preserves the
operation, and confirmed completion updates the map. Brake, other component
flows, dependency authoring and backend interactions keep their previous
behavior. This revision was then extended to Brake Health below.

## Brake Health map revision

Brake Health now uses the same release/dependency panel and Details/progress
dialogs. V1 can be installed with VDP V1; V3 requires VDP V3. Selecting its
provider retains the Brake candidate and returns to the same map panel.
Updates display the actual old/new versions and profiles, including the V1
to V3 transition. Tire retains an independent release choice. Existing
maneuvers and backend result views are preserved.
[Current mockup interaction](hardware-stand-presenter-ui-flows.md#component-panels-on-the-system-map).

## Shared component-panel revision

The operator extended the same interaction to all selectable components.
Cockpit software, Xen, physical boards, planned ADAS/AD blocks and external
backend containers now share the expanded panel and Details modal. Release
selection and dependencies remain beside the selected object. Eligible
VDP/health operations retain their progress dialogs.

The panel explains how each object can change. A bundled child selects its
owning update unit on the same map and offers a return to the child. AAOS
Draft and HAR In validation remain unavailable for update. Missing releases
produce an explicit empty state; planned inventory remains unknown. Boards
have hardware details without a software-update control. This avoids making
a consistent interface imply that every component has a deployable package.

Backend dashboards expose their container through **Backend container**.
Selecting a received record returns to record inspection without losing the
result history. The optional catalog and dependency authoring remain
separate tools rather than mandatory component-inspection steps.

The browser walkthrough covered all 23 objects at four widths and retained
the VDP/Brake/Tire journeys and backend records. Representative panels and
light/dark/narrow dialogs were inspected visually. A first-time-operator
study remains unperformed; automated completion does not establish intuitive
understanding. [Shared panel rules and validation](hardware-stand-presenter-ui-flows.md#component-panels-on-the-system-map).
