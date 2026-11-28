<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Gateway active advisory read contract

**Proposed.** Expose the identity and Gateway application time of the
current Brake or Tire recommendation in a single read-only VISS value
per service. The Vehicle Health publisher uses these values to populate
its VSIDL snapshots for DriverUI. The Gateway owns the active lease.

## Verified behavior

Both `Vehicle.OEM.BrakeHealth.Advisory.GatewayStatus` and
`Vehicle.OEM.TireHealth.Advisory.GatewayStatus` use the same strict v1
schema. The status event and active lease have different lifecycles.
[Gateway Status schema][status-schema] · [Gateway implementation][gateway-source]

| Current field or value | Verified meaning |
| --- | --- |
| `GatewayStatus.requestId`, `producerEpoch`, `sequence` | Identify the request associated with the recorded status event. An expiry event refers to the expired request. |
| `GatewayStatus.gatewayObservedAt` | Gateway time of that event. It is the application time on `APPLIED` and the rejection time on `REJECTED`. The outer VISS `GatewayStatus.dp.ts` timestamps the snapshot read. |
| `GatewayStatus.activeRecommendation`, `activeReasonCode`, `activeUntil` | Current recommendation, reason, and effective expiry. The status object has no field for the active decision's identity or application time. |
| `decisionId` in the decoded `Advisory.Request` value and its `dp.ts` | The JSON string carries the last accepted request's `decisionId`. The VISS datapoint timestamp is when the Gateway accepted that request. It can be a `SET` or a `CLEAR`. After expiry, the accepted request can remain readable. |

A local VISS protocol readback against Gateway revision
`19354402594ab2facf5f99f58bc3105740b4ad55` returned both datapoints in
one response for each service. The fixture applied a `SET` at
`07:00:00Z` and the Gateway rejected a different request at `07:00:01Z`.
The `07:00:02Z` read returned the accepted decision ID and
`07:00:00Z` on `Advisory.Request`. `GatewayStatus` carried the
rejected request's ID, sequence and event time, alongside the first
request's recommendation and `07:00:30Z` expiry. Brake inspection and
Tire inspection produced the same pattern. The local `qm_advisory` and
`viss_dashboard` tests also passed.
[VISS snapshot and Get path][viss-source] · [Gateway tests][gateway-tests]

### Installed Gateway on the M4 stand

On 2026-11-22 at 02:52 UTC, the installed Gateway was listening on its
configured VISS endpoint. The Gateway assignment status showed one
selected platform connection and one Engineering Dashboard connection.
Driving Control owned the Engineering Dashboard connection. The
installed Gateway had no configured qualification client identity.
A second connection using the Engineering Dashboard identity was reset
before it returned a response to the four-path VISS Get. The strict
profile permits one connection per role. Closing the retained Driving
Control panel would also stop the managed CARLA and Gateway session.
[Gateway connection admission][viss-admission]

The running executable's SHA-256 was
`7fdb8010d3fc96ecbfede05155664f1210671bc065b82ae80c2cbc966afff4fd`.
It contained both services' `Advisory.Request` and `GatewayStatus`
paths and the existing `decisionId`, `gatewayObservedAt`,
`activeRecommendation`, `activeReasonCode`, and `activeUntil`
field names. Neither proposed `ActiveDecision` path was present.
During the authorized maintenance window, the dashboard reader released
its VISS role. One VISS Get against the original Gateway process at
**2026-11-22 03:03:18.344 UTC** returned these values before the
managed session was restarted:

| Service | `Advisory.Request.dp.value` | `Advisory.GatewayStatus.dp.value` | `Advisory.Availability.dp.value` |
| --- | --- | --- | --- |
| Brake | `""` | `""` | `""` |
| Tire | `""` | `""` | `""` |

All six advisory datapoints were present, with `dp.ts` equal to the Get
timestamp. The same response contained `Vehicle.Speed = 0` with its own
telemetry timestamp, `03:03:18.329Z`. The empty strings represent
uninitialized advisory state for the selected session. The local
VISS read before the first request and readiness heartbeat returned
the same empty strings and snapshot timestamps for both services.
The active-lease and later-rejection behavior above remains verified
in the local fixture. The live session offered no populated decision
or Gateway application timestamp to compare.

The installed session supervisor restored CARLA, Gateway, and Driving
Control with the same Gateway image, certificate generation, and
selected Pi source. The Pi and dashboard reconnected, telemetry frames
advanced, and the controller confirmed Safe Stop at zero speed. The
Pi Lab separately reported that DomA had not confirmed guest poweroff
during a revision activation. Lab still reported the guests started
and CarPlay ready before its status endpoint stopped responding. The
last M4 check still showed the Pi and Engineering Dashboard connected
with advancing VSS frames. The readback did not issue advisory writes
or run a Pi activation.

