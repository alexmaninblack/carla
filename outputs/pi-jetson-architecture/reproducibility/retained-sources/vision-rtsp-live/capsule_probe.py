# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Run the pinned Vision code in a separate, scoped hardware qualification."""
from pathlib import Path
import json
import shlex
import subprocess
import sys

TOOLS = Path('/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/jetson-nvme-camera/tools/build')
IDENTITY = Path('/Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/aos-secondary/20261121T043318Z-166b709f')
sys.path.insert(0, str(TOOLS))
from jetson_nvme_baseline import target_ssh

REMOTE = r'''
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

def run(*args, timeout=12, **kw):
    return subprocess.run(args, timeout=timeout, check=True, **kw)

assert subprocess.check_output(['getenforce'], text=True).strip() == 'Enforcing'
assert subprocess.check_output(['findmnt','-n','-o','SOURCE','/'], text=True).strip() == '/dev/nvme0n1p1'
assert Path('/etc/machine-id').read_text().strip() == '4bbfbb0b4c2b443ead8e9089dd081e56'
instance = Path('/run/aos/runtime/4e9f7033-2bcb-3ecc-abb3-3a5dea029492')
pid = int((instance/'.pid').read_text())
config = json.loads((instance/'config.json').read_text())
assert Path(config['root']['path']) == instance/'rootfs'
assert config['process']['args'] == ['/usr/libexec/jetson-vision-perception-gpu']
assert config['process']['user']['uid'] == 5003
assert config['process']['noNewPrivileges']
assert len(config['linux']['devices']) == 5
assert json.loads((instance/'rootfs/app/service-manifest.json').read_text())['version'] == '0.2.5'
stem = 'sdv-vision-rtsp-proof-' + uuid4().hex[:8]
unit = stem + '.service'
with tempfile.TemporaryDirectory(prefix=stem+'-', dir='/run') as tmp:
    path = Path(tmp)
    path.chmod(0o755)
    entry = path/'entry.py'
    entry.write_text(json.load(sys.stdin)['worker'])
    entry.chmod(0o444)
    run('chcon', '-t', 'initrc_runtime_t', str(path))
    run('chcon', '-t', 'aos_var_run_t', str(entry))
    config['root']['readonly'] = True
    config['hostname'] = 'vision-rtsp-proof'
    config['linux']['cgroupsPath'] = '/system.slice/'+unit+'/perception'
    config['linux']['namespaces'] = [{'type': row['type']} for row in config['linux']['namespaces']]
    config['mounts'] = [mount for mount in config['mounts'] if mount['destination'] in
                        ('/proc','/dev','/dev/pts','/dev/shm','/dev/mqueue','/sys','/sys/fs/cgroup','/tmp')]
    config['mounts'].append(dict(destination='/app/entry.py',type='bind',source=str(entry),
                                 options=['bind','ro','nosuid','nodev','noexec']))
    (path/'config.json').write_text(json.dumps(config))
    state = path/'crun'
    opts = ['crun','--root',str(state)]
    call = ['systemd-run','--quiet','--wait','--collect','--unit='+unit,
            '-p','SELinuxContext=system_u:system_r:initrc_t:s0',
            '-p','Delegate=yes','-p','DelegateSubgroup=launcher',
            '-p','MemoryMax=1610612736','-p','CPUQuota=70%','-p','TasksMax=64',
            '-p','RuntimeMaxSec=20s',
            '--',*opts,'run','--bundle',str(path),stem]
    try:
        completed = subprocess.run(call, timeout=27)
        journal = subprocess.check_output(['journalctl','-b','-u',unit,'-o','cat','--no-pager'],text=True)
        print(journal,end='')
        if completed.returncode:
            audit = subprocess.run(['ausearch','-m','AVC','-ts','recent'],capture_output=True,text=True).stdout
            for line in audit.splitlines():
                if 'avc:  denied' in line and ('crun' in line or 'vision' in line or 'scontext=system_u:system_r:init_t' in line):
                    print(line)
            raise SystemExit(completed.returncode)
    finally:
        if subprocess.run(['systemctl','is-active','--quiet',unit],timeout=5).returncode == 0:
            run('systemctl','stop',unit)
        if (state/stem).exists():
            run(*opts,'delete','--force',stem)
    assert int((instance/'.pid').read_text()) == pid
'''

IDLE = '''
import json, os, socket
from pathlib import Path
import sys
sys.path[:0] = ['/app/common','/app','/app/libraries']
p = dict(row.split(':',1) for row in Path('/proc/self/status').read_text().splitlines() if ':' in row)
label = Path('/proc/self/attr/current').read_text().rstrip(chr(0))
assert os.getuid() == 5003 and p['CapEff'].strip() == '0000000000000000'
assert p['Seccomp'].strip() == '2' and p['NoNewPrivs'].strip() == '1'
assert ':jetson_vision_perception_gpu_t:' in label
try:
    socket.socket(socket.AF_INET, socket.SOCK_STREAM)
except PermissionError:
    pass
else:
    raise AssertionError('IP socket must be denied')
from vision_perception.runtime import Runtime
runtime=Runtime(Path('/app'))
runtime.close()
print(json.dumps({'event':'VISION_CAPSULE_READY','uid':os.getuid(),'label':label,'seccomp':True}),flush=True)
'''

if __name__ == '__main__':
    command = shlex.join(['sudo','-n','/usr/bin/python3.12','-I','-B','-c',REMOTE])
    payload = {'worker': IDLE if len(sys.argv) == 1 else Path(sys.argv[1]).read_text()}
    result = subprocess.run(target_ssh(IDENTITY)+[command],input=json.dumps(payload),
                            capture_output=True,text=True,timeout=45)
    print(result.stdout,end='')
    print(result.stderr,end='',file=sys.stderr)
    sys.exit(result.returncode)
