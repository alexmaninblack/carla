# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Own the lab front RGB camera and publish it directly from the CARLA host."""

from collections import Counter, deque
import hashlib
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import signal
import socket
import subprocess
import threading
import time

import carla

from rig_geometry import has_front_mount, unreal_matrix
from rtsp_rgb import HEIGHT, WIDTH, Publisher, RTSP

ROOT = Path(__file__).resolve().parent
HOST = "192.168.247.4"
URL = f"rtsp://{HOST}:8554/carla/front"
ROLE = "sdv-vision-front"
GEOMETRY = {"width": WIDTH, "height": HEIGHT, "horizontal_fov_deg": 50,
            "mount_metres": [1.6, 0, 1.5], "mount_degrees": [0, 0, 0],
            "attachment": "Rigid", "sensor_tick_s": .1}
RIG = hashlib.sha256(json.dumps(GEOMETRY, sort_keys=True).encode()).hexdigest()
LOG = logging.getLogger("vision-front")


def write_status(**status):
    path = ROOT / ".status-next.json"
    path.write_text(json.dumps(status) + "\n")
    path.replace(ROOT / "status.json")


def matching_camera(actor, vehicle):
    attrs = actor.attributes
    return (actor.parent is not None and actor.parent.id == vehicle.id
            and actor.type_id == "sensor.camera.rgb"
            and int(attrs["image_size_x"]) == WIDTH and int(attrs["image_size_y"]) == HEIGHT
            and abs(float(attrs["fov"]) - 50) < .01 and abs(float(attrs["sensor_tick"]) - .1) < .0001)


def same_pose(left, right):
    return all(abs(a-b) <= .001 for row, other in zip(left, right)
               for a, b in zip(row, other))


def camera_in_place(snapshot, camera, vehicle):
    owner = snapshot.find(vehicle.id)
    target = snapshot.find(camera.id)
    if owner is None or target is None:
        return False
    return has_front_mount(unreal_matrix(owner.get_transform()), unreal_matrix(target.get_transform()))


def publish(world, vehicle, camera, stop, media):
    condition = threading.Condition()
    snapshots = {}
    images = deque(maxlen=1)
    counts = Counter()

    def sample(tick):
        state = tick.find(camera.id)
        if state is None or tick.find(vehicle.id) is None:
            return
        with condition:
            snapshots[tick.frame] = (round(tick.timestamp.elapsed_seconds * 1e9),
                                     state.get_transform().get_matrix())
            if len(snapshots) > 32:
                snapshots.pop(next(iter(snapshots)))
            condition.notify()

    def capture(image):
        with condition:
            counts["camera_callbacks"] += 1
            if images:
                counts["replaced_before_match"] += 1
            images.append((image, time.monotonic_ns()))
            condition.notify()

    callback = world.on_tick(sample)
    try:
        camera.listen(capture)
        with RTSP(URL) as session:
            session.record()
            publisher = Publisher(session)
            last_matching = time.monotonic()
            last_status = 0.0
            last_frame = None
            while not stop.is_set() and media.poll() is None:
                with condition:
                    available = condition.wait_for(
                        lambda: bool(images) and images[0][0].frame in snapshots, timeout=.5)
                    if time.monotonic() - last_status >= 1:
                        last_status = time.monotonic()
                        write_status(state="publishing" if last_frame is not None else "waiting_for_capture",
                                     vehicle=vehicle.id, camera=camera.id,
                                     owns_camera=camera.attributes.get("role_name") == ROLE,
                                     frame=last_frame, epoch=str(publisher.epoch), rtsp=URL,
                                     counters=dict(counts))
                    if not available:
                        if time.monotonic() - last_matching > 4:
                            raise TimeoutError("Matching CARLA frames stopped")
                        continue
                    image, received_at = images.pop()
                    simulation, world_pose = snapshots[image.frame]
                pose = image.transform.get_matrix()
                time_invalid = abs(round(image.timestamp * 1e9) - simulation) > 1000
                pose_invalid = not same_pose(pose, world_pose)
                if time_invalid or pose_invalid:
                    with condition:
                        counts["capture_time_mismatch"] += int(time_invalid)
                        counts["capture_pose_mismatch"] += int(pose_invalid)
                    if time.monotonic() - last_matching > 4:
                        raise RuntimeError("Timestamp or pose differs from the source snapshot")
                    continue
                if (image.width, image.height, len(image.raw_data)) != (WIDTH, HEIGHT, WIDTH*HEIGHT*4):
                    raise RuntimeError("Camera pixel geometry changed")
                data = image.raw_data
                rgb = bytearray(WIDTH * HEIGHT * 3)
                rgb[0::3], rgb[1::3], rgb[2::3] = data[2::4], data[1::4], data[0::4]
                publisher.send(rgb, image.frame, simulation, received_at, RIG, pose)
                last_frame = image.frame
                last_matching = time.monotonic()
                with condition:
                    counts["published"] += 1
    finally:
        world.remove_on_tick(callback)
        if camera.is_alive and camera.is_listening:
            camera.stop()


