#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Export authenticated recipe source trees and cached submodules without fetch."""

import contextlib
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urljoin, urlsplit

from capture_vm import LIFECYCLE
from export_vm import transfer


HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', default='git-sources-campaign.json')
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    if Path(args.campaign).name != args.campaign:
        raise ValueError('Campaign must be a local filename')
    campaign = HERE / args.campaign
    if campaign.exists():
        raise ValueError('Existing source export campaign; reconcile before replay')
    discovery = json.loads((HERE / 'guest-discovery.json').read_text())
    fetch = json.loads((HERE / 'source-fetch-lock.json').read_text())
    mirrors = {Path(r['path']).name.lower().removesuffix('.git'): r['path'] for r in discovery['mirrors']}
    queue = [dict(r, kind='source', suffix='.source.tar.gz') for r in fetch['gitInputs']]
    # Also bind the eight earlier shallow layer snapshots to authentic commit bytes.
    for repo in discovery['repositories']:
        queue.append(dict(repo, kind='source', name='layer-' + Path(repo['path']).name,
                          url='https://local-layer.invalid/' + Path(repo['path']).name,
                          suffix='.source.tar.gz'))
    report = dict(status='RUNNING', startedAt=datetime.now(timezone.utc).isoformat(), objects=[],
                  unresolvedSubmodules=[], buildsRun=False, standAccessed=False)
    if args.resume:
        previous = json.loads(args.resume.read_text())
        if not previous.get('sshListenersClosed'):
            raise ValueError('Previous VM cleanup unverified')
        report.update(objects=previous['objects'], resumedFrom=str(args.resume),
                      priorCampaignSha256=hashlib.sha256(args.resume.read_bytes()).hexdigest())
    def add_links(parent):
        for link in parent['gitlinks']:
            url = link['url']
            if url and url.startswith('.'):
                url = urljoin(parent['url'] + '/', url)
            parsed = urlsplit(url or '')
            name = (parsed.netloc + parsed.path.replace('/', '.')).lower()
            mirror = mirrors.get(name.removesuffix('.git'))
            if not mirror:
                report['unresolvedSubmodules'].append(dict(parent=parent['name'], **link))
            else:
                queue.append(dict(kind='source', name=name + '--' + link['commit'][:12],
                    path=mirror, head=link['commit'], url=url, suffix='.source.tar.gz'))
    for record in report['objects']:
        add_links(record)
    script = (HERE / 'guest_export.py.source').read_bytes()
    report['guestScriptSha256'] = hashlib.sha256(script).hexdigest()
    (HERE / (campaign.stem + '-guest.py.source')).write_bytes(script)
    campaign.write_text(json.dumps(report, indent=2) + '\n')
    LIFECYCLE.assert_ports_closed()
    module = LIFECYCLE.load('jetson-arm64')
    module.preflight()
    config = module.configuration()
    vm = module.ROOT / 'builds/vm'
    process, log = None, io.StringIO()
    seen = {(r['path'], r['head']) for r in report['objects']}
    with tempfile.TemporaryDirectory(prefix='jetson-source-inputs-', dir=HERE.parents[2] / '.tmp') as temp:
        scratch = Path(temp)
        try:
            print('Jetson: starting Builder for authenticated cached source exports', flush=True)
            with contextlib.redirect_stdout(log):
                process = module.start(config['builder'], vm, scratch)
                module.connect(config['builder'], vm, scratch, process)
            ssh = module.ssh_args(config['builder'], vm)
            while queue:
                request = queue.pop(0)
                identity = request['path'], request['head']
                if identity in seen:
                    continue
                seen.add(identity)
                print('Source snapshot: ' + request['name'], flush=True)
                record = transfer(ssh, request, scratch)
                if len(record['members']) != 1:
                    raise ValueError('Source metadata missing')
                metadata = record.pop('members')[0]
                record.update(metadata)
                record['url'] = request['url']
                report['objects'].append(record)
                add_links(record)
                campaign.write_text(json.dumps(report, indent=2) + '\n')
            report['status'] = 'PASS' if not report['unresolvedSubmodules'] else 'PARTIAL'
        except Exception as error:
            report.update(status='FAILED', error=str(error))
            if isinstance(error, subprocess.CalledProcessError):
                report['diagnostic'] = error.stderr.decode(errors='replace')[-1500:]
            raise
        finally:
            with contextlib.redirect_stdout(log):
                if process is not None:
                    module.stop(config['builder'], vm, process)
            LIFECYCLE.assert_ports_closed()
            report.update(stoppedAt=datetime.now(timezone.utc).isoformat(), sshListenersClosed=True)
            (HERE / (campaign.stem + '-lifecycle.txt')).write_text(log.getvalue())
            campaign.write_text(json.dumps(report, indent=2) + '\n')
    print('Jetson: source exports ' + report['status'] + '; Builder stopped', flush=True)


if __name__ == '__main__':
    main()
