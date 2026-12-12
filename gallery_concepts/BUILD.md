# 展示編の制作手順

リポジトリ直下で実行します。Windows の Blender 4.3.0 で全100点のシーンを生成しました。既存の作品を開いているウィンドウでは実行せず、独立したバックグラウンドプロセスを使います。

## 001〜100

materials/studies.txt の各行が 001 から順番に一つの作例です。項目は題名、形状、照明、床の色、模様、スケール、XYZ 比、ランプ、粗さ、メタリック、コート、バンプ、追加設定、比較値、観察点です。

下記は 051 だけを再生成する例です。番号を省略すると全100件を上書きするので、編集済みなら別の作業コピーを使ってください。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/materials/studio.py -- 051
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/materials/verify.py
python gallery_concepts/src/lessons.py
```

studio.py は同じカメラで通常版と比較版をレンダーし、比較値を元に戻してから保存します。verify.py は各ファイルを開き、ノード名、設定値とポート間のリンクを lessons に書き出してから、新規シーンの球へ材質を割り当てます。公開前にはファイル内の作業用パスやメタデータを点検してください。lessons.py が公開用の catalog.js を更新します。

旧展示の part_a、part_b、旧モバイル PDF、既存のモーション試験は以前の展示に対応しています。

## 途中出力と実験室

カタログを更新後、リポジトリ直下で実行します。既存の出力は上書きされます。各処理は .blend を開いた独立のプロセスで動かしてください。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/materials/passes.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/materials/surfaces.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/lab/build.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_concepts/lab/verify.py
```

passes.py は対象番号を末尾の `-- 001 051` で絞れます。選んだ端子を一時的に放射に接続し、床とライトを隠して Standard でレンダーします。保存済みシーンは変更しません。画像名の数字は配線図のノード番号、-b は変更された設定です。surfaces.py はボリュームの接続を外して同じカメラから撮影します。

lab/build.py は末尾に `-- coords`、`-- mask`、`-- relief`、`-- light` または個別の `-- mask-010` を指定できます。ファイル名の3桁は順に配置した設定のインデックスです。UI の並びは lab/lab.js の experiments に対応します。法線画像と高さ画像は Blender 内で同じ数式から生成し、シーンにパックしています。比較画像は6サンプル、保存ファイルは再レンダー用に24サンプルを設定しました。

verify.py は全75ファイルの設定値、リンク、外部依存、画像の格納状況を確認します。公開前には作業パスのメタデータを別途点検してください。
