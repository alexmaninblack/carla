#!/usr/bin/env python3
"""Measured checksum progress and safe installer activity summaries. Stdlib only."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time


def hash_file(path, label, terminal=None):
    terminal = sys.stderr.isatty() if terminal is None else terminal == 'yes'
    started = last = time.monotonic()
    read = 0
    digest = hashlib.sha256()
    with open(path, 'rb') as source:
        before = os.fstat(source.fileno())
        total = before.st_size

        def display(final=False):
            elapsed = max(time.monotonic() - started, 0.001)
            percent = int(100 * read / total) if total else 100
            filled = percent * 20 // 100
            message = (f'[{"=" * filled}{"-" * (20-filled)}] {percent:3d}% '
                       f'{label}: {read / 1048576:.1f}/{total / 1048576:.1f} MiB '
                       f'({read / 1048576 / elapsed:.1f} MiB/s)')
            if terminal:
                try:
                    width = os.get_terminal_size(sys.stderr.fileno()).columns or 80
                except OSError:
                    width = 80
                sys.stderr.write('\r\x1b[2K' + message[:max(20, width-1)] + ('\n' if final else ''))
            else:
                sys.stderr.write(message + '\n')
            sys.stderr.flush()

        display()
        while True:
            block = source.read(4 * 1024 * 1024)
            if not block:
                break
            digest.update(block)
            read += len(block)
            now = time.monotonic()
            if now - last >= (0.25 if terminal else 10):
                display()
                last = now
        after = os.fstat(source.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns) or read != total:
            raise RuntimeError('The file changed while computing its checksum')
        display(final=True)
    print(digest.hexdigest())


def activity(path):
    try:
        with open(path, 'rb') as log:
            log.seek(max(0, os.fstat(log.fileno()).st_size - 131072))
            lines = log.read().decode(errors='replace').splitlines()
        for line in reversed(lines):
            if 'RENESAS_ACTIVITY ' not in line:
                continue
            data = json.loads(line.split('RENESAS_ACTIVITY ', 1)[1])
            age = max(0, int(time.time() - float(data['time'])))
            changed = max(0, int(time.time() - float(data['changed'])))
            package = data['package']
            if not re.fullmatch(r'[a-z0-9+.:_-]*', package):
                continue
            action = data['action']
            if action not in ('waiting', 'install', 'upgrade', 'configure', 'status installed'):
                continue
            if age > 30:
                return f'package observer silent for {age}s; inspect log'
            if package:
                action = 'installed' if action == 'status installed' else action
                return f'{int(data["completed"])} configured; last change {changed}s ago; {action} {package}'
            return 'waiting for package activity; no percentage available'
        age = max(0, int(time.time() - Path(path).stat().st_mtime))
        return f'last console output {age}s ago; no percentage available'
    except (OSError, ValueError, KeyError, TypeError):
        return 'waiting for installer activity; no percentage available'


if __name__ == '__main__':
    try:
        if sys.argv[1] == 'hash':
            hash_file(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
        elif sys.argv[1] == 'activity':
            print(activity(sys.argv[2]))
        else:
            raise ValueError('Unknown progress operation')
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Progress error: {exc}', file=sys.stderr)
        sys.exit(1)
