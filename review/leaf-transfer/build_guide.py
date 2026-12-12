"""Regenerate the reading card from the frozen v1.8 kit, with no network access.

Run from any directory:
    python review/leaf-transfer/build_guide.py

Requires Python with Pillow and Playwright, Chromium on PATH, Noto Sans CJK JP
and Noto Serif CJK JP. A writable --output path may also be supplied.
"""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
from shutil import which

from PIL import Image
from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent


def picture(sheet, x, y):
    crop = sheet.crop((x, y, x + 550, y + 350))
    stream = BytesIO()
    crop.save(stream, format="PNG")
    return "data:image/png;base64," + base64.b64encode(stream.getvalue()).decode()


STYLE = """
@page {size: A4; margin: 0}
* {box-sizing:border-box}
body {margin:0; color:#173a31; font:10.5pt/1.65 'Noto Sans CJK JP',sans-serif;
      font-feature-settings:'palt'; -webkit-print-color-adjust:exact}
.page {width:210mm; height:297mm; position:relative; padding:14mm 16mm 16mm;
       background:#f8f6ee; break-after:page}
.page:last-child {break-after:auto}
header, footer {display:flex;align-items:center;justify-content:space-between;
       border-bottom:1px solid #a5b5a5; padding-bottom:3mm;font-size:8.8pt;letter-spacing:.04em}
header b, .mark {color:#9b4636}
footer {border:0;border-top:1px solid #a5b5a5; padding:2.7mm 0 0;
       position:absolute;left:16mm;right:16mm;bottom:8mm;font-size:8pt;color:#56675d}
h1 {font:700 30pt/1.3 'Noto Serif CJK JP',serif; margin:7mm 0 2.5mm;letter-spacing:.015em}
h2 {font:700 15pt/1.35 'Noto Serif CJK JP',serif;margin:5mm 0 2mm}
p {margin:0 0 2.2mm}
.lead {font-size:11pt;line-height:1.7;margin-bottom:4.5mm}
.trip {display:flex;gap:2.4mm;margin:3mm 0 2mm}
.trip figure {width:calc((100% - 4.8mm) / 3);margin:0}
.trip img {width:100%;display:block}
figcaption {font-size:8.1pt;color:#475e50;text-align:center;margin:.8mm 0}
ul {margin:0;padding-left:5mm}
code,.path {font:8.8pt/1.5 'DejaVu Sans Mono','Noto Sans CJK JP',monospace}
.block {border-left:3.5px solid #83a388;padding:2.2mm 3.6mm;background:#e9eee2;margin:3.4mm 0}
.block p:last-child {margin:0}
.compact {font-size:9.6pt;line-height:1.65}
.small {font-size:8.5pt;color:#4c6054;line-height:1.65}
.rows {width:100%;border-collapse:collapse;margin:1.5mm 0 3mm}
.rows td,.rows th {vertical-align:top;text-align:left;border-bottom:1px solid #c4cdbf;padding:2mm 1mm}
.rows th {width:31%;font-weight:600}
.flow {display:flex;gap:2mm;align-items:center;margin:3mm 0}
.flow span {flex:1;background:#e5ecdf;border-top:2px solid #83a388;padding:2mm 1.5mm;text-align:center;font-size:8.8pt;font-weight:600}
.flow i {font-family:sans-serif;font-size:11pt;font-style:normal;color:#647d61}
.code {font-family:'DejaVu Sans Mono',monospace; font-weight:600}
.channels {display:grid;grid-template-columns:9mm 35mm 1fr;align-items:baseline;
           font-size:9.8pt;margin:1mm 0}
.channels b {color:#974638; font-family:sans-serif}
.channels span {font-weight:700}
.tight h2 {margin-top:4.2mm}
.results {width:100%;border-collapse:collapse;margin:5mm 0 3mm;font-size:10pt}
.results th {color:#fff;background:#315b48;font-weight:600}
.results th,.results td {text-align:right;padding:2.2mm 2.5mm;border-bottom:1px solid #bdc8ba}
.results th:first-child,.results td:first-child {text-align:left}
.results tbody tr:last-child td {background:#e6edde}
.results td {font-variant-numeric:tabular-nums}
"""


def page(number, title, content, extra=""):
    return f"""
    <article class="page {extra}">
      <header><b>色版　/　IROBAN</b><span>葉のパッチ　制作カード</span></header>
      <h1>{title}</h1>{content}
      <footer><span>Leaf-Patch.blend　・　Blender 4.3.2</span><span>{number} / 3</span></footer>
    </article>"""


def reproductions(sheet):
    fields = []
    captions = ["シード 7", "シード 21", "シード 16"]
    for i, label in enumerate(captions):
        url = picture(sheet, 40 + 570*i, 695)
        fields.append(f'<figure><img src="{url}"><figcaption>{label}</figcaption></figure>')
    return '<div class="trip">' + "".join(fields) + "</div>"


