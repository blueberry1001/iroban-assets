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
    browser=(STUDIES/"index.html").read_text(encoding="utf8").replace("../gallery/ui/","ui/").replace("../gallery/index.html","parts/index.html")
    (out/"index.html").write_text(browser,encoding="utf8")
    # The Pages entry points keep versioned URLs and their own page titles.
    shutil.copytree(PARTS/"ui",out/"ui",dirs_exist_ok=True)
    shutil.copyfile(STUDIES/"README.md",out/"README.md")
    shutil.copytree(STUDIES/"lab",out/"lab",dirs_exist_ok=True)
    shutil.copytree(STUDIES/"materials/passes",out/"materials/passes",dirs_exist_ok=True)
    rows=[]
    folder=STUDIES/"materials"
    (out/"compare").mkdir(exist_ok=True)
    for row in make_rows():
        key=row["id"]
        item={**row,"file":f"assets/{key}.blend","image":f"images/{key}.webp"}
        rows.append(item)
        shutil.copyfile(folder/row["compare"],out/row["compare"])
        shutil.copyfile(folder/item["file"],out/item["file"])
        with Image.open(folder/"previews"/(key+".png")) as im:
            im.convert("RGB").save(out/item["image"],format="WEBP",quality=93,method=5)
    (out/"catalog.js").write_text(catalog_text(rows),encoding="utf8")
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
