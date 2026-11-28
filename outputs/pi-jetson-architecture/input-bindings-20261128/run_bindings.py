#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Capture binding evidence and external AAOS inputs with owned VM cleanup."""

import contextlib
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
import tempfile


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
OLD = HERE.parent / 'builder-inputs-20261128'
SPEC = importlib.util.spec_from_file_location('retained_builder_lifecycle', OLD / 'run_inventory.py')
LIFECYCLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LIFECYCLE)
EXTERNAL = Path('/Volumes/SDV-Releases/pi-jetson-inputs')


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024**2), b''):
            value.update(chunk)
    return value.hexdigest()


def store_external(path, suffix):
    sha = digest(path)
    destination = EXTERNAL / 'sha256' / sha[:2] / (sha + suffix)
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if destination.exists():
        if destination.is_symlink() or digest(destination) != sha:
            raise ValueError('External object conflict')
    else:
        temporary = destination.with_suffix('.incoming')
        with path.open('rb') as source, temporary.open('xb') as target:
            shutil.copyfileobj(source, target)
            target.flush()
            os.fsync(target.fileno())
        os.chmod(temporary, 0o444)
        temporary.rename(destination)
    return dict(path=str(destination), bytes=destination.stat().st_size, sha256=sha)


def export_input(ssh, request, scratch):
    if request['kind'] == 'file':
        path = request['path']
        if not path.startswith('/home/builder/aaos-netboot-kernel/downloads/kernel-'):
            raise ValueError('Unapproved source archive path')
        output = scratch / 'kernel-source.tar.gz'
        with output.open('xb') as stream:
            subprocess.run(ssh + ['cat -- ' + shlex.quote(path)], stdout=stream,
                           stderr=subprocess.PIPE, check=True, timeout=180)
        if digest(output) != request['sha256']:
            raise ValueError('Kernel source archive digest mismatch')
        return dict(request, external=store_external(output, '.tar.gz'))
    code = '''import json,subprocess,sys,tempfile
from pathlib import Path
r=json.loads(sys.argv[1]); mirror=Path(r['mirror'])
with tempfile.TemporaryDirectory(prefix='source-bundle-') as temp:
 p=Path(temp)
 subprocess.run(['git','init','--bare','--quiet',str(p)],check=True)
 (p/'objects/info/alternates').write_text(str(mirror/'objects')+'\\n')
 subprocess.run(['git','-C',str(p),'update-ref','refs/heads/source',r['commit']],check=True)
 subprocess.run(['git','-C',str(p),'bundle','create','-','refs/heads/source'],check=True)
'''
    output = scratch / (request['name'] + '.bundle')
    with output.open('xb') as stream:
        subprocess.run(ssh + ['sudo -n python3 -B - ' + shlex.quote(json.dumps(request))],
                       input=code.encode(), stdout=stream, stderr=subprocess.PIPE,
                       check=True, timeout=180)
    heads = subprocess.check_output(['git', 'bundle', 'list-heads', str(output)], text=True)
    if heads.strip() != request['commit'] + ' refs/heads/source':
        raise ValueError('Source bundle ref mismatch')
    return dict(request, external=store_external(output, '.bundle'))


