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
    find("controls-section").hidden = !item.controls;
    const image = find("work-image");
    image.alt = item.title + "の試写";
    image.src = item.image;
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
    find("detail-scroll").scrollTop = 0;
  }

  function open(index, button) {
    opener = button;
    showDetails(index);
    dialog.showModal();
    find("close").focus({ preventScroll: true });
  }

  const cards = document.createDocumentFragment();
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
    button.append(image, number);
    button.addEventListener("click", () => open(index, button));
    cardButtons.push(button);
    cards.append(button);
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
