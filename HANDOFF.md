# 色版百景をPCで続ける

Gitとブラウザーがあれば一覧を開けます。制作環境は前半が Blender 4.3.2、後半が Blender 4.3.0 です。

1. `git clone https://github.com/blueberry1001/iroban-assets.git`
2. `cd iroban-assets`
3. `gallery_concepts/index.html` が展示編、`gallery/index.html` が部品編です。ローカルHTMLの表示を制限しているブラウザーでは、リポジトリ直下から `python -m http.server 8765 --bind 127.0.0.1` を実行し、http://127.0.0.1:8765/gallery_concepts/ を開きます。

**PC版Codexへの再開プロンプト**

> このフォルダーの色版百景を引き継いでください。HANDOFF.mdとgallery_concepts/README.mdを読み、最初にgit statusと直近の差分を確認してください。展示編051を写真から開き、二つのスケールの比較とノード接続、照明の配置を確認してください。番号と実レンダーだけの一覧を保ち、改善が必要なら詳細画面と生成元を一緒に直してください。公開・配布はせず、試したOSと結果を報告してください。

**編集時に参照した実例**

- GOV.UKは「Continue」と「Save and continue」を操作の違いで書き分けています。作品の保存と、制作条件の参照を別の操作にしました。[Button](https://design-system.service.gov.uk/components/button/)
- デジタル庁は、ボタンの役割ごとの強弱、44 CSS px以上の操作領域、色だけに頼らない区別を示しています。前後・閉じるの記号とキーボードフォーカスを残し、操作領域を広げました。[ボタンの使い方](https://design.digital.go.jp/components/button/usage/)
