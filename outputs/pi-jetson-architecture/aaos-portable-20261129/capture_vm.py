#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""One read-only AAOS Builder discovery scenario with owned shutdown."""

import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('aaos_inventory_lifecycle',
    HERE.parent / 'builder-inputs-20261128/run_inventory.py')
LIFECYCLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LIFECYCLE)


def main():
    campaign = HERE / 'discovery-campaign.json'
    if campaign.exists():
        raise ValueError('Existing discovery; reconcile instead of replaying')
    LIFECYCLE.assert_ports_closed()
    module = LIFECYCLE.load('aaos-arm64')
    script = (HERE / 'guest_discover.py').read_bytes()
    report = dict(status='RUNNING', startedAt=datetime.now(timezone.utc).isoformat(),
                  guestScriptSha256=hashlib.sha256(script).hexdigest(), compilationRun=False, standAccessed=False)
    campaign.write_text(json.dumps(report, indent=2) + '\n')
    (HERE / 'discovery-guest.py.source').write_bytes(script)
    log = io.StringIO()
    try:
        print('AAOS: starting retained Builder for tool/cache discovery', flush=True)
        with contextlib.redirect_stdout(log):
            module.start()
        result = subprocess.run(module.ssh_args() + ['python3 -B -'], input=script,
                                capture_output=True, check=True, timeout=900)
        (HERE / 'guest-discovery.json').write_text(json.dumps(json.loads(result.stdout), indent=2) + '\n')
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        if isinstance(error, subprocess.CalledProcessError):
            report['diagnostic'] = error.stderr.decode(errors='replace')[-1800:]
        raise
    finally:
        with contextlib.redirect_stdout(log):
            module.stop()
        LIFECYCLE.assert_ports_closed()
        report.update(stoppedAt=datetime.now(timezone.utc).isoformat(), sshListenersClosed=True)
        (HERE / 'discovery-lifecycle.txt').write_text(log.getvalue())
        campaign.write_text(json.dumps(report, indent=2) + '\n')
    print('AAOS: tool/cache discovery complete; Builder and DNS helper stopped', flush=True)


if __name__ == '__main__':
    main()
