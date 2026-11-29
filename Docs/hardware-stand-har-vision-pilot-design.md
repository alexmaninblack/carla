<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# HAR cluster with Vision Pilot

**Status** · Design proposal for the Pi Test stand.

Add a second composition for the same 1920 × 720 instrument cluster.
While the simulated car is driving, the center plays the live front-camera
output from Vision Pilot with detected objects and the predicted trajectory,
with a compact Now Playing card directly below
the video. Speed, engine speed, gear and protected indicators keep their
existing HAR ownership. The full Media and CarPlay navigation composition
remains available for the other parts of the demo.
The center display keeps its own AAOS and CarPlay session. Selection of the
demo composition is an operator action outside the instrument screen.

[Interactive preview](../outputs/har-vision-pilot/index.html) ·
[Matched result](../outputs/har-vision-pilot/cluster-vision.png) ·
[HAR fallback](../outputs/har-vision-pilot/cluster-fallback.png)

## Layout

Coordinates use the physical display's 1920 × 720 pixel canvas. The gauges
in the preview are visual studies within the existing left and right
instrument areas. Use the accepted HAR gauge and telltale definitions as
the integration baseline. Review any change to protected artwork, pixel
regions or signal mapping with the Safety Monitor configuration.

| Region | Proposed placement | Contents |
| --- | --- | --- |
| Left and right instrument areas | Existing left and right HAR areas | Speed and gear on the left. Engine speed and range on the right. Protected indicators remain in their approved locations. |
| DriverUI viewport | x 624, y 46, 672 × 556 | Vision Pilot heading and video, Now Playing, and Vehicle Health. HAR owns transparency and opaque fallback for this area. |
| Vision Pilot video | x 624, y 86, 672 × 378 | Fit the complete 1280 × 720 annotated stream into the 16:9 viewport. The video carries the detected object markers and predicted path. The top-left summary can show matched lead distance and signed relative speed when present. Show “None detected” only for an explicit valid no-lead result. |
| Now Playing | x 624, y 472, 672 × 64 | Reuse the current DriverUI media source, including track, artist, elapsed time and cover art when available. The compact card is visible during Vision playback. |
| Vehicle Health | x 624, y 544, 672 × 54 | Independent 330 × 54 Brake and Tire notices from the approved Gateway decision projection, separated by 12 px. Both can be visible together. A clear or expiry removes only the affected card. |

The viewport ends at y 602. The retained EU v13 `#HAR-stage` places
`#telltale/right-blinker` at x 1293, y 636 and `Notification` at
x 670, y 612. The viewport clears all 13 tagged telltale bounds, with
34 px to the right blinker, 10 px to the notification and approximately
21 px on each side to the instrument needle bounds. In the Vision Pilot
composition, reserve the center for DriverUI and keep Weather in the
existing Media and CarPlay composition. Keep the notification in its
existing position. Verify the generated native render and the Safety
Monitor separately.

Use a single cyan path overlay and spare object outlines so road detail
stays visible. Clip all Vision graphics to the camera rectangle. The
simulator operator or CARLA scenario controls the vehicle. Vision Pilot
provides images and estimates for display. Keep engineering
diagnostics and service versions on the operator display.
[Stand functional specification](hardware-stand-functional-specification.md#visionpilot-transitions)

## Display states

| Condition | DriverUI and HAR behavior |
| --- | --- |
| Fresh, matched frame and result | Play the annotated Vision Pilot frame with its own path and object markers. Show available matched lead values. Now Playing and valid Vehicle Health cards remain visible. |
| Waiting for the first result or for a fresh Assessment after an update | Show an opaque “Awaiting Vision Pilot assessment” placeholder in the camera rectangle. Clear the last image, overlay and lead values. Now Playing and valid Vehicle Health cards stay in place. |
| Camera, association or result stale, lost or mismatched | Show “Vision Pilot unavailable” in the camera rectangle. Clear the image, overlay and lead values. Now Playing and valid Vehicle Health cards stay in place. Restore the video on the first fresh matched result for the active source. |
| DriverUI heartbeat lost | HAR renders the full DriverUI viewport opaque and shows the cluster placeholder. HAR instruments and protected indicators stay visible. Restore the viewport through the existing heartbeat and document-ready rules. |

## Integration constraints

CARLA publishes front-camera video to Jetson over the existing RTSP path.
Vision Pilot detects objects and calculates the trajectory on Jetson.
Its display output pairs each frame with those results and provides the
annotated video for the Pi cluster. Carry the association with the active
Unit, run, source generation, capture frame and calibration. Apply the
approved display joining and freshness rules. The Pi presentation transport
still needs qualification. Measure display latency and recovery using the
same frame identifiers as the Jetson scenario.
[CARLA RTSP path](rtsp_camera.md) · [Current Vision Pilot plan](</Volumes/SDV-Lab/VisionPilot - AosEdge/visionpilot-jetson-next-2026-11-22.md>) · [Native Vision display contract](</Volumes/SDV-Dev/sdv/worktrees/vision-pilot-single-node/docs/planning/active/vision-driving-control.md>)

DriverUI in DomA renders the Vision Pilot video, Now Playing and
Vehicle Health. The compact media card reuses the existing media state
and renders within the same DriverUI viewport as the video.
HAR in DomM owns the protected elements and the viewport mask. For an
implementation, produce a shared design revision and verify that DriverUI
and HAR load the same document and bytes. Review Safety Monitor artifacts
against the revised composition. On the physical display exercise
protected telltales with video active, source loss, DriverUI heartbeat
loss and recovery. Verify the active track and playback position alongside
Vision and during Vision source loss. Verify return to the existing Media and CarPlay
navigation composition as a separate acceptance check.
[Google DriverUI composition](https://source.android.com/docs/automotive/sdv/display-safety/driverui) · [Google safety design toolchain](https://source.android.com/docs/automotive/sdv/display-safety/toolchain) · [Pi DriverUI qualification](</Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-bringup.md>)

The release pair uses the signed DriverUI inputs in DomA and a signed HAR
APEX in DomM. Record the shared design revision and byte digest in both
release records.
[DriverUI work packet](hardware-stand-driverui-vision-pilot-work-packet.md) · [HAR update work packet](hardware-stand-har-vision-pilot-update-work-packet.md)

The preview plays eight retained CARLA frames from the Jetson CPU replay,
capture frames 391 through 405. The instruments, object and path styling, media card and
Vehicle Health data are samples for review. The browser preview
demonstrates layout and state transitions. The shared DCF layout candidate
contains the Vision layout and HAR mask variants. The native bindings,
signed packages, Pi render and Safety Monitor validation are integration
deliverables.
[Recorded frame source](</Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/aos-secondary/20261121T043318Z-166b709f/vision-cpu-replay/replay-recorded-frames.json>)
