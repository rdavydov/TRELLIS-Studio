"""Contract checks for Pixal3D Linux staging without models or readiness."""
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pixal3d_setup as setup


class LinuxStaging(TestCase):
    def setUp(self):
        data = self.enterContext(TemporaryDirectory())
        self.root = Path(data)
        self.runtime = self.root / 'pixal-test'
        self.uv = self.root / '.tools' / 'uv' / 'uv'
        self.uv.parent.mkdir(parents=True)
        self.uv.touch()
        self.enterContext(patch.multiple(setup, ROOT=self.root, RUNTIME=self.runtime))
        self.enterContext(patch.object(setup.sys, 'platform', 'linux'))
        self.enterContext(patch.object(setup.sys, 'version_info', (3, 11, 18)))
        self.enterContext(patch.object(setup.platform, 'machine', return_value='x86_64'))

    def test_only_stages_source_and_dependencies(self):
        with patch.object(setup, 'install_source') as source, patch.object(setup, 'install_dependencies') as deps:
            setup.prepare_linux_runtime({}, self.root)
            source.assert_called_once_with({}, self.root, False)
            deps.assert_called_once_with(self.root, linux=True)
        self.assertEqual(list(self.runtime.iterdir()), [])

    def test_refuses_to_change_an_installed_runtime(self):
        self.runtime.mkdir()
        (self.runtime / 'verified.json').write_text('{}')
        with patch.object(setup, 'install_source') as source:
            with self.assertRaisesRegex(RuntimeError, 'receipt was preserved'):
                setup.prepare_linux_runtime({})
            source.assert_not_called()

    def test_linux_wheels_are_hash_required_and_staged_atomically(self):
        self.runtime.mkdir()
        def install(command, **kwargs):
            self.assertEqual(Path(command[0]), self.uv)
            self.assertIn('--require-hashes', command)
            self.assertIn('--no-config', command)
            self.assertEqual(Path(command[-1]), setup.LINUX_LOCKFILE)
            self.assertFalse((self.runtime / 'deps').exists())
            Path(command[command.index('--target') + 1]).mkdir()
        with patch.object(setup.subprocess, 'run', side_effect=install) as run:
            setup.install_dependencies(None, linux=True)
            setup.install_dependencies(None, linux=True)
            self.assertEqual(run.call_count, 1)
        marker = self.runtime / 'deps/.studio-pixal3d-deps.json'
        self.assertEqual(json.loads(marker.read_text()), {
            'sha256': hashlib.sha256(setup.LINUX_LOCKFILE.read_bytes()).hexdigest()})

    def test_lock_uses_exact_artifacts_and_preserves_package_set(self):
        rows = [line for line in setup.LINUX_LOCKFILE.read_text().splitlines() if not line.startswith('#')]
        names = {name.lower() for name in re.findall(r'^([\w.-]+)==', setup.LOCKFILE.read_text(), re.M)}
        self.assertEqual({row.split()[0] for row in rows}, names)
        self.assertEqual(len(rows), len(names))
        for row in rows:
            self.assertRegex(row, r'^[\w.-]+ @ https://files\.pythonhosted\.org/\S+\.whl --hash=sha256:[0-9a-f]{64}$')
        self.assertIn('av-18.1.1-', next(row for row in rows if row.startswith('av @ ')))


if __name__ == '__main__':
    main()
