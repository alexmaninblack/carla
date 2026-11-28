#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Configure the same runtime capacity for the Pi Service and Communication Managers."""

from pathlib import Path
import sys


def configure(path):
    before = "#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RUNTIMES 4"
    after = "#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RUNTIMES 5"
    text = path.read_text()
    if text.splitlines().count(before) != 1 or after in text:
        raise ValueError("Unexpected AosCore runtime capacity definition")
    path.write_text(text.replace(before, after, 1))


if __name__ == "__main__":
    configure(Path(sys.argv[1]))
