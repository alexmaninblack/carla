#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Admit an absent source disk, while refusing an active retained Builder."""

from pathlib import Path
import subprocess


def assert_source_disk_unused(value):
    path = Path(value)
    if path.is_symlink():
        raise RuntimeError('Original Builder disk hint is symlinked')
    if not path.exists():
        return dict(pathPresent=False, openHandles=0)
    if not path.is_file():
        raise RuntimeError('Original Builder disk hint is not a regular file')
    result = subprocess.run(['/usr/sbin/lsof', '-nP', '--', str(path)],
                            capture_output=True, check=False, timeout=30)
    if result.returncode != 1 or result.stdout or result.stderr:
        raise RuntimeError('Original Builder disk has a live handle or unresolved ownership')
    return dict(pathPresent=True, openHandles=0)
