"""Archive the gallery from a tagged checkout and verify its standalone Git bundle."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT=Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(["git",*args],cwd=PROJECT)


def main(tag,destination):
    destination.mkdir(parents=True,exist_ok=True)
    all_files=git("ls-tree","-r","--name-only",tag,"gallery").decode().splitlines()
    files=[p for p in all_files if not p.startswith(("gallery/src/","gallery/qa/","gallery/design/"))]
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        tmp=Path(tmp)
        archive=tmp/f"IROBAN-100-{tag}.zip"
        with ZipFile(archive,"w",compression=ZIP_DEFLATED,compresslevel=5) as z:
            for path in files:
                z.writestr(path.removeprefix("gallery/"),git("show",tag+":"+path))
        with ZipFile(archive) as z:
            assert z.testzip() is None
            assert len([n for n in z.namelist() if n.endswith(".blend")])==100
            assert len([n for n in z.namelist() if n.endswith(".webp")])==100
        bundle=tmp/"IROBAN-history.bundle"
        git("bundle","create",str(bundle),"--branches","--tags")
        verify=tmp/"verify.git"
        subprocess.run(["git","clone","--bare","--quiet",str(bundle),str(verify)],check=True)
        restored=subprocess.check_output(["git","rev-parse",tag+"^{commit}"],cwd=verify)
        assert restored==git("rev-parse",tag+"^{commit}")
        history=tmp/f"IROBAN-100-Git-{tag}.zip"
        with ZipFile(history,"w",compression=ZIP_DEFLATED,compresslevel=3) as z:
            z.write(bundle,bundle.name)
            z.writestr("復元手順.txt",
                "展開したフォルダーで次を実行してください。Gitが必要です。\n\n"
                "git clone --branch main IROBAN-history.bundle blender-lookdev-kit\n"
                "cd blender-lookdev-kit\ngit tag --list\n\n"
                "gallery/index.html が今回の一覧です。gallery/src に生成スクリプト、"
                "gallery/qa に取り込みと表示の検証結果があります。\n")
        with ZipFile(history) as z:
            assert z.testzip() is None
        for artifact in (archive,history):
            artifact.replace(destination/artifact.name)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tag")
    p.add_argument("destination",type=Path)
    args=p.parse_args()
    main(args.tag,args.destination.resolve())