def archive_aaos(ssh, records, scratch):
    root = Path('/home/builder/aaos-rpi5/source')
    expected = {}
    for record in records:
        path = Path(record['path'])
        relative = path.relative_to(root)
        if '..' in relative.parts or 'sha256' not in record or not record['exists']:
            raise ValueError('Invalid external artifact record')
        expected[str(relative)] = record
    code = '''import gzip,json,os,stat,sys,tarfile
from pathlib import Path
request=json.loads(sys.argv[1]); root=Path(request['root'])
with gzip.GzipFile(filename='',fileobj=sys.stdout.buffer,mode='wb',mtime=0) as compressed:
 with tarfile.open(fileobj=compressed,mode='w|') as archive:
  for relative in sorted(request['paths']):
   path=root/relative; before=path.lstat()
   if not stat.S_ISREG(before.st_mode):raise ValueError('Expected regular artifact')
   member=archive.gettarinfo(str(path),arcname=relative)
   member.uid=member.gid=0;member.uname=member.gname=''
   with path.open('rb') as stream:archive.addfile(member,stream)
   after=path.lstat()
   if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):
    raise RuntimeError('Artifact changed during transfer')
'''
    output = scratch / 'aaos-kernel-prebuilts.tar.gz'
    request = dict(root=str(root), paths=sorted(expected))
    with output.open('xb') as stream:
        subprocess.run(ssh + ['python3 -B - ' + shlex.quote(json.dumps(request))],
                       input=code.encode(), stdout=stream, stderr=subprocess.PIPE,
                       check=True, timeout=180)
    with tarfile.open(output, 'r:gz') as archive:
        members = archive.getmembers()
        if len(members) != len(expected) or {m.name for m in members} != set(expected):
            raise ValueError('Transferred archive membership mismatch')
        for member in members:
            wanted = expected[member.name]
            if not member.isfile() or member.size != wanted['bytes']:
                raise ValueError('Transferred artifact type/size mismatch')
            if hashlib.sha256(archive.extractfile(member).read()).hexdigest() != wanted['sha256']:
                raise ValueError('Transferred artifact digest mismatch')
    sha = digest(output)
    destination = EXTERNAL / 'sha256' / sha[:2] / (sha + '.tar.gz')
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if destination.exists():
        if destination.is_symlink() or digest(destination) != sha:
            raise ValueError('External object conflict')
    else:
        temporary = destination.with_suffix('.incoming')
        with output.open('rb') as source, temporary.open('xb') as target:
            shutil.copyfileobj(source, target)
            target.flush()
            os.fsync(target.fileno())
        os.chmod(temporary, 0o444)
        temporary.rename(destination)
    return dict(path=str(destination), bytes=destination.stat().st_size,
                sha256=sha, members=len(expected), verifiedMemberDigests=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='+', choices=['aaos-arm64', 'sdv-arm64'])
    parser.add_argument('--campaign', default='capture.json')
    parser.add_argument('--request-file', type=Path, default=HERE / 'requests.json')
    parser.add_argument('--output-suffix', default='')
    args = parser.parse_args()
    if Path(args.campaign).name != args.campaign:
        raise ValueError('Campaign filename must be local')
    if args.output_suffix and not args.output_suffix.replace('-', '').isalnum():
        raise ValueError('Invalid output suffix')
    request = json.loads(args.request_file.read_text())
    campaign = HERE / args.campaign
    if campaign.exists():
        raise ValueError('Existing campaign evidence; reconcile before rerunning')
    if not os.path.ismount('/Volumes/SDV-Releases'):
        raise RuntimeError('SDV-Releases is not mounted')
    if shutil.disk_usage('/Volumes/SDV-Releases').free < 60 * 1024**3:
        raise RuntimeError('Insufficient external storage reserve')
    report = dict(schema=1, startedAt=now(), builders=[], status='RUNNING',
                  guestScriptSha256=digest(HERE / 'guest_bindings.py'))
    script = (HERE / 'guest_bindings.py').read_bytes()
    (HERE / (Path(args.campaign).stem + '-guest.py.source')).write_bytes(script)
    scratch = WORKSPACE / '.tmp'
    scratch.mkdir(exist_ok=True)
    for name in ('aaos-arm64', 'sdv-arm64'):
        if args.only and name not in args.only:
            continue
        LIFECYCLE.assert_ports_closed()
        entry = dict(id=name, startedAt=now(), status='RUNNING')
        report['builders'].append(entry)
        campaign.write_text(json.dumps(report, indent=2) + '\n')
        module = LIFECYCLE.load(name)
        log = io.StringIO()
        print(name + ': starting read-only binding scenario', flush=True)
        try:
            with contextlib.redirect_stdout(log):
                module.start()
            ssh = module.ssh_args()
            command = ('sudo -n ' if name == 'sdv-arm64' else '') + 'python3 -B - '
            command += shlex.quote(json.dumps(request[name]))
            result = subprocess.run(ssh + [command], input=script,
                                    capture_output=True, check=True, timeout=300)
            data = json.loads(result.stdout)
            if name == 'aaos-arm64' and data.get('artifacts'):
                with tempfile.TemporaryDirectory(prefix='aaos-input-transfer-', dir=scratch) as temp:
                    data['externalArchive'] = archive_aaos(ssh, data['artifacts'], Path(temp))
                print('AAOS: external archive verified against every source digest', flush=True)
            if request[name].get('exports'):
                with tempfile.TemporaryDirectory(prefix='source-input-export-', dir=scratch) as temp:
                    data['exportedInputs'] = [export_input(ssh, value, Path(temp))
                                              for value in request[name]['exports']]
            (HERE / (name + args.output_suffix + '.json')).write_text(json.dumps(data, indent=2) + '\n')
            entry['status'] = 'PASS'
        except Exception as error:
            entry.update(status='FAILED', error=str(error))
            if isinstance(error, subprocess.CalledProcessError):
                entry['diagnostic'] = error.stderr.decode(errors='replace')[-2000:]
        finally:
            with contextlib.redirect_stdout(log):
                module.stop()
            LIFECYCLE.assert_ports_closed()
            entry.update(stoppedAt=now(), sshListenersClosed=True)
            (HERE / (name + args.output_suffix + '-lifecycle.txt')).write_text(log.getvalue())
            campaign.write_text(json.dumps(report, indent=2) + '\n')
        print(name + ': ' + entry['status'] + '; VM stopped', flush=True)
    report.update(status='PASS' if all(e['status'] == 'PASS' for e in report['builders']) else 'PARTIAL',
                  finishedAt=now())
    campaign.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
