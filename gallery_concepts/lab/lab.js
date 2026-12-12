"use strict";
const experiments={
 coords:{
  title:"模様はどこに貼り付く？", start:["110","120"], shared:0,
  fields:[["形",["球","円柱","波板"]],["座標",["生成","オブジェクト","UV"]],["スケール",["5","10"]]],
  focus:"生成は各軸の長さを 0〜1 に収めます。オブジェクトはローカル座標、UV は展開図を使います。",
  see:["球の上端まで線を追い、極で模様が集まる貼り方を探してください。","円柱の側面と上面の境目を見ます。UV は展開図のどこに面があるかで、柄のつながり方が変わります。","波板の折れ目を見ます。立体の中を切る市松と、板の面に沿って続く市松の違いが出ます。"],
  steps:["シェーダーエディターで「テクスチャ座標」「チェッカーテクスチャ」「プリンシプルBSDF」を追加します。","テクスチャ座標から選んだ出力をチェッカーの「ベクトル」へ。UV を使う場合は先に UV 展開します。波板の UV は横と高さをそれぞれ 0〜1 に割り当てています。","色を #123F40 と #F8CF91 に設定し、カラーを BSDF のベースカラーへ。粗さは 0.38。スケールを倍にすると一辺の模様の間隔が半分になります。"],
  practice:"細長い瓶の水玉を丸く保つには？",ref:"016"
 },
 mask:{
  title:"白と黒で材質を塗り分ける",start:["010","020"],shared:0,
  fields:[["質感",["琺瑯と銅","砂岩と苔","乾いた土と水"]],["境界の中心",["0.41","0.50","0.59"]],["マスク",["そのまま","反転"]]],
  focus:"白はミックスシェーダーの下側、黒は上側の入力です。切り替えの幅を 0.045 に保ち、位置だけを変えます。",
  see:["白が銅、黒が青い琺瑯です。白黒表示にしてから、縦の反射が強く出る場所を予想します。","白が苔、黒が石です。苔だけに細かい凹凸があるため、色の境目で光の散り方も変わります。","白が濡れた面、黒が乾いた面です。光源が映る場所とマスクの白い部分を見比べます。"],
  steps:["生成座標 → ノイズテクスチャ（スケール 4.8、細かさ 5）→ 係数をカラーランプにつなぎます。","ランプの二つの位置は、選んだ中心値から ±0.0225。反転は位置を保って黒と白を入れ替えます。出力をミックスシェーダーの係数へつなぎます。","二つのプリンシプルBSDF をミックスの上と下へ接続し、結果をマテリアル出力へ。白黒表示はこの係数だけを放射で確認した画像です。保存されるファイルは材質を合成した状態です。"],
  practice:"塗装の色を残し、地金の面積だけを変えるには？",ref:"011"
 },
 relief:{
  title:"凹凸は輪郭まで変わる？",start:["011","211"],shared:1,
  fields:[["手法",["バンプ","法線マップ","実変位"]],["視点",["斜め上","すれすれ"]],["高さ",["0.042 m","0.145 m"]]],
  focus:"バンプは高さから、法線マップは RGB から表面の向きを決めます。実変位は頂点の位置を動かします。",
  see:["中央の明暗に加え、板の奥の縁を追ってください。表面の盛り上がりとシルエットを分けて見ます。","板の手前の縁と床の影に注目。頂点が動くと、奥の山が手前の山に隠れます。"],
  steps:["一辺 2.7 m の平面を UV 展開し、6 × 6 の連続した山を用意します。各ファイルには対応する画像が埋め込まれています。画像の色空間は Non-Color です。","バンプは高さ画像 → バンプの高さ → BSDF のノーマル。距離に選んだ高さを入れます。法線マップは同じ高さの傾きから作った RGB 画像を「ノーマルマップ」（タンジェント空間、強さ 1）経由で接続します。","実変位は高さ画像 → ディスプレイスメント（中間レベル 0、スケールは選択値）→ マテリアル出力の変位。Cycles で実変位を有効にし、平面をシンプルで細分化します。レンダー時のレベルは 9 です。"],
  practice:"青磁の細いひびにはどの方法が向く？",ref:"051"
 },
 light:{
  title:"反射を広げる二つの方法",start:["000","002"],shared:0,
  fields:[["被写体",["黄銅の球","青磁の瓶","漆の椀"]],["粗さ",["0.085","0.285","0.58"]],["主光の幅",["0.24 m","1.15 m","3.6 m"]]],
  focus:"主光は 420 W、発光面の縦寸法は 4 m。横幅だけを変えると映る光の形が変わり、粗さを上げると縁がぼけます。",
  see:["左の明るい帯を追います。右の細い反射まで同時にぼけるのはどちらの操作でしょう。","瓶の肩で光が曲がる部分を見ます。幅を固定して粗さを変えると、暗い部分にも反射が広がります。","椀の外と内に映る光を探します。形が同じまま、幅と縁の鋭さを別々に比べます。"],
  steps:["プリンシプルBSDF で粗さを設定。黄銅は #E2A252、メタリック 1。青磁は #65A999、漆は #241521 で、どちらもメタリック 0。反射を追いやすいようコートは加えていません。","主光は長方形のエリアライト。位置 (−3, −2, 3) m、420 W、高さ 4 m、色 #FFF1DB。被写体の中心に向け、横幅だけを変えます。","副光は (2, 1.8, 2.6) m、480 W、0.36 × 3 m。正面の補助光は (0, −4, 4) m、135 W、4 × 3 m。二灯の出力と位置を固定します。"],
  practice:"黒い瓶に細い輪郭を残すには？",ref:"091"
 }
};
const exercises={
 coords:{
  task:"波板の上で、一枚の展開図に沿う市松と、物体のローカル座標を使う市松を比べてください。マスの倍率はそろえます。",
  run:([a,b])=>a[0]!==2?"形を波板にします。":a[2]!==b[2]?"A と B のスケールをそろえます。":a[1]+b[1]!==3?"オブジェクトと UV を一つずつ選びます。":"",
  result:"UV は展開図に沿って続き、オブジェクトは立体に配置した市松を波板で切ったように見えます。"
 },
 mask:{
  task:"琺瑯の青と銅の位置を、境界の形を変えずに入れ替えてください。",
  run:([a,b])=>a[0]!==0?"琺瑯と銅を選びます。":a[1]!==b[1]?"境界の中心がずれています。両方を同じ値にします。":a[2]===b[2]?"片方だけマスクを反転してください。":"",
  result:"白と黒が入れ替わりました。白黒マスクと完成像を行き来すると、同じ境界を確かめられます。"
 },
 relief:{
  task:"同じ高さで、シルエットまで変わる方法と、RGB で面の向きを変える方法をすれすれの視点から比べてください。",
  run:([a,b])=>a[1]!==1?"すれすれの視点にします。":a[2]!==b[2]?"高さを同じにします。":a[0]+b[0]!==3?"片方は実変位、もう片方は法線マップにします。":"",
  result:"法線マップは明暗だけを変え、実変位は手前の縁と床に落ちる影も変えます。"
 },
 light:{
  task:"黄銅の球で、ライトを動かさずに、B の左右両方の反射を A よりぼかしてください。",
  run:([a,b])=>a[0]!==0?"黄銅の球を選びます。":a[2]!==b[2]?"主光の幅を同じにします。":a[1]>=b[1]?"B の粗さを A より大きくします。":"",
  result:"両方の光が同時にぼけました。主光の幅だけを広げたときは、右の副光の映り方が保たれます。"
 }
};
const $=s=>document.querySelector(s);
const add=(el,tag,text,cl)=>{
 const n=document.createElement(tag);if(cl)n.className=cl;if(text)n.textContent=text;el.append(n);return n;
};
let key,lab,states,showMask=false,wipe=false;
function syncMode(){
 $(".images").classList.toggle("wipe",wipe);
 $("#split").hidden=!wipe;
 $("#pair").setAttribute("aria-pressed",!wipe);
 $("#wipe").setAttribute("aria-pressed",wipe);
 $("#mask").hidden=key!=="mask";
 $("#mask").setAttribute("aria-pressed",showMask);
}
function draw(){
 syncMode();
 $("#feedback").textContent="";
 $("#error").hidden=true;
 const parts=states.map(state=>state.join(""));
 for(let i=0;i<2;i++){
  const base=key+"-"+parts[i];
  const img=$(i?"#right":"#left"),side=document.querySelectorAll(".side")[i];
  const label=states[i].map((choice,j)=>lab.fields[j][1][choice]).join(" ／ ");
  img.alt=(i?"B":"A")+"　"+label+(showMask?"　白黒マスク":"");
  img.src="images/"+base+(showMask?"-mask.png":".webp");
  side.querySelector("a").href="assets/"+base+".blend";
  side.querySelector("a").setAttribute("aria-label",img.alt.slice(0,1)+" の Blender シーンを保存 "+label);
 }
 for(const btn of document.querySelectorAll(".seg button")){
  btn.setAttribute("aria-pressed",states[+btn.dataset.side][+btn.dataset.axis]===+btn.dataset.index);
 }
 const same=parts[0]===parts[1];
 const diff=states[0].map((x,i)=>x===states[1][i]?null:i).filter(i=>i!==null);
 const specific={
  coords:["","","スケールを倍にした側は、同じ長さに入るマスの数が倍になります。"],
  mask:["","反転していないとき、中心値を高くすると白い領域が狭くなります。","境界の形を保ったまま、二つの材質の担当する場所が入れ替わります。"],
  relief:["バンプと法線マップは面の向きを変え、実変位だけが輪郭を動かします。","","高さを増やすと山の斜面が急になります。実変位では、山が落とす影にも注目してください。"],
  light:["","粗さが大きい側では、主光だけでなく右の細い副光の輪郭もぼけます。","幅が変わるのは左の主光です。右側の副光は同じ形を保ちます。"]
 };
 const message=diff.length===1?specific[key][diff[0]]:"";
 $("#observe").textContent=(same?"今は同じ条件です。片方の設定を一つ変えてみましょう。":lab.see[states[0][lab.shared]])+" "+(message||lab.focus);
 syncURL();
}
function syncURL(){
 const hash=[key,...states.map(x=>x.join("")),Number(wipe),Number(showMask),$("#split").value].join("-");
 if(location.hash!=="#"+hash)history.replaceState(null,"","#"+hash);
}
function field(host,axis,side){
 const [title,opts]=lab.fields[axis];
 const row=add(host,"div","","setting");
 add(row,"span",title,"label");
 const buttons=add(row,"div","","seg");
 buttons.setAttribute("role","group");
 buttons.setAttribute("aria-label",(axis===lab.shared?"共通":side?"B":"A")+" "+title);
 opts.forEach((opt,j)=>{
  const b=add(buttons,"button",opt);b.type="button";
  Object.assign(b.dataset,{axis,side,index:j});
  b.onclick=()=>{
   if(axis===lab.shared)states.forEach(st=>st[axis]=j);
   else states[side][axis]=j;
   draw();
  };
 });
}
function init(reset=false){
 const [slug,a,b,mode,bw,split]=location.hash.slice(1).split("-");
 key=Object.hasOwn(experiments,slug)?slug:"coords";lab=experiments[key];
 const ok=v=>!!v&&/^\d{3}$/.test(v)&&[...v].every((ch,i)=>+ch<lab.fields[i][1].length);
 const valid=!reset&&ok(a)&&ok(b)&&a[lab.shared]===b[lab.shared];
 states=(valid?[a,b]:lab.start).map(v=>Array.from(v,Number));
 wipe=valid?mode==="1":matchMedia("(max-width: 700px)").matches;
 showMask=!!valid&&key==="mask"&&bw==="1";
 $("#split").value=valid&&/^\d{1,3}$/.test(split)?Math.min(100,+split):50;applySplit();
 for(const a of document.querySelectorAll("nav a")){
  if(a.hash==="#"+key)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
 }
 $("h1").textContent=lab.title;document.title=lab.title+" ｜ 色版百景";
 $("#shared").replaceChildren();field($("#shared"),lab.shared,0);
 document.querySelectorAll(".params").forEach((host,i)=>{
  host.replaceChildren();lab.fields.forEach((_,axis)=>{if(axis!==lab.shared)field(host,axis,i)});
 });
 $("#try").open=false;
 $("#task").textContent=exercises[key].task;
 $("details").open=false;$("ol").replaceChildren();
 for(const step of lab.steps)add($("ol"),"li",step);
 $("#practice").replaceChildren();
 const link=add($("#practice"),"a",lab.ref+"　"+lab.practice+" →");link.href="../index.html#"+lab.ref;
 draw();
}
function applySplit(){
 $(".images").style.setProperty("--split",$("#split").value+"%");
 $("#split").setAttribute("aria-valuetext","A "+$("#split").value+"%、B "+(100-$("#split").value)+"%");
}
$("#split").oninput=applySplit;
$("#split").onchange=syncURL;
$("#mask").onclick=()=>{showMask=!showMask;draw()};
$("#pair").onclick=()=>{wipe=false;draw()};
$("#wipe").onclick=()=>{wipe=true;draw()};
$("#check").onclick=()=>{
 const ex=exercises[key],hint=ex.run(states);
 $("#feedback").textContent=hint?"ヒント　"+hint:"できました。"+ex.result;
};
$("#reset").onclick=()=>init(true);
for(const img of document.images)img.onerror=()=>{$("#error").hidden=false};
window.addEventListener("hashchange",()=>init());
init();
