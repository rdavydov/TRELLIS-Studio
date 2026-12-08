"""Platform selection/guard checks for the experimental Linux Hi3D installer."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from installer import install_comfy_hi3d as setup


class LinuxSetup(unittest.TestCase):
    def test_platform_files(self):
        with patch.object(setup.os, 'name', 'nt'):
            self.assertEqual(setup.platform_files()[0], setup.WHEELS)
        with (patch.object(setup.os, 'name', 'posix'),
              patch.object(setup.sys, 'platform', 'linux'),
              patch.object(setup.platform, 'machine', return_value='x86_64')):
            wheel, uv, python, blender = setup.platform_files()
            self.assertEqual((uv, str(python), blender), ('.tools/uv/uv', 'bin/python', 'blender'))
            self.assertEqual(wheel, setup.LINUX_WHEELS)

    def test_lock_uses_only_hashed_linux_or_portable_wheels(self):
        lock = (ROOT / setup.LINUX_WHEELS).read_text()
        rows = [line for line in lock.splitlines() if not line.startswith('#')]
        names = {line.partition(' @ ')[0] for line in rows}
        self.assertEqual(len(names), len(rows))
        self.assertTrue({'torch', 'triton', 'nvidia-cuda-runtime', 'numba'} <= names)
        self.assertNotIn('triton-windows', names)
        for row in rows:
            self.assertNotRegex(row, 'win_amd64|macosx|aarch64')
            self.assertRegex(row, r' @ https://\S+\.whl --hash=sha256:[a-f0-9]{64}$')

    def test_linux_gpu_precheck(self):
        with patch.object(setup.shutil, 'which', return_value='/usr/bin/nvidia-smi'):
            for code, output in [(1, ''), (0, 'No devices were found')]:
                with patch.object(setup.subprocess, 'run', return_value=subprocess.CompletedProcess([], code, output)):
                    with self.assertRaisesRegex(ValueError, 'detect an NVIDIA GPU'):
                        setup.require_linux_gpu({})
            with patch.object(setup.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, 'GPU 0: Example')):
                setup.require_linux_gpu({})


if __name__ == '__main__':
    unittest.main()
