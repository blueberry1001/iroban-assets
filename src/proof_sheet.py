"""Lay out the four actual EEVEE renders. Requires Pillow and Japanese Noto CJK."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


FONTS = Path('/usr/share/fonts/opentype/noto')
LOOKS = [
    ('01_jade', '翡翠', 'JADE', '39AD99', '155660', '紙目を残す', '影の広さ  0.34', 'にじみ  0.035', '紙目の強さ  0.28'),
    ('02_yamabuki', '山吹', 'YAMABUKI', 'FFC857', 'AC452E', '硬いセル影', '影の広さ  0.44', 'にじみ  0.008', '紙目の強さ  0.00'),
    ('03_twilight', '薄暮', 'TWILIGHT', 'B2B4ED', '4C456E', '粗い紙に刷る', '影の広さ  0.35', 'にじみ  0.160', '紙目の強さ  0.73'),
    ('06_halftone', '網点', 'HALFTONE', 'F2AD9C', '2A3150', '影を点で刷る', '線数  10', '網角度  28°', '網点の濃さ  0.91'),
]


def make_sheet(previews, target):
    canvas = Image.new('RGB', (1800, 1020), '#F8F5EC')
    draw = ImageDraw.Draw(canvas)
    ink, subtle, rule, red = '#1C3337', '#53605B', '#B6BBB0', '#B64837'
    fonts = {}

    def label(x, y, value, size, color=ink, face='Sans', weight='Regular', anchor='lt'):
        key = (face, weight, size)
        if key not in fonts:
            fonts[key] = ImageFont.truetype(str(FONTS / f'Noto{face}CJK-{weight}.ttc'), size, index=0)
        draw.text((x, y), value, font=fonts[key], fill=color, anchor=anchor, language='ja')

    def line(y):
        draw.line((58, y, 1741, y), fill=rule)

    label(58, 32, 'MATERIAL STUDIES    /    EEVEE', 19, red, weight='Bold')
    label(1741, 32, 'BLENDER   4.3.2', 19, subtle, anchor='rt')
    line(69)
    label(53, 91, '色版', 99, face='Serif', weight='Bold')
    label(291, 114, 'IROBAN', 59, weight='Bold')
    label(1741, 100, '二色刷りと網点のマテリアル見本帳', 33, face='Serif', weight='Bold', anchor='rt')
    label(1741, 156, '同じカメラと照明で、ラジオの筐体だけを刷り替え。', 20, subtle, anchor='rt')
    line(219)
    for index, (slug, title, en, lit, dark, finish, first, second, third) in enumerate(LOOKS):
        col, row = index % 2, index // 2
        x, y = 58 + 865*col, 249 + 383*row
        with Image.open(previews / (slug+'.png')) as original:
            preview = original.convert('RGB').resize((490, 327), Image.Resampling.LANCZOS)
        canvas.paste(preview, (x, y))
        dx = x + 515
        label(dx, y+3, f'0{index+1}   /   {en}', 20, red, weight='Bold')
        label(dx-2, y+49, title, 52, face='Serif', weight='Bold')
        label(dx, y+124, finish, 22, subtle)
        draw.rectangle((dx, y+171, dx+51, y+198), fill='#'+lit)
        draw.rectangle((dx+52, y+171, dx+103, y+198), fill='#'+dark)
        for offset, text in enumerate((first, second, third)):
            label(dx, y+224+33*offset, text, 20)
    line(607)
    line(990)
    canvas.save(target)


if __name__ == '__main__':
    make_sheet(Path(sys.argv[1]), Path(sys.argv[2]))
