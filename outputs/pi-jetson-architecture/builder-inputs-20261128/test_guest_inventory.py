# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Local fixtures for the read-only Builder collector."""
from pathlib import Path
import tempfile
import unittest
import os

import guest_inventory as inventory


class CollectorTest(unittest.TestCase):
    def setUp(self):
        self.scratch = Path.cwd() / '.tmp'
        self.scratch.mkdir(exist_ok=True)

    def test_preserved_text_keeps_original_line_endings(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            path = Path(tmp) / 'input.conf'
            path.write_bytes(b'fixture\r\n')
            value = inventory.preserved_source(path)
            self.assertEqual(value['text'].encode(), b'fixture\r\n')
            self.assertIn('sha256', value)

    def test_source_link_and_key_contents_are_not_read(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            root = Path(tmp)
            key = root / 'fixture.key'
            key.write_text('fixture only')
            link = root / 'source-link'
            link.symlink_to(key.name)
            self.assertEqual(inventory.preserved_source(link)['symlink'], key.name)
            self.assertNotIn('text', inventory.preserved_source(link))
            self.assertNotIn('sha256', inventory.preserved_source(key))

    def test_unreadable_directory_is_reported_without_aborting(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            path = Path(tmp) / 'protected'
            path.mkdir()
            path.chmod(0)
            try:
                if os.access(path, os.R_OK | os.X_OK):
                    self.skipTest('Test identity can bypass mode restrictions')
                result = inventory.scan([tmp])
                self.assertEqual(result['unreadableDirectories'], [str(path)])
            finally:
                path.chmod(0o700)

    def test_sensitive_metadata_is_not_hashed_or_copied(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            path = Path(tmp) / 'local.conf'
            path.write_text('client_secret = fixture\n')
            result = inventory.file_info(path, content=True)
            self.assertNotIn('sha256', result)
            self.assertNotIn('text', result)

    def test_url_credentials_and_query_are_removed(self):
        self.assertEqual(inventory.safe_url('https://user:fixture@example.invalid/repo?token=fixture'),
                         'https://example.invalid/repo')

    def test_scan_does_not_descend_into_caches_or_read_models(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            root = Path(tmp)
            (root / 'downloads').mkdir()
            (root / 'downloads' / 'source-lock.json').write_text('{}')
            (root / 'local.conf').write_text('BB_NO_NETWORK = "1"\n')
            (root / 'model.onnx').write_bytes(b'fixture model')
            before = sorted(str(p.relative_to(root)) for p in root.rglob('*'))
            result = inventory.scan([tmp])
            self.assertEqual(len(result['metadataFiles']), 1)
            self.assertEqual(len(result['caches']), 1)
            self.assertEqual(result['retainedArtifacts'][0]['verification'], 'stat only')
            self.assertNotIn('sha256', result['retainedArtifacts'][0])
            self.assertEqual(before, sorted(str(p.relative_to(root)) for p in root.rglob('*')))


if __name__ == '__main__':
    unittest.main()
