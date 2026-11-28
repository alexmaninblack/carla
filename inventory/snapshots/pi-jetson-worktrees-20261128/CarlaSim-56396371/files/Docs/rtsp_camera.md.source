<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Publish a CARLA RGB camera over RTSP

Run the [Python example](../PythonAPI/examples/rtsp_camera.py) on the CARLA
host alongside FFmpeg and MediaMTX 1.21.4. The publisher reads BGRA pixels
from the CARLA Python API and sends H.264 over RTSP/TCP by default.
The H.264 mode requires FFmpeg with libx264.
It keeps only the newest waiting frame when the encoder falls behind.
The active scenario continues to own simulation ticks.

Start MediaMTX with the [wired bench configuration](../PythonAPI/examples/rtsp_camera.mediamtx.yml).
It listens on the Mac's lab interface and allows reads from the Mac and
the Jetson. With CARLA and its scenario already running, use the actor ID
of the existing front RGB camera.

```bash
mediamtx PythonAPI/examples/rtsp_camera.mediamtx.yml
python3 PythonAPI/examples/rtsp_camera.py --camera-id CAMERA_ACTOR_ID \
  --publish-url rtsp://192.168.247.1:8554/carla/front
```

If the scenario has no camera, use `--vehicle-id VEHICLE_ACTOR_ID` to
attach the existing Vision geometry to that vehicle. It uses 1280×720,
50° horizontal field of view, a rigid mount at `x=1.6 m, z=1.5 m` and a
0.1 s sensor tick. The publisher destroys its own camera on shutdown.

Read the Jetson stream at `rtsp://192.168.247.1:8554/carla/front`. To verify
that the endpoint delivers decodable video, run the following from a
permitted reader with FFmpeg installed.

```bash
ffmpeg -rtsp_transport tcp -i rtsp://192.168.247.1:8554/carla/front \
  -frames:v 20 -f null -
```

RTSP carries the video and presentation timestamps. CARLA frame IDs,
calibration identity and controller context need a separate association
if Vision Exchange still matches a plan to an exact source frame.

## Publish uncompressed RGB

Use `--raw-rgb` to reorder the camera's BGRA pixels as 8-bit RGB24 and
carry them in RFC 4175 RTP packets over the RTSP TCP connection. At
1280×720 and 10 fps, the pixels alone use 221.2 Mbit/s. Each frame spans
about 2,000 RTP packets. Set a larger MediaMTX write queue for this run
to absorb the packet bursts.

```bash
MTX_WRITEQUEUESIZE=4096 mediamtx PythonAPI/examples/rtsp_camera.mediamtx.yml
python3 PythonAPI/examples/rtsp_camera.py --camera-id CAMERA_ACTOR_ID \
  --raw-rgb --publish-url rtsp://192.168.247.1:8554/carla/front
```

The same FFmpeg reader command works for raw RGB.

## Bench verification

The raw RGB check sent 50 frames from a live CARLA RGB camera on
`Town10HD_Opt` to the Jetson Orin Nano via RTSP/TCP. The receiver assembled
all 50 frames in order with no gaps in the RTP sequence. Each frame's
SHA-256 matched the RGB24 bytes derived directly from the camera callback.
The camera produced 9.2 fps in wall-clock time, and the measured RTP rate
including RTSP interleaving was 210 Mbit/s. On the Jetson, median assembly
time from the first to the last packet of a frame was 39 ms. This metric
covers packet arrival within one frame.

A separate test used the 50-frame CARLA recording for direct RTP/UDP.
The standard receive buffer yielded zero complete frames. With an 8 MiB
buffer on the test socket, 44 of 50 frames matched the sender byte for
byte. Both UDP runs kept the Jetson's system receive-buffer limit.
Over RTSP/TCP, all 50 frames of the same recording matched in order
with no RTP sequence gaps.

The Jetson's deployed Perception 0.2.5 still reads JPEG pairs and its
three loaded model engines remain TensorRT FP32. The transport test
terminated at the Jetson receiver. Inference and plan timing were outside
this measurement.

The earlier H.264 transport check used 50 frames from the CARLA recording.
MediaMTX advertised H.264 at 1280×720 and a nominal 10 fps. FFmpeg decoded
20 frames on the Mac. A Jetson client completed RTSP DESCRIBE, SETUP and
PLAY, then received interleaved H.264 RTP over the same TCP connection.

[CARLA RGB sensor](https://carla.readthedocs.io/en/latest/ref_sensors/#rgb-camera) ·
[FFmpeg RTSP publisher](https://mediamtx.org/docs/publish/ffmpeg) ·
[RFC 4175](https://www.rfc-editor.org/rfc/rfc4175.html) ·
[MediaMTX configuration reference](https://mediamtx.org/docs/references/configuration-file)
