#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Capture public portable tool/cache profiles in one read-only Builder cycle."""

import contextlib
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import time

from capture_vm import LIFECYCLE


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('portable_storage',
    HERE.parent / 'input-bindings-20261128/run_bindings.py')
STORAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STORAGE)
GROUPS = [
    dict(name='host-tools', roots=['/usr', '/opt', '/bin', '/sbin', '/lib', '/lib64',
        '/etc/alternatives', '/etc/ld.so.cache', '/etc/ld.so.conf', '/etc/ld.so.conf.d',
        '/etc/nsswitch.conf', '/etc/os-release', '/etc/debian_version', '/etc/locale.alias',
        '/etc/locale.gen', '/etc/default/locale', '/etc/java-21-openjdk', '/etc/java-11-openjdk',
        '/etc/java-8-openjdk', '/var/lib/dpkg/status', '/var/cache/apt/archives']),
    dict(name='native-runtime', roots=['/home/builder/android17-probe/tools',
        '/home/builder/aaos-rpi5/tools', '/home/builder/aaos-rpi5/host-fixtures',
        '/home/builder/aaos-rpi5/active-rust-host.json']),
    dict(name='aosp-prebuilts', roots=['/home/builder/aaos-rpi5/source/prebuilts']),
    dict(name='download-cache', roots=['/home/builder/aaos-rpi5/downloads', '/home/builder/.cache/go-build',
        '/home/builder/.cache/ccache', '/home/builder/.ccache', '/home/builder/.gradle/caches',
        '/home/builder/.gradle/wrapper', '/home/builder/.m2/repository']),
    dict(name='repo-cache', roots=['/home/builder/aaos-rpi5/source/.repo']),
]



def transfer(ssh, request, scratch):
    script = ('REQUEST = ' + repr(request) + '\n').encode() + (HERE / 'guest_export.py.source').read_bytes()
    output, log_path = scratch / 'transfer.tar.zst', scratch / 'members.log'
    with output.open('wb') as out, log_path.open('wb') as log:
        process = subprocess.Popen(ssh + ['sudo -n python3 -B -'], stdin=subprocess.PIPE,
                                   stdout=out, stderr=log)
        process.stdin.write(script)
        process.stdin.close()
        began = heartbeat = time.monotonic()
        while process.poll() is None:
            time.sleep(1)
            if time.monotonic() - heartbeat > 20:
                print(request['name'] + ': ' + str(output.stat().st_size // 1024**2) + ' MiB received', flush=True)
                heartbeat = time.monotonic()
            if time.monotonic() - began > 7200:
                raise RuntimeError('Export deadline reached; inspect the owned worker')
    if process.returncode:
        diagnostic = log_path.read_text(errors='replace')[-2000:]
        raise RuntimeError('Export failed: ' + diagnostic)
    manifest = scratch / 'members.jsonl.gz'
    count, omitted, summary = 0, [], None
    with gzip.GzipFile(filename='', fileobj=manifest.open('wb'), mode='wb', mtime=0) as target:
        for line in log_path.open('rb'):
            if line.startswith(b'NODE '):
                json.loads(line[5:])
                target.write(line[5:])
                count += 1
            elif line.startswith(b'OMIT '):
                omitted.append(json.loads(line[5:]))
            elif line.startswith(b'SUMMARY '):
                summary = json.loads(line[8:])
    if not summary or count != summary['nodes']:
        raise ValueError('Export member manifest incomplete')
    external = STORAGE.store_external(output, '.' + request['name'] + '.tar.zst')
    members = STORAGE.store_external(manifest, '.' + request['name'] + '.members.jsonl.gz')
    if STORAGE.digest(Path(external['path'])) != external['sha256']:
        raise ValueError('Stored archive differs from transferred object')
    return dict(request, external=external, manifest=members, summary=summary, omitted=omitted)


def probes(ssh):
    code = (HERE / 'tool_probes.py').read_bytes()
    result = subprocess.run(ssh + ['python3 -B -'], input=code, capture_output=True, check=True, timeout=180)
    return json.loads(result.stdout)


def main():
    campaign = HERE / 'export-campaign.json'
    if campaign.exists():
        raise ValueError('Existing export; reconcile instead of replay')
    LIFECYCLE.assert_ports_closed()
    module = LIFECYCLE.load('aaos-arm64')
    module.preflight()
    report = dict(status='RUNNING', startedAt=datetime.now(timezone.utc).isoformat(), objects=[],
        guestScriptSha256=hashlib.sha256((HERE / 'guest_export.py.source').read_bytes()).hexdigest(),
        compilationRun=False, standAccessed=False)
    (HERE / 'export-guest.py.source').write_bytes((HERE / 'guest_export.py.source').read_bytes())
    campaign.write_text(json.dumps(report, indent=2) + '\n')
    process, log = None, io.StringIO()
    with tempfile.TemporaryDirectory(prefix='portable-export-', dir=HERE.parents[2] / '.tmp') as temp:
        scratch = Path(temp)
        try:
            print('AAOS: starting Builder for portable environment capture', flush=True)
            with contextlib.redirect_stdout(log):
                module.start()
                process = True
            ssh = module.ssh_args()
            runtime = subprocess.run(ssh + ['python3 -B -'], input=(HERE / 'guest_runtime.py').read_bytes(), capture_output=True, check=True, timeout=600)
            (HERE / 'runtime-discovery.json').write_text(json.dumps(json.loads(runtime.stdout), indent=2) + '\n')
            before = probes(ssh)
            if any(r['exit'] for r in before['commands']):
                (HERE / 'source-tool-probes.json').write_text(json.dumps(before, indent=2) + '\n')
                raise ValueError('Source tool queries failed; classify before exporting')
            (HERE / 'source-tool-probes.json').write_text(json.dumps(before, indent=2) + '\n')
            for group in GROUPS:
                print('Exporting portable profile: ' + group['name'], flush=True)
                report['objects'].append(transfer(ssh, group, scratch))
                campaign.write_text(json.dumps(report, indent=2) + '\n')
            after = probes(ssh)
            if before != after:
                raise ValueError('Source tool profile changed during capture')
            report['status'] = 'PASS'
        except Exception as error:
            report.update(status='FAILED', error=str(error))
            raise
        finally:
            with contextlib.redirect_stdout(log):
                if process is not None:
                    module.stop()
            LIFECYCLE.assert_ports_closed()
            report.update(stoppedAt=datetime.now(timezone.utc).isoformat(), sshListenersClosed=True)
            (HERE / 'export-lifecycle.txt').write_text(log.getvalue())
            campaign.write_text(json.dumps(report, indent=2) + '\n')
    print('AAOS: portable input capture complete; original Builder stopped', flush=True)


if __name__ == '__main__':
    main()
