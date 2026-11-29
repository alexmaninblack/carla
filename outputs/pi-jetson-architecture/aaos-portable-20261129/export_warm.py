#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Preserve scoped Soong/host/Go warm state in a second read-only VM cycle."""

import contextlib
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile

import export_vm
from capture_vm import LIFECYCLE


HERE = Path(__file__).resolve().parent
OUT = '/home/builder/aaos-rpi5/out'


def main():
    campaign = HERE / 'warm-export-campaign.json'
    if campaign.exists():
        raise ValueError('Existing warm-cache capture; reconcile instead of replaying')
    primary = json.loads((HERE / 'export-campaign.json').read_text())
    if primary['status'] != 'PASS' or not primary['sshListenersClosed']:
        raise ValueError('Primary capture has not finished and stopped')
    LIFECYCLE.assert_ports_closed()
    module = LIFECYCLE.load('aaos-arm64')
    script_root = HERE / 'warm-source'
    script_root.mkdir(exist_ok=True)
    raw = (HERE / 'guest_export.py.source').read_text()
    raw = raw.replace("def private(path):\n    return (",
        "def private(path):\n    return ('.environment.' in path.name or "
        "path.name.endswith(('.log', '.log.gz', '.trace', '.trace.gz')) or ")
    (script_root / 'guest_export.py.source').write_text(raw)
    roots = [OUT + '/' + name for name in ['soong', 'host', 'targeted-go-cache', 'targeted-go-modcache',
        '..path_interposer_intermediates', '.microfactory_Linux_intermediates', '.mk2rbc_intermediates',
        '.module_paths', '.path', '.rbcrun_intermediates', '.release-config_intermediates',
        '.soong_ui_intermediates', 'bootstrap', 'empty', 'siso_config']]
    report = dict(status='RUNNING', startedAt=datetime.now(timezone.utc).isoformat(), objects=[],
                  guestScriptSha256=hashlib.sha256(raw.encode()).hexdigest(), compilationRun=False,
                  standAccessed=False, excludedOutputRoot=OUT + '/target')
    log, started = io.StringIO(), False
    campaign.write_text(json.dumps(report, indent=2) + '\n')
    with tempfile.TemporaryDirectory(prefix='aaos-warm-export-', dir=HERE.parents[2] / '.tmp') as temp:
        try:
            print('AAOS: starting Builder for scoped warm-cache export', flush=True)
            started = True
            with contextlib.redirect_stdout(log):
                module.start()
            ssh = module.ssh_args()
            before = export_vm.probes(ssh)
            baseline = json.loads((HERE / 'source-tool-probes.json').read_text())
            if before != baseline:
                raise ValueError('Source tool profile changed after primary capture')
            metadata_script = '''import json,pathlib,stat
paths=['/home/builder','/home/builder/.cache','/home/builder/aaos-rpi5',
       '/home/builder/aaos-rpi5/source','/home/builder/aaos-rpi5/out','/home/builder/android17-probe']
rows=[]
for value in paths:
 p=pathlib.Path(value);s=p.lstat()
 if not stat.S_ISDIR(s.st_mode):raise ValueError('Expected retained parent directory')
 rows.append(dict(path=value.lstrip('/'),mode=oct(stat.S_IMODE(s.st_mode)),uid=s.st_uid,gid=s.st_gid,mtimeNs=s.st_mtime_ns))
out=pathlib.Path('/home/builder/aaos-rpi5/out')
files=[str(p) for p in sorted(out.iterdir()) if p.is_file() and
       (p.name.endswith('.ninja') or p.name in ['.ninja_log','.ninja_deps','.out-dir'])]
print(json.dumps(dict(parents=rows,graphFiles=files)))
'''
            parent_metadata = subprocess.run(ssh + ['sudo -n python3 -B -'], input=metadata_script,
                capture_output=True, text=True, check=True, timeout=30)
            metadata = json.loads(parent_metadata.stdout)
            (HERE / 'parent-directories.json').write_text(json.dumps(metadata['parents'], indent=2) + '\n')
            roots += metadata['graphFiles']
            export_vm.HERE = script_root
            try:
                report['objects'].append(export_vm.transfer(ssh, dict(name='build-cache', roots=roots), Path(temp)))
            finally:
                export_vm.HERE = HERE
            if export_vm.probes(ssh) != baseline:
                raise ValueError('Source tool profile changed during warm-cache capture')
            report['status'] = 'PASS'
        except Exception as error:
            report.update(status='FAILED', error=str(error))
            raise
        finally:
            with contextlib.redirect_stdout(log):
                if started:
                    module.stop()
            LIFECYCLE.assert_ports_closed()
            report.update(stoppedAt=datetime.now(timezone.utc).isoformat(), sshListenersClosed=True)
            (HERE / 'warm-export-lifecycle.txt').write_text(log.getvalue())
            campaign.write_text(json.dumps(report, indent=2) + '\n')
    print('AAOS: warm-cache export complete; Builder and DNS helper stopped', flush=True)


if __name__ == '__main__':
    main()