def controls(sheet):
    return page(1, "輪郭だけを少し変える", f"""
      <p class="lead"><span class="path">examples/Leaf-Patch.blend</span> を開くと、葉が選択されています。
        右のレンチのタブ「モディファイアープロパティ」で、葉の長さと向きを揃えたまま個体差を調整できます。</p>
      {reproductions(sheet)}
      <p class="small">同じ1枚を同じ基部・向き・倍率で撮影。違いが見やすいよう、上の3枚では「形のばらつき」を1にしました。</p>
      <h2>控えめな変化を作る</h2>
      <table class="rows">
      <tr><th>密度　0.04</th><td>原点の1枚だけを表示。シードを <b>7</b> にして輪郭を見ます。</td></tr>
      <tr><th>形のばらつき　0 → 0.3</th><td>0で標準形を確認してから、0.2〜0.4の間で調整。値を下げるほど元の形に近づきます。</td></tr>
      <tr><th>密度　0.04 → 0.80</th><td>1枚から20枚へ。元の葉は同じ場所・同じ形のまま、別の区画に葉が加わります。</td></tr>
      </table>
      <h2>何を変えたいかで入力を選ぶ</h2>
      <p><b>シード</b>で各葉の輪郭を引き直し、元の数値に戻せば同じ形を再現できます。
      <b>葉の幅</b>と<b>葉の長さ</b>は全体の寸法、<b>ふくらみ</b>は長さに対する中脈の高さです。0にすると葉が平らになります。</p>
      <div class="block compact"><p><b>作例の初期値</b>　密度 0.80　／　形のばらつき 1　／　シード 7</p>
      <p>F12で20枚の全景を試写できます。作例は稜線を見やすくする緑色の標本用マテリアルを使用しています。</p></div>
    """)


def transfer():
    return page(2, "個体差を別の形に移す", """
      <p class="lead">自分のシーンに、アセットブラウザーの「色版 → 配置用」から葉のパッチを一時配置。葉を選び、ジオメトリノードエディターで「IROBAN • 葉のパッチ」を開きます。共有グループ自体を改造する場合は先に作業用オブジェクトを複製し、グループ名の横の使用数を押してノードツリーも独立させます。</p>
      <h2>葉の中で、3つの値はどこへ行くか</h2>
      <p class="compact">フレーム「個体の形 ｜ 配置と独立した乱数」を探してください。</p>
      <div class="flow"><span>IDに固定した輪郭の値</span><i>→</i><span>ばらつき0で標準形</span><i>→</i><span>肩・曲がり・ひねり</span></div>
      <div class="channels"><b>X</b><span>肩の位置</span><div>「肩の偏り」から「肩を先・根側へ」。幅のピークが移動。</div></div>
      <div class="channels"><b>Y</b><span>横曲がり</span><div>「曲がりの強さ」から「端点は軸に戻す」。中脈が横に反る。</div></div>
      <div class="channels"><b>Z</b><span>張り＋ひねり</span><div>「輪郭の張り」と「左右のひねり」に分岐。横幅と折り目の左右差を一緒に変える。</div></div>
      <p class="small">各値の範囲は −ばらつき 〜 ＋ばらつき。出力X／Y／Zと、頂点を動かす方向は別々に決められます。</p>
      <h2>個体IDとローカル座標を分ける</h2>
      <p class="compact">「増える順序 ｜ IDは密度から独立」の「葉IDを保存」は、候補点に整数
      <code>iroban_leaf_id</code> を付与します。「候補ごとに一枚」→「葉の独立した面」で実体化しても、同じ葉の全頂点に同じIDが届きます。</p>
      <p class="compact">原点に重ねた格子を、葉のローカルX＝幅、+Y＝根元から先端、Z＝高さとして成形。
      「根元0 → 先端1」で長手の比率を取り、「葉の局所形状」を作ってから「根元から配置」で各個体の位置を足します。</p>
      <h2>2ノードをコピーし、放熱フィンを反らす</h2>
      <p class="compact">上図の左2ノードだけを選択し、Ctrl+C。受け取りオブジェクトを選びます。エディターが葉のままなら上部のピン留めを解除。受け取り側のツリー名を確認して Ctrl+V。
      2ノード間の配線は残るので、次の4本をつなぎます。</p>
      <div class="block compact"><p><b>①</b> 「名前付き属性」（整数）の <code>rx_part</code> を各フィンで一定にし、乱数の「ID」へ<br>
      <b>②</b> 転用先の整数シード → 乱数の「シード」<br>
      <b>③</b> 転用先の強さ（0〜1） → 「ばらつき0で標準形」の「スケール」<br>
      <b>④</b> そのベクトル出力 → 転用先の変形量を掛けるノードのベクトル入力</p></div>
      <p class="compact">検証例の変形量は <code>rx_flex = 0.20 × t²</code>（高さ比 t は根元0〜頂端1）。
      ④のベクトルに掛けて「位置設定」のオフセットへ。根元を固定したまま頂端ほど変形します。
      1成分だけ使うときは、図の右端のXYZ分離ノードも使います。</p>
      <p class="small">実体化後の各頂点の Index は部品ごとに共通の値を返しません。未接続では、試験の1本のフィンで頂端4点の変位の差が最大0.327 BUでした。接続順とトポロジーの固定された独立片なら「メッシュアイランド」の「アイランドインデックス」も使えます。</p>
    """, "tight")


