# 原点外にある既存作品での照明テスト

カメラ、床、小物、既存の補助光があるシーンを使う。撮影対象は (12, −7, 2)、受け入れ時のタイムラインは109f。すべてLinux版 Blender 4.3.2で計測した。

## v1.7.1 の受け入れ条件

[比較画像](v171/comparison.png)の左はv1.7.0の生スポットを被写体の床面へスナップした場合。右は同じ場所へ新しい照射ターゲットをスナップした場合。右の25fは、従来スポットを正しい発光位置に置いた比較画像と全画素一致した。

通常のCollectionアペンドで「コレクションのインスタンス」をオフにし、「ローカルデータを再利用」をオフにして2回取り込む。各組には独立した親エンプティと子スポットがあり、それぞれの子のNLA開始とワット数を変更できた。受け入れ先を保存し、アペンド元の一時コピーを取り除き、再度開いて109fをレンダーした。[検証値](v171/verification.json)

リポジトリ直下で次を実行する。元ファイルは読み取り専用として扱い、Blenderへのアペンドや保存は一時コピーで行う。比較用のv1.7.0 PNGはこのフォルダーに保管している。

```sh
blender -b --factory-startup --python-exit-code 1 -P qa/receiver_light/check_target_171.py -- AssetLibrary/IROBAN-Assets.blend
```

## v1.7.0 の調査記録

このフォルダー直下の番号付きPNG、`verification.json`、`parent_workflow.json` は **v1.7.0**（ライブラリSHA-256先頭 `8fbc8bb1`）の証跡。生スポットを通常のアペンドで取り込むとワールド原点側に留まる。生スポットの原点は発光位置にあるため、選択物を被写体カーソルにスナップすると床面に光源が接し、この試験の画角では追加前と全画素一致した。

原点に作成したエンプティを親にして「トランスフォームを維持」でペアレントし、親だけを被写体カーソルへスナップする方法では正しく照射される。元スポットのNLAを編集して109fに合わせた結果も、光源に正しい位置補正を加えた画像と全画素一致した。朝刷りと夕刷りの既存ハンドルも比較した。カメラの再配置や再フレーミングは行っていない。

照射位置の実体を補償してしまうドラッグの挙動を切り分けるための一時的なデルタ・制約案は `candidate_transforms.json` に記録した。配布ファイルに採用した仕組みは、照射対象を原点とするコレクションインスタンスである。

過去のテストを再実行する際は、v1.7.0のバイナリを別名で取り出して渡す。

```sh
git show v1.7.0:AssetLibrary/IROBAN-Assets.blend > /tmp/iroban-original-v170.blend
blender -b --factory-startup --python-exit-code 1 -P qa/receiver_light/verify.py -- /tmp/iroban-original-v170.blend
blender -b --factory-startup --python-exit-code 1 -P qa/receiver_light/parent_workflow.py -- /tmp/iroban-original-v170.blend
```
