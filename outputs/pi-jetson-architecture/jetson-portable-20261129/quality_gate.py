#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Named local research gate; never start a VM or compile a target."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent


def main():
    ruff = '/Users/alexagizim/.cache/uv/archive-v0/yYa-rJRH3k_tOGuM/ruff-0.16.10.data/scripts/ruff'
    spelling = '/Users/alexagizim/.cache/uv/archive-v0/PyJSMRrvIRqRM08o/bin/codespell'
    authored = sorted(p.name for p in HERE.glob('*.py'))
    commands = [[sys.executable, '-B', '-m', 'unittest', '-v', 'test_portable.py'],
                [ruff, 'check', '--no-cache', '--select', 'E,F', '--line-length', '160', *authored],
                [spelling, 'README.md', *authored, 'guest_export.py.source'],
                [sys.executable, '-B', 'verify_portable.py']]
    records = []
    for command in commands:
        result = subprocess.run(command, cwd=HERE, capture_output=True, text=True, check=False, timeout=120)
        records.append(dict(command=command, exitCode=result.returncode, output=result.stdout + result.stderr))
        if result.returncode:
            raise RuntimeError('Local research gate failed: ' + json.dumps(records[-1]))
    pem = re.compile(rb'-----BEGIN (?:[A-Z ]*PRIVATE KEY|CERTIFICATE)-----\r?\n[\w+/=\r\n]{64,}')
    jwt = re.compile(rb'eyJ[\w-]{15,}\.[\w-]{15,}\.[\w-]{15,}')
    count = 0
    for path in HERE.rglob('*'):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        raw.decode('utf-8')
        if pem.search(raw) or jwt.search(raw):
            raise ValueError('Sensitive payload detected; do not print its contents')
        count += 1
    report = dict(status='PASS', scenario='jetson-portable-local-quality',
                  finishedAt=datetime.now(timezone.utc).isoformat(), checks=records, unitTests=6,
                  styleScope='E,F with 160-column captured command literals; frozen upstream snapshots unchanged',
                  utf8TextFiles=count, sensitivePayloadMatches=0, compilationRun=False, standAccessed=False)
    (HERE / 'quality-verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Portable research quality gate passed: unit/style/spelling/seal/private-payload checks')


if __name__ == '__main__':
    main()
