#!/usr/bin/env python3
"""Observe native BitBake UI events; execute the original BitBake entry point."""
import json
import logging
import os
from pathlib import Path
import runpy
import shutil
import sys
import time

workspace = Path(sys.argv.pop(1)).resolve()
destination = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(workspace / 'bitbake/lib'))
import bb.build
import bb.event
import bb.runqueue
import bb.ui.knotty as knotty

state = dict(started_at=time.time(), updated_at=time.time(), phase='Loading metadata',
             completed=0, total=0, skipped=0, failed=0, tasks=[], errors=[])
running = {}
last_save = 0

def save(force=False):
    global last_save
    now = time.time()
    if not force and now - last_save < 0.5:
        return
    last_save = now
    state['updated_at'] = now
    state['tasks'] = list(running.values())
    state['free_gib'] = round(shutil.disk_usage(workspace).free / 1024**3, 1)
    temporary = destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(state) + '\n')
    temporary.replace(destination)

def observe(event):
    if isinstance(event, (bb.event.ParseProgress, bb.event.CacheLoadProgress)):
        state['phase'] = 'Parsing recipes' if isinstance(event, bb.event.ParseProgress) else 'Loading recipe cache'
        state['metadata'] = dict(current=event.current, total=event.total)
    elif isinstance(event, bb.event.ParseCompleted):
        state['phase'] = 'Resolving dependencies'
    if isinstance(event, bb.runqueue.runQueueEvent):
        stats = event.stats
        state.update(completed=stats.completed, total=stats.total,
                     skipped=stats.skipped, failed=stats.failed, phase='Building')
        # This event precedes the corresponding statistics increment in BitBake.
        if isinstance(event, bb.runqueue.runQueueTaskSkipped):
            state['completed'] += 1
            state['skipped'] += 1
    if isinstance(event, bb.build.TaskStarted):
        running[event.pid] = dict(name=f'{event._package}: {event.taskname}',
                                 started_at=event.time, progress=None, rate=None)
    elif isinstance(event, (bb.build.TaskSucceeded, bb.build.TaskFailed, bb.build.TaskFailedSilent)):
        running.pop(event.pid, None)
    elif isinstance(event, bb.build.TaskProgress) and event.pid in running:
        running[event.pid].update(progress=event.progress, rate=event.rate)
    elif isinstance(event, logging.LogRecord) and event.levelno >= logging.ERROR:
        state['errors'] = (state['errors'] + [event.getMessage()])[-8:]
    save()

class ObservedEvents:
    def __init__(self, delegate):
        self.delegate = delegate
    def __getattr__(self, name):
        return getattr(self.delegate, name)
    def waitEvent(self, delay):
        event = self.delegate.waitEvent(delay)
        observe(event)
        return event

original_main = knotty.main
def observed_main(server, event_handler, params, *args, **kwargs):
    return original_main(server, ObservedEvents(event_handler), params, *args, **kwargs)

knotty._evt_list.extend(['bb.runqueue.runQueueTaskCompleted', 'bb.runqueue.runQueueTaskSkipped'])
knotty.main = observed_main
sys.argv[0] = str(workspace / 'bitbake/bin/bitbake')
save(True)
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
except SystemExit as exc:
    state['exit_code'] = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    state['phase'] = 'BitBake succeeded' if state['exit_code'] == 0 else 'BitBake failed'
    save(True)
    raise
