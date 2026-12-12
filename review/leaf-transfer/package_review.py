"""Package the reviewed nodes, guide, evidence and Git delta from tagged files.

Run with the project checked out: python review/leaf-transfer/package_review.py OUTPUT.zip
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT = Path(__file__).resolve().parents[2]
BASE = "v1.8.0"
REVIEW = "review/v1.8.0-transfer"
HERE = "review/leaf-transfer/"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=PROJECT)


def package(output):
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        temp = Path(temp)
        bundle = temp / "IROBAN-Leaf-Review.bundle"
        git("bundle", "create", str(bundle), "refs/tags/" + REVIEW, "^" + BASE)
        staged = temp / "release.zip"
        with ZipFile(staged, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for folder in ("qa/leaf_review", "qa/leaf_patch", HERE.rstrip("/")):
                paths = git("ls-tree", "-r", "--name-only", REVIEW, folder).decode().splitlines()
                for path in paths:
                    if folder == "qa/leaf_patch" and not path.endswith(".json"):
                        continue
                    dest = path
                    if path in (HERE + "Leaf-Guide.pdf", HERE + "README.md"):
                        dest = Path(path).name
                    archive.writestr(dest, git("show", REVIEW + ":" + path))
            for leaf in ("IROBAN-Assets.blend", "blender_assets.cats.txt", "START-HERE.md"):
                archive.writestr("IROBAN-Assets/" + leaf, git("show", BASE + ":AssetLibrary/" + leaf))
            for path in ("examples/Leaf-Patch.blend", "previews/16_leaf_patch.png"):
                archive.writestr(path, git("show", BASE + ":" + path))
            archive.write(bundle, bundle.name)
        with ZipFile(staged) as check:
            if check.testzip():
                raise ValueError("Corrupt ZIP member")
        staged.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output.resolve())