def performance(benchmark):
    rows = []
    for tag, values in benchmark["aggregate"].items():
        objects = values["patch_objects"]
        total = values["total_leaves"]
        leaves = total // objects
        median = values["wall_ms"]["median"]
        p95 = values["wall_ms"]["p95"]
        faces = values["vertices_faces"][1]
        rows.append(
            f"<tr><td>{objects} パッチ × {leaves} 枚</td><td>{leaves/25:.2f}</td>"
            f"<td>{faces:,}</td><td>{median:.3f}</td><td>{p95:.3f}</td></tr>"
        )
    all_rows = "".join(rows)
    return page(3, "密度を変えたときの負荷", f"""
      <p class="lead">葉のパッチの密度を1枚分だけ変更し、評価後のメッシュが得られるまでの経過時間を計りました。1枚は77頂点・64面。上限は1パッチ25枚です。</p>
      <table class="results"><thead><tr><th>パッチ数 × 各枚数</th><th>密度</th><th>合計面数</th><th>中央値 ms</th><th>p95 ms</th></tr></thead>
      <tbody>{all_rows}</tbody></table>
      <p class="small">p95は、測定値を短い順に並べたとき95%の位置にある値。10個の条件では、独立したメッシュとモディファイアーが同じノードグループを共有し、10件の書き換え後にまとめて1回更新しています。</p>
      <h2>測定条件</h2>
      <p>Linux版 Blender 4.3.2 のバックグラウンド実行。Intel Xeon Platinum 8573C、Blender 2スレッド、コンテナCPU割当は2コア相当です。</p>
      <p>4回の独立起動で条件順をシャッフル。各起動で6巡のウォームアップ後に48巡を記録しました。
      表は各条件192回の経過時間を集計しています。</p>
      <div class="block compact"><p><b>計時の範囲</b>　密度の入力変更、更新通知、依存グラフの同期更新、評価済みメッシュの頂点数・面数の読み取り。ファイルの起動、操作待ち、ビューポートの描画、F12レンダーは計時の対象外です。</p></div>
      <h2>v1.8の実ジオメトリで確認したこと</h2>
      <p class="compact">16枚でシードを7から19へ変更すると、根元・先端を保ったまま16枚すべてで断面幅の分布が変わりました。元のシードへ戻したときの再現性も、保存・再読込後のメッシュで確認しています。</p>
      <p class="small">計測値　<code>qa/leaf_review/benchmark.json</code><br>
      2ノードの転用試験　<code>qa/leaf_review/transfer.json</code>（4.3.2）<br>　　　　　<code>qa/leaf_review/transfer-5.2.5.json</code>（公式Pythonモジュール）<br>形状の試験　<code>qa/leaf_patch/blender-4.3.2/report.json</code><br>
      試写の再現性　<code>qa/leaf_patch/scene-proof.json</code></p>
    """)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "Leaf-Guide.pdf")
    output = parser.parse_args().output.resolve()
    benchmark = json.loads((PROJECT / "qa/leaf_review/benchmark.json").read_text())
    with Image.open(PROJECT / "previews/16_leaf_patch.png") as sheet:
        doc = controls(sheet) + transfer() + performance(benchmark)
    html = ('<!doctype html><html lang="ja"><head><meta charset="utf-8">'
            '<title>色版　葉のパッチ制作カード</title><style>' + STYLE +
            '</style></head><body>' + doc + '</body></html>')
    chromium = which("chromium") or which("google-chrome")
    if not chromium:
        raise RuntimeError("Install Chromium or Google Chrome to render the card.")
    with sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=chromium)
        tab = browser.new_page()
        tab.set_content(html, wait_until="load")
        tab.evaluate("document.fonts.ready")
        tab.emulate_media(media="print")
        for page in tab.locator(".page").all():
            end = page.locator("footer").bounding_box()["y"]
            prev = page.locator("footer").evaluate(
                "(node) => node.previousElementSibling.getBoundingClientRect().bottom")
            if prev >= end - 8:
                raise ValueError(f"Page content overlaps running footer by {prev - end:.1f}px")
        output.parent.mkdir(parents=True, exist_ok=True)
        tab.pdf(path=str(output), prefer_css_page_size=True, print_background=True)
        browser.close()


if __name__ == "__main__":
    main()
