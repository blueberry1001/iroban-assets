# 生成・検証

コードは `src/`、アセットブラウザー用の埋め込み画像は `assets/`、実機の検証ログは `qa/` にあります。普段の利用にはBlenderでファイルを開くだけで十分です。

## 作例を再生成する

Blender 4.3.2がPATHにある環境で、展開先のルートから実行します。生成先には新しいファイル名を指定してください。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build_kit.py -- IROBAN-rebuilt.blend
blender -b IROBAN-rebuilt.blend --python-exit-code 1 -P src/render_looks.py -- renders 100
```

1行目は素材、モデル、撮影シーンとアセット画像を組み込んだ .blend を生成します。2行目は二色刷り3種を100%解像度で試写します。素材のサムネイルを刷り直すには `src/asset_swatches.py -- assets` をBlenderの `-P` で実行します。見本帳の再レイアウトは通常のPython、Pillow、Noto CJK JPフォントを使用します。

## 検証を再実行する

標準のPython 3とBlenderが必要です。動画試験はさらにFFmpeg・ffprobe（H.264エンコード）を使用。各検証は新しいBlenderプロセスでファイルを開きます。出力ディレクトリには未使用の名前を指定してください。

```sh
python src/verify_release.py IROBAN-rebuilt.blend checks
python src/verify_release.py IROBAN-rebuilt.blend checks-ink --suite materials
```

| 検証 | 確認内容 |
| --- | --- |
| materials | 4.3のファイルヘッダー、外部参照、独立アペンド。試験球の6入力を一つずつ変更し、基準画像と画素比較。 |
| outputs | 紙目まで含むカラー出力の再現、明部マスクの変化、再読込した各アセットのサムネイルとカタログ。 |
| knobs | 3種の形状、溝数と寸法変化、閉じたメッシュと面の向き。 |
| lights | 2灯ずつの独立アペンド、固定カメラで照明だけを交換した比較。 |
| halftone | UVを持たない試験板への素材アペンド、網角・線数・濃さ・明部と各色の効果。 |
| array | 空のシーンへ形状グループをアペンド。種と本数、ばらつき0、列の追加前後の全頂点、マテリアルを比較。最大8個で46,096面。 |
| motion | 動画シーンの独立アペンド、元シーンの静止、照明変化、ループ境界、3秒動画のフレーム数とデコード。 |

`qa/verification.json` など各試験のJSONには対象ファイルのSHA-256と結果を記録。作業用ファイルを使わず、ソースと同梱アセットから空のフォルダーで再生成した結果は `qa/rebuild.json` にあります。720×480で配布ファイルと全画素一致しました。各版の記録はその版のGitタグから復元できます。動画はv1.4で全72フレームと次周期の先頭を描画し、v1.5で同じMP4に対する代表6フレームの画素・アニメーション設定・デコードを再検証しています。ラベル付きの見本画像を作る試験はBlender側のPythonからPillowを使用します。照明の旧版比較は `qa/lighting/baseline_regression.json` に比較対象の両ハッシュを保存しています。

公式資料　[Shader to RGB](https://docs.blender.org/manual/ja/4.5/render/shader_nodes/converter/shader_to_rgb.html) ／ [Link & Append（4.3）](https://docs.blender.org/manual/ja/4.3/files/linked_libraries/link_append.html) ／ [NodeTreeInterface API](https://docs.blender.org/api/current/bpy.types.NodeTreeInterface.html) ／ [Asset Catalogs](https://developer.blender.org/docs/features/asset_system/backend/asset_catalogs/)

## 持ち出し版と植物作例を再生成する

v1.5.0のラジオ本編を互換性の基準として保存しています。そこから素材・ノード・ライトを書き出し、配置用オブジェクトを加えます。ライブラリを生成した後は、下の手順でラジオのファイルに依存しない植物作例を生成できます。新しい出力先で実行します。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build_asset_library.py -- IROBAN.blend rebuilt/AssetLibrary/IROBAN-Assets.blend
blender -b --factory-startup --python-exit-code 1 -P src/check_asset_library.py -- rebuilt/AssetLibrary/IROBAN-Assets.blend rebuilt/library-test.json
blender -b --factory-startup --python-exit-code 1 -P src/botanical.py -- rebuilt/AssetLibrary/IROBAN-Assets.blend rebuilt/Botanical.blend rebuilt/lemon.png rebuilt/botanical-test.json
```

