"""Compile the offline, file:// friendly gallery from catalog.json."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
catalog=json.loads((root/'catalog.json').read_text())
page=r'''<!doctype html><html lang="ja"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>色版 ｜ 051–100</title>
<style>
*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#f6f4ed;color:#262821;font:16px/1.65 system-ui,"Yu Gothic",sans-serif}
main{max-width:1500px;margin:auto;padding:clamp(16px,4.6vw,76px);display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:clamp(28px,4vw,64px) clamp(16px,2.6vw,46px)}
button,a{font:inherit;color:inherit}button{cursor:pointer}.tile{border:0;text-align:left;padding:0;background:none;min-width:0}.tile img{display:block;width:100%;height:auto}.tile span{display:block;font:13px/1.3 ui-monospace,monospace;letter-spacing:.05em;margin-top:8px}
:focus-visible{outline:3px solid #275651;outline-offset:3px}dialog{background:#f8f6ef;color:inherit;border:0;padding:0;width:min(850px,94vw);max-height:92dvh}dialog::backdrop{background:rgba(21,24,22,.72)}.sheet{padding:clamp(18px,4vw,42px)}.top{display:flex;justify-content:space-between;align-items:center}.close{background:none;border:1px solid #7d7d71;padding:4px 12px}#hero{width:100%;margin-top:16px;max-height:46vh;object-fit:contain;background:#e6e4db}h1{font-size:clamp(23px,4vw,38px);font-weight:560;margin:.55em 0 .15em}p{margin:.25em 0 1em}dt{font-size:.87em;color:#56594e;margin-top:.7em}dd{margin:0}ul{margin:.25em 0;padding-left:1.25em}
@media (max-width:560px){main{grid-template-columns:1fr 1fr;gap:24px 12px;padding:14px}.tile span{font-size:12px}}
</style><main aria-label="色版の作品一覧"></main><dialog aria-labelledby="name"><div class="sheet"><div class="top"><span id="ident"></span><button class="close" type="button" autofocus>閉じる</button></div><img id="hero" alt=""><h1 id="name"></h1><p id="use"></p><dl><dt>作り方</dt><dd id="recipe"></dd><dt>調整項目</dt><dd><ul id="controls"></ul></dd><dt>色版と組み合わせる</dt><dd id="reuse"></dd></dl><a id="scene" download>編集用の .blend</a></div></dialog>
<script id="data" type="application/json">__DATA__</script>
<script>
const rows=JSON.parse(document.getElementById('data').textContent);
const $=s=>document.querySelector(s), grid=$('main'),dialog=$('dialog');
function detail(row){
  const {list,detail:d}=row;
  $('#ident').textContent=list.number+'　'+d.category;$('#name').textContent=d.title;$('#hero').src=list.image;$('#hero').alt=d.title;
  $('#use').textContent=d.use;$('#recipe').textContent=d.construction;
  $('#controls').replaceChildren(...d.parameters.map(p=>{const li=document.createElement('li');li.textContent=p.label+'　'+p.default+' '+p.unit+'（'+p.min+'〜'+p.max+'）';return li}));
  $('#reuse').textContent=d.iroban;$('#scene').href=d.scene;dialog.showModal();dialog.scrollTop=0;
}
for(const row of rows){
  const btn=document.createElement('button'),img=new Image(),n=document.createElement('span');
  btn.type='button';btn.className='tile';btn.setAttribute('aria-label',row.list.number+' の詳細を開く');
  img.src=row.list.image;img.loading='lazy';img.alt='';img.width=480;img.height=380;n.textContent=row.list.number;
  btn.append(img,n);btn.addEventListener('click',()=>detail(row));grid.append(btn);
}
$('.close').addEventListener('click',()=>dialog.close());
dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()}});
</script></html>'''
(root/'index.html').write_text(page.replace('__DATA__',json.dumps(catalog['items'],ensure_ascii=False).replace('</','<\\/')))

