#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT

"""Publish CARLA's front RGB camera to an RTSP server through FFmpeg."""

import argparse
from collections import deque
import os
import select
import signal
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

WIDTH, HEIGHT, FPS = 1280, 720, 10
FRAME_BYTES = WIDTH * HEIGHT * 4


class LatestFrame:
    """Keep only the newest waiting frame while the encoder is busy."""

    def __init__(self):
        self.frames = deque(maxlen=1)
        self.changed = threading.Condition()
        self.last_id = -1

    def push(self, image):
        if (image.width, image.height) != (WIDTH, HEIGHT):
            return
        pixels = image.raw_data
        if len(pixels) != FRAME_BYTES:
            return
        with self.changed:
            if image.frame <= self.last_id:
                return
            self.last_id = image.frame
            self.frames.append(pixels)
            self.changed.notify()

    def take(self, timeout):
        with self.changed:
            if self.changed.wait_for(lambda: bool(self.frames), timeout):
                return self.frames.popleft()
            return None


def ffmpeg_command(executable, url, raw_rgb=False):
    command = [
        executable, '-hide_banner', '-loglevel', 'warning', '-nostdin',
        '-f', 'rawvideo', '-pixel_format', 'bgra',
        '-video_size', f'{WIDTH}x{HEIGHT}', '-framerate', str(FPS), '-i', 'pipe:0',
        '-an',
    ]
    if raw_rgb:
        # Avoid frame-thread delay and fit within MediaMTX's RTP payload limit.
        command.extend(['-c:v', 'rawvideo', '-threads:v', '1',
                        '-pix_fmt', 'rgb24', '-pkt_size', '1400'])
    else:
        command.extend(['-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'zerolatency',
                        '-pix_fmt', 'yuv420p', '-g', str(FPS), '-bf', '0'])
    return command + ['-f', 'rtsp', '-rtsp_transport', 'tcp', url]


def write_frame(fd, pixels):
    """Write all bytes of one frame, or stop on a stalled pipe."""
    remaining = memoryview(pixels)
    deadline = time.monotonic() + 3
    while remaining:
        timeout = deadline - time.monotonic()
        if timeout <= 0 or not select.select([], [fd], [], timeout)[1]:
            raise RuntimeError('FFmpeg stopped accepting camera frames')
        try:
            remaining = remaining[os.write(fd, remaining):]
        except BlockingIOError:
            continue


def publish(frames, process, stop):
    fd = process.stdin.fileno()
    os.set_blocking(fd, False)
    last_frame = time.monotonic()
    while not stop.is_set():
        if process.poll() is not None:
            raise RuntimeError(f'FFmpeg exited with code {process.returncode}')
        pixels = frames.take(0.2)
        if pixels is not None:
            write_frame(fd, pixels)
            last_frame = time.monotonic()
        elif time.monotonic() - last_frame > 5:
            raise RuntimeError('No RGB frames received. Check that the simulation is advancing.')


def run(args, stop):
    import carla

    client = carla.Client(args.carla_host, args.carla_port)
    client.set_timeout(5.0)
    world = client.get_world()
    if args.camera_id is not None:
        camera = world.get_actor(args.camera_id)
        if camera is None or camera.type_id != 'sensor.camera.rgb':
            raise RuntimeError('Camera ID must name a CARLA RGB sensor')
        attributes = camera.attributes
        if (int(attributes['image_size_x']), int(attributes['image_size_y'])) != (WIDTH, HEIGHT):
            raise RuntimeError('The selected camera must use 1280x720')
        if abs(float(attributes['sensor_tick']) - 1 / FPS) > 0.0001:
            raise RuntimeError('The selected camera must set sensor_tick=0.1')
    else:
        vehicle = world.get_actor(args.vehicle_id)
        if vehicle is None or not vehicle.type_id.startswith('vehicle.'):
            raise RuntimeError('Vehicle ID must name an existing CARLA vehicle')
        blueprint = world.get_blueprint_library().find('sensor.camera.rgb')
        for key, value in (('image_size_x', WIDTH), ('image_size_y', HEIGHT),
                           ('fov', 50), ('sensor_tick', 1 / FPS)):
            blueprint.set_attribute(key, str(value))
        camera = world.spawn_actor(
            blueprint, carla.Transform(carla.Location(x=1.6, z=1.5)),
            attach_to=vehicle, attachment_type=carla.AttachmentType.Rigid)

    frames = LatestFrame()
    listening = False
    try:
        with subprocess.Popen(ffmpeg_command(args.ffmpeg, args.publish_url, args.raw_rgb),
                              stdin=subprocess.PIPE, bufsize=0) as process:
            try:
                camera.listen(frames.push)
                listening = True
                codec = 'raw RGB' if args.raw_rgb else 'H.264'
                print(f'Publishing CARLA camera {camera.id} as {codec} at {WIDTH}x{HEIGHT}, {FPS} fps',
                      flush=True)
                publish(frames, process, stop)
            finally:
                process.stdin.close()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    finally:
        if args.camera_id is None:
            camera.destroy()
        elif listening:
            camera.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--carla-host', default='127.0.0.1')
    parser.add_argument('--carla-port', type=int, default=2000)
    parser.add_argument('--publish-url', default='rtsp://127.0.0.1:8554/carla/front')
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--raw-rgb', action='store_true',
                        help='Use RFC 4175 RGB24 over interleaved RTP/TCP')
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--camera-id', type=int, help='Reuse an existing RGB camera')
    target.add_argument('--vehicle-id', type=int, help='Attach a front RGB camera to an existing vehicle')
    args = parser.parse_args()
    url = urlsplit(args.publish_url)
    if url.scheme not in ('rtsp', 'rtsps') or not url.hostname or url.path in ('', '/'):
        parser.error('--publish-url must be an RTSP server URL with a stream path')

    stop = threading.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: stop.set())
    try:
        run(args, stop)
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        print(f'RTSP camera: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
