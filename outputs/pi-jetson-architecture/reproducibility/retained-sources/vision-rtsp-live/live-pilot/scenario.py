# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Single-entry live Vision Pilot proof. Media and results travel M4 ↔ Jetson."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import select
import shlex
import stat
import subprocess
import sys
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
EVIDENCE=Path(os.environ.get('SDV_QUALIFICATION_EVIDENCE', HERE/'evidence'))
EVIDENCE.mkdir(mode=0o700,exist_ok=True)
sys.path.insert(0,str(HERE.parent))
from capsule_probe import IDENTITY, target_ssh

VISION=Path('/Volumes/SDV-Dev/sdv/worktrees/vision-camera-gateway')
SERVICES=VISION.parent/'vision-pilot-services'
EXCHANGE=VISION.parent/'vision-camera-platform/camera-access/src/aos_vision_exchange/visualization.py'
PROOF=HERE/'DrivingControlVisionRenderProof.app'
APP=Path('/Volumes/SDV-Dev/sdv/build/vision-bootstrap/0.6.15-native-feed-linear-scan/AosEdge Vision Bootstrap 0.6.15.bundle/Contents/Resources/tooling/vision-host/native/DrivingControlVision.app')
PYTHON='/Users/alexagizim/AosEdge SDV Packages/versions/b52101995a45044d74e246c42ddd3cac18f13ba3a52e1e0ed6a29f1e449c9b8e/demo-artifacts/aosedge-sdv-demo/host-runtime/python/bin/python3.12'
sys.path.insert(0,str(SERVICES/'common'))
from vision_common import protocol as contract

M4_WRAP=r'''
import base64,io,json,os,shutil,signal,subprocess,sys,tarfile,tempfile
from pathlib import Path
payload=json.load(sys.stdin)
with tempfile.TemporaryDirectory(prefix='vpl.',dir='/tmp') as d:
    root=Path(d)
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(payload['archive'])),mode='r:gz') as archive:
        archive.extractall(root,filter='data')
    app,=root.glob('DrivingControlVision*.app')
    subprocess.run(['/usr/bin/codesign','--verify','--strict',str(app)],check=True)
    ready=Path.home()/'SDV-Qualification/pi-factory-vdp-20261114/pi-viss-continuity-20261118/ready'
    owner=int(json.loads(ready.read_text())['owner'])
    def live_children():
        output=subprocess.check_output(['/bin/ps','-axo','pid=,ppid=,comm='],text=True,timeout=8)
        return {int(pid):exe for pid,ppid,exe in (line.split(maxsplit=2) for line in output.splitlines())
                if int(ppid)==owner}
    before=live_children()
    assert any(exe.endswith('/CarlaUnreal') for exe in before.values())
    assert any(exe.endswith('/KeyboardControl') for exe in before.values())
    assert any(exe.endswith('/carla-ego-runtime') for exe in before.values())
    p=subprocess.Popen([sys.executable,'-B',str(root/'m4_run.py')],stdin=subprocess.PIPE)
    p.stdin.write((json.dumps({'key':payload['key']})+'\n').encode())
    p.stdin.close()
    def end(*_):
        if p.poll() is None: p.terminate()
    signal.signal(signal.SIGTERM,end)
    try: status=p.wait(timeout=68)
    finally:
        end()
        p.wait(timeout=10)
    assert live_children()==before
    report={'source_processes_unchanged':True,'exit_code':status}
    for filename in ('result.json','driving.log','window.png','render.json','live.png','stale.png','resumed.png'):
        path=root/filename
        if path.is_file() and path.stat().st_size<=4_000_000:
            report[filename]=base64.b64encode(path.read_bytes()).decode()
    print(json.dumps(report),flush=True)
    assert status==0
'''


def profile():
    document=json.dumps(dict(schemaVersion=1,profile=contract.PREPROCESSING_PROFILE,scope='PLANAR_REFERENCE_ONLY',
        camera=dict(width=1280,height=720,horizontalFovDegrees=50,mountTranslationMetres=[1.6,0,1.5],
                    mountRotationDegrees=[0,0,0]),
        modelViewToVehicle=contract.MODEL_VIEW,
        projection=dict(algorithm='CARLA_PINHOLE_LOCAL_PLANAR_V1',coordinates='forward-metres-left-positive',
                        maximumPlaneResidualMetres=.02,maximumNormalAngleDegrees=.5,referenceDistancesMetres=[15,30,75,150]),
        origin=contract.CALIBRATION_ORIGIN),separators=(',', ':'))
    return dict(document=document,id=sha256(document.encode()).hexdigest())


def m4_args():
    path=Path.home()/'Library/Application Support/SDV-Lab/carla-viss-rotation/bench.json'
    assert not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600
    ssh=json.loads(path.read_text())['ssh']
    assert ssh[0]=='ssh' and {'BatchMode=yes','StrictHostKeyChecking=yes'}<=set(ssh)
    assert ssh[-1]=='alexagizim@192.168.247.4'
    return ssh


