# 受け取りシーンでのドラッグ検証

Linux 版 Blender 4.3.2 の日本語UIを 1440×1000 の独立した Xvfb 画面で起動した。花形ノブ、集中線、朝刷り照明、横切るスポットを原点から離れた床へ、山吹マテリアルを立方体へ、マウスの押下・移動・解放で配置した。ノブの「溝の数」を6から12に、山吹の「紙目の強さ」を0から0.6に編集し、受け取りファイルを保存・再読込して検査した。

- v170/drop.json と v171/drop.json に光軸と床の交点、編集結果、受け取りファイルのリンク状況を記録。
- v171/light-comparison.png は同じカメラで撮った床面。上段は v1.7.0 の生スポット、下段は v1.7.1 の照射ターゲット。列は1、25、49フレーム。
- floor-before-after.png はソリッド表示の床に置いた集中線の同じ範囲。左は配置直後、右は G → Z → 0.01 → Enter の後。床と同じ高さでは見えなかった線が右で見える。
- v171/material-edited.png は日本語UIで山吹の設定を変更した直後の受け取りシーン。

## 再現

Blender 4.3.2、Python 3、Xvfb、xauth、libX11、libXtst、ImageMagick の import を使用する。比較画像の生成には Blender Python で読み込める Pillow と Noto CJK フォントも必要。プロジェクトのルートから以下を実行する。表示番号137と作業用の新しい一時ディレクトリを使用する。ライブラリは一時領域へコピーされる。

    python qa/receiver_gui/run_private.py /usr/bin/Xvfb AssetLibrary /tmp/iroban-fresh-receiver &
    python qa/receiver_gui/exercise.py /tmp/iroban-fresh-receiver full '照射ターゲット 横切るスポット'
    wait
    blender -b --factory-startup -t 2 /tmp/iroban-fresh-receiver/receiver.blend --python-exit-code 1 -P qa/receiver_gui/inspect_drop.py -- /tmp/iroban-fresh-receiver /tmp/iroban-fresh-receiver/drop.json

旧版を比較する場合は別の新しい一時ディレクトリと旧版の AssetLibrary を指定し、検索語を「光キュー 横切るスポット」に変更する。旧版と新版の両方を実行した後、保存済みの受け取りファイルのパスを順に指定する。

    blender -b --factory-startup -t 2 --python-exit-code 1 -P qa/receiver_gui/compare_light.py -- OLD_RECEIVER.blend NEW_RECEIVER.blend light-comparison.png

GUIのマウス座標は上記の解像度・日本語UI・版で確認した。Windows、他のUIスケール、傾いた面へのドロップはこの試験の対象外。

v1.8.0の葉は同じ受け取りシーンに `exercise.py SCRATCH leaf` でドラッグし、モディファイアーの密度を0.64から0.04に入力して保存します。ワークフロー終了後に次を実行すると一時コピーのライブラリを別の名前へ移し、受け取り側を開き直して葉のID・頂点数・既存モデルを点検します。

    blender -b --factory-startup --python-exit-code 1 -P qa/receiver_gui/inspect_leaf.py -- SCRATCH RESULT.json AssetLibrary/IROBAN-Assets.blend
