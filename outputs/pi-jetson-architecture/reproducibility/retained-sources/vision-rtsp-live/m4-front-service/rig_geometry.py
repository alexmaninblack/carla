# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Rigid front-camera pose in CARLA's Unreal world coordinates."""
import math

MOUNT = (1.6, 0., 1.5)


def unreal_matrix(transform):
    # CARLA's Python convenience matrix uses the opposite pitch/roll signs
    # from the physical Unreal matrix used to place attached actors.
    angles = transform.rotation
    pitch, yaw, roll = map(math.radians, (angles.pitch, angles.yaw, angles.roll))
    sp, cp = math.sin(pitch), math.cos(pitch)
    sy, cy = math.sin(yaw), math.cos(yaw)
    sr, cr = math.sin(roll), math.cos(roll)
    position = transform.location
    return (
        (cp*cy, cy*sp*sr-sy*cr, -cy*sp*cr-sy*sr, position.x),
        (cp*sy, sy*sp*sr+cy*cr, -sy*sp*cr+cy*sr, position.y),
        (sp, -cp*sr, cp*cr, position.z),
    )


def has_front_mount(parent, camera, tolerance=.001):
    for owner, sensor in zip(parent, camera):
        offset = sum(value * shift for value, shift in zip(owner[:3], MOUNT))
        if abs(sensor[3] - owner[3] - offset) > tolerance:
            return False
        if any(abs(a-b) > tolerance for a, b in zip(owner[:3], sensor[:3])):
            return False
    return True
