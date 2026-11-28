#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Configure the same runtime capacity for the Pi Service and Communication Managers."""

import argparse
from pathlib import Path


def configure(path, capacity=5):
    if capacity not in (5, 6):
        raise ValueError("Unsupported Pi runtime capacity")
    before = "#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RUNTIMES 4"
    after = f"#define AOS_CONFIG_TYPES_MAX_NUM_NODE_RUNTIMES {capacity}"
    text = path.read_text()
    if text.splitlines().count(before) != 1 or after in text:
        raise ValueError("Unexpected AosCore runtime capacity definition")
    path.write_text(text.replace(before, after, 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--capacity", type=int, choices=(5, 6), default=5)
    args = parser.parse_args()
    configure(args.path, args.capacity)
