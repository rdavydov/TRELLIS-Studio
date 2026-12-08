"""Verify managed Hi3D source archives without requiring Git on Windows."""
import hashlib
import json
from pathlib import Path
import stat

LOCK = 'installer/comfy-hi3d-sources.lock.json'


def lock(root):
    return json.loads((Path(root) / LOCK).read_text(encoding='utf-8'))


def tree_digest(directory, *, exclude=()):
    directory = Path(directory)
    table = []
    for path in directory.rglob('*'):
        parts = path.relative_to(directory).parts
        if len(parts) >= 2 and parts[0] == 'custom_nodes' and parts[1] in exclude:
            continue
        st = path.lstat()
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400:
            raise ValueError('A managed Hi3D source path is redirected.')
        if stat.S_ISREG(st.st_mode):
            table.append((path.relative_to(directory).as_posix(), path))
        elif not stat.S_ISDIR(st.st_mode):
            raise ValueError('Unexpected managed Hi3D source entry.')
    h = hashlib.sha256()
    for name, path in sorted(table):
        with path.open('rb') as stream:
            h.update(name.encode() + b'\0' + hashlib.file_digest(stream, 'sha256').digest())
    return h.hexdigest()


def verify(root, comfy, pins):
    entries = {item['id']:item for item in lock(root)}
    nodes = set(entries) - {'comfy'}
    for name, revision in pins.items():
        item = entries[name]
        path = comfy if name == 'comfy' else comfy / 'custom_nodes' / name
        if item['revision'] != revision or tree_digest(path, exclude=nodes if name == 'comfy' else ()) != item['tree_sha256']:
            raise ValueError('A managed Hi3D source tree differs from its pinned archive. Repair the component.')