## Proposed wire contract

Add these OEM read-only VSS sensors as VISS `string` leaves:

- `Vehicle.OEM.BrakeHealth.Advisory.ActiveDecision`
- `Vehicle.OEM.TireHealth.Advisory.ActiveDecision`

Each value carries one canonical JSON object with `schemaVersion: 1`
and a required `activeDecision` member. This is a new schema for these
leaves. Preserve the v1 `Advisory.Request`, `GatewayStatus` and
`Advisory.Availability` contracts. The existing dashboard requires
exactly ten fields and schema version 1 in `GatewayStatus`. A dedicated
leaf lets the publisher consume one authoritative record without
joining request bytes and status in the cockpit.
[Request schema][request-schema] · [Current dashboard parser][dashboard-source]

| Active decision member | Required value |
| --- | --- |
| `decisionId` | The `decisionId` from the accepted `SET`, with the existing request format. It identifies the producer's decision within its service and selection scope. |
| `requestId`, `producerEpoch`, `sequence` | The identity tuple of the exact accepted `SET` that established the current lease. It distinguishes accepted refreshes even if they reuse a `decisionId`. |
| `appliedAt` | The UTC instant when the Gateway applied that `SET`. Capture it at acceptance and keep it fixed for that lease. Use the Gateway clock that establishes the effective lease. |
| `recommendation`, `reasonCode`, `activeUntil` | The endpoint-valid active values and effective Gateway expiry. Copy the bounded expiry already calculated for the lease. |

Return `activeDecision: null` for an authoritative snapshot with no
current lease. Treat a missing, denied, invalid, or stale response as
unavailable in the bridge. Keep session freshness separate from
`appliedAt` and from `Advisory.Availability`. The publisher binds
each snapshot to the authorized Unit and run and copies the Gateway
application time and expiry into VSIDL. Projection and transport
retries cannot extend the lease.
[Readiness and reset contract][readiness] · [DriverUI work packet][driverui-packet]

## Lifecycle and acceptance cases

Build each record from the Gateway's active state at one read boundary,
after evaluating its existing wall-clock and monotonic deadlines.
Grant the authorized publisher read access to the two exact new leaves.
Both leaves reject writes. Confirm the VSS registrations, VISS read
permissions, and provider and consumer compatibility for the selected
Gateway build before enabling the DriverUI feed.

| Case | Required result |
| --- | --- |
| Apply `SET` for Brake and for Tire | Each service's record carries the accepted decision and request identities, Gateway application time, and effective expiry. |
| Reject a later request or replay an identical request | The active record stays byte-for-byte equivalent under the same canonical encoding while the lease is valid. The existing status can report the rejection independently. |
| Apply a new `SET` or refresh | The applied record, acceptance time, and bounded expiry come from the newly accepted request. Test Tire inspection to replacement and a permitted refresh with the same `decisionId`. |
| Clear or expire one service | Its record becomes `null` and a valid peer lease remains visible. Cover both an accepted `CLEAR` and automatic expiry, including monotonic expiry after a backward clock step. |
| Reconnect or change Unit or run | A fresh read after reconnect may return the same still-valid lease for the same selection. Restart or handover discards the previous selection's state. A fresh read yields no active lease until a new `SET` applies. |
| Validate interoperability | Exercise authorized VISS Get and subscription, denied reads and writes, and old clients consuming the original v1 payloads. Verify DomA receives the same decision identity, time, and expiry through VSIDL. |

[status-schema]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/qm-advisory-status.schema.json
[request-schema]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/qm-advisory-request.schema.json
[readiness]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/qm-advisory-profile/readiness-and-reset.md
[gateway-source]: /Users/alexagizim/OpenAI/carla-ego-runtime/src/qm_advisory.cpp
[viss-source]: /Users/alexagizim/OpenAI/carla-ego-runtime/src/viss_protocol.cpp
[viss-admission]: /Users/alexagizim/OpenAI/carla-ego-runtime/src/viss_server.cpp
[gateway-tests]: /Users/alexagizim/OpenAI/carla-ego-runtime/tests/qm_advisory_test.cpp
[dashboard-source]: /Users/alexagizim/OpenAI/carla-ego-runtime/src/viss_client.cpp
[driverui-packet]: hardware-stand-driverui-vehicle-health-work-packet.md
