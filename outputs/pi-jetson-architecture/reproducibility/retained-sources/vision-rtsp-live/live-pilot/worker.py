# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Stdio only. Execute the unchanged Perception and Assessment model code."""
import base64
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import time
from uuid import uuid4

sys.path[:0] = ['/app/common','/app','/app/libraries']
from vision_common import protocol as protocol


def output(value):
    print(json.dumps(value,allow_nan=False,separators=(',', ':')),flush=True)


def requests():
    for piece in iter(lambda: sys.stdin.buffer.readline(131072), b''):
        yield json.loads(piece)


def check(assessment=False):
    status = dict(row.split(':',1) for row in Path('/proc/self/status').read_text().splitlines() if ':' in row)
    domain = Path('/proc/self/attr/current').read_text().rstrip(chr(0))
    assert os.getuid() == (5001 if assessment else 5003)
    assert status['CapEff'].strip() == '0000000000000000'
    assert status['Seccomp'].strip() == '2' and status['NoNewPrivs'].strip() == '1'
    assert ':initrc_t:' in domain if assessment else ':jetson_vision_perception_gpu_t:' in domain
    try:
        socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    except PermissionError:
        return domain
    raise RuntimeError('IP sockets must be blocked')


def perception():
    domain = check()
    from vision_perception.preprocessing import tensors
    from vision_perception.runtime import Runtime, calibration
    root = Path('/app')
    manifest = json.loads((root/'service-manifest.json').read_text())
    assert manifest['version']=='0.2.5' and manifest['inferenceBackend']=='TensorRT-10.3.0-FP32'
    runtime = Runtime(root)
    np,cv2 = runtime.np,runtime.cv2
    epoch = str(uuid4())
    output({'ready':'perception','uid':os.getuid(),'domain':domain,'backend':manifest['inferenceBackend']})
    try:
        for seq, request in enumerate(requests(),1):
            binding = request['binding']
            profile = request['profile']
            calibration(profile,binding['calibrationId'])
            captures = request['captures']
            frames = [dict(frame=source['frame'], simulationTimeNs=source['simulation_ns'],
                           sensorSimulationTimeNs=source['simulation_ns'], sha256=source['sha256'])
                      for source in captures]
            protocol.frames(frames)
            images = []
            mappings = []
            began = time.perf_counter()
            for source in captures:
                raw = sys.stdin.buffer.read(1280*720*3)
                assert len(raw)==1280*720*3 and hashlib.sha256(raw).hexdigest()==source['sha256']
                rgb = np.frombuffer(raw,np.uint8).reshape(720,1280,3)
                images.append(cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR))
                ground = np.linalg.inv(np.asarray(source['ground_to_image'],dtype=np.float64))
                mapping = np.linalg.solve(np.asarray(protocol.MODEL_VIEW),ground)
                mappings.append(mapping.tolist())
            after_rgb = time.perf_counter()
            plain, temporal = tensors(images, mappings, np, cv2, buffers=runtime._inputs[0])
            models,timings = runtime.infer_prepared((plain,temporal,began,after_rgb,time.perf_counter()))
            result = dict(schemaVersion=1,kind='perception',binding=binding,frames=frames,
                          producer=dict(epoch=epoch,sequence=seq,serviceVersion='0.2.5'),
                          modelProfile=protocol.MODEL_PROFILE,preprocessingProfile=protocol.PREPROCESSING_PROFILE,
                          models=models,timingsMs=timings)
            protocol.perception(result)
            now = captures[-1]
            context = dict(schemaVersion=1,kind='context',binding=binding,frame=frames[-1],
                           dynamics=dict(available=True,speedMps=now['speed_mps'],simulationTimeNs=now['simulation_ns']),
                           vehicleProfile=dict(id=None,available=False,frontAxleToCogM=None,speedLimitMps=None),
                           calibration=dict(available=True,reason='CURRENT',profile=profile,rawToModel=mappings[-1],
                                            resizedToVehicle=protocol.resized_mapping(mappings[-1])))
            protocol.context(context)
            valid, jpg = cv2.imencode('.jpg', images[-1], [cv2.IMWRITE_JPEG_QUALITY,80])
            assert valid and jpg.nbytes <= 1048576
            output(dict(raw=result, context=context, jpeg=base64.b64encode(jpg.tobytes()).decode('ascii')))
    finally:
        runtime.close()


def assessment():
    domain = check(assessment=True)
    from vision_assessment.core import Assessment
    from vision_assessment.native import Native
    assert Path('/ipopt.opt').read_text().strip()=='max_cpu_time 0.03'
    native = Native(Path('/app'))
    app = Assessment(native, service_version='0.1.4')
    output({'ready':'assessment','uid':os.getuid(),'domain':domain})
    try:
        for request in requests():
            output(app.process(request['raw'],request['context']))
    finally:
        native.close()


if __name__=='__main__':
    if os.getuid()==5003:
        perception()
    else:
        assessment()
