"""Assemble the two contributed sources and reusable parts into one offline gallery.

python gallery_concepts/src/assemble.py /tmp/iroban-studio-final
"""
import argparse
import io
import json
from pathlib import Path
import shutil

from lessons import make_rows
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


HERE=Path(__file__).resolve().parent
STUDIES=HERE.parent
PARTS=STUDIES.parent/"gallery"


def catalog_text(rows):
    return "window.IROBAN_CATALOG = "+json.dumps(rows,ensure_ascii=False,indent=2)+";\n"


def read_parts():
    return json.loads((PARTS/"catalog.js").read_text(encoding="utf8").split("=",1)[1].strip().rstrip(";"))


def contact_book(rows,root):
    page_w,page_h=A4
    c=Canvas(str(root/"IROBAN-100-Studies.pdf"),pagesize=A4,invariant=1,pageCompression=1)
    c.setTitle("IROBAN STUDIES 001–100")
    margin,gap=17,6
    width=(page_w-2*margin-3*gap)/4
    height=(page_h-2*margin)/5
    for offset in range(0,len(rows),20):
        c.setFillColorRGB(.963,.958,.947)
        c.rect(0,0,page_w,page_h,fill=1,stroke=0)
        for i,row in enumerate(rows[offset:offset+20]):
            x=margin+(i%4)*(width+gap)
            top=page_h-margin-(i//4)*height
            with Image.open(root/row["image"]) as photo:
                factor=min(width/photo.width,(height-21)/photo.height)
                w,h=photo.width*factor,photo.height*factor
                data=io.BytesIO()
                photo.convert("RGB").save(data,format="JPEG",quality=94,subsampling=0)
                data.seek(0)
                c.drawImage(ImageReader(data),x+(width-w)/2,top-h,w,h)
            c.setFont("Helvetica",9)
            c.setFillColorRGB(.21,.20,.18)
            c.drawString(x,top-h-12,row["id"])
        c.showPage()
    c.save()


def collect(out, studies_only=False):
    out.mkdir(parents=True,exist_ok=True)
    for name in ["images","assets"]:
        (out/name).mkdir(exist_ok=True)
    parts_rows=read_parts()
    parts_by_id={int(r['id']):r for r in parts_rows}
    related=json.loads((HERE/"related.json").read_text(encoding="utf8"))
    browser=(PARTS/"index.html").read_text(encoding="utf8")
    (out/"index.html").write_text(browser,encoding="utf8")
    # The Pages entry points keep versioned URLs and their own page titles.
    shutil.copytree(PARTS/"ui",out/"ui",dirs_exist_ok=True)
    shutil.copyfile(STUDIES/"README.md",out/"README.md")
    rows=[]
    repo_rows=[]
    catalog_lines={}
    all_rows=make_rows()
    for part in ["part_a","materials"]:
        folder=STUDIES/part
        for row in (all_rows[:50] if part=="part_a" else all_rows[50:]):
            key=row["id"]
            source_image=next(p for p in (folder/"previews").glob(key+".*") if p.suffix.lower() in {".png",".jpg",".jpeg",".webp"})
            source_file=folder/"assets"/(key+".blend")
            assert source_file.stat().st_size>0 and row['kind'] in ('Collection','Material','Object')
            item={**row,"file":f"assets/{key}.blend","image":f"images/{key}.webp"}
            item["parts"]=[{"id":parts_by_id[n]["id"],"title":parts_by_id[n]["title"]}
                           for n in related.get(key,[]) if part=="part_a"]
            rows.append(item)
            repo_rows.append({**item,"file":source_file.relative_to(STUDIES).as_posix(),
                               "image":source_image.relative_to(STUDIES).as_posix()})
            if "compare" in row:
                (out/"compare").mkdir(exist_ok=True)
                shutil.copyfile(folder/row["compare"],out/row["compare"])
                repo_rows[-1]["compare"]=part+"/"+row["compare"]
            shutil.copyfile(source_file,out/item["file"])
            with Image.open(source_image) as im:
                im.convert("RGB").save(out/item["image"],format="WEBP",quality=93,method=5)
        cats=folder/"assets"/"blender_assets.cats.txt"
        if cats.exists():
            for line in cats.read_text(encoding="utf8").splitlines():
                if not line or line.startswith(("VERSION","#")):
                    continue
                key=line.split(":",1)[0]
                assert key not in catalog_lines or catalog_lines[key]==line
                catalog_lines[key]=line
    assert [r["id"] for r in rows]==[f"{i:03}" for i in range(1,101)]
    (out/"catalog.js").write_text(catalog_text(rows),encoding="utf8")
    (STUDIES/"catalog.js").write_text(catalog_text(repo_rows),encoding="utf8")
    if catalog_lines:
        (out/"assets/blender_assets.cats.txt").write_text("VERSION 1\n"+"\n".join(catalog_lines.values())+"\n",encoding="utf8")
    if not studies_only:
        parts_out=out/"parts"
        parts_out.mkdir(exist_ok=True)
        for name in ("index.html","catalog.js","README.md","IROBAN-100.pdf"):
            shutil.copyfile(PARTS/name,parts_out/name)
        for name in ("assets","images","ui"):
            shutil.copytree(PARTS/name,parts_out/name,dirs_exist_ok=True)
    old=out/"iroban"
    old.mkdir(exist_ok=True)
    for name in ("IROBAN-Assets.blend","blender_assets.cats.txt","START-HERE.md"):
        shutil.copyfile(STUDIES.parent/"AssetLibrary"/name,old/name)
    contact_book(rows,out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--studies-only",action="store_true",help="Prepare the study files for independent import checks.")
    args=p.parse_args()
    collect(args.output.resolve(),args.studies_only)
