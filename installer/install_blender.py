"""Provision the official private Blender archive for Windows Setup."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from uuid import uuid4

from setup import digest, extract, fetch

ASSET = {
    'url': 'https://download.blender.org/release/Blender5.2/blender-5.2.5-windows-x64.zip',
    'bytes': 405726688,
    'sha256': '1fad54a676c3bb08fdcb5a2ae1eaaf02f8c492af02bd5ca292bcdbb28b6bb29a',
}
VERSION = '5.2.5'


def validate(executable):
    if not executable.is_file():
        raise RuntimeError('The portable Blender executable is missing.')
    result = subprocess.run([str(executable), '--version'], stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, errors='replace', timeout=30,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode or result.stdout.splitlines()[:1] not in ([f'Blender {VERSION}'], [f'Blender {VERSION} LTS']):
        raise RuntimeError('The portable Blender executable did not report the pinned version.')


def ensure(root, verify_only=False):
    root = Path(root).resolve()
    tools = root / '.tools'
    target = tools / f'blender-{VERSION}'
    executable = target / 'blender.exe'
    marker = target / '.studio-blender-archive'
    for path in (tools, target, root / '.downloads', marker, executable):
        if not path.resolve().is_relative_to(root) or path.is_symlink() or (
                path.exists() and getattr(path.stat(follow_symlinks=False), 'st_file_attributes', 0) & 0x400):
            raise RuntimeError('A portable Blender installation path is redirected.')
    if marker.is_file() and marker.read_text(encoding='ascii') == ASSET['sha256']:
        try:
            validate(executable)
            return executable
        except (RuntimeError, OSError, subprocess.SubprocessError):
            if verify_only:
                raise
    if verify_only:
        raise RuntimeError('No verified portable Blender installation was found.')

    cache = root / '.downloads'
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / f'blender-{VERSION}-windows-x64.zip'
    if archive.is_symlink() or not archive.resolve().is_relative_to(cache.resolve()):
        raise RuntimeError('The portable Blender download path is redirected.')
    if archive.is_file() and (archive.stat().st_size != ASSET['bytes'] or digest(archive) != ASSET['sha256']):
        os.replace(archive, archive.with_name(archive.name + '.invalid-' + uuid4().hex))
    if shutil.disk_usage(root).free < 2 * 1024**3:
        raise RuntimeError('Portable Blender requires at least 2 GiB free for download and extraction.')
    fetch(ASSET, archive, root=root)
    tools.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.blender-', dir=tools) as temporary:
        stage = Path(temporary) / 'source'
        extract(archive, stage, strip_root=True)
        if not (stage / 'blender.exe').is_file():
            raise RuntimeError('The verified Blender archive lacks its executable.')
        (stage / marker.name).write_text(ASSET['sha256'], encoding='ascii')
        prior = target.with_name(target.name + '.previous-' + uuid4().hex)
        if target.exists():
            if not marker.is_file() or marker.read_text(encoding='ascii') != ASSET['sha256']:
                raise RuntimeError('An unrecognized Blender directory was preserved. Choose that executable manually or move the directory first.')
            os.replace(target, prior)
        try:
            for attempt in range(20):
                try:
                    os.rename(stage, target)
                    break
                except PermissionError:
                    if attempt == 19:
                        raise
                    time.sleep(.25)  # Antivirus can briefly hold newly extracted executables.
        except OSError:
            if prior.exists() and not target.exists():
                os.replace(prior, target)
            raise
    validate(executable)
    return executable


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    try:
        if os.name != 'nt':
            raise RuntimeError('Portable Blender Setup is available on Windows only.')
        ensure(args.root, args.verify_only)
        print(f'Portable Blender {VERSION} is ready.', flush=True)
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f'BLENDER SETUP STOPPED: {error}\n')
