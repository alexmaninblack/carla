# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Regression controls for status paths, safe restoration and source replay."""
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from guest_bindings import parse_status
from source_binding import GitStore, captured_entries, checked_archive, sha256


class StatusTest(unittest.TestCase):
    def test_first_unstaged_path_keeps_its_initial_character(self):
        self.assertEqual(parse_status(b' M Image\0 M modules/test.ko\0')[0],
                         dict(status=' M', path='Image'))

    def test_spaces_newlines_and_leading_spaces_are_path_bytes(self):
        self.assertEqual(parse_status(b'??  file with\nnewline\0')[0]['path'],
                         ' file with\nnewline')

    def test_rename_order_is_destination_then_source(self):
        self.assertEqual(parse_status(b'R  target\0original\0')[0],
                         dict(status='R ', path='target', previousPath='original'))

    def test_truncated_records_are_rejected(self):
        for raw in (b' M Image', b'R  target\0', b'M Image\0'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_status(raw)


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='input-archive-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def archive(self, name='dir/input', raw=b'approved input', mode=0o664, symlink=False):
        path = self.root / 'input.tar.gz'
        with tarfile.open(path, 'w:gz') as archive:
            member = tarfile.TarInfo(name)
            member.mode = mode
            if symlink:
                member.type = tarfile.SYMTYPE
                member.linkname = '/outside'
                archive.addfile(member)
            else:
                member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))
        return path

    def record(self, path='dir/input', raw=b'approved input', mode=0o664):
        return dict(path=path, bytes=len(raw), sha256=sha256(raw), mode=oct(mode))

    def test_restore_checks_content_and_preserves_exact_permissions(self):
        target = self.root / 'restore'
        self.assertEqual(checked_archive(self.archive(), [self.record()], target), 1)
        self.assertEqual((target / 'dir/input').read_bytes(), b'approved input')
        self.assertEqual((target / 'dir/input').stat().st_mode & 0o777, 0o664)

    def test_corruption_is_rejected_before_destination_creation(self):
        target = self.root / 'restore'
        with self.assertRaises(ValueError):
            checked_archive(self.archive(raw=b'altered input!'), [self.record()], target)
        self.assertFalse(target.exists())

    def test_links_and_permission_mismatch_are_rejected(self):
        for arguments in (dict(symlink=True), dict(mode=0o777)):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                checked_archive(self.archive(**arguments), [self.record()])

    def test_traversal_and_unexpected_members_are_rejected(self):
        for name in ('../escape', '/absolute', 'other'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                checked_archive(self.archive(name=name), [self.record()])
        with self.assertRaises(ValueError):
            checked_archive(self.archive(name='../escape'), [self.record(path='../escape')])

    def test_existing_destination_is_preserved(self):
        target = self.root / 'existing'
        target.mkdir()
        sentinel = target / 'owned'
        sentinel.write_text('preserve')
        with self.assertRaises(ValueError):
            checked_archive(self.archive(), [self.record()], target)
        self.assertEqual(sentinel.read_text(), 'preserve')


class SourceReplayTest(unittest.TestCase):
    def test_patch_round_trip_preserves_links_executability_and_deletions(self):
        with tempfile.TemporaryDirectory(prefix='input-tree-test-') as temp:
            store = GitStore(Path(temp) / 'source.git')
            before = store.tree(store.empty, {'old': ('100644', b'remove'),
                                              'file': ('100644', b'before\n')})
            entries = {'file': ('100755', b'after\n'), 'link': ('120000', b'file')}
            after = store.tree(before, entries, deleted=['old'])
            self.assertEqual(store.replay(before, store.patch(before, after)), after)
            store.verify_entries(after, entries)
            self.assertNotIn(b'\told\0', store.command('ls-tree', '-r', '-z', after))

    def test_unsupported_overlay_semantics_fail_closed(self):
        for node in (dict(whiteout=True), dict(xattrs={'trusted.overlay.opaque': '79'}),
                     dict(xattrs={'trusted.overlay.metacopy': '79'})):
            node.update(path='/retained/upper/input', relativePath='input')
            with self.subTest(node=node), self.assertRaises(ValueError):
                captured_entries(dict(nodes=[node]))

    def test_altered_capture_is_rejected(self):
        node = dict(path='/retained/upper/input', relativePath='input', text='changed',
                    bytes=7, mode='0o664', sha256=sha256(b'original'))
        with self.assertRaises(ValueError):
            captured_entries(dict(nodes=[node]))


if __name__ == '__main__':
    unittest.main()
