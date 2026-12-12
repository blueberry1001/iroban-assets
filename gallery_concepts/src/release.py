"""Archive the verified offline gallery, or export and test the tagged Git history.

python gallery_concepts/src/release.py kit /tmp/iroban-studio-final /tmp/dist v2.0.0
python gallery_concepts/src/release.py history /tmp/iroban-studio-final /tmp/dist v2.0.0
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT=Path(__file__).resolve().parents[2]


def archive_kit(staged,output):
    assert (staged/"index.html").is_file()
    assert (staged/"parts"/"index.html").is_file()
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=4) as z:
        for p in sorted(staged.rglob("*")):
            if p.is_file():
                z.write(p,p.relative_to(staged))
    with ZipFile(output) as z:
        assert z.testzip() is None
        for folder in ("assets/","parts/assets/"):
            assert sum(n.startswith(folder) and n.endswith(".blend") for n in z.namelist())==100
        assert "iroban/IROBAN-Assets.blend" in z.namelist()


def archive_history(folder,tag,output):
    bundle=folder/"IROBAN-history.bundle"
    subprocess.run(["git","bundle","create",str(bundle),"--branches","--tags"],cwd=PROJECT,check=True)
    restore=folder/"restore.git"
    subprocess.run(["git","clone","--bare","--quiet",str(bundle),str(restore)],check=True)
    def commit(repo,ref):
        return subprocess.check_output(["git","rev-parse",ref+"^{commit}"],cwd=repo)
    assert commit(restore,tag)==commit(PROJECT,tag)==commit(PROJECT,"HEAD")
    for branch in ("contrib/eevee-studies-001-050","contrib/studies-051-100"):
        assert commit(PROJECT,branch)==commit(restore,branch)
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=3) as z:
        z.write(bundle,bundle.name)
        z.writestr("復元手順.txt",
                   "Gitを使えるフォルダーでZIPを展開し、次を実行します。\n\n"
                   "git clone --branch main IROBAN-history.bundle blender-lookdev-kit\n"
                   "cd blender-lookdev-kit\ngit tag --list\ngit branch -a\n\n"
                   "展示編は gallery_concepts/index.html、部品編は gallery/index.html。\n"
                   "各編の src に生成コード、qa に検証結果があります。\n"
                   "contrib/eevee-studies-001-050 と contrib/studies-051-100 は協力先の元履歴です。\n")
    with ZipFile(output) as z:
        assert z.testzip() is None


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("kit","history"))
    p.add_argument("staged",type=Path)
    p.add_argument("target",type=Path)
    p.add_argument("tag")
    a=p.parse_args()
    dest=a.target.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        tmp=Path(tmp)
        if a.mode=="kit":
            artifact=tmp/f"IROBAN-Studio-100-{a.tag}.zip"
            archive_kit(a.staged.resolve(),artifact)
        else:
            artifact=tmp/f"IROBAN-Studio-History-{a.tag}.zip"
            archive_history(tmp,a.tag,artifact)
        artifact.replace(dest/artifact.name)
