#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Verify the dated Builder inventory packet without accessing any VM."""

from datetime import datetime
import hashlib
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_text(value):
    count = 0
    if isinstance(value, dict):
        if {'text', 'sha256', 'bytes'} <= value.keys():
            raw = value['text'].encode('utf-8')
            require(len(raw) == value['bytes'], 'Retained text length mismatch')
            require(hashlib.sha256(raw).hexdigest() == value['sha256'],
                    'Retained text digest mismatch')
            count += 1
        for child in value.values():
            count += verify_text(child)
    elif isinstance(value, list):
        count += sum(verify_text(child) for child in value)
    return count


def verify_files(directory, records):
    count = 0
    for record in records:
        relative = Path(record['path'])
        require(not relative.is_absolute() and '..' not in relative.parts,
                'Invalid packet path')
        path = directory / relative
        require(path.is_file() and not path.is_symlink(), 'Missing regular packet file')
        raw = path.read_bytes()
        require(len(raw) == record['bytes']
                and hashlib.sha256(raw).hexdigest() == record['sha256'],
                'Packet checksum mismatch: ' + str(relative))
        if path.suffix == '.json':
            count += verify_text(json.loads(raw))
    return count


def main():
    directory = Path(__file__).resolve().parent
    manifest = json.loads((directory / 'manifest.json').read_text())
    count = verify_files(directory, manifest['files'])
    cycles = []
    for filename in manifest['campaigns']:
        campaign = json.loads((directory / filename).read_text())
        if 'guestScriptSha256' in campaign:
            source = directory / (Path(filename).stem + '-guest.py.source')
            require(hashlib.sha256(source.read_bytes()).hexdigest()
                    == campaign['guestScriptSha256'], 'Campaign input script mismatch')
        cycles.extend(campaign['builders'])
    cycles.sort(key=lambda record: datetime.fromisoformat(record['startedAt']))
    require(all(record.get('sshListenersClosed') for record in cycles),
            'A campaign did not close its SSH listener')
    require(all(datetime.fromisoformat(a['stoppedAt'])
                <= datetime.fromisoformat(b['startedAt'])
                for a, b in zip(cycles, cycles[1:])), 'VM cycles overlapped')
    for name in ('jetson-arm64', 'aaos-arm64', 'aos-yocto', 'sdv-arm64'):
        latest = next(record for record in reversed(cycles) if record['id'] == name)
        require(latest['status'] == 'PASS', 'Latest inventory failed: ' + name)
    stopped = json.loads((directory / 'post-stop.json').read_text())
    require(all(not record['processPids'] and not record['sshListenerOpen']
                and not record['qmpSocketExists'] for record in stopped['builders']),
            'Post-stop ownership check failed')
    print(f"Verified {len(manifest['files'])} packet files, {count} retained text "
          f"records and {len(cycles)} sequential VM cycles. No VM accessed.")


if __name__ == '__main__':
    main()
