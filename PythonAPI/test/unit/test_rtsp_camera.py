# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT

import importlib.util
import os
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
import unittest


spec = importlib.util.spec_from_file_location(
    'rtsp_camera', Path(__file__).resolve().parents[2] / 'examples/rtsp_camera.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


class RtspCameraTest(unittest.TestCase):
    def test_raw_rgb_keeps_rtsp_tcp_and_skips_compression(self):
        url = 'rtsp://127.0.0.1:8554/carla/front'
        command = publisher.ffmpeg_command('ffmpeg', url, raw_rgb=True)
        self.assertEqual(command[command.index('-c:v') + 1], 'rawvideo')
        self.assertEqual(command[command.index('-pix_fmt') + 1], 'rgb24')
        self.assertEqual(command[command.index('-threads:v') + 1], '1')
        self.assertEqual(command[command.index('-pkt_size') + 1], '1400')
        self.assertEqual(command[-5:], ['-f', 'rtsp', '-rtsp_transport', 'tcp', url])
        original = publisher.ffmpeg_command('ffmpeg', url)
        self.assertEqual(original[original.index('-c:v') + 1], 'libx264')

    def image(self, frame_id, pixels):
        return SimpleNamespace(frame=frame_id, raw_data=pixels,
                               width=publisher.WIDTH, height=publisher.HEIGHT)

    def test_waiting_frame_is_replaced_and_older_callbacks_are_ignored(self):
        frames = publisher.LatestFrame()
        frames.push(self.image(5, b'a' * publisher.FRAME_BYTES))
        frames.push(self.image(7, b'c' * publisher.FRAME_BYTES))
        frames.push(self.image(6, b'b' * publisher.FRAME_BYTES))
        self.assertEqual(frames.take(0)[:1], b'c')
        self.assertIsNone(frames.take(0))

    def test_bad_size_does_not_displace_pending_frame(self):
        frames = publisher.LatestFrame()
        pixels = b'a' * publisher.FRAME_BYTES
        frames.push(self.image(1, pixels))
        frames.push(self.image(2, b'truncated'))
        self.assertIs(frames.take(0), pixels)

    def test_nonblocking_pipe_writes_a_complete_frame(self):
        read_fd, write_fd = os.pipe()
        pixels = bytes(range(256)) * 512
        received = bytearray()

        def read():
            with os.fdopen(read_fd, 'rb') as stream:
                received.extend(stream.read())

        reader = Thread(target=read)
        reader.start()
        try:
            os.set_blocking(write_fd, False)
            publisher.write_frame(write_fd, pixels)
        finally:
            os.close(write_fd)
            reader.join(timeout=3)
        self.assertEqual(received, pixels)
