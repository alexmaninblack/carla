# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Negative controls for archived input verification."""

import hashlib
import tempfile
import unittest
from pathlib import Path

import verify_inventory as inventory


class PacketVerificationTest(unittest.TestCase):
    def test_changed_source_text_is_rejected(self):
        value = dict(text='modified', bytes=8,
                     sha256=hashlib.sha256(b'original').hexdigest())
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            inventory.verify_text(value)

    def test_corrupted_packet_is_rejected(self):
        scratch = Path.cwd() / '.tmp'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            root = Path(tmp)
            (root / 'input.txt').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                inventory.verify_files(root, [dict(path='input.txt', bytes=7,
                    sha256=hashlib.sha256(b'initial').hexdigest())])

    def test_parent_path_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Invalid packet path'):
            inventory.verify_files(Path('/unused'), [dict(path='../escape')])


if __name__ == '__main__':
    unittest.main()
