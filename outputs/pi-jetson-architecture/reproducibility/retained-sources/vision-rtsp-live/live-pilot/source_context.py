# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read the camera/road context for an exact CARLA world snapshot."""
import math

import carla

from rig_geometry import has_front_mount, unreal_matrix

DISTANCES = (15., 30., 75., 150.)


def xyz(value):
    return value.x, value.y, value.z


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def column(matrix, index):
    return tuple(matrix[row][index] for row in range(3))


def scale(vector, factor):
    return tuple(factor * value for value in vector)


def length(vector):
    return math.sqrt(dot(vector, vector))


def unit(vector):
    norm = length(vector)
    return scale(vector, 1 / norm) if norm > 1e-9 else None


def capture_context(road_map, snapshot, hero, camera, *, rejected=lambda _: None):
    vehicle = snapshot.find(hero)
    sensor = snapshot.find(camera)
    if vehicle is None or sensor is None:
        return rejected("ACTOR_SNAPSHOT_MISSING")
    vehicle_transform = vehicle.get_transform()
    waypoint = road_map.get_waypoint(vehicle_transform.location)
    if waypoint is None:
        return rejected("WAYPOINT_UNAVAILABLE")
    road = waypoint.transform
    normal = column(unreal_matrix(road), 2)
    if normal[2] < .5:
        return rejected("ROAD_NORMAL_INVALID")
    for distance in DISTANCES:
        points = waypoint.next(distance)
        if not 1 <= len(points) <= 16:
            return rejected("REFERENCE_WAYPOINTS_UNAVAILABLE")
        for point in points:
            offset = subtract(xyz(point.transform.location), xyz(road.location))
            next_normal = column(unreal_matrix(point.transform), 2)
            if abs(dot(offset, normal)) > .02 or dot(normal, next_normal) < math.cos(math.radians(.5)):
                return rejected("NONPLANAR_REFERENCE")
    matrix = unreal_matrix(vehicle_transform)
    forward = column(matrix, 0)
    forward = unit(subtract(forward, scale(normal, dot(forward, normal))))
    if forward is None:
        return rejected("FORWARD_VECTOR_INVALID")
    left = (forward[1]*normal[2]-forward[2]*normal[1],
            forward[2]*normal[0]-forward[0]*normal[2],
            forward[0]*normal[1]-forward[1]*normal[0])
    location = xyz(vehicle_transform.location)
    origin = subtract(location, scale(normal, dot(subtract(location, xyz(road.location)), normal)))
    sensor_transform = sensor.get_transform()
    pose = unreal_matrix(sensor_transform)
    if not has_front_mount(matrix,pose):
        return rejected("RIG_MISMATCH")
    if not .1 < dot(subtract(column(pose, 3), origin), normal) < 10:
        return rejected("CAMERA_CLEARANCE_INVALID")
    offset = subtract(origin, column(pose, 3))
    local = [[dot(axis, forward), dot(axis, left), dot(axis, offset)]
             for axis in (column(pose, index) for index in range(3))]
    focal = 640 / math.tan(math.radians(25))
    projection = [[focal*r + 640*f for r,f in zip(local[1],local[0])],
                  [-focal*u + 360*f for u,f in zip(local[2],local[0])], local[0]]
    return dict(frame=snapshot.frame, simulation_ns=round(snapshot.timestamp.elapsed_seconds*1e9),
                pose=[v for row in sensor_transform.get_matrix()[:3] for v in row],
                ground_to_image=projection, speed_mps=length(xyz(vehicle.get_velocity())))


if __name__ == '__main__':
    import json
    client = carla.Client('127.0.0.1', 2000)
    client.set_timeout(3)
    world = client.get_world()
    world.wait_for_tick(3)
    camera, = [item for item in world.get_actors().filter('sensor.camera.rgb')
               if item.attributes.get('role_name') == 'sdv-vision-front']
    print(json.dumps(capture_context(world.get_map(), world.wait_for_tick(3),
                                     camera.parent.id,camera.id)))
