# 同梱の制作補助ツールを使う

[日本語](model-tools.md) · [English](en/model-tools.md)

**Skillsが作業の判断と順番を示し、ツールが繰り返す検査と処理を担当します。** 毎回同じ検査コードを書き直さず、同じ条件で修正前後を比べるための補助です。

実制作で使ったLida Avatar Toolkitの汎用処理を基に、[lida_model_tools.py](../scripts/lida_model_tools.py)を配布用に再構成しています。常駐アドオン全体を登録せず、必要な時だけBlenderの別セッションから実行するスクリプトです。既存アドオンの設定や制作パネルを置き換えません。

## 含まれるものと、できること

| 機能 | 使う場面 | 出力 |
| --- | --- | --- |
| `rig-audit` | オートリグの受領後、骨の修正前後、モーション作成前 | 明示リグの構造、人型割当（`--human-bones` 省略時は `J_Bip_*` / `mixamorig:*` を自動推定）、中心骨ロールねじれ・左右ペアロール対称性（Z軸符号付き 180° 反転検知）・膝ヒンジ方向（`knee_hinge_inverted`）・つま先横倒し（`toe_roll_sideways`）（`bone_axes`）、靴底接地＆足先角（`grounding`）、対象メッシュの機械検査。画像・連続モーションの未確認も明記 |
| `neck-audit` | 頭と体の首結合（4-1）の前後、襟・首飾りの遮蔽物確認時 | 生メッシュの孤立浮遊片（`floating_islands`）・首帯の露出開境界ループ（`neck_open_loops`）・襟/首縁ギザギザ（`jagged_rims`）を自動検出するJSON（`unverified` 明記） |
| `eye-audit` | 4層立体眼球の構築後（4-2：`--eyelash-objects` なし）、および睫毛分離・再構築後（Step 8：`--eyelash-objects` あり） | 眼球の法線反転・過陥没/過凹み・前面遮蔽（`eye_issues`）、睫毛の独立性・縮退面/法線破綻・根元密着（`eyelash_issues`）、L4ハイライトのAlpha/透過/発光・L3層順・L2 Metallic（`material_and_layer_issues`）を自動検出するJSON（`unverified` 明記） |
| `poly-optimize` | 最終出力前（Step 10）に VRChat PC（70,000）や Quest（20,000）等のポリゴン・材質予算へ合わせる時 | 顔・手・シェイプキー・`LW_StrandUV` を完全保護したまま非保護パーツのみの削減計画JSON（ドライラン）または新規 `.blend`（UV/シーム保持減面＋未使用材質スロット整理、`unverified` 明記） |
| `audit` | 粗い3Dの受領後、網目・UV・ウェイト・表情キーの調整前後 | 明示したメッシュの構造と値を調べたJSON |
| `snapshot` | 修正前、保存して開き直した後、部位の合流前後 | 基礎座標・接続・UV・変形ウェイト・キー座標と差分・材質スロットと面の割当の項目別ハッシュ、入力ファイルSHA |
| `compare` | 修正前後のsnapshotがそろった時 | 対象と項目ごとの一致・差分。通常のPythonでも実行可 |
| `normalize-copy` | ウェイト総和だけを直す必要があり、対象と保持条件が決まった時 | 対象の候補コピーと、別名のblend、検査JSON |
| [飾り合わせ](accessory-fit.md)の`measure`／`fit`（別ファイル `lida_accessory_fit.py`） | 別々に作った飾りを置いた後、食い込みと浮きを測り、置き方を変えずに沿わせる時 | 方位ごとのすき間のJSON、合わせたコピーを加えた別名のblend |
| [貫通の検査](penetration-check.md)の`check`／`advise`／`compare`（別ファイル `lida_penetration_check.py`） | 髪・リボン・布を体へ合わせた後、突き抜けた所を全部挙げ、所ごとの直し方を決める時。直した前後の比較 | 箇所と提案のJSON、印を付けた寄りの画像（新しいフォルダ）。入力は保存しない |
| [5つの検査](automated-checks.md)：`lida_vrm_check.py`・`lida_rigid_group_check.py`・`lida_shape_key_sweep.py`・`lida_evidence_manifest.py`・`lida_reference_check.py` | VRMを書き出した後（ハイライトOPAQUE黒板化・角膜高Metallic・感情別 `overrideMouth` の検査含む）、固い飾りのウェイトの後、表情キーを作った後、確認用の画像・動画を作った時と見せる前、途中ファイルを消す・動かす前 | 警告つきのJSON。入力は変えない。VRMの点検・資料の照合・整理の影響は通常のPythonだけで動く |
| [手の関節の配置](hand-rig.md)の`measure`／`place`／`check`／`compare`／`bones`／`run`（別ファイル `lida_hand_rig.py`） | 手の形を直した後、関節・ロール・ウェイトを形に合わせて置き直し、握る姿勢で確かめ、前後を数値で比べる時。`bones`は骨組みから人型の対応表を作り、`run`は一度に実行する（画像は既定で作らない） | 関節ごとの測り方と今の骨との差、姿勢ごとの交差・折れ・伸びたJSON。`place`は新しいblendへ書き、入力は保存しない |
| [肘・膝の補助の骨](mesh-weight.md#肘膝の深い曲げは半分だけ回る補助の骨で受ける)の`check`／`helpers`（別ファイル `lida_joint_check.py`） | 肘・膝などを曲げたつぶれと伸びた辺を数える時。つぶれが残る関節に、下の骨の回転を半分受ける補助の骨を足した写しを作る時 | 関節・角度ごとの距離の比、伸びた辺の場所と重み、横と内側の画像（新しいフォルダ）のJSON。`helpers`は新しいblendへ書き、入力は保存しない |
| [オートリグの返却の取り込み](tripo-autorig.md#返却を取り込むlida_rig_returnpy)の`inspect`／`apply`／`rigid-follow`／`bands`（別ファイル `lida_rig_return.py`） | オートリグの返却を受け取った時。返却を送ったFBXの枠へ戻し、点の並びと枝の外の重みを調べ、骨と重みだけを自分のモデルへ写す。頭だけ回したずれと高さごとの重みを数える | 枠の倍率と移動、部品ごとの対応と警告のJSON。`apply`は新しいblendへ書き、入力は保存しない |
| [二次揺れ](secondary-motion.md)の`check`（別ファイル `lida_spring_check.py`） | VRMの揺れの値を決める時・変えた時。基準姿勢のずれ、親からの遅れ、止めた後を鎖ごとに数える（VRM Add-onが要る） | 鎖ごとの値、脚を上げた向き、指定のコマの画像のJSON。値の試しは計算の中だけで、入力は保存しない |
| [二次揺れ](secondary-motion.md#鎖と重みを作りvrmの揺れを設定するlida_spring_buildpy)の`build`／`vrm`（別ファイル `lida_spring_build.py`） | 揺れ物の骨と重みを作る時（髪・すそ・袖・尾・垂れ飾り）と、VRMの揺れの値・当たり判定・末端の骨を足す時（VRM Add-onが要る） | 鎖ごとの骨の数・点の数・警告のJSON。新しいblendへ書き、入力は保存しない |
| [全身のポーズの伸び](mesh-weight.md#全身のポーズで伸びた辺を数えその周りだけ重みをならすlida_pose_stretchpy)の`check`／`smooth`（別ファイル `lida_pose_stretch.py`） | リグを受け取った時、揺れ物を足した時、重みを直した時に、全身のポーズで伸びた辺を物体ごとに数える。伸びた辺の周りだけ重みをならす | ポーズ・物体ごとの本数、集まる場所と両端の骨、前・横・後ろの図（新しいフォルダ）のJSON。`smooth`は新しいblendへ書き、全部のポーズで数え直す。入力は保存しない |
| [再テクスチャの道具](tripo-retexture.md#道具で行うlida_retexture_kitpy)の`export`／`fit-refs`／`import`（別ファイル `lida_retexture_kit.py`） | 形を直した部品をサービスで貼り直す時。組ごとの1物体・1材質のファイルとガイド、参照画像の外枠の合わせ、返却のUVと画像の取り込み | 組ごとの数・読み戻し・図、合わせた倍率と重なり、返却の枠・点のずれ・UVが送ったままか・対応した面の割合のJSON。入力は保存しない |
| [服・飾りの肌沿わせの道具](part-generation.md#道具で行うlida_cloth_fitpy)の`inspect`／`push-out`／`conform`（別ファイル `lida_cloth_fit.py`） | 服やインナーの食い込み・隙間の点検、必要量保護平滑付き BVH 外向き押し出し（シェイプキー同期込み）、飾りパーツの格子光線による下層曲面沿わせ | 前後の隙間統計・押し出し／曲げ頂点数・シェイプキー同期・`unverified` を含む JSON と新しい `.blend`。入力は保存しない |
| 表情・睫毛・テクスチャ補修の非破壊ビルダー `eyelash-ribbon`／`blink-key`／`mouth-vowels`／`inpaint-skin`／`bleed-alpha`／`smooth-eyelid-depth`（別ファイル [lida_facial_builder.py](../scripts/lida_facial_builder.py)） | Step 8 の左右対称3D睫毛リボン構築、顔マスク限定の瞬き・ウインク（別オブジェクト睫毛の同一変位場同期含む）、上下唇連動5母音、まぶた奥行き外側限定平滑化、および暗線除外多段ガウス肌埋め・透過エッジ白フリンジ除去を行う時 | 左右対称誤差・外向き法線・マスク外変位0・`WL+WR=1`・上下唇変位・顎固定域変位0・X/Z不変＆内側沈み0・肌補完/白フリンジ除去統計・`unverified` を含む JSON と新規 `.blend`/画像。入力は保存しない |
| 2Dイラスト調ハードセルトゥーンの非破壊ビルダー `apply`（別ファイル [lida_cel_toon.py](../scripts/lida_cel_toon.py)） | Step 9 でパキッとした2段暖色ハードセル影・帯状セルハイライト（髪・小物）・シャープリム・AO クリース暗化・色付きインク輪郭線（顎を含め、目・睫毛・口内・透過は除外）を一括適用する時 | 適用マテリアル・ロール分類・アウトライン付与一覧・`unverified` を含む JSON と新規 `.blend`。入力は保存しない |

ウェイト検査は変形に使う骨のグループを対象にし、単なるマスクを総和へ混ぜません。正規化はロックとマスクを保持し、未ロックの変形ウェイトの合計を調整します。未割当・負値・非有限値・ロック条件の矛盾は、勝手に補完骨へ割り当てず未解決として扱います。

このツールは、原画に似ているか、線の配置が適切か、自然に曲がるかを自動採点しません。境界辺、範囲外UV、変化のないキーは意図的な場合もあるため、件数だけで削除・修復せず[画像で判断](visual-handoff.md)してください。正規化も、骨位置・形状・面の流れ・不適切な割当先を直す処理ではありません。

## 用意するもの

- Blenderと、検査する保存済みのblend。実測した対応版は検証欄で確認します。
- 対象メッシュ名。ウェイトを扱う場合は対応するアーマチュア名。
- 新しく作るJSONの保存先。修復候補には入力と異なる新規blendの保存先。
- [工程のゴール](quality-goals.md)と、どの項目の変化を許し、何を保持するか。

APIキー、外部サービス、追加Pythonパッケージ、ネットワーク接続は使いません。Blenderの自動導入や、元モデル・参考モーションの取得を行うツールでもありません。スキルを読むだけなら実行環境の導入は不要です。

## AIが行う順序

1. 使用可能なBlender、入力版、メッシュ名、リグ、出力先を確認する。名前を推測せず、現在のファイルと対応を調べる。
2. まず`audit`を実行し、JSONの対象・検査範囲・未検査項目を読む。診断だけで原blendを保存しない。
3. 変更前の`snapshot`を取り、固定する項目を決める。修正後と保存再読込後に取り直し、`compare`で比較する。
4. 必要な場合だけ、明示した対象へ`normalize-copy`を使う。新規候補と保持結果を確認し、原本へ自動採用しない。
5. 同じ角度・姿勢の画像と動作を比較し、数値検査、外観、保存、使用先の合格を分けて報告する。

Blenderが使えない場合は、ツールを実行済みと報告しません。実行できない理由と手動で確認した範囲を残します。既存の採用版や原画を、検査に通すために変えないでください。

機械検査の終了コードだけで工程を完了にしません。[機械・画像・動作の役割と判定](mechanical-visual-review.md)で、同じ保存版の原画比較、必要な途中動作、使用先の残件を確認します。

## 最初の実行例

パスと名前は自分のファイルへ置き換えます。`--`より後ろはこのツールの引数です。入力のスクリプト自動実行を無効にし、通常の作業セッションとは別に起動します。

```sh
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- audit --input source.blend --objects Body --rig Rig --report audit-before.json
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- snapshot --input source.blend --objects Body --rig Rig --report before.json
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- snapshot --input candidate.blend --objects Body --rig Rig --report after.json
python lida_model_tools.py compare --left before.json --right after.json --report difference.json
```

JSONの出力先には既存ファイルを指定しません。実際の呼び方は`--help`でも確認できます。モデルを開いたままのUIから同名スクリプトを繰り返し登録する手順ではありません。

同梱のCLI（このツール、手・飾り合わせ・貫通・固い部品・表情キーの各CLI）は、どれも既存の出力を断ります。つまずきやすい点：

- **失敗した時も、報告のパスにエラーのJSONが残ります。** 例えば snapshot を通常の Python で起動すると「Blender が要る」というエラーの報告がそのパスに書かれ、次に Blender で回しても「既存の出力」として断られます。作り直す前に、前の報告（エラーの報告を含む）を消すか、新しい名前にします。読む前に `status` を見て、古い結果やエラーの報告を新しい結果と読み違えないようにします。
- **Blender から起動すると、終了コードが 0 に見えることがあります。** `--python-exit-code 1` を付け、標準エラーに出るJSONも読みます。
- 画像の出力先（`--render-dir`）も新しいフォルダを指定します。先に作っておくと止まります。
- `lida_rigid_group_check.py` は、引数の行末の改行コード（CR・LF）を外してから読みます。Windows のプログラムの出力をシェルの配列へ読んで渡すと、`--group` の後ろに CR が付いて「--group が無い」と止まっていました。ほかのCLIへ渡す時は、行末を LF にしてから読んでください。

ウェイトの影響骨数は`audit --max-influences N`で使用先の条件へ合わせます。既定の4は集計の比較基準で、全モデルの品質条件ではありません。検査の終了コード0は処理完了、1は入力・実行エラー、2はsnapshotの差または正規化の未解決です。差が予定どおりかはJSONを読み、終了コードだけで自動修正を繰り返しません。

引数不足や未知の引数など、使用方法のエラーも終了コード2となり、JSON生成前に停止します。差分・未解決との区別は、新しく生成されたJSONの有無と`status`で判断してください。以前のJSONを今回の結果として読みません。

### 首結合の浮遊片・露出開境界・襟ギザギザを調べる

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- neck-audit --input source.blend --objects Body Head --rig Rig --report neck-audit.json
```

チョーカー・襟・リボン・髪に隠れて目視で見逃しやすい喉元の浮遊切りカス（`floating_islands`：首帯内 `in_neck_band == true` にある主成分以外の小連結成分、既定 `face_count <= 80` または `area <= 0.0005` m²。首帯外の小パーツ・ボタン等は誤検出を避けるため `non_neck_islands` の情報枠へ分離）、首〜鎖骨帯の露出した開境界ループ（`neck_open_loops`：周長と他メッシュとの最接近距離から露出切り口を判定）、および首帯境界のZ振動ギザギザ（`jagged_rims`）を生メッシュから直接自動検出します。`--z-min` / `--z-max` を省いた場合は `--rig` の `neck`/`head` 骨周辺、または対象全体の高さ比率から首帯を算出します。終了コードは `0`＝検出なし、`2`＝検出ありまたは引数誤り、`1`＝入力・実行エラー。入力 `.blend` は変更せず、既存出力は拒否します。機械検査だけで意図的アクセサリかや見た目の自然さは判定できないため、`unverified` を確認したうえで[裸首／着衣の2モード近接4視点アップ](head-neck-join.md#7-渡す前に確かめること)と併用します。

### 眼球過陥没・睫毛独立・ハイライト黒化を調べる

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- eye-audit --input source.blend --eye-objects Eye.L Eye.R --eyelash-objects Eyelash --highlight-objects Highlight --shadow-objects LidShadow --cornea-objects Cornea --face-object Face --report eye-audit.json
```

眼窩内壁が独立し、外周の頂点が顔の開口縁と一致する場合は、`--face-object Face` とともに `--socket-objects Socket.L Socket.R` を眼球と同じ順に指定します。各眼で顔と対応する閉じた縁を1本特定し、弧長に沿って等間隔に測った前後位置の20パーセンタイルを奥行きの基準にします。開口内全体の光線で顔と眼球の前後を比較し、遮蔽率の上限は既定10%です。中央（幅と高さの中央半分）の遮り、縁から孤立した遮り、眼球に届かない光線は各1点でも指摘します。件数は `eyes` 内の `aperture` に記録されます。指定した縁が対応しない場合はエラーで停止します。オプションを省くと従来の円形検査を使います。

Step 4-2（4 層立体眼球の構築時：`--eyelash-objects` を省いて眼球・前面遮蔽・L4 ハイライト・L2 メタリックを中心に検査）と Step 8（前髪・頭ボーン分離後の睫毛分離・再構築時：`--eyelash-objects` を指定して睫毛の法線・根元密着まで検査）の 2 段階で使い分けます。検査内容は、①眼球中心からの内向き法線比率（`> 5%` で裏返り椀検出）、正面 `-Y` の過凹み（`--max-concavity-mm` 既定 `1.5`）・眼球開口の周囲まぶた縁の前面寄り基準（p20、眼窩内壁による偽陰性と鼻先等による誤検出を除外）に対する過陥没（`--max-recess-mm` 既定 `3.5`）、視線移動用の白目水平角度幅不足（`--min-sclera-span-deg` 既定 `70.0` 度未満で `eye_narrow_sclera_coverage`）、および顔メッシュによる眼球前面遮蔽（旧目床面の切り残し：`eye_front_occluded_by_face`）（`eye_issues`）、②`--eyelash-objects` 指定時の睫毛の独立性・縮退面（`area < 1e-10`）・隣接面法線破綻・睫毛法線の裏返り（`> 20%` で `eyelash_inverted_normals`）・および顔（まぶた縁）からの根元側浮き距離 p40（`lid_gap_root_p40_mm > --max-lash-lid-gap-mm` 既定 `3.0` mm 超で `eyelash_lid_gap`、先端カールによる偽陽性を防ぎつつ `lid_gap_p90_mm` も情報値として記録）（`eyelash_issues`）、③L1 眼球マテリアルの画像テクスチャ欠落または極小ダミー画像（`< 32px`）（単色プロシージャル代用を検出：`eye_missing_image_texture`）、L4 ハイライト（および L2/L3 透過層）の `Principled BSDF` 不使用／`Mix Shader` 直結による glTF 黒化リスク（`gltf_incompatible_shader`）、L4 ハイライトの `Alpha` ソケット実リンク接続・`BLENDED`/`BLEND` 透過（`OPAQUE` 禁止）・`Emission`/Unlit 出力、L4 最前面 `-Y` が L3 上まぶた影より手前にあるか、および L2 角膜の `Metallic <= 0.05`（`material_and_layer_issues`）です。終了コードは `0`＝検出なし、`2`＝検出ありまたは引数誤り、`1`＝入力・実行エラー。入力 `.blend` は変更せず、既存出力は拒否します。原画再現や表情追従は `unverified` として記録し、[眼球モデリング §12](eye-modeling.md) の近接アップ・GLB 実表示確認と併用します。

### 顔・手・シェイプキーを完全保護してポリゴン数と未使用材質を最適化する

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- poly-optimize --input source.blend --objects Face Body Dress Boots --platform vrchat-pc --min-ratio 0.35 --output-blend optimized.blend --report poly-opt.json
```

`--platform`（`vrchat-pc`［70,000面／8材質］・`vrchat-quest`［20,000面／4材質］・`vrm-standard`［70,000面／8材質］・`custom`）または `--target-tris` / `--max-materials` の品質目標に合わせてポリゴン数と未使用マテリアルスロット（割り当て面 0）を非破壊で最適化します。**完全保護ルール**として、①シェイプキーを持つ全メッシュ、②顔・頭・目・瞳・睫毛・まつ毛・眉・歯・舌・口・手・指・爪に該当する名前（英語・日本語トークン両対応）のメッシュ、③Kanzashi 毛束 UV（`LW_StrandUV`）を持つメッシュ、④`--protect-objects` で明示指定したメッシュには一切触れず、実行前後で保護メッシュの頂点数・座標ハッシュが 100% 不変であることを検証します。非保護メッシュ（体・服・靴・飾り等）にのみ `DECIMATE`（`delimit={'UV', 'SEAM'}` で UV・シーム保護）と未使用マテリアルスロット除去を適用し、`--output-blend` 未指定時はドライラン計画 JSON のみ出力します。プラットフォームのポリゴン上限または材質上限に合わない（超過している／保護メッシュだけで収まらない）場合は、具体的な超過数とプラットフォーム名入りの `platform_warnings` を出力して終了コード `2` で明確に警告します（`0`＝予算内または警告なしで最適化完了、`1`＝入力・実行エラー）。入力 `.blend` は変更せず、既存出力は拒否します。シルエット・関節曲げ・VRChat 実機外観は `unverified` として記録し、必ず Before/After 目視比較と `lida_vrm_check.py` を併用します。

### Step 8 の睫毛リボン・マスク限定閉眼・5母音を非破壊で構築する

別ファイル [lida_facial_builder.py](../scripts/lida_facial_builder.py) は、Step 8 で起きやすい「前髪巻き込み・まぶた溶け・唇メッシュ欠け・下唇不動・睫毛裏返り」を防ぐための非破壊ビルダーです（計算核は numpy のみで動作、入力 `.blend` は変更せず新規パスへ出力）。

- **`eyelash-ribbon`**：顔メッシュの実際の瞼開口縁頂点列から Catmull-Rom スプライン＋3 列クワッドリボン（C¹ 目尻ウイング付き）を生成し、片側から完全 X 鏡映（対称誤差 `0`・前向き外向き法線・UV `u=目頭→目尻, v=根元→先端`・Solidify なし・`visible_shadow = False`・Principled マテリアル）で `Eyelash_L` / `Eyelash_R` を新規 `.blend` へ作成します。
- **`blink-key`**：指定マスク頂点（顔メッシュの目周り）以外の変位を厳密に `0` に保ちつつ、C² 五次スムースステップ減衰＋眼球球面クリアランス保証＋中央遷移帯 `WL + WR = 1` で `blink` / `blinkLeft` / `blinkRight` シェイプキーを非破壊生成します。`--sync-eyelash-objects` を指定すると、別オブジェクトの睫毛へも顔と同一の変位場を評価・同期して二重睫毛や厚み潰れを防ぎます。
- **`mouth-vowels`**：唇ポリゴンを一切削除せず（トポロジ非破壊）、上唇（約 30〜35%）＋下唇（約 65〜70%）の上下両側連動・釣り鐘曲線・C² 五次スムースステップ減衰・顎固定域変位 `0` で 5 母音（`aa`/`ih`/`ou`/`ee`/`oh`）シェイプキーを非破壊生成します。
- **`smooth-eyelid-depth`**：指定したまぶた頂点グループに対し、X/Z 座標を厳密に不変としたまま**奥行き（Y 軸）のみ・外側（前方 `-Y`）方向限定**の純 Laplacian 平滑化を適用し、眼球側（`+Y`）へ沈めずにへこみ・歪みを平坦化します。
- **`inpaint-skin`**：純 numpy の 1D 分離多段ガウス正規化畳み込みにより、マスク外から暗線（`luma < 0.72`）を除外してマスク内を補完し、チーク・肌グラデーションを保ったまま旧まつ毛・口線焼き付きを除去します（入力画像は非破壊で新規 PNG へ出力）。
- **`bleed-alpha`**：不透明画素（`alpha >= 0.05`）の RGB を透明画素へ反復ブリードさせ、アルファチャンネルを不変に保ったまま透過まつ毛・髪・ハイライトの白フリンジを除去します（新規 PNG へ出力）。

出力後は必ず `lida_shape_key_sweep.py`・`lida_model_tools.py eye-audit --eyelash-objects` および 1:1 マクロ・90° 真横で見た目を確認します。

### 骨構成と人型への割当を調べる

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- rig-audit --input source.blend --rig Rig --objects Body --human-bones human-bones.json --symmetry-axis X --report rig-before.json
```

リグ・メッシュの実名を調べて指定します。`--objects`を省くとメッシュ/重みとの対応および靴底左右の接地検査が未検査となります。`--human-bones`を省いた場合でも、VRM 標準（`J_Bip_*`）または Mixamo 標準（`mixamorig:*`）のボーン名が存在すれば自動で人型対応を推定（`humanoid_mapping.status = "inferred"`）し、骨ロール軸（`bone_axes`）と足先接地（`grounding`）を実行します（標準命名に該当しない汎用リグでは未検査）。`--symmetry-axis`（`X` または `Y`、モデルの正中面に直交する左右軸）、`--max-center-roll-skew-deg`（既定 `10.0`）、`--max-pair-roll-asymmetry-deg`（既定 `10.0`）に加えて、接地監査用の `--floor-z`（既定 `0.0`）、`--max-sole-offset`（既定 `0.0015`）、`--max-sole-lr-diff`（既定 `0.001`）、`--max-toe-pitch-deg`（既定 `15.0`）を指定すると、体幹・首・頭のロール傾き（`center_bone_roll_skew`）、左右腕脚の鏡映ロール差（Z 軸符号付き内積による片側 180° 反転を含む `lr_bone_roll_asymmetry`）、膝ヒンジの前後反転（ローカル `+Z` が前方 `-Y` を向き `+X` 回転で鳥足反転する `knee_hinge_inverted`）、つま先の横倒しロール（`toe_roll_sideways`）、足先ボーンの床下貫通／急角度（`toe_bone_below_floor` / `toe_bone_steep_pitch`）、左右靴底の浮き・左右段差（`sole_grounding_offset` / `sole_lr_height_mismatch`）を機械検出し、しきい値超過時は終了コード `2` を返します。骨名から自動推定して合格にはしません（完全な人型階層検証には `--human-bones` を明示指定します）。`rig-audit`の0は指定した機械項目に問題を検出しなかったこと、2は機械的な指摘、1は入力/実行エラーです。指摘の理由と観測値を読み、見た目を確かめず一律に修正しません。

`human-bones.json`は、このツール専用の対応表です。左はVRM 1.0の役割、右は**実際の骨名**。次は必須部分の例で、使用先で必要な眼・顎・指・肩などは実データを調べて加えます。

```json
{
  "schema": "lida.model-tools.humanoid-map.v1",
  "spec_version": "1.0",
  "human_bones": {
    "hips": "Hips", "spine": "Spine", "head": "Head",
    "leftUpperArm": "UpperArm.L", "leftLowerArm": "LowerArm.L", "leftHand": "Hand.L",
    "rightUpperArm": "UpperArm.R", "rightLowerArm": "LowerArm.R", "rightHand": "Hand.R",
    "leftUpperLeg": "UpperLeg.L", "leftLowerLeg": "LowerLeg.L", "leftFoot": "Foot.L",
    "rightUpperLeg": "UpperLeg.R", "rightLowerLeg": "LowerLeg.R", "rightFoot": "Foot.R"
  }
}
```

[VRM 1.0公式仕様](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/humanoid.md)の必須/任意、重複割当、骨の存在、途中の補助骨を許す祖先関係を調べます。任意骨にも親が必要なものがあり、例えば`upperChest`には`chest`、親指の`Proximal`には`Metacarpal`の割当が必要です。15本は必須の役割数であり、モデルの総骨数や高品質の条件ではありません。このJSONはVRMファイル自体の`humanBones`やglTFノード番号ではなく、エクスポーターへの割当書込みも行いません。

骨の数値・長さ、基準姿勢と現在姿勢、指定メッシュのArmature参照と変形ウェイトも調べます。`--length-epsilon`はリグのローカル単位での長さの閾値、`--weight-tolerance`は総和の許容差、`--max-influences`は使用先に合わせた影響数の集計上限です。既定の影響数4をVRM仕様の固定条件にしません。左右を逆に対応表へ書いた場合の意味上の正しさ、肩や膝の位置が原画に合うか、曲げた時に自然かは画像と動作で確認してください。

### Tripoへ送るFBXの容量と識別形式を調べる

次は通常Pythonで動く別の補助CLI [lida_file_check.py](../scripts/lida_file_check.py)です。Blenderや追加パッケージは不要です。

```sh
python lida_file_check.py --input upload.fbx --report upload-check.json
```

実ファイルの容量・拡張子・FBX識別ヘッダ・SHAを確認します。既定上限は150,000,000バイトを安全側の目安とし、実行時のTripoの表示も[送信準備](tripo-autorig.md)で確認します。必要な上限が明示された場合だけ`--max-bytes`で変更します。

0は列挙したファイル条件に適合、2は条件不適合、1は入力/I/Oエラーです。識別ヘッダの確認は、完全なFBX構文・骨/画像の保持・インポート可能性やTripoの受付成功を保証しません。原本を変更せず、新規JSONへ出力します。モデルや入力ファイルと同じ出力先、既存レポートは拒否します。

### ウェイト総和だけを候補コピーで直す

```sh
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- normalize-copy --input source.blend --objects Body --rig Rig --report normalize.json --output-blend weight-candidate.blend
```

入力と同じパス、既存の出力ファイルは拒否します。未解決のウェイトがあれば、その内容を報告し、修復済みの候補として保存しません。影響骨数の削減、最近傍面への転写、全自動リグ、形状の再生成は初版の機能に含みません。

候補blendには元メッシュと新しい候補コピーが両方残ります。レポートの元名・候補名を使い、一方ずつ表示して比較してください。同位置の両方を重ねて描画した画像を修正結果にせず、確認後にどちらを採用するか決めます。

## レポートで分かる範囲

`snapshot`の内容一致は、列挙した基礎データの確認です。骨の基準姿勢、親子・制約、ドライバー、Geometry Nodes、材質ノードの内部、評価後の形状、外部画像の内容、アニメーション、使用先の実行まで同じとは判断できません。未対応の項目は別に確認します。

マスクなどの非変形グループ、グループのロック、キー値・ミュート・再生設定もsnapshotの比較対象外です。相対キーは各キーの座標・差分と参照先を記録し、絶対キーのsnapshotは対応外として拒否します。材質はスロットの名前・順・リンクと面への割当を記録し、ノード内部は記録しません。ウェイト正規化時のロック・マスク保持は、その処理の検査で別に確認します。

`compare`はハッシュで完全一致を調べます。差がある時の最大距離や許容差の合格を出す機能ではありません。形状を変える修正では、その項目が変わるのは正常です。変更を許した項目と固定項目を照合し、頂点の意味上の対応や外観は実メッシュで判断してください。

監査は基礎メッシュと現在の保存データが対象です。自己交差、身体と衣装の接触、全フレームの動作を調べる機能ではありません。眼球や翼の専用生成、制作時の全操作パネル、旧Toolkitの二次揺れハンドラ、宝石生成、シェーダーもこのスクリプトへまとめていません。

## 確認済みの範囲

**Blender 5.2.1 LTSの背景実行**で、合成モデルに対するAPI・CLIの検査（`audit`・`snapshot`・`compare`・`normalize-copy`・`rig-audit`）と、通常Pythonの回帰テストで確認しています。元のToolkitの過去の合格を、この実装の検証の代わりにしていません。

正常なモデルに加え、退化面・非有限座標・範囲外UV・変化のないキー・未割当／非有限ウェイト・ロック矛盾、同じ頂点数でも異なる接続を試しています。コピーのロックとマスク保持、原本ファイルのSHA保持、別候補の保存と再読込、既存出力の拒否も確認しました。

FBX条件CLIは合成ヘッダ・容量境界・既存出力の保持など19テストを用意しました。リンクを作れない環境では、リンク作成を使う2件は飛ばされます。同一パスや通常の別名参照による出力拒否は確認済みです。Blenderで生成した合成FBX1件でも識別ヘッダと容量の適合・原本SHA保持を確認しました。これはFBX全構文やサービス受付の検証ではありません。

これは合成モデルで列挙した処理の検証です。他のBlender版、GUIアドオン導入、実モデルの全姿勢、造形・原画再現・使用先の品質を検証したという意味ではありません。

## 利用条件と導入範囲

このBlender用スクリプトは **GPL-3.0-or-later**。適用範囲はファイル冒頭と[同梱GPL本文](../scripts/LICENSE-GPL-3.0-or-later.txt)を確認します。文書・図解の条件とは分け、GPLコードへ独自の出典条件を上乗せしません。元の著作者表示と適用ライセンスを保持します。

[飾り合わせ](accessory-fit.md)の `lida_accessory_fit.py` と任意パネル `lida_accessory_fit_panel.py` も同じ GPL-3.0-or-later です。パネルはそのセッションだけ登録するスクリプトで、導入や設定の保存は行いません。 [貫通の検査](penetration-check.md)の `lida_penetration_check.py` も同じ GPL-3.0-or-later です。 [5つの検査](automated-checks.md)の `lida_vrm_check.py`・`lida_rigid_group_check.py`・`lida_shape_key_sweep.py`・`lida_evidence_manifest.py`・`lida_reference_check.py` も同じです。 [手の関節の配置](hand-rig.md)の `lida_hand_rig.py` も同じ GPL-3.0-or-later です。 [肘・膝の補助の骨](mesh-weight.md)の `lida_joint_check.py` と[二次揺れ](secondary-motion.md)の `lida_spring_check.py` も同じ GPL-3.0-or-later です。 [オートリグの返却の取り込み](tripo-autorig.md)の `lida_rig_return.py` も同じ GPL-3.0-or-later です。 [二次揺れ](secondary-motion.md)の `lida_spring_build.py` も同じ GPL-3.0-or-later です。 [曲がるメッシュ](mesh-weight.md)の `lida_pose_stretch.py` も同じ GPL-3.0-or-later です。 [Tripoでの再テクスチャ](tripo-retexture.md)の `lida_retexture_kit.py` も同じ GPL-3.0-or-later です。Step 8 用の `lida_facial_builder.py` も同じ GPL-3.0-or-later です。

モデル・画像・動画を制作するだけなら、その成果物へのクレジットは不要です。文書や指示を組み込む公開アプリ・新Skillsの出典は[利用区分](usage-and-attribution.md)を引き継ぎます。
