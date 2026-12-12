"""Archive a tagged main commit and include a portable Git history."""
import argparse
import subprocess
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd, text=True).strip()


def pack(tag, destination, library_destination=None):
    commit = git('rev-parse', '--verify', f'refs/tags/{tag}^{{commit}}')
    if commit != git('rev-parse', '--verify', 'refs/heads/main'):
        raise ValueError("Tag the current main commit before packaging it.")
    destination = destination.resolve()
    if destination.suffix.lower() != '.zip':
        raise ValueError('Supply a .zip path for the full kit.')
    if library_destination is not None:
        library_destination = library_destination.resolve()
        if library_destination.suffix.lower() != '.zip' or library_destination == destination:
            raise ValueError('The standalone library needs a different .zip path.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        folder = Path(folder)
        bundle = folder / 'IROBAN-history.bundle'
        archive = folder / 'IROBAN.zip'
        tags = git('tag', '--merged', commit).splitlines()
        git('bundle', 'create', str(bundle), 'refs/heads/main', *(f'refs/tags/{t}' for t in tags))
        git('bundle', 'verify', str(bundle))
        git('archive', '--format=zip', '--prefix=IROBAN/', '-o', str(archive), commit)
        with zipfile.ZipFile(archive, 'a') as package:
            package.write(bundle, 'IROBAN/IROBAN-history.bundle')
        with zipfile.ZipFile(archive) as package:
            if package.testzip() is not None:
                raise RuntimeError('A ZIP entry failed its CRC check.')
        clone = folder / 'check'
        git('clone', '--quiet', '--branch', 'main', str(bundle), str(clone))
        if git('rev-parse', 'HEAD', cwd=clone) != commit:
            raise RuntimeError('Restored repository has an unexpected commit.')
        archive.replace(destination)
    if library_destination is not None:
        library_destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=library_destination.parent) as folder:
            small = Path(folder)/'IROBAN-Assets.zip'
            git('archive', '--format=zip', '--prefix=IROBAN-Assets/', '-o', str(small), f'{commit}:AssetLibrary')
            with zipfile.ZipFile(small) as package:
                actual = {n for n in package.namelist() if not n.endswith('/')}
                expected = {f'IROBAN-Assets/{n}' for n in ('IROBAN-Assets.blend', 'blender_assets.cats.txt', 'START-HERE.md')}
                if expected != actual or package.testzip() is not None:
                    raise RuntimeError('Invalid standalone library archive.')
            small.replace(library_destination)
        print(f'{tag}  {library_destination}  {library_destination.stat().st_size:,} bytes')
    print(f'{tag}  {commit}  {destination}  {destination.stat().st_size:,} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('tag')
    parser.add_argument('zip_path', type=Path)
    parser.add_argument('--library-zip', type=Path, help='Also export the asset-library folder alone')
    args = parser.parse_args()
    pack(args.tag, args.zip_path, args.library_zip)
