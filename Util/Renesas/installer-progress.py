#!/usr/bin/env python3
"""Read-only package telemetry for the live Ubuntu installer, via its serial port.

Only known package actions/names and counts are emitted, never arbitrary log text.
No percentage is inferred from time, log length or a guessed package total.
"""
import json
from pathlib import Path
import re
import sys
import time


def monitor(console):
    paths = [Path('/target/var/log/dpkg.log')]
    offsets = {}
    completed = set()
    started = time.time()
    action, package, changed = 'waiting', '', started
    while True:
        for path in paths:
            try:
                size = path.stat().st_size
                offset = offsets.get(path, 0)
                if size < offset:
                    offset = 0
                with path.open() as log:
                    log.seek(offset)
                    for line in iter(log.readline, ''):
                        match = re.match(r'^\S+ \S+ (install|upgrade|configure|status installed) ([a-z0-9][a-z0-9+.:_-]*) ', line)
                        if match:
                            try:
                                event_time = time.mktime(time.strptime(line[:19], '%Y-%m-%d %H:%M:%S'))
                            except ValueError:
                                continue
                            # Ignore historical dpkg logs copied from the ISO.
                            if event_time < started - 1:
                                continue
                            action, package = match.groups()
                            changed = event_time
                            if action == 'status installed':
                                completed.add(package)
                    offsets[path] = log.tell()
            except OSError:
                continue
        # A heartbeat proves the observer is alive, not that installation advanced.
        record = dict(time=time.time(), changed=changed, action=action,
                      package=package, completed=len(completed))
        try:
            with open(console, 'w') as output:
                output.write('RENESAS_ACTIVITY ' + json.dumps(record) + '\n')
        except OSError:
            pass
        time.sleep(5)


if __name__ == '__main__':
    monitor(sys.argv[1])
