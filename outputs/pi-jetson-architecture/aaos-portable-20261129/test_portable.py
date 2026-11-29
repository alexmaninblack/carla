#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Negative restore/ownership checks and the no-build query boundary."""

import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import tarfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import guest_recovery
import cache_probes
from recovery_vm import RecoveryVM
from source_guard import assert_source_disk_unused
import tool_probes


class PortableTests(unittest.TestCase):
    def test_rust_download_cache_can_have_zero_git_stores(self):
        archives = [Path('/home/builder/aaos-rpi5/downloads/rust.tar.xz')]
        expected = dict(downloadGitStores=0, rustArchives=[str(archives[0]).lstrip('/')])
        cache_probes.validate_download_layout([], archives, expected)
        with self.assertRaises(ValueError):
            cache_probes.validate_download_layout([], [], expected)
        with self.assertRaises(ValueError):
            cache_probes.validate_download_layout([Path('unexpected.git')], archives, expected)

    def test_unsafe_member_names_are_rejected(self):
        for value in ['', '.', '..', '/etc/shadow', 'usr/../../etc/passwd', 'usr//bin/x', 'a\0b']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                guest_recovery.safe_path(value)

    def test_payload_and_hardlink_relationship_both_must_match(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(guest_recovery, 'ROOT', Path(tmp)):
            root = Path(tmp)
            first, second = root / 'first', root / 'second'
            first.write_bytes(b'sealed AAOS input\n')
            os.link(first, second)
            meta = first.stat()
            row = dict(mode=oct(meta.st_mode & 0o7777), uid=meta.st_uid, gid=meta.st_gid,
                bytes=meta.st_size, mtimeNs=meta.st_mtime_ns, xattrs={}, sha256=hashlib.sha256(first.read_bytes()).hexdigest())
            rows = [dict(row, path='first', kind='file'), dict(row, path='second', kind='hardlink', target='first')]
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
            first.write_bytes(b'corrupt AAOS input\n')
            with self.assertRaises(ValueError):
                guest_recovery.verify_group(group)

    def test_active_original_endpoint_prevents_allocation(self):
        with tempfile.TemporaryDirectory() as tmp, patch('recovery_vm.port_closed', return_value=False):
            vm = RecoveryVM(Path(tmp), Path(tmp), {})
            with self.assertRaises(RuntimeError):
                vm.start()
            self.assertFalse(vm.disk.exists())
            self.assertFalse(vm.key.exists())

    def test_original_disk_can_be_absent_but_cannot_be_live(self):
        with tempfile.TemporaryDirectory() as tmp, patch('source_guard.subprocess.run') as run:
            p = Path(tmp) / 'original.qcow2'
            self.assertFalse(assert_source_disk_unused(p)['pathPresent'])
            run.assert_not_called()
            p.write_bytes(b'owned unit fixture')
            run.return_value.returncode, run.return_value.stdout, run.return_value.stderr = 1, b'', b''
            self.assertEqual(assert_source_disk_unused(p)['openHandles'], 0)
            run.return_value.returncode, run.return_value.stdout = 0, b'owner'
            with self.assertRaises(RuntimeError):
                assert_source_disk_unused(p)

    def test_tool_queries_cannot_schedule_build_or_fetch_work(self):
        class Result:
            returncode, stdout, stderr = 0, '', ''
        with patch('tool_probes.Path.exists', return_value=True), \
                patch('tool_probes.subprocess.run', return_value=Result()) as run, \
                patch('sys.stdout', new_callable=io.StringIO) as out:
            tool_probes.main()
        data = json.loads(out.getvalue())
        self.assertEqual(len(data['commands']), 41)
        for call in run.call_args_list:
            command, env = call.args[0], call.kwargs['env']
            self.assertNotIn('LD_LIBRARY_PATH', env)
            self.assertEqual(env['GOPROXY'], 'off')
            self.assertFalse(any('soong_ui' in p or 'envsetup.sh' in p for p in command))
            if Path(command[0]).name in ['ninja', 'make', 'cmake', 'clang', 'clang++', 'cargo']:
                self.assertEqual(command[1:], ['--version'])
            self.assertFalse(any(p.endswith(('.c', '.cpp', '.rs', '.java')) for p in command))

    def test_synthetic_parents_keep_owner_permissions_without_escaping_home(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(guest_recovery, 'ROOT', Path(tmp)):
            p = Path(tmp) / 'home/builder/.cache'
            p.mkdir(parents=True)
            meta = p.stat()
            record = dict(path='home/builder/.cache', mode='0o750', uid=meta.st_uid, gid=meta.st_gid)
            guest_recovery.apply_parent_metadata([record])
            self.assertEqual(p.stat().st_mode & 0o777, 0o750)
            with self.assertRaises(ValueError):
                guest_recovery.apply_parent_metadata([dict(record, path='etc')])

    def test_corrupt_vendor_package_is_rejected_before_metadata_execution(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(guest_recovery, 'CONTROL', Path(tmp)), \
                patch('guest_recovery.subprocess.check_output') as query:
            (Path(tmp) / 'public-runtime.deb').write_bytes(b'corrupt public package fixture')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                guest_recovery.provision_public_runtime(dict(packageArchive=dict(sha256='0' * 64)))
            query.assert_not_called()

    def test_vendor_runtime_extract_is_scoped_and_repeat_is_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            control, root = Path(tmp) / 'control', Path(tmp) / 'profile'
            control.mkdir()
            relative = 'usr/lib/aarch64-linux-gnu/libgnutls.so.30.31.0'
            target = root / relative
            target.parent.mkdir(parents=True)
            package = control / 'public-runtime.deb'
            package.write_bytes(b'owned public package fixture')
            record = dict(path=relative, package='libgnutls30:arm64', version='1.0', publishedPackageFileMd5='b' * 32)
            plan = dict(files=[record], packageArchive=dict(sha256=hashlib.sha256(package.read_bytes()).hexdigest()))
            def archive(path, payload):
                stream = io.BytesIO()
                with tarfile.open(fileobj=stream, mode='w') as tar:
                    member = tarfile.TarInfo('./' + path)
                    member.uid, member.gid, member.mode, member.size = os.getuid(), os.getgid(), 0o644, len(payload)
                    tar.addfile(member, io.BytesIO(payload))
                return stream.getvalue()
            metadata = archive('md5sums', (record['publishedPackageFileMd5'] + '  ' + relative + '\n').encode())
            files = archive(relative, b'public runtime fixture')
            def child(command, **kwargs):
                raw = metadata if '--ctrl-tarfile' in command else files
                return SimpleNamespace(stdout=io.BytesIO(raw), wait=lambda: 0)
            def query(command, **kwargs):
                return dict(Package='libgnutls30', Version='1.0', Architecture='arm64')[command[-1]] + '\n'
            with patch.object(guest_recovery, 'CONTROL', control), patch.object(guest_recovery, 'ROOT', root), \
                    patch('guest_recovery.subprocess.Popen', side_effect=child), \
                    patch('guest_recovery.subprocess.check_output', side_effect=query):
                self.assertTrue(guest_recovery.provision_public_runtime(plan)[0]['sameBytesVerified'])
                self.assertTrue(guest_recovery.provision_public_runtime(plan)[0]['sameBytesVerified'])
                target.write_bytes(b'changed runtime')
                with self.assertRaisesRegex(ValueError, 'Previously provisioned'):
                    guest_recovery.provision_public_runtime(plan)


if __name__ == '__main__':
    unittest.main()
