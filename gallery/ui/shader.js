"use strict";
// The diagram is a read-only view of the links exported from each Blender file.
window.shaderStudy = function (sheet, item, add) {
  const {nodes, edges} = item.graph;
  const caption = {
    TEX_COORD:"生成座標は物体を囲う箱を基準に、各軸を 0 から 1 に正規化します。UV 展開なしで模様の位置を決められます。",
    MAPPING:"座標に倍率を掛けます。X を大きくすると、横方向に模様が細かくなります。値を下げた軸に沿って模様が伸びます。",
    TEX_NOISE:"座標を連続した濃淡に変えます。スケールが模様の大きさ、細かさが細部の重なり、歪みが輪郭のうねりを決めます。",
    TEX_WAVE:"座標に沿って明暗を繰り返します。スケールで縞の間隔、歪みで縞が蛇行する量を調整します。",
    LAYER_WEIGHT:"視線と面の向きの関係を数値にします。ブレンドを変えると、正面から輪郭までの色の分布が変わります。",
    SEPXYZ:"座標を軸ごとに分け、Z だけを取り出します。下端を 0、上端を 1 として色や質感を変化させます。",
    VALTORGB:"左ほど小さい値、右ほど大きい値に対応します。隣の色との距離を縮めると境界が鋭くなります。",
    BSDF_PRINCIPLED:"粗さを上げると反射が広がります。メタリックは地の色を反射に乗せ、コートはその上に別の反射を作ります。",
    MAP_RANGE:"元の信号の範囲を粗さの幅に置き換えます。変換先の大小を逆にすると、明るい部分ほど滑らかになります。",
    BUMP:"高さの変化から表面の向きを計算します。輪郭を変えずに、反射と陰影で凹凸を見せます。",
    VOLUME_ABSORPTION:"光が内部を進むほど色が濃くなります。吸収の密度と、光が通る実際の厚みが効きます。",
    OUTPUT_MATERIAL:"サーフェスは表面で起こる反射や透過、ボリュームは物体内部での光の変化を受け取ります。",
    "微細な肌":"細かい粒を作る専用のノイズです。大きい模様の配置を保ったまま、表面の粒だけを細かくできます。",
    "層の間隔":"濃淡に倍率を掛けて値の幅を広げます。次のピンポンで折り返す回数が増え、縞が細くなります。",
    "濃淡の反復":"値を 0 → 1 → 0 と折り返し、同じ配色を繰り返します。折り返しの頂点にランプ右端の色が現れます。",
    "交点":"直交する波の値を掛け合わせます。両方が明るくなる糸の交点だけに強い値が残ります。",
    "地金の露出":"しきい値を超えた部分は 1、残りは 0 です。この白黒のマスクで地金と塗装を分けます。",
    "模様の凹凸":"色を決めた信号で大きな凹凸を作り、ノーマル入力から受け取った細かな肌と重ねます。"
  };
  const controls = {
    "伝播のウェイト":"透過する成分の割合です。1 に近いほど背後の光が通り、粗さを上げると像がぼけます。",
    "散乱スケール":"光が内部を進む距離を調整します。物体を小さくしたら、この値も同じ比率で下げます。",
    "薄膜の厚さ (nm)":"膜の厚さをナノメートルで指定します。見る角度ごとに強め合う光の波長が変わります。",
    "異方性":"反射の伸び方です。回転を 0.25 変えると、伸びる方向が 90 度変わります。",
    "シーンのウェイト":"輪郭に柔らかな反射を足す量です。起毛した繊維が斜めからの光を拾う様子を作れます。",
    "放射の強さ":"自ら光る成分の強さです。0 にすると、ライトの光が反射した分だけが残ります。"
  };
  const paints = {VALUE:"#b9c0c4",RGBA:"#f4d067",VECTOR:"#a6a1ff",SHADER:"#83d897"};
  const graph = add(sheet, "section", "", "shader");
  const toolbar = add(graph, "div", "", "graph-bar");
  add(toolbar,"h2","シェーダーノード");
  const tools = add(toolbar,"div");
  const view = add(graph,"div","","viewport");
  const frame = add(view,"div","","frame");
  const scene = add(frame,"div","","scene");
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  scene.append(svg);
  const stages = add(graph,"div","","stage-view");
  const pictures = add(stages,"div","","stage-pictures");
  function pane(){
    const fig=add(pictures,"figure");
    const picture=add(fig,"img");picture.width=448;picture.height=336;
    const label=add(fig,"figcaption");
    return (url,caption)=>{
      if(picture.getAttribute("src")!==url)picture.src=url;
      picture.alt=item.title+"　"+caption;label.textContent=caption;
    };
  }
  const result=pane(),finished=pane();
  const player=add(stages,"div","","stage-player");
  const affected=new Set(item.focus?[item.focus[0]]:[]);
  for(let i=0;i<nodes.length;i++)for(const [a,,b] of edges)if(affected.has(a))affected.add(b);
  const passPath="materials/passes/"+item.id+"/";
  const depth=i=>Math.max(0,...edges.filter(e=>e[2]===i).map(e=>depth(e[0])+1));
  const sequence=nodes.map((_,i)=>i).sort((a,b)=>depth(a)-depth(b)||a-b);
  const previous=add(player,"button","←");
  const title=add(player,"strong");
  const next=add(player,"button","→");
  for(const [button,d] of [[previous,-1],[next,1]]){
    button.type="button";button.setAttribute("aria-label",d<0?"前のノード":"次のノード");
    button.onclick=()=>choose(sequence[(sequence.indexOf(selected)+d+sequence.length)%sequence.length],true);
  }
  const note=add(stages,"p","","stage-note");
  function preview(i){
    const n=nodes[i],edge=edges.find(e=>e[0]===i);
    const final=variant?item.compare:item.image;
    const shader=["BSDF_PRINCIPLED","OUTPUT_MATERIAL","VOLUME_ABSORPTION"].includes(n.type);
    const volume=nodes.some(o=>o.type==="VOLUME_ABSORPTION");
    const bare=volume && n.type!=="OUTPUT_MATERIAL" && shader;
    const caption=n.type==="BUMP"?"法線の向きを RGB で表示":n.type==="MAPPING"?"座標の小数部を RGB で表示":n.type==="TEX_COORD"?"XYZ を RGB で表示":n.label==="層の間隔"?"0〜23 を黒から白で表示":edge?.[4]==="RGBA"?"照明を外した色":"値を白黒で表示";
    const port=edge?.[1]||"ベクトル";
    title.textContent=n.name+(shader?"":"　·　"+port);
    pictures.classList.toggle("single",shader&&!bare);
    const suffix=variant&&affected.has(i)?"-b":"";
    if(bare) result(passPath+"surface"+(variant&&item.test!=="吸収"?"-b":"")+".webp","吸収なし");
    else if(shader)result(final,"完成");
    else result(passPath+i+suffix+".webp",caption);
    finished(final,bare?"吸収を接続":"完成");
    note.textContent=!shader&&!edge?"この出力は仕上がりに接続されていません。":n.type==="VOLUME_ABSORPTION"?"吸収の有無を同じ表面で比較します。":"";
    note.hidden=!note.textContent;
  }

  const inspector = add(graph,"div","","inspector");
  inspector.setAttribute("aria-live","polite");
  const incoming = i => edges.filter(e=>e[2]===i);
  const outgoing = i => edges.filter(e=>e[0]===i);
  const role = i => nodes[i].role || nodes[i].name;
  const rank = i => Math.max(0,...incoming(i).map(e=>1+rank(e[0])));
  const columns = [];
  const cards = [];
  const W=176, gap=55, pad=20;
  let selected=item.focus && !["BSDF_PRINCIPLED","VOLUME_ABSORPTION"].includes(nodes[item.focus[0]].type) ? item.focus[0] : nodes.findIndex(n=>n.type==="VALTORGB");
  let scale=1, variant=0;
  const changing=(i,k)=>item.focus?.[0]===i && item.focus[1]===k;
  const value=(i,k)=>changing(i,k)?item.values[variant]:nodes[i].params[k];
  const gradient="linear-gradient(90deg,"+item.stops.map(([p,c])=>"#"+c+" "+p*100+"%").join(",")+")";
  const ramp = host => {add(host,"span","","gradient").style.background=gradient};
  const primary = n=>n.type==="BSDF_PRINCIPLED"?"#366950":n.type==="OUTPUT_MATERIAL"?"#91493d":
    n.type==="TEX_COORD"||n.type==="LAYER_WEIGHT"?"#8a455a":n.type.startsWith("TEX_")?"#965326":
    ["MAPPING","BUMP","SEPXYZ"].includes(n.type)?"#51478a":"#386979";
  const outputRank=rank(nodes.findIndex(n=>n.type==="OUTPUT_MATERIAL"));
  nodes.forEach((n,i)=>{
    let level=rank(i);
    if(n.type==="VOLUME_ABSORPTION")level=outputRank-1;
    (columns[level]??=[]).push(i);
    const card=add(scene,"button","","node");
    card.type="button";
    card.style.width=W+"px";
    card.setAttribute("aria-label",n.name+" "+(n.role||""));
    const head=add(card,"span",n.name,"node-title");head.style.background=primary(n);
    const sockets={};
    const port=(inlet,key,tint)=>{
      const row=add(card,"span",key,inlet?"inlet":"outlet");
      row.style.setProperty("--socket",paints[tint]||paints.VALUE);
      sockets[(inlet?"i":"o")+key]=row;
    };
    for(const [,key,,,tint] of outgoing(i))if(!sockets["o"+key])port(false,key,tint);
    if(n.type==="VALTORGB")ramp(card);
    const fields=Object.keys(n.params);
    const key=fields.find(k=>changing(i,k))||["スケール","粗さ","倍率","強さ","ブレンド"].find(k=>fields.includes(k))||fields[0];
    let display;
    if(key)display=add(card,"span","","node-value"+(changing(i,key)?" variable":""));
    for(const [,,,label,tint] of incoming(i)) port(true,label,tint);
    cards[i]={card,sockets,key,display};
    card.onclick=()=>choose(i);
  });
  const wires=edges.map(([a,out,b,input,tint])=>{
    const path=document.createElementNS(svg.namespaceURI,"path");
    path.setAttribute("stroke",paints[tint]||paints.VALUE);
    svg.append(path);
    return {path,a,b,out,input};
  });
  function choose(i,recenter=false) {
    selected=i;
    preview(i);
    cards.forEach(({card,display,key},j)=>{
      card.setAttribute("aria-pressed",String(i===j));
      if(display)display.textContent=key+"   "+value(j,key);
    });
    for(const w of wires)w.path.classList.toggle("lit",w.a===i||w.b===i);
    inspector.replaceChildren();
    const n=nodes[i];
    add(inspector,"h3",n.name+(n.role?"　／　"+n.role:""));
    const vor=n.params["特徴"]==="辺との距離"?"セルの境界では距離が 0 になります。ランプの左側を狭くすると細い亀裂になります。":
      outgoing(i)[0]?.[1]==="カラー"?"セルごとに異なる色を出し、明度を使って粒ごとに色を塗り分けます。":"最も近い点からの距離を出します。中心は 0、外へ行くほど大きくなります。";
    add(inspector,"p",caption[n.role]||caption[n.type]||vor);
    if(n.type==="BSDF_PRINCIPLED"){
      for(const [k,msg] of Object.entries(controls)) if(k in n.params)add(inspector,"p",msg);
    }
    if(n.type==="VALTORGB"){
      ramp(inspector);
      const palette=add(inspector,"div","","palette");
      item.stops.forEach(([x,hex])=>{
        const chip=add(palette,"span");
        add(chip,"i").style.backgroundColor="#"+hex;
        add(chip,"span",x+"  #"+hex.toUpperCase());
      });
    }
    const dl=add(inspector,"dl");
    for(const key of Object.keys(n.params)){
      const pair=add(dl,"div","","pair"+(changing(i,key)?" changing":""));
      add(pair,"dt",key);
      add(pair,"dd",value(i,key));
    }
    const flow=add(inspector,"div","","flow");
    for(const [a,out,b,input] of [...incoming(i),...outgoing(i)]){
      const row=add(flow,"div");
      const end=(j,label)=>{
        const el=add(row,j===i?"span":"button",role(j)+" · "+label);
        if(i!==j){el.type="button";el.onclick=()=>choose(j,true);}
      };
      end(a,out);add(row,"small","→");end(b,input);
    }
    if(recenter)center();
  }
  let width,height;
  function center(){
    const c=cards[selected].card;
    view.scrollLeft=(c.offsetLeft+W/2)*scale-view.clientWidth/2;
    view.scrollTop=(c.offsetTop+c.offsetHeight/2)*scale-view.clientHeight/2;
  }
  function zoom(s){
    scale=Math.max(Math.min(1,view.clientWidth/width),Math.min(1.85,s));
    scene.style.transform="scale("+scale+")";
    frame.style.width=width*scale+"px";frame.style.height=height*scale+"px";
    center();
  }
  function layout(){
    if(!view.clientWidth)return;
    const priority=i=>({VALTORGB:-2,BUMP:3,MAP_RANGE:1,VOLUME_ABSORPTION:2}[nodes[i].type]??(nodes[i].role==="微細な肌"?4:0));
    const sizes=columns.map(ids=>ids.reduce((s,i)=>s+cards[i].card.offsetHeight+26,-26));
    width=columns.length*(W+gap)-gap+pad*2;height=Math.max(...sizes)+pad*2;
    const bypass=w=>cards[w.b].card.offsetLeft-cards[w.a].card.offsetLeft>W+gap+2;
    scene.style.width=width+"px";scene.style.height=height+"px";
    columns.forEach((ids,col)=>{
      let top=(height-sizes[col])/2;
      ids.sort((a,b)=>priority(a)-priority(b)).forEach(i=>{
        const c=cards[i].card;
        c.style.left=pad+col*(W+gap)+"px";c.style.top=top+"px";
        top+=c.offsetHeight+26;
      });
    });
    let lane=height-pad;
    height+=wires.filter(bypass).length*13;
    scene.style.height=height+"px";
    for(const wire of wires){
      const {path,a,b,out,input}=wire;
      const x=cards[a].card.offsetLeft+W, X=cards[b].card.offsetLeft;
      const yy=(id,key)=>{const r=cards[id].sockets[key];return cards[id].card.offsetTop+r.offsetTop+r.offsetHeight/2};
      const y=yy(a,"o"+out),Y=yy(b,"i"+input),mid=(X-x)*.49;
      if(bypass(wire)){
        lane+=13;
        const bend=gap/2;
        path.setAttribute("d",`M ${x} ${y} C ${x+42} ${y} ${x+6} ${lane} ${x+bend+18} ${lane} L ${X-bend-18} ${lane} C ${X-6} ${lane} ${X-42} ${Y} ${X} ${Y}`);
        continue;
      }
      path.setAttribute("d","M"+x+" "+y+" C"+(x+mid)+" "+y+" "+(X-mid)+" "+Y+" "+X+" "+Y);
    }
    zoom(Math.min(1.05,Math.max(view.clientWidth < 720 ? .94 : .76,view.clientWidth/width)));
  }
  for(const [txt,label,fn] of [["−","縮小",()=>zoom(scale/1.24)],["全体","全体表示",()=>zoom(Math.min(view.clientWidth/width,1.12))],["＋","拡大",()=>zoom(scale*1.24)]]){
    const btn=add(tools,"button",txt);btn.type="button";btn.setAttribute("aria-label",label);btn.onclick=fn;
  }
  let drag;
  view.onpointerdown=e=>{
    if(e.pointerType!=="mouse"||e.target.closest("button"))return;
    view.setPointerCapture(e.pointerId);
    drag=[view.scrollLeft+e.clientX,view.scrollTop+e.clientY];
  };
  view.onpointermove=e=>{if(drag){view.scrollLeft=drag[0]-e.clientX;view.scrollTop=drag[1]-e.clientY;}};
  view.onlostpointercapture=()=>{drag=null};
  choose(selected);
  let previousWidth=0;
  const resize=new ResizeObserver(()=>{
    if(view.clientWidth && view.clientWidth!==previousWidth){previousWidth=view.clientWidth;layout();}
  });
  resize.observe(graph.parentElement.closest(".notes"));
  sheet.dispose=()=>resize.disconnect();
  requestAnimationFrame(layout);
  return v=>{variant=v;choose(item.focus?.[0]??selected,true);};
};
