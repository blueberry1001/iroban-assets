"use strict";

(() => {
  const items = window.IROBAN_CATALOG;
  const find = (id) => document.getElementById(id);
  if (!Array.isArray(items) || items.length === 0) {
    find("catalog-error").hidden = false;
    return;
  }

  const grid = find("gallery");
  const dialog = find("detail");
  const cardButtons = [];
  let current = 0;
  let opener = null;
  const types = { Material: "マテリアル", Collection: "コレクション", Object: "オブジェクト" };

  function setEntry(id) {
    const url = new URL(location.href);
    url.hash = id;
    history.replaceState(null, "", url.href);
  }

  function lesson(item) {
    const plate = find("work-image").parentElement;
    plate.querySelector(".switcher")?.remove();
    find("lesson")?.dispose?.();
    find("lesson")?.remove();
    if (!item.graph) return;
    const add = (parent, tag, text, css) => {
      const el = document.createElement(tag);
      if (css) el.className = css;
      if (text) el.textContent = text;
      parent.append(el);
      return el;
    };
    const sheet = document.createElement("section");
    sheet.id = "lesson";
    find("work-file").before(sheet);
    const showVariant = window.shaderStudy(sheet,item,add);
    if (item.compare) {
      const bar = add(plate, "div", "", "switcher");
      bar.setAttribute("role", "group");
      bar.setAttribute("aria-label", "設定別の実レンダー");
      const unit = item.test === "主光の幅" ? " m" : item.test === "主光の出力" ? " W" : item.test === "薄膜" ? " nm" : "";
      add(bar, "span", item.test);
      item.values.forEach((v, i) => {
        const btn = add(bar, "button", v + unit);
        btn.type = "button";
        btn.setAttribute("aria-pressed", String(!i));
        btn.addEventListener("click", () => {
          const img = find("work-image");
          showVariant(i);
          if(item.test.startsWith("主光")){
            const light=sheet.querySelector(".light-settings .spec");
            const [,power,w,h]=item.lights[0];
            light.querySelector("strong").textContent="主光　エリア　"+(item.test==="主光の出力"?v:power)+" W";
            light.querySelector("p").textContent=(item.test==="主光の幅"?v:w)+" × "+h+" m";
          }
          img.src = i ? item.compare : item.image;
          img.alt = item.title + "　" + item.test + " " + v + unit;
          for (const b of bar.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b === btn));
        });
      });
    }
    const swatch = (parent, hex, text) => {
      const cell = add(parent, "span", "", "swatch");
      add(cell, "i").style.backgroundColor = "#" + hex;
      add(cell, "span", text + "  #" + hex.toUpperCase());
    };
    const xyz = v => "(" + v.join(", ") + ")";
    const light = (host, spec, index) => {
      const [kind, pos, to, power, w, h, col] = spec;
      const type = kind === "AREA" ? "エリア" : kind === "SUN" ? "サン" : "スポット";
      const size = kind === "AREA" ? w + " × " + h + " m" : kind === "SUN" ? "角度 " + w + "°" : w + "°　ブレンド " + h + "　半径 0.06 m";
      const line = add(host, "div", "", "spec");
      add(line, "strong", (item.rig ? "" : ["主光　","副光　","補助光　"][index]) + type + "　" + power + (kind === "SUN" ? " W/m²" : " W"));
      add(line, "p", size);
      add(line, "p", xyz(pos) + " → " + xyz(to));
      if (typeof col === "string") swatch(line, col, "");
      else add(line, "p", "リニア RGB　" + col.join(" / "));
    };
    const lighting = () => {
      add(sheet, "h2", "光の作り方");
      add(sheet, "p", item.lighting);
      const settings = add(sheet, "details", "", "light-settings");
      add(settings, "summary", "光源の配置とカメラ設定");
      add(settings, "p", "位置 → 狙う点の順に XYZ を m で表記。エリアは長方形で幅 × 高さ。");
      const target = [0, 0, item.target];
      const lights = item.rig || item.lights.map(([pos,...rest]) => ["AREA",pos,target,...rest]);
      lights.forEach((spec, i) => light(settings, spec, i));
      const [pos, to, lens] = item.rig ? item.camera : [item.camera[0], target, item.camera[1]];
      add(settings, "p", "カメラ " + lens + " mm　" + xyz(pos) + " → " + xyz(to));
      add(settings, "p", (item.rig ? "EEVEE · AgX" : "Cycles · AgX / Medium High Contrast") + "　ワールド強度 " + (item.world ?? 0.32));
      if (item.floor) swatch(settings, item.floor, "床　粗さ 0.79");
    };
    const guide=add(sheet,"details","","steps");
    add(guide,"summary","シェーダーの作り方");
    add(guide,"p","Cycles で新規マテリアルを作り、プリンシプルBSDF を出力のサーフェスにつなぎます。");
    const steps=add(guide,"ol");
    for(const step of item.steps){
      const li=add(steps,"li",step);
      if(step.includes("sRGB")){
        const chips=add(li,"div","","stops");
        item.stops.forEach(([pos,hex])=>swatch(chips,hex,pos));
      }
    }
    lighting();
    const category=item.test.startsWith("主光")?"light":item.test==="金属境界"?"mask":item.test==="バンプ"?"relief":"coords";
    const names={light:"光と粗さ",mask:"マスク",relief:"凹凸",coords:"座標"};
    const link=add(sheet,"a",names[category]+"の実験室へ →","lab-related");
    link.href="lab/index.html#"+category;

  }

  function showDetails(index) {
    current = (index + items.length) % items.length;
    const item = items[current];
    const type = types[item.kind];
    const path = item.file.split("/");
    const filename = path.pop();
    const assetFolder = path.join("/");
    find("work-id").textContent = item.id;
    find("work-count").textContent = String(items.length);
    find("work-title").textContent = item.title;
    find("work-description").textContent = item.description;
    find("work-category").textContent = item.category === type ? type : [item.category, type].filter(Boolean).join("　／　");
    find("work-controls").textContent = item.controls || "";
    find("controls-section").hidden = !item.controls || item.controls === item.lighting;
    const image = find("work-image");
    image.alt = item.title + "の試写";
    image.src = item.image;
    if (dialog.open || location.hash) setEntry(item.id);
    const recipe = find("recipe-info");
    recipe.open = false;
    recipe.hidden = !item.recipe;
    find("work-recipe").textContent = item.recipe || "";
    find("material-tip").textContent = item.materialTip || "";
    const file = find("work-file");
    file.href = item.file;
    file.download = filename;

    const apply = {
      Material: "使いたいメッシュを選び、マテリアルプロパティのマテリアル一覧から「" + item.asset + "」を割り当てます。",
      Collection: "中のライトやモディファイアーを編集するには、「コレクションのインスタンス」をオフにして確定し、アウトライナーで対象を選びます。一組のまま移動・回転したいときはオンにします。",
      Object: "シーンに追加された「" + item.asset + "」を選び、G で移動、R で回転します。"
    };
    const list = find("import-steps");
    list.replaceChildren();
    const select = "「" + filename + "」を開き、" + item.kind + " →「" + item.asset + "」を選択します。";
    for (const step of ["作業中の Blender ファイルで「ファイル → アペンド」を開きます。", select, apply[item.kind]]) {
      const row = document.createElement("li");
      row.textContent = step;
      list.append(row);
    }
    const drop = {
      Material: "3Dビューポートの適用したいメッシュへドラッグします。",
      Collection: "3Dビューポートの配置したい場所へドラッグし、追加されたコレクションインスタンスを移動・回転します。",
      Object: "3Dビューポートの配置したい場所へドラッグします。"
    };
    find("browser-instructions").textContent =
      "「編集 → プリファレンス → ファイルパス → アセットライブラリ」で、展開した「" + assetFolder + "」フォルダーを登録します。アセットブラウザーで「" +
      item.asset + "」を検索し、" + drop[item.kind];
    find("browser-help").open = false;
    const parts = (item.parts || []).filter((part) => /^\d{3}$/.test(part.id) && part.title);
    const links = find("related-parts");
    links.replaceChildren();
    for (const part of parts) {
      const link = document.createElement("a");
      link.href = (window.IROBAN_PARTS_PATH || "parts/index.html") + "#" + part.id;
      link.textContent = part.id + "　" + part.title;
      link.addEventListener("click", () => history.replaceState({ irobanReturn: item.id }, ""));
      const row = document.createElement("li");
      row.append(link);
      links.append(row);
    }
    find("related-section").hidden = parts.length === 0;
    lesson(item);
    find("detail-scroll").scrollTop = 0;
  }

  function open(index, button) {
    opener = button;
    showDetails(index);
    dialog.showModal();
    if (items[index].steps || items[index].rig) setEntry(items[index].id);
    find("close").focus({ preventScroll: true });
  }

  const cards = document.createDocumentFragment();
  const study = document.body.classList.contains("study");
  let series = cards;
  items.forEach((item, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "card";
    button.setAttribute("aria-label", item.id + " " + item.title + "の詳細");
    button.setAttribute("aria-haspopup", "dialog");
    const image = document.createElement("img");
    image.alt = "";
    image.decoding = "async";
    image.loading = index < 8 ? "eager" : "lazy";
    image.width = 600;
    image.height = 480;
    image.src = item.image;
    const number = document.createElement("span");
    number.className = "card-number";
    number.textContent = item.id;
    if (study) {
      if (index % 10 === 0) {
        series = document.createElement("div");
        series.className = "series";
        cards.append(series);
      }
      const photo = document.createElement("span");
      photo.className = "photo";
      photo.append(image);
      const colors = document.createElement("span");
      colors.className = "pigments";
      colors.setAttribute("aria-hidden", "true");
      const stops = item.stops;
      for (let i=0, count=Math.min(5,stops.length); i<count; i++) {
        const sample = document.createElement("i");
        sample.style.backgroundColor = "#" + stops[Math.round(i*(stops.length-1)/Math.max(count-1,1))][1];
        colors.append(sample);
      }
      number.append(colors);
      button.append(photo, number);
    } else {
      button.append(image, number);
    }
    button.addEventListener("click", () => open(index, button));
    cardButtons.push(button);
    series.append(button);
  });
  grid.append(cards);

  find("close").addEventListener("click", () => dialog.close());
  find("previous").addEventListener("click", () => showDetails(current - 1));
  find("next").addEventListener("click", () => showDetails(current + 1));
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => {
    const clear = new URL(location.href);
    clear.hash = "";
    if (location.hash || history.state?.irobanReturn) history.replaceState(null, "", clear.href);
    if (opener) opener.focus({ preventScroll: true });
  });
  dialog.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      showDetails(current + (event.key === "ArrowRight" ? 1 : -1));
    }
  });

  function restoreEntry() {
    const id = location.hash.slice(1) || history.state?.irobanReturn;
    const index = items.findIndex((item) => item.id === id);
    if (index === -1) return;
    if (dialog.open) {
      showDetails(index);
    } else {
      cardButtons[index].scrollIntoView({ block: "center" });
      open(index, cardButtons[index]);
    }
  }
  window.addEventListener("hashchange", restoreEntry);
  window.addEventListener("pageshow", restoreEntry);

  grid.addEventListener("keydown", (event) => {
    const button = event.target.closest(".card");
    if (!button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const index = cardButtons.indexOf(button);
    if (study && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
      event.preventDefault();
      const box = button.getBoundingClientRect();
      const cx = box.left + box.width / 2;
      let best = Infinity, next = button;
      for (const candidate of cardButtons) {
        const rect = candidate.getBoundingClientRect();
        const gap = event.key === "ArrowDown" ? rect.top-box.bottom : box.top-rect.bottom;
        if (gap < -1) continue;
        const score = gap + Math.abs(cx-rect.left-rect.width/2)*.35;
        if (score < best) { best = score; next = candidate; }
      }
      next.focus();
      return;
    }
    const columns = getComputedStyle(grid).gridTemplateColumns.split(" ").length;
    const destinations = {
      ArrowRight: index + 1, ArrowLeft: index - 1,
      ArrowDown: index + columns, ArrowUp: index - columns,
      Home: 0, End: cardButtons.length - 1
    };
    if (Object.hasOwn(destinations, event.key)) {
      event.preventDefault();
      const target = Math.max(0, Math.min(cardButtons.length - 1, destinations[event.key]));
      cardButtons[target].focus();
    }
  });
})();