def m4_payload(key):
    selected=PROOF if '--render-proof' in sys.argv[1:] else APP
    files={path.name:path for path in (selected,HERE/'m4_run.py',HERE/'source_context.py',HERE/'transport.py',HERE/'window-id',
                                      HERE.parent/'m4-front-service/rig_geometry.py',
                                      VISION/'tools/native_vision_feed.py')}
    with tempfile.TemporaryFile() as bundle:
        with tarfile.open(fileobj=bundle,mode='w:gz') as archive:
            for name,path in files.items():
                archive.add(path,arcname=name)
        bundle.seek(0)
        return dict(key=key,archive=base64.b64encode(bundle.read()).decode())


def jetson_payload(key):
    files={path.name:path for path in (HERE/'worker.py',HERE/'transport.py',HERE/'jetson_run.py',HERE.parent/'rtsp_rgb.py',EXCHANGE)}
    files.update({'vision_common/'+n:SERVICES/'common/vision_common'/n for n in ('__init__.py','protocol.py')})
    return dict(files={k:p.read_text() for k,p in files.items()},session={'key':key,'profile':profile()})


def run():
    key=secrets.token_hex(32)
    command=m4_args()+[shlex.join([PYTHON,'-I','-B','-c',M4_WRAP])]
    with (EVIDENCE/'m4-stderr.log').open('wb') as log:
        m4=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
        try:
            m4.stdin.write(json.dumps(m4_payload(key)).encode())
            m4.stdin.close()
            if not select.select([m4.stdout],[],[],13)[0]:
                raise TimeoutError('M4 diagnostic display did not listen')
            first=m4.stdout.readline()
            if not first:
                raise RuntimeError('M4 process ended before display startup')
            assert json.loads(first).get('ready')=='m4', 'M4 did not start the isolated display'
            jetson=target_ssh(IDENTITY)+[shlex.join(['sudo','-n','/usr/bin/python3.12',
                   '-I','-B','-c',(HERE/'jetson_stage.py').read_text()])]
            completed=subprocess.run(jetson,input=json.dumps(jetson_payload(key)).encode(),
                                     capture_output=True,timeout=50)
            (EVIDENCE/'jetson.log').write_bytes(completed.stdout+completed.stderr)
            print(completed.stdout.decode()[-8500:],flush=True)
            events=[json.loads(row) for row in completed.stdout.splitlines() if row.startswith(b'{')]
            final=m4.stdout.readline()
            assert m4.wait(timeout=8)==0 and final
            m4_report=json.loads(final)
            for name in ('result.json','driving.log','window.png','render.json','live.png','stale.png','resumed.png'):
                if name in m4_report:
                    (EVIDENCE/('m4-'+name)).write_bytes(base64.b64decode(m4_report[name],validate=True))
            if completed.returncode:
                raise RuntimeError('Jetson scenario failed. See the per-stage journal.')
            summary,=[item for item in events if item.get('event')=='SUMMARY']
            m4stats=json.loads((EVIDENCE/'m4-result.json').read_text())
            assert summary['confirmed_by_m4']==m4stats['acks'] and m4stats['ui_matched_pulls']>=2
            assert m4stats['stale_display'] and m4_report['source_processes_unchanged']
            assert any(row['path'] or row['objects'] for row in m4stats['frames'])
            assert any(row.get('aos_processes_unchanged') for row in events)
            render={}
            if '--render-proof' in sys.argv[1:]:
                render=json.loads((EVIDENCE/'m4-render.json').read_text())
                assert render['live'] < render['resumed'] and render['stale'] is True
                assert all((EVIDENCE/f'm4-{stage}.png').is_file() for stage in ('live','stale','resumed'))
                accepted={row['frame'] for row in m4stats['frames']}
                assert {render['live'],render['resumed']} <= accepted
                from verify_render import main as verify_render
                verify_render(EVIDENCE)
            report=dict(status='PASS',processed=summary['processed'],m4_matched=m4stats['acks'],
                        native_feed_matched=m4stats['ui_matched_pulls'],
                        stale_cleared=True,source_processes_unchanged=True,
                        max_m4_capture_age_ms=max(m4stats['ages_ms']),
                        subscriber_reconnect=summary['phases'], rendering=render,
                        screenshot=bool(render) or (EVIDENCE/'m4-window.png').is_file(),
                        scope='Bounded live lab trial with released model code in isolated capsules')
            (EVIDENCE/'live-vision-pilot-result.json').write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps(report),flush=True)
        finally:
            if m4.poll() is None:
                m4.terminate()
                m4.wait(timeout=8)


if __name__=='__main__':
    run()
