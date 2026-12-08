"""Fast checks for the Windows Hi3D installer without GPU, network or licence changes."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hi3d_setup_sources import lock, tree_digest
from hi3d_comfy import PINS, LOW_POLY_PINS, _environment
from installer.install_comfy_hi3d import MANIFEST, WHEELS, ensure, model_entries, obtain, read


class Setup(unittest.TestCase):
    def test_pins_cover_models_sidecars_graph_sources_and_windows_wheels(self):
        manifest = read(ROOT / MANIFEST)
        self.assertEqual(len(model_entries(ROOT, manifest)), 19)
        self.assertEqual({e['id']:e['revision'] for e in lock(ROOT)}, PINS | LOW_POLY_PINS)
        wheel_rows = [line for line in (ROOT / WHEELS).read_text().splitlines() if not line.startswith('#')]
        self.assertEqual(len(wheel_rows), 97)
        self.assertTrue(all(' --hash=sha256:' in row and '.whl' in row for row in wheel_rows))
        self.assertTrue(any(row.startswith(('torch @ https://download.pytorch.org/','torch @ https://download-r2.pytorch.org/')) and 'cu130' in row for row in wheel_rows))
        self.assertTrue(any(row.startswith('setuptools @ ') for row in wheel_rows))

    def test_no_consent_no_network_or_changes(self):
        with patch('installer.install_comfy_hi3d.ensure_python') as python:
            with self.assertRaisesRegex(ValueError, 'explicitly accept'):
                ensure(ROOT, accepted=False, verify_only=False)
            python.assert_not_called()

    def test_repair_quarantines_same_size_damage_reuses_valid_and_resumes_partial(self):
        valid = b'valid fixture payload'
        broken = b'x'*len(valid)
        digest = hashlib.sha256(valid).hexdigest()
        item = {'bytes':len(valid), 'sha256':digest}
        with tempfile.TemporaryDirectory() as work:
            root=Path(work).resolve()
            path=root/'expected.bin'
            part=root/'expected.bin.part'
            path.write_bytes(broken)
            part.write_bytes(valid[:4])
            def downloader(_item, target, *, root):
                self.assertEqual(part.read_bytes(),valid[:4])
                target.write_bytes(valid)
            with patch('installer.install_comfy_hi3d.fetch',side_effect=downloader) as download:
                obtain(root,item,path)
                obtain(root,item,path)
                download.assert_called_once()
            self.assertEqual(path.read_bytes(),valid)
            self.assertEqual(next(root.glob('expected.bin.invalid-*')).read_bytes(),broken)

    def test_numba_cache_is_inside_the_owned_phase_workspace(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            self.assertEqual(_environment(folder)['NUMBA_CACHE_DIR'], str(folder/'n'))

    def test_source_digest_detects_mutation_and_unknown_file(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/'entry.py').write_bytes(b'abc')
            expected=tree_digest(root)
            (root/'entry.py').write_bytes(b'xyz')
            self.assertNotEqual(tree_digest(root),expected)
            (root/'entry.py').write_bytes(b'abc')
            (root/'extra.py').write_bytes(b'abc')
            self.assertNotEqual(tree_digest(root),expected)


if __name__ == '__main__':
    unittest.main()
