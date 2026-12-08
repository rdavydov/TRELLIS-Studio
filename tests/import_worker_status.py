"""Windows import records survive transient sharing violations."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import studio_import


with TemporaryDirectory(prefix='trellis-import-test-') as directory:
    job = Path(directory)
    settings = job / 'settings.json'
    status = job / 'status.json'
    settings.write_text('{}', encoding='utf-8')
    (job / 'result.json').write_text(json.dumps(dict(height_m=2, texture_size=0, triangles=12)), encoding='utf-8')
    locked = {status, settings}
    replace = Path.replace

    def try_replace(source, target):
        if target in locked:
            locked.remove(target)
            raise PermissionError('The reader briefly holds the destination.')
        return replace(source, target)

    with (patch.object(Path, 'replace', try_replace),
          patch.object(studio_import, 'find_blender', return_value='blender'),
          patch.object(studio_import, 'validate_glb', return_value={}),
          patch.object(subprocess, 'Popen', return_value=Mock(wait=Mock(return_value=0))),
          patch.object(sys, 'argv', [str(ROOT / 'import_worker.py'), str(job)])):
        run_path(sys.argv[0], run_name='__main__')

    assert not locked, 'Expected a sharing violation on both records.'
    assert json.loads(status.read_text(encoding='utf-8'))['state'] == 'done'
    assert json.loads(settings.read_text(encoding='utf-8'))['triangles'] == 12
    assert not list(job.glob('*.tmp'))

# Blender's optional rendering failure must not block a valid model, and a
# partial preview cannot be promoted. Real Blender can return nonzero even
# after a Python exception handler caught its rendering failure.
with TemporaryDirectory(prefix='trellis-preview-test-') as directory:
    job = Path(directory)
    (job / 'settings.json').write_text('{}', encoding='utf-8')
    (job / 'result.json').write_text(json.dumps(dict(height_m=2, texture_size=0, triangles=12)), encoding='utf-8')
    (job / 'model.blend').write_bytes(b'test placeholder')

    def failed_render(command, **_kwargs):
        assert '--disable-autoexec' in command
        (job / 'input.pending.png').write_bytes(b'partial')
        raise subprocess.CalledProcessError(1, command)

    with (patch.object(studio_import, 'find_blender', return_value='blender'),
          patch.object(studio_import, 'validate_glb', return_value={}),
          patch.object(subprocess, 'Popen', return_value=Mock(wait=Mock(return_value=0))),
          patch.object(subprocess, 'run', side_effect=failed_render),
          patch.object(sys, 'argv', [str(ROOT / 'import_worker.py'), str(job)])):
        run_path(sys.argv[0], run_name='__main__')
    assert json.loads((job / 'status.json').read_text(encoding='utf-8'))['state'] == 'done'
    assert not list(job.glob('*.png'))
