"""Create and verify the linked Japanese mobile photo book.

python mobile_book.py STAGED_GALLERY OUTPUT.pdf [ZIP_DOWNLOAD_URL]
Requires PyMuPDF, fontTools, Pillow, and the Noto CJK JP regular fonts.
The first ten pages contain ten live photo links each. Every detail links back to
its own contact-sheet page. The optional URL must identify the actual ZIP.
"""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import urlparse

import fitz
from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageStat


W, H = 360, 720
TEXT = (.145,.15,.14)
MUTED = (.32,.34,.30)
PAPER = (.969,.961,.935)
RULE = (.81,.81,.76)
TEAL = (.13,.30,.27)
MARGIN = 17
N_INDEX = 10
LABELS = "用途調整作品ファイル一覧へ戻る作品集ZIPを開くアペンド →「」"
FONT_DIR = Path("/usr/share/fonts/opentype/noto")


def load_catalog(root):
    script = (root/"catalog.js").read_text(encoding="utf8")
    raw = script.split("window.IROBAN_CATALOG",1)[1].split("=",1)[1].lstrip()
    rows,_ = json.JSONDecoder().raw_decode(raw)
    assert [r["id"] for r in rows] == [f"{i:03}" for i in range(1,101)]
    return rows


class Typeface:
    def __init__(self, file, text, alias):
        tt = TTFont(str(file),fontNumber=0)
        assert tt["OS/2"].fsType == 0 and "CJKjp" in tt["name"].getDebugName(6)
        options = subset.Options()
        options.layout_features = []
        options.name_IDs = [0,1,2,3,4,5,6,13,14]
        fonts = subset.Subsetter(options=options)
        fonts.populate(text=text)
        fonts.subset(tt)
        buffer = BytesIO()
        # PyMuPDF can extract text correctly yet render empty glyphs when a
        # subsetted CID-keyed CFF is embedded directly. Convert the selected
        # Noto outlines to a regular Unicode TrueType subset for PDF readers.
        order = tt.getGlyphOrder()
        src = tt.getGlyphSet()
        outlines = {}
        for name in order:
            pen = TTGlyphPen(None)
            src[name].draw(Cu2QuPen(pen,max_err=1.,reverse_direction=True))
            outlines[name] = pen.glyph()
        builder = FontBuilder(tt["head"].unitsPerEm,isTTF=True)
        builder.setupGlyphOrder(order)
        builder.setupCharacterMap(tt.getBestCmap())
        builder.setupGlyf(outlines)
        builder.setupHorizontalMetrics(tt["hmtx"].metrics)
        builder.setupHorizontalHeader(ascent=tt["hhea"].ascent,descent=tt["hhea"].descent)
        names = tt["name"]
        family = "IROBAN JP " + ("Serif" if alias=="BookSerif" else "Sans")
        builder.setupNameTable({"familyName":family,"styleName":"Regular",
                                "fullName":family+" Regular","psName":family.replace(" ","")+"-Regular",
                                "copyright":names.getDebugName(0) or "",
                                "licenseDescription":names.getDebugName(13) or "",
                                "licenseInfoURL":names.getDebugName(14) or ""})
        os2 = tt["OS/2"]
        builder.setupOS2(sTypoAscender=os2.sTypoAscender,sTypoDescender=os2.sTypoDescender,
                         usWinAscent=os2.usWinAscent,usWinDescent=os2.usWinDescent)
        builder.setupPost()
        builder.save(buffer)
        tt.close()
        self.data = buffer.getvalue()
        self.alias = alias
        self.metrics = fitz.Font(fontbuffer=self.data)
        missing = {c for c in text if not c.isspace() and not self.metrics.has_glyph(ord(c))}
        assert not missing, (file, missing)

    def draw(self,page,x,baseline,text,size,color=TEXT):
        page.insert_font(fontname=self.alias,fontbuffer=self.data)
        page.insert_text((x,baseline),text,fontname=self.alias,fontsize=size,color=color)

    def wrap(self,text,size,width):
        tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9_./:+%−–-]*|.",text)
        lines, line = [], ""
        for token in tokens:
            combined = line + token
            if line and self.metrics.text_length(combined,fontsize=size)>width:
                if token[0] in "、。，．！？）】」』":
                    lines.append(line[:-1].rstrip())
                    line = line[-1] + token
                else:
                    lines.append(line.rstrip())
                    line = token.lstrip()
            else:
                line = combined
        if line:
            lines.append(line.rstrip())
        return lines


