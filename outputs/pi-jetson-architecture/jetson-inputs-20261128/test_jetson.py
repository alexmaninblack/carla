# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Guard archive restoration and authentic source-tree reconstruction."""

import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

from verify_jetson import git_tree, oid, relative, source_tree, verify_fetch_archive


class GitTreeTest(unittest.TestCase):
    def test_recursive_order_modes_and_gitlinks_match_git(self):
        with tempfile.TemporaryDirectory(prefix='jetson-tree-test-') as temp:
            subprocess.run(['git', 'init', '--bare', '--quiet', temp], check=True)
            def git(*args, raw=None):
                return subprocess.check_output(['git', '-C', temp, *args], input=raw).decode().strip()
            blob = git('hash-object', '-w', '--stdin', raw=b'content\n')
            child = git('mktree', raw=f'100755 blob {blob}\trun\n'.encode())
            root = git('mktree', '--missing', raw=(f'100644 blob {blob}\ta.b\n'
                f'040000 tree {child}\ta\n120000 blob {blob}\tlink\n160000 commit {"1" * 40}\tmodule\n').encode())
            entries = {'a.b': ('100644', blob), 'a/run': ('100755', blob),
                       'link': ('120000', blob), 'module': ('160000', '1' * 40)}
            self.assertEqual(git_tree(entries), root)

    def test_file_directory_collision_is_rejected(self):
        with self.assertRaises(ValueError):
            git_tree({'a': ('100644', '1' * 40), 'a/b': ('100644', '2' * 40)})

    def test_unsafe_archive_names_are_rejected(self):
        for path in ('../escape', '/absolute', '.git/config', 'a/../b', './name'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                relative(path)


class SourceArchiveTest(unittest.TestCase):
    def record(self, directory, contents, canonical=None, annotated=False):
        path = directory / 'source.tar.gz'
        entries = {}
        with tarfile.open(path, 'w:gz') as archive:
            for name, raw in contents.items():
                member = tarfile.TarInfo(name)
                member.size = len(raw)
                member.mode = 0o644
                archive.addfile(member, io.BytesIO(raw))
                entries[name] = ('100644', oid('blob', (canonical or contents)[name]))
        tree = git_tree(entries)
        commit = f'tree {tree}\nauthor Test <test@example.invalid> 0 +0000\n\nSynthetic fixture\n'
        head = oid('commit', commit.encode())
        record = dict(name='synthetic-test-source', external=dict(path=str(path)), tree=tree,
                      head=head, commitObject=commit, gitlinks=[])
        if annotated:
            tag = f'object {head}\ntype commit\ntag fixture\n\nSynthetic annotated fixture\n'
            record.update(head=oid('tag', tag.encode()), requestedObject=tag,
                          requestedObjectType='tag', resolvedCommit=head)
        return record

    def test_plain_source_and_annotated_revision_are_verified(self):
        with tempfile.TemporaryDirectory(prefix='jetson-source-test-') as temp:
            record = self.record(Path(temp), {'file': b'unchanged\n'}, annotated=True)
            self.assertEqual(source_tree(record), 1)

    def test_git_checkout_crlf_conversion_is_reversed_and_root_verified(self):
        with tempfile.TemporaryDirectory(prefix='jetson-source-test-') as temp:
            contents = {'.gitattributes': b'*.sln text eol=crlf\n', 'project.sln': b'a\r\nb\r\n'}
            canonical = dict(contents, **{'project.sln': b'a\nb\n'})
            record = self.record(Path(temp), contents, canonical=canonical)
            transformations = []
            self.assertEqual(source_tree(record, transformations), 2)
            self.assertEqual(transformations[0]['checkoutConversionsReversed'], ['project.sln'])

    def test_changed_payload_does_not_pass_an_authentic_root(self):
        with tempfile.TemporaryDirectory(prefix='jetson-source-test-') as temp:
            record = self.record(Path(temp), {'file': b'altered\n'}, canonical={'file': b'original\n'})
            with self.assertRaises(ValueError):
                source_tree(record)


class FetchArchiveTest(unittest.TestCase):
    def record(self, directory, *, name='cache/input', raw=b'input', link=False):
        path = directory / 'fetch.tar'
        with tarfile.open(path, 'w:') as archive:
            member = tarfile.TarInfo(name)
            member.mode = 0o664
            if link:
                member.type = tarfile.SYMTYPE
                member.linkname = '/outside'
                archive.addfile(member)
            else:
                member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))
        return dict(external=dict(path=str(path)), members=[dict(path=name, bytes=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest(), mode='0o664')])

    def test_restore_preserves_payload_and_permissions(self):
        with tempfile.TemporaryDirectory(prefix='jetson-fetch-test-') as temp:
            root = Path(temp)
            self.assertEqual(verify_fetch_archive(self.record(root), root / 'restored'), 1)
            self.assertEqual((root / 'restored/cache/input').read_bytes(), b'input')
            self.assertEqual((root / 'restored/cache/input').stat().st_mode & 0o777, 0o664)

    def test_traversal_symlink_and_corruption_fail_before_restore(self):
        for kwargs in (dict(name='../escape'), dict(link=True), dict(raw=b'altered')):
            with self.subTest(kwargs=kwargs), tempfile.TemporaryDirectory(prefix='jetson-fetch-test-') as temp:
                root = Path(temp)
                record = self.record(root, **kwargs)
                if 'raw' in kwargs:
                    record['members'][0]['sha256'] = hashlib.sha256(b'original').hexdigest()
                with self.assertRaises(ValueError):
                    verify_fetch_archive(record, root / 'restored')
                self.assertFalse((root / 'restored').exists())

    def test_existing_restore_destination_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix='jetson-fetch-test-') as temp:
            root = Path(temp)
            existing = root / 'existing'
            existing.mkdir()
            (existing / 'sentinel').write_text('preserve')
            with self.assertRaises(ValueError):
                verify_fetch_archive(self.record(root), existing)
            self.assertEqual((existing / 'sentinel').read_text(), 'preserve')


if __name__ == '__main__':
    unittest.main()
