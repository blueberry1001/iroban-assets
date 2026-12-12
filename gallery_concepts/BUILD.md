# 展示編の制作手順

リポジトリ直下で実行します。Windows の Blender 4.3.0 で後半のシーンを生成しました。既存の作品を開いているウィンドウでは実行せず、独立したバックグラウンドプロセスを使います。

## 001〜050

part_a/metadata/eevee-001-050.json が元の照明、カメラ、材質の設定です。part_a/src/build_assets.py が編集用データを作ります。src/light_notes.txt は番号順の観察ポイントです。

## 051〜100

materials/studies.txt の各行が 051 から順番に一つの作例です。項目は題名、形状、照明、床の色、模様、スケール、XYZ 比、ランプ、粗さ、メタリック、コート、バンプ、追加設定、比較値、観察点です。

下記は 051 だけを再生成する例です。番号を省略すると後半全件を上書きするので、編集済みなら別の作業コピーを使ってください。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/materials/studio.py -- 051
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/materials/verify.py
python gallery_concepts/src/lessons.py
```

studio.py は同じカメラで通常版と比較版をレンダーし、比較値を元に戻してから保存します。verify.py は各ファイルを開き、ノードのリンクを lessons に書き出してから、新規シーンの球へ材質を割り当てます。公開前にはファイル内の作業用パスやメタデータを点検してください。lessons.py が公開用の catalog.js を更新します。

旧造形編の part_b、旧モバイル PDF、既存のモーション試験は以前の展示に対応しています。
