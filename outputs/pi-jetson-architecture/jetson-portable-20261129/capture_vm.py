#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Own one read-only Jetson Builder discovery cycle and its verified shutdown."""

import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('builder_lifecycle',
    HERE.parent / 'builder-inputs-20261128/run_inventory.py')
LIFECYCLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LIFECYCLE)


def main():
    campaign = HERE / 'discovery-campaign.json'
    if campaign.exists():
        raise ValueError('Existing discovery campaign; reconcile instead of replaying')
    LIFECYCLE.assert_ports_closed()
    module = LIFECYCLE.load('jetson-arm64')
    module.preflight()
    configuration = module.configuration()
    vm = module.ROOT / 'builds/vm'
    script = (HERE / 'guest_discover.py').read_bytes()
    report = dict(status='RUNNING', startedAt=datetime.now(timezone.utc).isoformat(),
                  guestScriptSha256=hashlib.sha256(script).hexdigest(), buildsRun=False, standAccessed=False)
    campaign.write_text(json.dumps(report, indent=2) + '\n')
    (HERE / 'discovery-guest.py.source').write_bytes(script)
    log = io.StringIO()
    process = None
    with tempfile.TemporaryDirectory(prefix='jetson-discovery-', dir=HERE.parents[2] / '.tmp') as temp:
        try:
            print('Jetson: starting retained Builder for read-only discovery', flush=True)
            with contextlib.redirect_stdout(log):
                process = module.start(configuration['builder'], vm, Path(temp))
                module.connect(configuration['builder'], vm, Path(temp), process)
            result = subprocess.run(module.ssh_args(configuration['builder'], vm) + ['python3 -B -'],
                                    input=script, capture_output=True, check=True, timeout=600)
            data = json.loads(result.stdout)
            (HERE / 'guest-discovery.json').write_text(json.dumps(data, indent=2) + '\n')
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
            (HERE / 'discovery-lifecycle.txt').write_text(log.getvalue())
            campaign.write_text(json.dumps(report, indent=2) + '\n')
    print('Jetson: discovery complete; Builder stopped', flush=True)


if __name__ == '__main__':
    main()