- **4.3.2の独立性**　受け取り先に既存モデルがある状態でノブをアペンド。素材再利用・高さ・列の個数を確認し、元のライブラリを一時コピーから取り除いて受け取り先を再読込しました。2つの照明ハンドルはローカル2灯で描画でき、125°回転で中央パッチの色が変化しました。[空の出力先での再生成](qa/asset_library/rebuild.json) ／ [ノブの検証](qa/asset_library/verification.json) ／ [照明の検証](qa/rig_handles/verification.json)
- **表示と作例**　別プロジェクトの4.3.2日本語GUIで「色版 → 配置用」を選ぶと現在版では6オブジェクトに絞り込めます。静物はライブラリから3素材をアペンドして別フォルダーへ移動後、外部パス0件で再描画しました。[カタログの検証](qa/asset_library/browser.json) ／ [作例の検証](qa/botanical.json)
- **別バージョン**　LinuxのBlender公式Pythonモジュール **bpy 5.2.5 LTS** で、v1.6のライブラリを直接開いて14件のプレビューを読込。空のシーンへアペンドし、花形・ノブ列・照明をEEVEEでレンダーしました。ここで確認したのは完成品の利用です。生成スクリプトの対象は4.3.2です。[ライブラリの検証](qa/cross_version/v160-library/report.json) ／ [本編の検証](qa/cross_version/v150-kit/report.json) ／ [別フォルダーに移した静物の検証](qa/cross_version/v160-botanical/report.json) ／ [公式bpy配布元](https://pypi.org/project/bpy/5.2.5/)

## 映像用の光と集中線を再生成する（v1.7.0）

上の `build_asset_library.py` は現在のソースでは20件のライブラリを生成します。v1.6.0当時の14件を再生成する場合は同名のGitタグを使用します。映像作例にはビルトインフォントを使用しました。アドオンと自動実行スクリプトは使いません。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build_asset_library.py -- IROBAN.blend rebuilt/AssetLibrary/IROBAN-Assets.blend
blender -b rebuilt/AssetLibrary/IROBAN-Assets.blend --python-exit-code 1 -P src/check_film_light.py -- rebuilt/cue rebuilt/cue-proof.png
blender -b --factory-startup --python-exit-code 1 -P src/check_film_accent.py -- rebuilt/AssetLibrary/IROBAN-Assets.blend rebuilt/accent rebuilt/accent-proof.png rebuilt/accent-thumb.png
blender -b --factory-startup --python-exit-code 1 -P src/signal_ident.py -- rebuilt/AssetLibrary/IROBAN-Assets.blend rebuilt/Signal-ID.blend
blender -b --factory-startup --python-exit-code 1 -P src/check_signal_ident.py -- rebuilt/Signal-ID.blend rebuilt/ident.mp4 rebuilt/ident.png rebuilt/ident.json
```

試写にはBlender側のPythonからPillow、動画書き出しと検証にはPATH上のffmpegとffprobeを使用します。

- **スポット光**　4.3.2で通常のアペンドから新規シーンへ。NLA開始・再生スケール・反転、元ファイル除去後の受け取り先再読込、13/25/37フレームの光斑位置を確認しました。[同一条件の比較](previews/12_light_cue.png) ／ [測定値](qa/film_light/verification.json)
- **集中線**　グループ単独と設定済みオブジェクトをアペンド。全周29本の重複、最大160本、開き0の完全消去と中間フレームの実寸、インク交換後の試写を確認しました。[比較](previews/13_accent.png) ／ [検証値](qa/film_accent/verification.json)
- **完成カット**　独立した局名板の `.blend` を別フォルダーへ移し、外部参照0で全49フレームをEEVEE描画。カメラ、両アセットのキーフレーム評価、出力したMP4の全フレームのデコードを点検しました。[動画の検証](qa/signal_ident.json) ／ [5.2.5での局名板の試写](qa/cross_version/v170-ident/report.json)
- **既存アセットとの互換性**　Linuxの公式bpy 5.2.5 LTSで旧14件をv1.6と照合。プレビュー全画素、カタログ、ソケット、既存ノブの頂点列、4素材スウォッチの全画素が一致。追加3件の集中線とスポットも空の受け取り先で描画しました。[別版での検証](qa/cross_version/v170-library/report.json)
- **日本語GUI**　4.3.2の一時プロファイルでアセットブラウザーに登録し、現在版の全20件と「配置用」7件の実名を取得しました。[GUIの検証](qa/asset_library/browser.json)

[Blender公式NLAサイドバー・再生スケール](https://docs.blender.org/manual/ja/latest/editors/nla/sidebar.html) ／ [ジオメトリノードのモディファイアー](https://docs.blender.org/manual/en/4.3/modeling/modifiers/generate/geometry_nodes.html)

## 既存作品への受け入れ試験（v1.7.1）

取り込み前に作った受け取り先には、カメラ、光、既存モデル、独自のタイムラインまたは同名のマテリアルがあります。ラジオ作例を開いた状態からは開始していません。試験は作業用コピーを使用します。

| 試験 | 結果 |
| --- | --- |
| スポットを日本語GUIで床へドラッグ | v1.7.0では発光点が床の高さになり、1・25・49フレームの照射点がほぼ同じ位置。新しい照射ターゲットでは25フレームで配置点に光が届き、左右へ横切ります。[旧版の測定](qa/receiver_gui/v170/drop.json) ／ [新版の測定](qa/receiver_gui/v171/drop.json) ／ [実際のドロップ後の比較](qa/receiver_gui/v171/light-comparison.png) |
| 既存撮影セットで配置・編集・移動 | 被写体 (12, −7, 2) へ置き、編集用コレクションを2回アペンド。別々の開始（85／1）とパワー（1500／525 W）で描画。元のライブラリを外して再読込した後も、片方だけが109フレームに中央を照らしました。[比較レンダー](qa/receiver_light/v171/comparison.png) ／ [検証記録](qa/receiver_light/v171/verification.json) |
| 同じ物理寸法で異なる縮尺のモデルに網点 | 同名の既存素材を維持したまま新しい素材を割り当て、元ファイルを取り除き、移動先で再描画。4.3.2の比較領域では、スケール適用済み・横3倍縦0.45倍・mmモデルで同一画素。親の非均一スケールとローカルYZ面の組も平均差0.001/255。旧モードの描画はv1.7.0と全画素一致。[比較](previews/15_receiver_print.png) ／ [旧版](qa/receiver_print/v170/report.json) ／ [新版](qa/receiver_print/v171/report.json) ／ [既存作品への素材追加](qa/receiver_print/upgrade.json) |
| データ再利用と各個体の編集 | v1.7.0配布ZIPから既存案件へノブ・集中線を各2回アペンドし、右側だけの形と素材を変更。左側の比較領域は全画素一致し、受け取り先移動後のレンダーも編集後と一致しました。[試験](qa/receiver_shapes/verification.json) |
| 旧版と別バージョンでの互換性 | Linuxの公式bpy 5.2.5でv1.7.0とv1.7.1の18件を比較し、旧17件の名前とサムネイル、等倍4素材の試写は一致。直接編集用ライトを「照明」に移し、「配置用」に新しいターゲットを収録しました。[5.2.5の比較と実際の照射](qa/cross_version/v171-library/report.json) |

```sh
blender -b --factory-startup --python-exit-code 1 -P qa/receiver_print/check.py -- /path/to/IROBAN-Assets-v1.7.0.zip scratch/old baseline
blender -b --factory-startup --python-exit-code 1 -P qa/receiver_print/check.py -- AssetLibrary/IROBAN-Assets.blend scratch/new fixed --reference scratch/old
python qa/receiver_print/proof.py scratch/old scratch/new scratch/before-after.png
```

補正後の網点は、物体のローカル3軸をワールド空間へベクトル変換し、それぞれの長さでローカル座標を補正します。平行移動や回転で網目が滑らず、伸縮だけを打ち消せます。せん断を含む変換での真円や曲面上の切れ目のない投影は対象外です。単体グループは従来の座標方式が初期値、配布用の網点マテリアルは実寸補正を有効にしています。

## 葉のパッチを作って確かめる（v1.8.0）

葉の作例は1つです。「配置用」のメッシュは、「形状」の同じノードグループを呼び出します。密度は5×5区画で使う個体IDの個数を変えます。配置用の乱数と輪郭用のシードを分け、同じ個体IDでは全頂点が同じ乱数を受け取ります。根元から先端までの位置に応じて肩の張り、横方向の湾曲、葉脈の折れを変えています。組み立ては標準のジオメトリノードだけです。[生成ソース](src/leaf_patch.py) ／ [Blender公式のランダム値ノード](https://docs.blender.org/manual/ja/latest/modeling/geometry_nodes/utilities/random_value.html)

- **輪郭**　16枚の根元・先端を揃え、各葉の最大幅でも正規化して17断面を比較しました。4.3.2で、ばらつき0の断面幅比は誤差範囲で一致し、ばらつき0.8では最大40.4ポイントの差が出ています。シード7から19に変えると全16枚の断面形が変わり、7に戻すと頂点・面・ID・素材のハッシュが復元されました。[検証記録](qa/leaf_patch/blender-4.3.2/report.json)
- **密度と再利用**　0枚から最大25枚（1,925頂点・1,600面）までを検査。増やす前に存在したIDは全頂点座標が一致しました。設定済みオブジェクトと単体グループの双方を既存シーンにアペンドし、ライブラリを外して再読込後に翡翠・山吹で描画しました。公式bpy 5.2.5 LTSでも同じ試験を行い、既存18アセットのカタログとサムネイル全画素を照合しました。[5.2.5の記録](qa/leaf_patch/bpy-5.2.5/report.json) ／ [両版での再現手順](qa/leaf_patch/README.md)
- **日本語GUI**　4.3.2のアセットブラウザーから原点外の床へドラッグし、レンチの密度欄へ0.04を入力。保存後にドナーを移し、残った葉がID 0の1枚であることを確認しました。[入力画面](qa/receiver_gui/v180/leaf-controls.png) ／ [再読込記録](qa/receiver_gui/v180/leaf-drop.json)

次のコマンドは、ライブラリを取り込んだ作例・比較図を新しい出力先に再生成します。試写の組版にはBlenderのPythonからPillowを使用します。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/proof_leaf.py -- --library AssetLibrary/IROBAN-Assets.blend --proof rebuilt/leaf-proof.png --example rebuilt/Leaf-Patch.blend
```
