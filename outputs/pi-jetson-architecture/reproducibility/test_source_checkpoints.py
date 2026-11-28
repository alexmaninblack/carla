# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Run the source archive recovery scenario using disposable Git fixtures."""

import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

import source_checkpoints as sources


class SourceRecoveryTest(unittest.TestCase):
    def setUp(self):
        scratch = Path.cwd() / '.tmp'
        scratch.mkdir(exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.repo = self.root / 'owner'
        self.repo.mkdir()
        self.git('init', '--quiet')
        self.git('config', 'user.name', 'Recovery fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        (self.repo / 'edited.txt').write_bytes(b'original\n')
        (self.repo / 'deleted.txt').write_bytes(b'remove me\n')
        (self.repo / 'script.sh').write_bytes(b'#!/bin/sh\nexit 0\n')
        (self.repo / 'link').symlink_to('edited.txt')
        self.git('add', '.')
        self.git('commit', '--quiet', '-m', 'fixture: create baseline')
        base = self.git('rev-parse', 'HEAD').decode().strip()
        (self.repo / 'edited.txt').write_bytes(b'changed\r\n')
        (self.repo / 'new.txt').write_bytes(b'new\n')
        (self.repo / 'deleted.txt').unlink()
        (self.repo / 'script.sh').chmod(0o755)
        (self.repo / 'link').unlink()
        (self.repo / 'link').symlink_to('new.txt')
        self.git('add', '-A')
        expected = self.git('write-tree').decode().strip()
        self.git('reset', '--quiet', '--mixed', 'HEAD')
        self.index_before = self.git('write-tree')
        index = self.root / 'archive.index'
        self.git('read-tree', base, index=index)
        entries = [dict(path='deleted.txt', mode='deleted')]
        for name in ('edited.txt', 'new.txt', 'script.sh', 'link'):
            path = self.repo / name
            mode = '100644'
            if path.is_symlink():
                data = os.readlink(path).encode()
                mode = '120000'
            else:
                data = path.read_bytes()
                if path.stat().st_mode & 0o111:
                    mode = '100755'
            archived = 'inventory/' + name + '.source'
            oid = self.git('hash-object', '-w', '--stdin', data=data).decode().strip()
            self.git('update-index', '--add', '--cacheinfo', '100644', oid,
                     archived, index=index)
            entries.append(dict(path=name, mode=mode, bytes=len(data),
                                sha256=sources.digest(data), archivePath=archived))
        checkpoint = dict(id='fixture', baseCommit=base, restoredTree=expected,
                          files=entries)
        data = json.dumps(dict(checkpoints=[checkpoint])).encode()
        oid = self.git('hash-object', '-w', '--stdin', data=data).decode().strip()
        self.git('update-index', '--add', '--cacheinfo', '100644', oid,
                 'inventory/manifest.json', index=index)
        tree = self.git('write-tree', index=index).decode().strip()
        commit = self.git('commit-tree', tree, '-p', base,
                          data=b'inventory: preserve fixture\n').decode().strip()
        self.git('tag', '-a', 'archive', commit, '-m', 'Fixture archive')
        self.git('update-ref', 'refs/tags/base', base)
        bundle = self.root / 'fixture.bundle'
        self.git('bundle', 'create', str(bundle), 'refs/tags/archive',
                 'refs/tags/base', '^' + base)
        raw = bundle.read_bytes()
        self.manifest = dict(owners=[dict(name='fixture',
            repositoryPath=str(self.repo), commit=commit, prerequisite=base,
            tagRef='refs/tags/archive',
            tagObject=self.git('rev-parse', 'archive').decode().strip(),
            baseRefs={'refs/tags/base': base},
            manifestPath='inventory/manifest.json', checkpoints=[checkpoint],
            bundle=dict(path=bundle.name, bytes=len(raw),
                        sha256=sources.digest(raw)))])

    def git(self, *args, **kwargs):
        return sources.git(self.repo, *args, **kwargs)

    def verify(self, manifest=None, **kwargs):
        return sources.verify(self.root, manifest or self.manifest,
                              self.root, **kwargs)

    def test_recovery_preserves_bytes_modes_deletion_and_symlink(self):
        destination = self.root / 'restored'
        result = self.verify(restore='fixture:fixture', destination=destination)
        self.assertEqual(result, dict(owners=1, worktrees=1, files=5))
        self.assertEqual((destination / 'edited.txt').read_bytes(), b'changed\r\n')
        self.assertEqual((destination / 'new.txt').read_bytes(), b'new\n')
        self.assertFalse((destination / 'deleted.txt').exists())
        self.assertTrue((destination / 'script.sh').stat().st_mode & 0o111)
        self.assertEqual(os.readlink(destination / 'link'), 'new.txt')
        self.assertEqual(self.git('write-tree'), self.index_before)
        self.assertFalse(list(self.root.glob('source-checkpoints-*')))

    def test_corrupt_bundle_is_rejected(self):
        with (self.root / 'fixture.bundle').open('ab') as stream:
            stream.write(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Bundle mismatch'):
            self.verify()

    def test_changed_integration_manifest_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest['owners'][0]['checkpoints'][0]['files'][1]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'manifests disagree'):
            self.verify(manifest)

    def test_changed_archive_ref_is_rejected(self):
        self.git('update-ref', 'refs/tags/archive', 'HEAD')
        with self.assertRaisesRegex(ValueError, 'tag object mismatch'):
            self.verify()

    def test_existing_destination_is_rejected(self):
        with self.assertRaises(FileExistsError):
            self.verify(restore='fixture:fixture', destination=self.repo)
        self.assertEqual((self.repo / 'edited.txt').read_bytes(), b'changed\r\n')

    def test_path_traversal_and_git_metadata_are_rejected(self):
        for path in ('../escape', '/absolute', '.git/config', 'a/.git/index', ''):
            with self.subTest(path=path), self.assertRaises(ValueError):
                sources.relative_path(path)

    def test_restored_tree_identity_is_checked(self):
        checkpoint = copy.deepcopy(self.manifest['owners'][0]['checkpoints'][0])
        checkpoint['restoredTree'] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'Restored source tree mismatch'):
            sources.reconstruct(self.repo, self.manifest['owners'][0]['commit'],
                                checkpoint, self.root / 'negative.index')


if __name__ == '__main__':
    unittest.main()
