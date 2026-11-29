#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Bounded runtime dependency discovery; no source/graph/build entry is run."""

import json
import os
from pathlib import Path
import subprocess


def main():
    roots = ['/home/builder/android17-probe/tools', '/home/builder/aaos-rpi5/host-fixtures',
             '/home/builder/aaos-rpi5/out', '/home/builder/android17-probe/out', '/home/builder/.cache/go-build']
    records = []
    for value in roots:
        p = Path(value)
        record = dict(path=value, exists=p.exists(), symlink=os.readlink(p) if p.is_symlink() else None)
        if p.exists():
            r = subprocess.run(['du', '-sk', value], capture_output=True, text=True, check=False, timeout=180)
            record.update(bytesKiB=r.stdout.strip(), exit=r.returncode)
        records.append(record)
    links = []
    for root in ['/home/builder/aaos-rpi5/tools', '/home/builder/aaos-rpi5/source/prebuilts']:
        for directory, names, files in os.walk(root, followlinks=False):
            for name in names + files:
                path = Path(directory) / name
                if path.is_symlink():
                    target = os.readlink(path)
                    if target.startswith('/') and not target.startswith('/home/builder/aaos-rpi5/source/prebuilts/'):
                        links.append(dict(path=str(path), target=target, exists=path.exists()))
    print(json.dumps(dict(roots=records, externalSymlinks=links)))


if __name__ == '__main__':
    main()
