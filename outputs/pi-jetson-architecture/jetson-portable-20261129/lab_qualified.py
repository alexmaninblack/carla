#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Dispatch Lab qualify with an isolated, task-owned qualification directory."""

from pathlib import Path
import sys


def main():
    tools = Path('/Volumes/SDV-Lab/sdv-carplay/tools/lab')
    sys.path.insert(0, str(tools))
    import client_common
    import lab_client

    owner = Path(__file__).resolve().parents[3] / '.tmp/jetson-portable-qualification-20261129'
    owner.mkdir(mode=0o700, exist_ok=True)
    if owner.resolve() != owner:
        raise RuntimeError('Qualification owner is symlinked')
    (owner / '.local').mkdir(mode=0o700, exist_ok=True)
    # Only the in-process qualification output owner changes. The existing
    # volume preflight remains active; no backend RPC/start function is called.
    client_common.REPO = owner
    sys.argv = ['lab', 'qualify', '--', *sys.argv[1:]]
    lab_client.main()


if __name__ == '__main__':
    main()
