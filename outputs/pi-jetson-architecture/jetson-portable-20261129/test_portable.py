#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Negative restoration checks; no compilation, VM or external-state changes."""

import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import guest_recovery
import cache_probes
import qualified_tool_probes
from recovery_vm import RecoveryVM
from source_guard import assert_source_disk_unused


class RestorationTests(unittest.TestCase):
    def test_escaping_or_ambiguous_member_paths_are_rejected(self):
        for value in ['', '.', '..', '/etc/shadow', 'usr/../../etc/passwd', 'usr//bin/x', 'usr/./bin/x', 'a\0b']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                guest_recovery.safe_path(value)

    def test_bytes_and_hardlink_identity_are_both_required(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(guest_recovery, 'ROOT', Path(temp)):
            root = Path(temp)
            first, second = root / 'first', root / 'second'
            first.write_bytes(b'sealed compiler input\n')
            os.link(first, second)
            meta = first.stat()
            base = dict(mode=oct(meta.st_mode & 0o7777), uid=meta.st_uid, gid=meta.st_gid,
                        bytes=meta.st_size, mtimeNs=meta.st_mtime_ns, xattrs={},
                        sha256=hashlib.sha256(first.read_bytes()).hexdigest())
            rows = [dict(base, path='first', kind='file'),
                    dict(base, path='second', kind='hardlink', target='first')]
            manifest = root / 'members.gz'
            with gzip.open(manifest, 'wt') as out:
                out.writelines(json.dumps(r) + '\n' for r in rows)
            group = dict(name='test', manifestPath=str(manifest), nodes=2)
            self.assertTrue(guest_recovery.verify_group(group)['byteDigestsVerified'])
            second.unlink()
            second.write_bytes(first.read_bytes())
            second.chmod(meta.st_mode & 0o7777)
            with self.assertRaisesRegex(ValueError, 'hardlink relationship'):
                guest_recovery.verify_group(group)
            first.write_bytes(b'mutated compiler data\n')
            with self.assertRaisesRegex(ValueError, 'digest mismatch|type/size mismatch'):
                guest_recovery.verify_group(group)

    def test_recovery_refuses_active_source_endpoint_before_allocating(self):
        with tempfile.TemporaryDirectory() as temp, patch('recovery_vm.port_closed', return_value=False):
            vm = RecoveryVM(Path(temp), Path(temp), {})
            with self.assertRaisesRegex(RuntimeError, 'endpoint is active'):
                vm.start()
            self.assertFalse(vm.disk.exists())
            self.assertFalse(vm.key.exists())

    def test_ubuntu_loader_never_inherits_the_yocto_library_profile(self):
        class Result:
            returncode, stdout, stderr = 0, '', ''

        cross = qualified_tool_probes.ROOT + '/sysroots-components/aarch64/gcc-cross-aarch64/usr/bin/aarch64/gcc'
        with patch('qualified_tool_probes.glob.glob', return_value=[cross]), \
                patch('qualified_tool_probes.subprocess.run', return_value=Result()) as run, \
                patch('sys.stdout', new_callable=io.StringIO):
            qualified_tool_probes.main()
        host_count = yocto_count = 0
        for call in run.call_args_list:
            command, env = call.args[0], call.kwargs['env']
            if command[0].startswith(qualified_tool_probes.ROOT):
                self.assertIn('sysroots-uninative', env['LD_LIBRARY_PATH'])
                yocto_count += 1
            else:
                self.assertNotIn('LD_LIBRARY_PATH', env)
                host_count += 1
        self.assertGreater(host_count, 0)
        self.assertGreater(yocto_count, 0)

    def test_git_metadata_exception_does_not_hide_other_objects_or_rules(self):
        path = Path('github.com.pocoproject.poco.git')
        known = 'warning in commit 381ac1d9a82c9682a5046dd51802a687a81ace91: badTimezone: bad time zone'
        self.assertEqual(len(cache_probes.validate_metadata_diagnostics(path, known)), 1)
        for changed in [known.replace('381ac1', '481ac1'), known.replace('badTimezone', 'missingTree')]:
            with self.assertRaises(ValueError):
                cache_probes.validate_metadata_diagnostics(path, changed)
        self.assertEqual(len(cache_probes.validate_metadata_diagnostics(Path('another.git'), known)), 1)
        with self.assertRaises(ValueError):
            cache_probes.validate_metadata_diagnostics(Path('another.git'), known.replace('warning', 'error'))

    def test_absent_builder_disk_is_not_required_and_live_handles_are_refused(self):
        with tempfile.TemporaryDirectory() as temp, patch('source_guard.subprocess.run') as run:
            path = Path(temp) / 'source.qcow2'
            self.assertFalse(assert_source_disk_unused(path)['pathPresent'])
            run.assert_not_called()
            path.write_bytes(b'owned test fixture')
            run.return_value.returncode = 1
            run.return_value.stdout = run.return_value.stderr = b''
            self.assertEqual(assert_source_disk_unused(path)['openHandles'], 0)
            run.return_value.returncode = 0
            run.return_value.stdout = b'test owner'
            with self.assertRaises(RuntimeError):
                assert_source_disk_unused(path)


if __name__ == '__main__':
    unittest.main()
