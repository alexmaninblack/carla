#!/usr/bin/env python3
"""Read a detached build's log and measured progress without controlling it."""
import json
from pathlib import Path
import sys
import time

run = Path(sys.argv[1])
offset = 0
last_progress = None
while True:
    log = run / 'output.log'
    if log.exists():
        with log.open('rb') as stream:
            stream.seek(offset)
            chunk = stream.read()
            offset = stream.tell()
        if chunk:
            sys.stdout.buffer.write(chunk)
            if not chunk.endswith(b'\n'):
                sys.stdout.buffer.write(b'\n')
            sys.stdout.buffer.flush()
    progress = run / 'progress.json'
    if progress.exists():
        data = progress.read_text().strip()
        if data != last_progress:
            print('@@RENESAS_PROGRESS ' + data, flush=True)
            last_progress = data
    result = run / 'result.json'
    if result.exists():
        value = json.loads(result.read_text())
        print(f"Build worker exit code: {value['exit_code']}", flush=True)
        sys.exit(value['exit_code'])
    time.sleep(1)
