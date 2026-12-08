"""Pinned Hi3D inventory shared between Setup and runtime checks."""
from pathlib import Path

from studio_model_assets import model_asset_path


def managed_paths(root, manifest):
    root = Path(root).resolve()
    expected = {}
    for entry in manifest['models']:
        relative = entry['path']
        if relative.startswith('models/native-pixal3d/'):
            path = model_asset_path(root, 'native-pixal3d', entry['source_path'])
        elif relative.startswith('models/native-game-texture/'):
            path = model_asset_path(root, 'native-ultratex', entry['source_path'])
        else:
            path = root / relative
        expected[path.resolve()] = entry
    return expected
