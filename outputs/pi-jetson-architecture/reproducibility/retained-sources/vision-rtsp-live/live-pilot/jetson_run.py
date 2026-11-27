# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Bounded RTSP to Perception to Assessment to M4 qualification on Jetson."""
import base64
import hashlib
import json
from pathlib import Path
import os
import queue
import select
import socket
import subprocess
import sys
import threading
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from rtsp_rgb import RTSP, read_frames
from transport import receive_message, send_message
from visualization import project
from vision_common import protocol as contract

SOURCE='fa889923-4248-42f3-896d-3d91ece17e0e'
URL='rtsp://192.168.247.4:8554/carla/front'
UNIT=sys.argv[1]


def wire(key,operation,source,**more):
    data={k:source[k] for k in ('epoch','frame','simulation_ns','pose','capture_ns')}
    with socket.create_connection(('192.168.247.4',18554),timeout=1.1) as connection:
        assert connection.getsockname()[0]=='192.168.247.5'
        with connection.makefile('rwb') as handle:
            send_message(handle,key,b'jetson:',dict(data,op=operation,**more))
            return receive_message(handle,key,b'm4:')


class Worker:
    def __init__(self, role):
        self.role = role
        self.output = os.fdopen(os.open(ROOT/role/'output',os.O_RDWR), 'rb', buffering=0)
        self.input = (ROOT/role/'input').open('wb',buffering=1024*1024)
        self.buffer = bytearray()

    def send(self, value, pixels=()):
        self.input.write(json.dumps(value,separators=(',', ':'),allow_nan=False).encode()+b'\n')
        for raw in pixels:
            self.input.write(raw)
        self.input.flush()

    def read(self):
        limit=time.monotonic()+14
        while time.monotonic()<limit and len(self.buffer)<1_500_000:
            if b'\n' not in self.buffer:
                remaining=limit-time.monotonic()
                if remaining<=0 or not select.select([self.output],[],[],remaining)[0]:
                    break
                self.buffer.extend(self.output.read(65536))
                continue
            row, _, rest = self.buffer.partition(b'\n')
            self.buffer[:] = rest
            if row.startswith(b'TENSORRT_PLAN_READY model='):
                continue
            return json.loads(row)
        raise TimeoutError(f'{self.role} ended without a result')

    def close(self):
        self.input.close()
        self.output.close()


def emit(**value):
    print(json.dumps(value,separators=(',', ':')),flush=True)


def read_source(output, stop):
    try:
        with RTSP(URL) as receiver:
            assert receiver.socket.getpeername()[0]=='192.168.247.4'
            assert receiver.socket.getsockname()[0]=='192.168.247.5'
            receiver.play()
            previous=None
            for current in read_frames(receiver,110):
                if stop.is_set():
                    return
                identity=current[0]
                if (previous and identity['epoch']==previous[0]['epoch'] and
                    80_000_000<=identity['simulation_ns']-previous[0]['simulation_ns']<=120_000_000):
                    try:
                        output.get_nowait()
                    except queue.Empty:
                        pass
                    output.put_nowait((previous,current))
                previous=current
    except (OSError,ValueError,EOFError) as error:
        emit(error=type(error).__name__,stage='source')


def run():
    spec=json.loads((ROOT/'session.json').read_text())
    key=bytes.fromhex(spec['key'])
    profile=spec['profile']
    contract.calibration_profile(profile,profile['id'])
    programs=[]
    try:
        gpu=Worker('perception')
        programs.append(gpu)
        cpu=Worker('assessment')
        programs.append(cpu)
        for process,name in ((gpu,'perception'),(cpu,'assessment')):
            hello=process.read()
            assert hello.pop('ready')==name
            emit(event='READY',role=name,**hello)
        if spec.get("preflight") is True:
            return
        elder=0
        component=str(uuid4())
        obtained=0
        processed=0
        phases={}
        for phase in ('live','resumed'):
            if phase=='resumed':
                time.sleep(1.75)
            results=queue.Queue(maxsize=1)
            stopped=threading.Event()
            incoming=threading.Thread(target=read_source,args=(results,stopped),daemon=True)
            incoming.start()
            before=obtained
            end=time.monotonic()+4.8
            while time.monotonic()<end:
                try:
                    pair=results.get(timeout=1)
                except queue.Empty:
                    continue
                if pair[1][0]['frame']<=elder:
                    continue
                elder=pair[1][0]['frame']
                captures=[]
                for metadata,_ in pair:
                    context=wire(key,'context',metadata)
                    if context is not None:
                        captures.append(dict(metadata,ground_to_image=context['ground_to_image'],
                                             speed_mps=context['speed_mps']))
                if len(captures)!=2:
                    continue
                binding=dict(componentEpoch=component,sourceId=SOURCE,sourceEpoch=captures[1]['epoch'],
                             cameraId='front',calibrationId=profile['id'])
                gpu.send(dict(binding=binding,captures=captures,profile=profile), [pixels for _,pixels in pair])
                perception=gpu.read()
                raw,context=perception['raw'],perception['context']
                contract.perception(raw)
                assert raw['binding']==binding
                assert [item['sha256'] for item in raw['frames']]==[item['sha256'] for item in captures]
                processed+=1
                cpu.send(dict(raw=raw,context=context))
                assessment=cpu.read()
                contract.assessment(assessment)
                visualization=project(raw,assessment,context)
                valid=all(value['valid'] for value in raw['models'].values())
                emit(event='VISION_RESULT',frame=elder, valid=valid,state=assessment['state'],
                     objects=len(visualization['detections']),path=len(visualization['path']),
                     inference_ms=round(raw['timingsMs']['total'],2))
                if not valid or assessment['state']!='AVAILABLE':
                    continue
                image=perception['jpeg']
                jpeg_hash=hashlib.sha256(base64.b64decode(image,validate=True)).hexdigest()
                sent=wire(key,'result',captures[1],sequence=raw['producer']['sequence'],
                          image=image,image_sha256=jpeg_hash,raw_sha256=captures[1]['sha256'],
                          pair_raw_sha256=[item['sha256'] for item in raw['frames']],
                          visualization=visualization,versions={'perception':'0.2.5','assessment':'0.1.4'})
                if sent is not None:
                    assert sent==dict(display_frame=elder,jpeg_sha256=jpeg_hash)
                    obtained+=1

            stopped.set()
            incoming.join(timeout=6)
            assert not incoming.is_alive(), 'RTSP reader did not close its subscription'
            phases[phase]=obtained-before
            assert phases[phase]>=2
            emit(event='PHASE',phase=phase,confirmed=phases[phase])
        emit(event='SUMMARY',processed=processed,confirmed_by_m4=obtained, phases=phases)
        assert obtained>=2
    finally:
        for process in programs:
            process.close()


if __name__=='__main__':
    if json.loads((ROOT/'session.json').read_text()).get('runSeconds'):
        from jetson_soak import run as soak
        raise SystemExit(soak())
    run()
