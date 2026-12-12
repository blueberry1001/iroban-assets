"""Make a phone-readable, five-page contact sheet from the 100 delivered photographs."""
import io
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


ROOT=Path(__file__).resolve().parents[1]


def make():
    page_w,page_h=A4
    book=Canvas(str(ROOT/"IROBAN-100.pdf"),pagesize=A4,pageCompression=1,invariant=1)
    book.setTitle("IROBAN 001–100")
    margin, gap = 18, 7
    card_w=(page_w-2*margin-3*gap)/4
    card_h=(page_h-2*margin)/5
    photo_h=card_w*0.8
    for page in range(5):
        book.setFillColorRGB(.963,.958,.947)
        book.rect(0,0,page_w,page_h,fill=1,stroke=0)
        for cell in range(20):
            n=page*20+cell+1
            x=margin+(cell%4)*(card_w+gap)
            top=page_h-margin-(cell//4)*card_h
            y=top-photo_h
            key=f"{n:03}"
            data=io.BytesIO()
            with Image.open(ROOT/"images"/(key+".webp")) as photo:
                photo.convert("RGB").save(data,format="JPEG",quality=94,subsampling=0)
            data.seek(0)
            book.drawImage(ImageReader(data),x,y,card_w,photo_h)
            book.setFont("Helvetica",9)
            book.setFillColorRGB(.21,.20,.18)
            book.drawString(x+1,y-13,key)
        book.showPage()
    book.save()


if __name__=="__main__":
    make()
