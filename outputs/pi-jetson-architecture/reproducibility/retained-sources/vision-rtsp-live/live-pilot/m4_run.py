# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Exact CARLA context and private native display feed for one lab scenario."""
import base64
from collections import OrderedDict
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time

from source_context import capture_context, carla
from transport import receive_message, send_message

HOME = Path.home()
FRONT = HOME/'Library/Application Support/SDV-Lab/vision-front/status.json'
ROOT = Path(__file__).resolve().parent
SOURCE = 'fa889923-4248-42f3-896d-3d91ece17e0e'
PORT = 18554


class Live:
    def __init__(self):
        self.lock=threading.Lock()
        self.contexts=OrderedDict()
        self.latest=None
        self.acks=0
        self.reads=0
        self.active_reads=0
        self.seq=0
        self.after_pause=False
        self.age=[]
        self.frames=[]
        self.stats=ROOT/'result.json'

    def snapshot(self,world,road,capture):
        status=json.loads(FRONT.read_text())
        if status.get('state')!='publishing':
            return
        row=capture_context(road,capture,status['vehicle'],status['camera'])
        if row is not None:
            with self.lock:
                self.contexts[(status['epoch'],row['frame'])]=row
                if len(self.contexts)>64:
                    self.contexts.popitem(last=False)

    def request(self,request):
        operation=request['op']
        with self.lock:
            epoch,frame=request['epoch'],request['frame']
            row=self.contexts.get((epoch,frame))
            if row is None:
                return None
            if (request['simulation_ns']!=row['simulation_ns']
                    or max(abs(a-b) for a,b in zip(request['pose'],row['pose']))>.001
                    or len(request['pose'])!=12):
                return None
            if operation=='context':
                return row
            if operation!='result' or request['sequence']<=self.seq:
                return None
            age=(time.monotonic_ns()-request['capture_ns'])/1e6
            if not 0<=age<880:
                return None
            jpeg=base64.b64decode(request['image'],validate=True)
            digest=hashlib.sha256(jpeg).hexdigest()
            if len(jpeg)>1048576 or digest!=request['image_sha256'] or not jpeg.startswith(b'\xff\xd8'):
                return None
            if request['raw_sha256']!=request['pair_raw_sha256'][-1]:
                return None
            display=dict(schemaVersion=1,kind='native-vision-display',sourceId=SOURCE,state='AVAILABLE',
                         reason='CURRENT',captureAgeMs=age,frame=dict(
                             frame=frame,simulationTimeNs=row['simulation_ns'],sensorSimulationTimeNs=row['simulation_ns'],sha256=digest),
                         image=dict(encoding='JPEG',width=1280,height=720,bytes=len(jpeg),sha256=digest,base64=request['image']),
                         visualization=request['visualization'],serviceVersions=request['versions'])
            self.seq=request['sequence']
            self.acks+=1
            self.age.append(round(age,2))
            self.frames.append({'frame':frame,'raw':request['raw_sha256'],'jpeg':digest,
                                'objects':len(request['visualization']['detections']),
                                'path':len(request['visualization']['path'])})
            self.latest=(request['capture_ns'],display)
            return dict(display_frame=frame, jpeg_sha256=digest)

    def display(self):
        with self.lock:
            self.reads+=1
            if self.latest:
                captured,value=self.latest
                age=(time.monotonic_ns()-captured)/1e6
                if 0<=age<900:
                    self.active_reads+=1
                    return dict(value,captureAgeMs=age)
                self.after_pause=True
            return dict(schemaVersion=1,kind='native-vision-display',sourceId=SOURCE,state='UNAVAILABLE',
                        reason='RESULT_STALE' if self.latest else 'UNAVAILABLE',captureAgeMs=None,frame=None,
                        image=None,visualization=None,serviceVersions=None)

    def save(self):
        self.stats.write_text(json.dumps(dict(acks=self.acks, ui_pulls=self.reads,
                                              ui_matched_pulls=self.active_reads, stale_display=self.after_pause,
                                              ages_ms=self.age,frames=self.frames),indent=2)+'\n')


class Wire(socketserver.StreamRequestHandler):
    def handle(self):
        if self.client_address[0]!='192.168.247.5':
            return
        self.connection.settimeout(2)
        try:
            value=receive_message(self.rfile,self.server.key,b'jetson:')
            result=self.server.live.request(value)
            send_message(self.wfile,self.server.key,b'm4:',result)
        except (ValueError, KeyError, OSError, EOFError):
            return


class Display(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(2)
        request=json.loads(self.rfile.readline(4096))
        if request.get('action')=='vision-display':
            answer=dict(schemaVersion=1,requestId=request['requestId'],result='ACCEPTED',
                        display=self.server.live.display())
            self.wfile.write(json.dumps(answer,separators=(',', ':')).encode()+b'\n')


class WireServer(socketserver.ThreadingTCPServer):
    daemon_threads=True
    allow_reuse_address=True


def event(data):
    print(json.dumps(data),flush=True)


def main():
    key=bytes.fromhex(json.loads(sys.stdin.readline(128))['key'])
    assert len(key)==32 and Path('/dev/console').stat().st_uid==os.getuid()
    stop=threading.Event()
    signal.signal(signal.SIGTERM,lambda *_:stop.set())
    client=carla.Client('127.0.0.1',2000)
    client.set_timeout(4)
    world=client.get_world()
    world.wait_for_tick(3)
    road=world.get_map()
    live=Live()
    callback=world.on_tick(lambda snapshot: live.snapshot(world,road,snapshot))
    server=WireServer(('192.168.247.4',PORT),Wire)
    server.key=key
    server.live=live
    path=ROOT/'u.sock'
    display=socketserver.ThreadingUnixStreamServer(str(path),Display)
    display.daemon_threads=True
    display.live=live
    path.chmod(0o600)
    threads=[threading.Thread(target=service.serve_forever,daemon=True) for service in (server,display)]
    for thread in threads:
        thread.start()
    feed=json.dumps([sys.executable,str(ROOT/'native_vision_feed.py'),'--socket',str(path),
                     '--source-id',SOURCE,'--pull'])
    app=next(ROOT.glob('DrivingControlVision*.app'))/'Contents/MacOS/VisionDrivingControl'
    with (ROOT/'driving.log').open('wb') as log:
        proc=subprocess.Popen([str(app),'/usr/bin/false','["/usr/bin/false"]',
                               '["/usr/bin/false"]','[]',feed,SOURCE],stdout=log,stderr=log,
                              cwd=ROOT,env={**os.environ,'SDV_VISION_RENDER_PROOF':str(ROOT)})
        try:
            event(dict(ready='m4',pid=proc.pid))
            end=time.monotonic()+36
            while not stop.wait(.05) and time.monotonic()<end and proc.poll() is None:
                if not app.parents[2].name.endswith('RenderProof.app') and live.active_reads>=2 and not (ROOT/'window.png').exists():
                    capture_window(proc.pid)
            live.save()
            if proc.poll() is not None:
                raise RuntimeError('Native Driving Control ended prematurely')
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=6)
            for service in (display,server):
                service.shutdown()
                service.server_close()
            world.remove_on_tick(callback)
            path.unlink(missing_ok=True)


def capture_window(pid):
    number=subprocess.run([str(ROOT/'window-id'),str(pid)],capture_output=True,text=True,timeout=3)
    if number.returncode==0 and number.stdout.strip().isdigit():
        subprocess.run(['/usr/sbin/screencapture','-x','-l',number.stdout.strip(),str(ROOT/'window.png')],
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3)


if __name__=='__main__':
    main()