def fit_image(box,img):
    scale = min(box.width/img.width,box.height/img.height)
    width,height = img.width*scale,img.height*scale
    x,y = (box.x0+box.x1-width)/2,(box.y0+box.y1-height)/2
    return fitz.Rect(x,y,x+width,y+height)


def gallery_cell(index):
    x = MARGIN + (index%2)*169
    y = 16 + (index//2)*139
    return fitz.Rect(x,y,x+157,y+118)


def paint_page(doc):
    p = doc.new_page(width=W,height=H)
    p.draw_rect(p.rect,color=None,fill=PAPER,overlay=False)


def paint_detail(page, item, source, xref, body, title, zip_url):
    width = W-2*MARGIN
    body.draw(page,MARGIN,25,item["id"],10.5,MUTED)
    y = 52
    for line in title.wrap(item["title"],21,width):
        title.draw(page,MARGIN,y,line,21)
        y += 25
    picture = fit_image(fitz.Rect(MARGIN,y-10,W-MARGIN,y+220),source)
    page.insert_image(picture,xref=xref)
    y += 240
    sections = [
        ("用途", item["description"]),
        ("調整", item["controls"]),
        ("作品ファイル", item["file"] + "\nアペンド → " + item["kind"] + " →「" + item["asset"] + "」"),
    ]
    for heading, paragraph in sections:
        body.draw(page,MARGIN,y,heading,10.5,MUTED)
        y += 19
        for paragraph_line in paragraph.splitlines():
            for line in body.wrap(paragraph_line,13,width):
                body.draw(page,MARGIN,y,line,13)
                y += 19.5
        y += 12
    assert y <= H-42, (item["id"], "Body overflows the link bar", y)
    page.draw_line((MARGIN,H-49),(W-MARGIN,H-49),color=RULE,width=.7)
    body.draw(page,MARGIN,H-24,"一覧へ戻る",13,TEAL)
    if zip_url:
        label = "作品集ZIPを開く"
        x = W-MARGIN-body.metrics.text_length(label,fontsize=13)
        body.draw(page,x,H-24,label,13,TEAL)


def make(root,output,zip_url):
    rows = load_catalog(root)
    text = LABELS + "".join(str(row[key]) for row in rows for key in
                            ("id","title","description","controls","file","asset","kind"))
    body = Typeface(FONT_DIR/"NotoSansCJK-Regular.ttc",text,"BookSans")
    title = Typeface(FONT_DIR/"NotoSerifCJK-Regular.ttc","".join(r["title"] for r in rows),"BookSerif")
    doc = fitz.open()
    for _ in range(N_INDEX+len(rows)):
        paint_page(doc)
    for n,row in enumerate(rows):
        index_page = n//10
        detail_no = N_INDEX+n
        thumb = doc[index_page]
        cell = gallery_cell(n%10)
        with Image.open(root/row["image"]) as photo:
            rgb = photo.convert("RGB")
            rgb.thumbnail((720,600), Image.Resampling.LANCZOS)
            encoded = BytesIO()
            rgb.save(encoded,format="JPEG",quality=85,subsampling=1,optimize=True)
            xref = thumb.insert_image(fit_image(cell,rgb),stream=encoded.getvalue())
            body.draw(thumb,cell.x0,cell.y1+12,row["id"],9.5,MUTED)
            thumb.insert_link({"kind":fitz.LINK_GOTO,"from":fitz.Rect(cell.x0,cell.y0,cell.x1,cell.y1+15),
                               "page":detail_no,"to":fitz.Point(0,0)})
            detail = doc[detail_no]
            paint_detail(detail,row,rgb,xref,body,title,zip_url)
            detail.insert_link({"kind":fitz.LINK_GOTO,"from":fitz.Rect(MARGIN-3,H-47,134,H-5),
                                "page":index_page,"to":fitz.Point(0,0)})
            if zip_url:
                detail.insert_link({"kind":fitz.LINK_URI,"from":fitz.Rect(191,H-47,W-MARGIN+3,H-5),
                                    "uri":zip_url})
    doc.set_metadata({"title":"色版百景｜写真から選ぶ100の作品","author":"IROBAN","subject":"Blender作品の写真・用途・調整・作品ファイル"})
    output.parent.mkdir(parents=True,exist_ok=True)
    doc.save(output,garbage=4,deflate=True)
    doc.close()
    return verify(root,output,zip_url)


def compact(s):
    return "".join(s.split())


def verify(root,output,zip_url):
    rows = load_catalog(root)
    font_refs = {}
    links_count = Counter()
    color_errors = []
    with fitz.open(output) as doc:
        assert len(doc)==110
        for n in range(N_INDEX):
            p = doc[n]
            assert p.get_text().split() == [row["id"] for row in rows[n*10:n*10+10]]
            links = p.get_links()
            assert [l["page"] for l in links] == list(range(N_INDEX+n*10,N_INDEX+(n+1)*10))
            assert all(l["kind"]==fitz.LINK_GOTO for l in links)
            assert len(p.get_image_info(xrefs=True))==10
            for j,link in enumerate(links):
                cell = gallery_cell(j)
                assert link["from"].contains(cell) or (link["from"] & cell).get_area()/cell.get_area()>.999
                label_box = fitz.Rect(cell.x0,cell.y1,cell.x0+34,cell.y1+16)
                raster = p.get_pixmap(clip=label_box,colorspace=fitz.csGRAY)
                assert sum(v<155 for v in raster.samples)>=15, (n,j,"invisible index number")
            links_count["index_to_detail"]+=len(links)
        for i,row in enumerate(rows):
            p = doc[N_INDEX+i]
            text = compact(p.get_text())
            for key in ("id","title","description","controls","file","asset"):
                assert compact(row[key]) in text, (row["id"],key,text)
            assert compact("一覧へ戻る") in text
            internal = [l for l in p.get_links() if l["kind"]==fitz.LINK_GOTO]
            assert len(internal)==1 and internal[0]["page"]==i//10
            external = [l for l in p.get_links() if l["kind"]==fitz.LINK_URI]
            assert [l["uri"] for l in external] == ([zip_url] if zip_url else [])
            detail_images = p.get_image_info(xrefs=True)
            assert len(detail_images)==1 and detail_images[0]["xref"] == doc[i//10].get_image_info(xrefs=True)[i%10]["xref"]
            encoded = doc.extract_image(detail_images[0]["xref"])["image"]
            with Image.open(root/row["image"]) as source, Image.open(BytesIO(encoded)) as printed:
                original = source.convert("RGB")
                original.thumbnail((720,600), Image.Resampling.LANCZOS)
                assert original.size == printed.size
                error = ImageStat.Stat(ImageChops.difference(original,printed.convert("RGB"))).mean
                color_errors.append(sum(error)/3)
            links_count["detail_to_index"]+=1
            links_count["zip_uri"]+=len(external)
            for block in p.get_text("dict",flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
                assert p.rect.contains(fitz.Rect(block["bbox"])), (i,block["bbox"])
            for font in p.get_fonts():
                font_refs[font[0]]=font[3]
        for ref in font_refs:
            assert len(doc.extract_font(ref)[3])>1000
        # A text layer alone is insufficient. Check the rendered ink bounds
        # for the number, Japanese title, and return button on every detail.
        for i in range(N_INDEX,len(doc)):
            p = doc[i]
            for box,minimum in ((fitz.Rect(15,13,42,29),25),
                                (fitz.Rect(15,30,345,57),70),
                                (fitz.Rect(15,H-38,110,H-16),65)):
                pix = p.get_pixmap(matrix=fitz.Matrix(1,1),clip=box,colorspace=fitz.csGRAY)
                assert sum(v<155 for v in pix.samples)>=minimum,(i,box,"missing visible lettering")
    assert max(color_errors)<7, max(color_errors)
    return {"result":"PASS","pages":len(rows)+N_INDEX,"index_pages":N_INDEX,
            "links":dict(links_count),"embedded_font_names":sorted(set(font_refs.values())),
            "photo_xref_matched_all_100":True,"max_mean_JPEG_color_error_of_255":round(max(color_errors),3),"all_Japanese_fields_extracted":True,"rendered_lettering_checked_all_details":True,
            "font_sources":["Noto Sans CJK JP","Noto Serif CJK JP"],
            "size_bytes":output.stat().st_size,"zip_url":zip_url}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gallery",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("zip_url",nargs="?")
    args = parser.parse_args()
    if args.zip_url and (urlparse(args.zip_url).scheme != "https" or not urlparse(args.zip_url).netloc):
        parser.error("Use an absolute https URL for the ZIP.")
    print(json.dumps(make(args.gallery,args.output,args.zip_url),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