def run(stop):
    media = subprocess.Popen([str(ROOT/"mediamtx"), str(ROOT/"mediamtx.yml")],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env={**os.environ, "MTX_WRITEQUEUESIZE": "4096"})
    camera = None
    try:
        ready_until = time.monotonic() + 15
        while not stop.is_set() and media.poll() is None:
            try:
                with socket.create_connection((HOST,8554), timeout=.4):
                    break
            except OSError:
                if time.monotonic() >= ready_until:
                    raise TimeoutError("RTSP could not listen on the M4 lab interface")
                stop.wait(.2)
        while not stop.is_set() and media.poll() is None:
            try:
                client = carla.Client("127.0.0.1", 2000)
                client.set_timeout(4)
                world = client.get_world()
                tick = world.wait_for_tick(2)
                hero = [actor for actor in world.get_actors().filter("vehicle.*")
                        if actor.attributes.get("role_name") == "hero"]
                if len(hero) != 1:
                    write_status(state="waiting_for_hero")
                    stop.wait(2)
                    continue
                owner = hero[0]
                attached = [actor for actor in world.get_actors().filter("sensor.camera.rgb")
                            if actor.parent and actor.parent.id == owner.id]
                existing = [actor for actor in attached
                            if matching_camera(actor, owner) and camera_in_place(tick, actor, owner)]
                if len(existing) > 1:
                    raise RuntimeError("Several RGB cameras match the front rig")
                if existing:
                    camera = existing[0]
                elif any(actor.attributes.get("role_name") == ROLE for actor in attached):
                    raise RuntimeError("Existing managed front camera is not ready")
                else:
                    blueprint = world.get_blueprint_library().find("sensor.camera.rgb")
                    for name, value in (("image_size_x",WIDTH), ("image_size_y",HEIGHT),
                                        ("fov",50), ("sensor_tick",.1), ("role_name",ROLE)):
                        blueprint.set_attribute(name, str(value))
                    camera = world.spawn_actor(blueprint,
                                               carla.Transform(carla.Location(x=1.6,z=1.5)),
                                               attach_to=owner, attachment_type=carla.AttachmentType.Rigid)
                    LOG.info("Attached camera %s to hero %s", camera.id, owner.id)
                publish(world, owner, camera, stop, media)
            except (OSError, RuntimeError) as error:
                LOG.warning("%s", type(error).__name__)
                write_status(state="waiting_for_source", cause=type(error).__name__)
                stop.wait(2)
        if not stop.is_set():
            raise RuntimeError("The M4 RTSP listener exited")
    finally:
        try:
            if camera is not None and camera.is_alive and camera.attributes.get("role_name") == ROLE:
                camera.destroy()
        finally:
            if media.poll() is None:
                media.terminate()
                try:
                    media.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    media.kill()
                    media.wait()
            write_status(state="stopped")


def main():
    handler = RotatingFileHandler(ROOT/"camera.log", maxBytes=262144, backupCount=2)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOG.addHandler(handler)
    LOG.setLevel(logging.INFO)
    stop = threading.Event()
    for kind in (signal.SIGINT, signal.SIGTERM):
        signal.signal(kind, lambda *_: stop.set())
    run(stop)


if __name__ == "__main__":
    main()
