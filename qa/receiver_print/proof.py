"""Lay out actual before/after renders of the same plate in three coordinate scales."""
from pathlib import Path
import argparse
from PIL import Image, ImageDraw, ImageFont


def make(old, new, destination):
    page=Image.new('RGB',(1136,650),'#f7f3e9')
    draw=ImageDraw.Draw(page)
    folder=Path('/usr/share/fonts/opentype/noto')
    def font(size,serif=False):
        name='NotoSerifCJK-Bold.ttc' if serif else 'NotoSansCJK-Regular.ttc'
        return ImageFont.truetype(str(folder/name),size,index=0)
    ink='#253a3d'
    draw.text((34,15),'同じ寸法の板に網点を刷る',fill=ink,font=font(32,True))
    draw.text((38,67),'EEVEE  /  1.8 × 1.2 BU  /  8 lines per BU',fill=ink,font=font(17))
    for index,(case,title) in enumerate([('baked','スケール適用済み'),('stretched','横3倍・縦0.45倍'),('millimetres','mmモデルを0.001倍')]):
        x=163+index*313
        draw.text((x,108),title,fill=ink,font=font(19))
        for row,source in enumerate((old,new)):
            y=153+row*240
            with Image.open(source/(case+'.png')) as im:
                tile=im.convert('RGB').crop((31,21,329,219))
                page.paste(tile,(x,y))
    for y,tag,what in [(210,'v1.7.0','元の網点'),(445,'v1.7.1','実寸で揃える')]:
        draw.text((36,y),tag,fill=ink,font=font(24,True))
        draw.text((36,y+39),what,fill=ink,font=font(16))
    draw.line((35,366,1100,366),fill='#bfb8aa',width=1)
    draw.text((39,610),'左下の金具は取り込み先の既存素材。各画像はライブラリを外して作品を開き直した後のレンダー。',fill=ink,font=font(16))
    destination.parent.mkdir(exist_ok=True,parents=True)
    page.save(destination)


if __name__=='__main__':
    parser=argparse.ArgumentParser(__doc__)
    for item in ('old','new','output'):parser.add_argument(item,type=Path)
    args=parser.parse_args()
    make(args.old,args.new,args.output)
