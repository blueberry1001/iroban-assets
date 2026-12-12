# 展示編のビルド

リポジトリには、両協力ブランチの写真、各案の編集済み .blend、アペンド用のデータブロック、制作時に使ったシーンまたは再生成コードを収録しています。番号との対応は各 part の **entries.json** から追えます。

- 001–050 の元資料と初期実装は **contrib/eevee-studies-001-050**。元の写真と照合した配置用ファイルは **part_a/assets**、生成コードは **part_a/src/build_assets.py** です。
- 051–100 の元資料と初期実装は **contrib/studies-051-100**。親子関係・アニメーション・ノードを含む配置用ファイルは **part_b/assets** です。
- 部品編は **gallery/src/build.py** から各カテゴリを生成します。[部品編の生成手順](../gallery/README.md)

## 配布フォルダーの構築

リポジトリ直下から実行してください。Python 3、Pillow（WebP対応）、ReportLabを使用します。100枚ずつの .blend と撮影画像を生成済みの場合、配布フォルダーをまとめる工程で再レンダーは不要です。

```sh
python gallery/src/proof_book.py
python gallery_concepts/src/assemble.py /tmp/iroban-studio-final
python gallery_concepts/src/release.py kit /tmp/iroban-studio-final /tmp/dist v2.0.0
python gallery_concepts/src/release.py history /tmp/iroban-studio-final /tmp/dist v2.0.0
```

履歴版を作る際は、リリースタグを付けたmainのコミットをチェックアウトします。履歴を復元したクローンでは、先に `git branch contrib/eevee-studies-001-050 origin/contrib/eevee-studies-001-050` と `git branch contrib/studies-051-100 origin/contrib/studies-051-100` を実行して協力ブランチをローカルに用意してください。

モバイル用のPDFは **src/mobile_book.py** を使います。リンク先には同じ版の制作ZIPのURLを渡します。PDFは全体の写真一覧から各案の詳細へ移動でき、詳細からも元の一覧に戻れます。
