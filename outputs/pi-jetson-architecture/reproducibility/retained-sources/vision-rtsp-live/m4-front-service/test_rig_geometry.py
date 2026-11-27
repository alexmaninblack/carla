# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Check the rigid mount with the observed tilted stand pose."""
from types import SimpleNamespace
import unittest

from rig_geometry import has_front_mount, unreal_matrix


def transform(x, y, z, pitch, yaw, roll):
    return SimpleNamespace(
        location=SimpleNamespace(x=x, y=y, z=z),
        rotation=SimpleNamespace(pitch=pitch, yaw=yaw, roll=roll),
    )


class RigGeometryTest(unittest.TestCase):
    def test_nonzero_pitch_and_roll(self):
        # The stand's same-frame hero and optical sensor translations.
        car = transform(65.9601212, 141.1635132, .0802677, -.294479, .23179, .58527)
        sensor = transform(67.5677338, 141.1853333, 1.5719461, -.294479, .23179, .58527)
        self.assertTrue(has_front_mount(unreal_matrix(car), unreal_matrix(sensor)))
        sensor.location.x += .01
        self.assertFalse(has_front_mount(unreal_matrix(car), unreal_matrix(sensor)))

    def test_reject_relative_rotation(self):
        car = transform(0, 0, 0, 0, 0, 0)
        sensor = transform(1.6, 0, 1.5, 0, 0, 2)
        self.assertFalse(has_front_mount(unreal_matrix(car), unreal_matrix(sensor)))


if __name__=='__main__':
    unittest.main()
