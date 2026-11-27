# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Stage two isolated, temporary capsules without editing installed releases."""
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

ROLES={
    'perception': ('4e9f7033-2bcb-3ecc-abb3-3a5dea029492','0.2.5',5003,
                   ['/usr/libexec/jetson-vision-perception-gpu'],5),
    'assessment': ('97e35045-a7e3-35de-a29b-307eb9e56eec','0.1.4',5001,
                   ['/usr/bin/vision-assessment'],0),
}
START_WORKER = r"""
import ctypes
import os
import signal
from pathlib import Path
import sys
role,name = sys.argv[1:]
root = Path(__file__).resolve().parent
context=Path('/proc/self/attr/current').read_bytes().rstrip(b'\0')
assert context==b'system_u:system_r:initrc_t:s0'
for file,target in (('input',0),('output',1)):
    mode=os.O_RDONLY if target==0 else os.O_WRONLY
    fd=os.open(root/role/file,mode)
    os.dup2(fd,target)
    os.close(fd)
lib=ctypes.CDLL('libselinux.so.1',use_errno=True)
if lib.setexeccon(context)!=0:
    raise OSError(ctypes.get_errno(),'Could not retain the stock runtime launcher context')
os.execv('/usr/bin/crun',['crun','--root',str(root/'crun'),'run','--bundle',str(root/role),name])
"""
MOUNTS=('/proc','/dev','/dev/pts','/dev/shm','/dev/mqueue','/sys','/sys/fs/cgroup','/tmp')
FILES={'worker.py','transport.py','jetson_run.py','rtsp_rgb.py','visualization.py',
       'vision_common/__init__.py','vision_common/protocol.py'}


def run(*args,timeout=12,**kwargs):
    return subprocess.run(args, check=True, timeout=timeout, **kwargs)


def observe():
    assert subprocess.check_output(['getenforce'],text=True).strip()=='Enforcing'
    assert subprocess.check_output(['findmnt','-n','-o','SOURCE','/'],text=True).strip()=='/dev/nvme0n1p1'
    assert Path('/etc/machine-id').read_text().strip()=='4bbfbb0b4c2b443ead8e9089dd081e56'
    return {role:int((Path('/run/aos/runtime')/spec[0]/'.pid').read_text()) for role,spec in ROLES.items()}


def stage(file,content):
    file.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
    file.write_text(content)
    file.chmod(0o444)


def capsule(role,root,unit):
    instance_id,version,uid,args,devices=ROLES[role]
    instance=Path('/run/aos/runtime')/instance_id
    config=json.loads((instance/'config.json').read_text())
    fs=instance/'rootfs'
    assert Path(config['root']['path'])==fs
    assert config['process']['args']==args and config['process']['user']['uid']==uid
    assert config['process']['noNewPrivileges'] is True
    assert len(config['linux'].get('devices',[]))==devices
    assert json.loads((fs/'app/service-manifest.json').read_text())['version']==version
    assert (fs/'app/entry.py').is_file()
    config['root']['readonly']=True
    config['hostname']='vision-rtsp-'+role
    config['linux']['cgroupsPath']='/system.slice/'+unit+'-'+role+'.service/worker'
    config['linux']['namespaces']=[{'type':row['type']} for row in config['linux']['namespaces']]
    config['mounts']=[row for row in config['mounts'] if row['destination'] in MOUNTS]
    config['mounts'].append(dict(destination='/app/entry.py',type='bind',source=str(root/'worker.py'),
                                 options=['bind','ro','nosuid','nodev','noexec']))
    (root/role).mkdir(mode=0o755)
    for name in ('input','output'):
        fifo=root/role/name
        os.mkfifo(fifo,0o600)
        os.chown(fifo,uid,uid)
    stage(root/role/'config.json',json.dumps(config))



def main():
    before=observe()
    payload=json.load(sys.stdin)
    seconds=payload['session'].get('runSeconds',0)
    assert type(seconds) is int and 0<=seconds<=7200
    assert set(payload['files'])==(FILES|{'jetson_soak.py'} if seconds else FILES)
    unit='sdv-vision-rtsp-live-'+uuid4().hex[:8]
    with tempfile.TemporaryDirectory(prefix=unit+'-',dir='/run') as scratch:
        root=Path(scratch)
        root.chmod(0o755)
        for path,code in payload['files'].items():
            stage(root/path,code)
        stage(root/'session.json',json.dumps(payload['session']))
        stage(root/'start_worker.py',START_WORKER)
        (root/'session.json').chmod(0o400)
        for role in ROLES:
            capsule(role,root,unit)
        run('chcon','-R','-t','initrc_runtime_t',scratch)
        run('chcon','-t','aos_var_run_t',str(root/'worker.py'))
        primed=[]
        active=[]
        def cancelled(*_):
            raise InterruptedError('Timed fixture connection closed')
        signal.signal(signal.SIGHUP,cancelled)
        signal.signal(signal.SIGTERM,cancelled)
        try:
            for role,quota,memory,tasks in (('perception',70,1610612736,64),('assessment',20,134217728,32)):
                name=unit+'-'+role
                for fifo in ('input','output'):
                    primed.append(os.open(root/role/fifo,os.O_RDWR|os.O_NONBLOCK))
                call=['systemd-run','--quiet','--collect','--unit='+name,
                      '-p','SELinuxContext=system_u:system_r:initrc_t:s0',
                      '-p','Delegate=yes','-p','DelegateSubgroup=launcher',
                      '-p',f'MemoryMax={memory}','-p',f'CPUQuota={quota}%','-p',f'TasksMax={tasks}',
                      '-p',f'RuntimeMaxSec={seconds+48 if seconds else 33}s',
                      '--','/usr/bin/python3.12','-I','-B',str(root/'start_worker.py'),role,name]
                run(*call)
                active.append(name)
            status=subprocess.run(['/usr/bin/python3.12','-I','-B',str(root/'jetson_run.py'),unit],
                                  timeout=seconds+55 if seconds else 38).returncode
        finally:
            signal.signal(signal.SIGHUP,signal.SIG_IGN)
            signal.signal(signal.SIGTERM,signal.SIG_IGN)
            for fd in primed:
                os.close(fd)
            for name in active:
                if subprocess.run(['systemctl','is-active','--quiet',name],timeout=5).returncode==0:
                    subprocess.run(['systemctl','stop',name],timeout=10,capture_output=True)
                assert subprocess.run(['systemctl','is-active','--quiet',name],timeout=5).returncode!=0
                if (root/'crun'/name).exists():
                    run('crun','--root',str(root/'crun'),'delete','--force',name)
                run('journalctl','-b','-u',name,'-o','cat','--no-pager')
        assert observe()==before
    print(json.dumps(dict(event='CLEANED',aos_processes_unchanged=True)),flush=True)
    return status


if __name__=='__main__':
    raise SystemExit(main())
