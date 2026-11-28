#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Export discovered public Jetson inputs in one owned, build-free VM cycle."""

import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from capture_vm import LIFECYCLE


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('external_input_store',
    HERE.parent / 'input-bindings-20261128/run_bindings.py')
STORAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STORAGE)


def transfer(ssh, request, scratch):
    script = ('REQUEST = ' + repr(request) + '\n').encode() + (HERE / 'guest_export.py.source').read_bytes()
    output = scratch / 'transfer'
    with output.open('wb') as stream:
        result = subprocess.run(ssh + ['python3 -B -'], input=script, stdout=stream,
                                stderr=subprocess.PIPE, check=True, timeout=3600)
    members = [json.loads(line.removeprefix('INPUT-MEMBER '))
               for line in result.stderr.decode().splitlines() if line.startswith('INPUT-MEMBER ')]
    expected = request.get('expectedSha256')
    if request['kind'] == 'file':
        actual = STORAGE.digest(output)
        if len(members) != 1 or members[0]['sha256'] != actual or (expected and actual != expected):
            raise ValueError('Artifact transfer digest mismatch')
    elif request['kind'] == 'archive' and len(members) != len(request['files']):
        raise ValueError('Transferred member evidence incomplete')
    suffix = request['suffix']
    external = STORAGE.store_external(output, suffix)
    if STORAGE.digest(Path(external['path'])) != external['sha256']:
        raise ValueError('Stored object digest mismatch')
    return dict(name=request['name'], kind=request['kind'], external=external, members=members,
                source=request.get('path'), head=request.get('head'), tree=request.get('tree'))


def main():
    campaign = HERE / 'export-campaign.json'
    if campaign.exists():
        raise ValueError('Existing export campaign; reconcile rather than replay')
    if shutil.disk_usage(STORAGE.EXTERNAL).free < 80 * 1024**3:
        raise RuntimeError('External storage reserve below 80 GiB')
    discovery = json.loads((HERE / 'guest-discovery.json').read_text())
    original = Path('/Volumes/SDV-Lab/Jetson Orin Nano - AosEdge/results/aos-secondary/'
                    '20261121T043318Z-166b709f/warm-build-artifacts.json')
    wanted = {x['path']: x['sha256'] for x in json.loads(original.read_text())['files']}
    requests = []
    for record in sorted(discovery['artifacts'], key=lambda r: (not r['path'].endswith('.spdx.tar.zst'), r['bytes'])):
        requests.append(dict(name=Path(record['path']).name, kind='file', files=[record],
                             expectedSha256=wanted[record['path']], suffix='.' + Path(record['path']).name))
    downloads = [r for r in discovery['downloadFiles'] if not r['path'].endswith('.done')
                 and 'symlink' not in r]
    for record in downloads:
        path = Path(record['path'])
        if path.suffix in ('.pem', '.key', '.crt') or any(x in path.name.lower() for x in ('credential', 'secret')):
            raise ValueError('Unexpected sensitive download filename')
    requests.append(dict(name='fetch-files', kind='archive', root='/home/builder/jetson/cache/downloads',
                         files=downloads, gzip=False, suffix='.fetch-inputs.tar'))
    for repo in discovery['repositories']:
        if repo['porcelainZ']:
            raise ValueError('Upstream working source changed')
        requests.append(dict(repo, kind='source', name=Path(repo['path']).name, suffix='.source.tar.gz'))
    (HERE / 'export-requests.json').write_text(json.dumps(requests, indent=2) + '\n')
    LIFECYCLE.assert_ports_closed()
    module = LIFECYCLE.load('jetson-arm64')
    module.preflight()
    configuration = module.configuration()
    vm = module.ROOT / 'builds/vm'
    report = dict(status='RUNNING', startedAt=datetime.now(timezone.utc).isoformat(), objects=[],
                  guestScriptSha256=hashlib.sha256((HERE / 'guest_export.py.source').read_bytes()).hexdigest(),
                  buildsRun=False, standAccessed=False)
    campaign.write_text(json.dumps(report, indent=2) + '\n')
    process = None
    log = io.StringIO()
    with tempfile.TemporaryDirectory(prefix='jetson-export-', dir=HERE.parents[2] / '.tmp') as temp:
        scratch = Path(temp)
        try:
            print('Jetson: starting retained Builder for immutable input export', flush=True)
            with contextlib.redirect_stdout(log):
                process = module.start(configuration['builder'], vm, scratch)
                module.connect(configuration['builder'], vm, scratch, process)
            ssh = module.ssh_args(configuration['builder'], vm)
            for request in requests:
                print('Exporting: ' + request['name'], flush=True)
                report['objects'].append(transfer(ssh, request, scratch))
                campaign.write_text(json.dumps(report, indent=2) + '\n')
            report['status'] = 'PASS'
        except Exception as error:
            report.update(status='FAILED', error=str(error))
            if isinstance(error, subprocess.CalledProcessError):
                report['diagnostic'] = error.stderr.decode(errors='replace')[-1500:]
            raise
        finally:
            with contextlib.redirect_stdout(log):
                if process is not None:
                    module.stop(configuration['builder'], vm, process)
            LIFECYCLE.assert_ports_closed()
            report.update(stoppedAt=datetime.now(timezone.utc).isoformat(), sshListenersClosed=True)
            (HERE / 'export-lifecycle.txt').write_text(log.getvalue())
            campaign.write_text(json.dumps(report, indent=2) + '\n')
    print('Jetson: input export complete; Builder stopped', flush=True)


if __name__ == '__main__':
    main()
