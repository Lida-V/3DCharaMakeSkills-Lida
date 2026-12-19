# 図解索引

4-4 / 9　[頬の主輪郭と顎下の補助線を作る](chin-ink.md)　·　8-1B / 8-1C　[歯列の断面と笑顔で見える弧を作る](dental-build.md)

[日本語](diagram-index.md) · [English](en/diagram-index.md)

[工程索引](process-index.md)

文字だけでは取り違えやすい「変える場所・固定する場所・方向・つながり」を図で確認します。各工程では対応する説明章へ進んでください。PNGは表示・AIへの添付用、SVGは拡大用です。

| 工程・つまずき | 図で確かめること | 説明章 | 図版 |
|---|---|---|---|
| 膝の曲げ戻し | 膝頭の輪、短い折れ、太ももとふくらはぎの断面 | [膝の線と厚み](knee-edge-placement.md) | [PNG](../assets/knee-contact.png) / [SVG](../assets/knee-contact.svg) |
| 斜め顔と瞬き | 目頭と目尻の奥行き、鼻筋の線、虹彩の欠け | [顔の形](face-form.md) | [PNG](../assets/face-angle-check.png) / [SVG](../assets/face-angle-check.svg) |
| 入力素材・三面図 | 同じ基準から素材を分け、複数角度と基準絵を両方渡す | [入力素材](input-materials.md)、[三面図](multiangle-threeview.md) | [PNG](../assets/input-alignment-flow.png) / [SVG](../assets/input-alignment-flow.svg) |
| パーツの生成と組み立て | 全身・頭（髪あり）・小物を別に生成し、中心線・目印で組み立てる（パーツ分けは任意設定ON時のみ）。分けたい部品や分けきれない部品は部品画像で別に生成 | [パーツの生成と組み立て](part-generation.md) | [PNG](../assets/part-generation-flow.png) / [SVG](../assets/part-generation-flow.svg) |
| 首を伸ばす・襟でつなぐ | 首の長さを原画の比でそろえ、襟の高さで頭の首と体の首の内外を入れ替え、つなぎ目の輪の位置・法線・色をそろえる | [頭と体をつなぐ](head-neck-join.md) | [PNG](../assets/neck-collar-swap.png) / [SVG](../assets/neck-collar-swap.svg) |
| 首の傾きとうなじ・後頭部の線 | 首は垂直にせず少し前へ。後ろの線を後頭部の丸み・うなじのくぼみ・背中の上の丸みの S 字にし、1つのなめらかな変形を全部の層へかける | [頭と体をつなぐ](head-neck-join.md#横から見て首の傾きとうなじ後頭部の線を直す) | [PNG](../assets/neck-tilt-nape.png) / [SVG](../assets/neck-tilt-nape.svg) |
| 形を直した後の再テクスチャ | 今のUVのまま取り込み、原画3面を参照に貼り直し、UVをループごとに写し戻して崩れを直す | [Tripoでの再テクスチャ](tripo-retexture.md) | [PNG](../assets/retexture-flow.png) / [SVG](../assets/retexture-flow.svg) |
| 進むだけで揺れ物が傾く | 進む分を Root に、体の傾きを腰に入れ、Root を揺れの中心にする | [二次揺れ](secondary-motion.md) | [PNG](../assets/root-spring-center.png) / [SVG](../assets/root-spring-center.svg) |
| 揺れ物の骨と重みを作る | 列と節に分け、骨の中ほどで1・関節で半々、隣の列と混ぜて境で裂けないようにする | [二次揺れ](secondary-motion.md#鎖と重みを作りvrmの揺れを設定するlida_spring_buildpy) | [PNG](../assets/spring-chain-weights.png) / [SVG](../assets/spring-chain-weights.svg) |
| ポーズで伸びた辺の周りの重み | 長く伸びた辺の両端から3輪だけ隣とならし、全部のポーズで数え直して悪くなっていないかを見る | [曲がるメッシュ](mesh-weight.md#全身のポーズで伸びた辺を数えその周りだけ重みをならすlida_pose_stretchpy) | [PNG](../assets/pose-stretch-smoothing.png) / [SVG](../assets/pose-stretch-smoothing.svg) |
| 再テクスチャの書き出しと取り込み | 1物体・1材質とガイド、参照画像の外枠の合わせ、角・向き・距離のそろう面だけでUVを写す | [Tripoでの再テクスチャ](tripo-retexture.md#道具で行うlida_retexture_kitpy) | [PNG](../assets/retexture-kit-flow.png) / [SVG](../assets/retexture-kit-flow.svg) |
| 局所補正の境目 | 移動量と戻す幅を別々に決める。修正マスクとスキンウェイトは別 | [調整方法](adjustment-methods.md) | [PNG](../assets/local-mask-transition.png) / [SVG](../assets/local-mask-transition.svg) |
| 装飾の白飛び・曇り・細部の潰れ | M1割当/画像設定/UV・M2材質値/共有先・M3形/法線を分け、共有材質への波及と保持を確認 | [装飾の材質補正](accessory-materials.md) | [PNG](../assets/material-repair-selection.png) / [SVG](../assets/material-repair-selection.svg) |
| 飾りの食い込み・浮き | F1相手を包む外形で測る・F2輪の座標で半径だけ動かす・F3帯は目標のすき間へ、上は入った所だけ外へ・F4崩れた方法と判定の表。置き方は人が決める | [飾りを体・頭へ合わせる](accessory-fit.md) | [PNG](../assets/accessory-ring-fit.png) / [SVG](../assets/accessory-ring-fit.svg) |
| 穴・誤接続・部位の欠落 | 意図した開口は保持。K1向き/表示・K2面張り・K3境界接続・K4再構築を選ぶ | [修復と補完](mesh-repair-completion.md) | [PNG](../assets/mesh-repair-selection.png) / [SVG](../assets/mesh-repair-selection.svg) |
| 境界から面を作り直す | P1局所パッチ・P2対応点の接続・P3局所再構築。固定境界・新規面・推定を区別 | [修復の具体手順](mesh-repair-completion.md) | [PNG](../assets/mesh-boundary-repair.png) / [SVG](../assets/mesh-boundary-repair.svg) |
| 眼球の構成と視線 | 球面・虹彩/瞳孔・白目・任意の反射面と固定する線の層を分ける | [眼球の制作](eye-modeling.md) | [PNG](../assets/eye-structure-flow.png) / [SVG](../assets/eye-structure-flow.svg) |
| 板の目の作り直し・瞳の演技 | E1生成のままの目の断面と外す面の選び方・E2 4つの層と付け先・E3表情で縮む虹彩・E4感情で揺れるハイライト | [眼球の制作](eye-modeling.md) | [PNG](../assets/eye-layer-stack.png) / [SVG](../assets/eye-layer-stack.svg) |
| 口・表情キー | 共通の顔で対象部位だけ動かす。顎・輪郭・対象外を固定する | [口型](mouth-shapes.md) | [PNG](../assets/face-key-locality.png) / [SVG](../assets/face-key-locality.svg) |
| 口線と実際の開口・口角の接続 | 描画線と上下の開口境界、口角の支点と表裏を分けて照合。通常顔・顎・口外の保持も確認する自作模式図 | [最新制作の実践知見](recent-production-lessons.md) | [PNG](../assets/mouth-seam-opening.png) / [SVG](../assets/mouth-seam-opening.svg) |
| 開口時の口縁ガタつき・口角ジワ・2段裏袋 | 補助点漏れ・口角の局所圧縮・1階膜補間の折れと、全縁点のガウス畳み込み曲線・薄板スプライン補間・2段裏袋の浅角度退避を比較する自作模式図 | [口型](mouth-shapes.md)、[表情の調整](expression-adjustment.md)、[最新制作の実践知見](recent-production-lessons.md) | [PNG](../assets/mouth-rim-smoothing.png) / [SVG](../assets/mouth-rim-smoothing.svg) |
| 通常の瞬きとウインクの閉じ方 | W1目だけの差分・W2本人左右の分離・W3途中/隣接列/別層。通常blinkと口・眉・反対眼を保持 | [ウインクの閉じ方](wink-closure.md) | [PNG](../assets/wink-eye-isolation.png) / [SVG](../assets/wink-eye-isolation.svg) |
| まぶたの白い帯・折れ | 縁と隣接列で同じ局所変換を共有し、外側へ減衰する | [表情の調整](expression-adjustment.md) | [PNG](../assets/eyelid-band-follow.png) / [SVG](../assets/eyelid-band-follow.svg) |
| 目の閉じ方・二重・口縁と歯の5本柱監査 | キャラ固有の `u ∈ [0, 1]` 閉鎖曲線、3D二重格納と眼窩残滓・滲み除去、口縁細分割と上下歯配置、識別色＋レイキャスト 0 リーク等の5本柱監査 | [表情の調整](expression-adjustment.md)、[口型](mouth-shapes.md) | [PNG](../assets/eyelid-closure-audit.png) / [SVG](../assets/eyelid-closure-audit.svg) |
| 非破壊フェイシャルリグ・専用ボーンとアニメ演技 | `Body` / `Face_Master` / `Hair_Face` / `Face_Detail` 4層分離（鼻・3節舌・独立歯・髪揺れ）、頬〜顎 C² 平滑化、排他正規化ブレンドのアニメ手順（エリースの作例） | [表情の調整](expression-adjustment.md)、[口型](mouth-shapes.md) | [PNG](../assets/facial-rig-animation.png) / [SVG](../assets/facial-rig-animation.svg) |
| 手の形・関節・網目 | 甲/掌の向き、目印、指の輪と母指球・指間のつながりを対応させる | [手](hand-shape.md) | [PNG](../assets/hand-structure-map.png) / [SVG](../assets/hand-structure-map.svg) |
| 手の変形の診断と検収 | 空間距離と表面経路を区別し、形・骨・重み・爪を単指/握り/途中で確認する | [手](hand-shape.md) | [PNG](../assets/hand-deformation-check.png) / [SVG](../assets/hand-deformation-check.svg) |
| 手を短くしたときの段 | 掌の高さとU字周辺の輪郭を分け、保持端へ滑らかにつなぐ | [手](hand-shape.md) | [PNG](../assets/hand-shortening-flow.png) / [SVG](../assets/hand-shortening-flow.svg) |
| 手の外縁直線化と対向時の潰れ・くぼみ | 外縁の比例圧縮と凍結表面への接線再配分、対向時の親指円周対称重み・掌中央アンカー・人差し指外縁保護を分ける | [手](hand-shape.md)、[最新制作の実践知見](recent-production-lessons.md) | [PNG](../assets/hand-opposition-weights.png) / [SVG](../assets/hand-opposition-weights.svg) |
| 4指の手首中央収束と3節の漸増ロール配分 | 全指ロール0°の平行降下と横ずれ÷指長の収束軸、定数ロールの180°戻りと基節＜中節＜末節の漸増ロール＋外開き減衰を分ける | [手](hand-shape.md)、[最新制作の実践知見](recent-production-lessons.md) | [PNG](../assets/finger-wrist-convergence.png) / [SVG](../assets/finger-wrist-convergence.svg) |
| スカートの干渉・見えない面 | 層順序と自由裾を保持し、脚が布を横切る経路を診断する | [スカートと補完](skirt-hidden-modeling.md) | [PNG](../assets/skirt-layer-route.png) / [SVG](../assets/skirt-layer-route.svg) |
| 毛束の形・根元・毛先 | 配置、中心線と断面、幅/厚み、重なり、頭皮下地と固定/自由端を対応させる | [髪の制作](hair-workflow.md) | [PNG](../assets/hair-strand-structure.png) / [SVG](../assets/hair-strand-structure.svg) |
| 髪の模様・穴・突出 | 基本色、接続、面の順序を一つずつ切り分ける | [髪の制作](hair-workflow.md)、[調整方法](adjustment-methods.md) | [PNG](../assets/hair-cause-isolation.png) / [SVG](../assets/hair-cause-isolation.svg) |
| 翼を最初から作る順序 | 外形→支持体→少数羽→全列→途中動作の順で確認する | [翼の制作](wing-workflow.md) | [PNG](../assets/wing-build-sequence.png) / [SVG](../assets/wing-build-sequence.svg) |
| 翼全体の羽の配置と名前 | 初列/次列/三列、雨覆、小翼羽、肩羽を上下面と対応させる | [翼の配置と用語](wing-feather-terms.md) | [PNG](../assets/wing-feather-terms.png) / [SVG](../assets/wing-feather-terms.svg) |
| 翼の羽の配置と向き | 羽種別、羽軸、覆う順序、根元を面で付ける意味を確認する | [翼の制作](wing-workflow.md) | [PNG](../assets/wing-feather-layout.png) / [SVG](../assets/wing-feather-layout.svg) |
| 翼の根元が浮く | 支持体断面、付着幅、方向、重みを同時に合わせる | [翼の制作](wing-workflow.md)、[試行錯誤](trial-and-error.md) | [PNG](../assets/wing-root-fit.png) / [SVG](../assets/wing-root-fit.svg) |
| 部品を統合する | 採用版と依存物を対応させ、保存・全身・使用先を別確認する | [画像の渡し方と統合](visual-handoff.md) | [PNG](../assets/integration-dependencies.png) / [SVG](../assets/integration-dependencies.svg) |
| 曲がる場所の線 | 関節の前後に連続した支持帯を作る | [網目と重み](mesh-weight.md) | [PNG](../assets/bend-support.png) / [SVG](../assets/bend-support.svg) |
| 強く変形する帯の接続 | 面と辺の流れ、急な密度変化、接続集中を見る | [網目と重み](mesh-weight.md) | [PNG](../assets/flow-continuity.png) / [SVG](../assets/flow-continuity.svg) |
| 膝の実メッシュの線 | 当時の実辺と、未実施の配置案を区別する | [膝の図の読み方](knee-edge-placement.md) | [PNG](../assets/actual-knee-layout.png) / [SVG](../assets/actual-knee-layout.svg) |
| 膝を曲げた診断 | 通常・途中・曲げた形で伸びと潰れを確認する | [膝の図の読み方](knee-edge-placement.md) | [PNG](../assets/actual-knee-bend.png) / [SVG](../assets/actual-knee-bend.svg) |
| 指定箇所の服モデリングと肌沿わせ | 肌切り出し・軸と360°光線計測で帯生成・BVH押し出し（必要量保護平滑）＆格子光線で曲面沿わせ | [パーツの生成と組み立て](part-generation.md#指定箇所の服をモデリングして肌に沿わせるエリースの作例) | [PNG](../assets/cloth-skin-modeling.png) / [SVG](../assets/cloth-skin-modeling.svg) |
| 首から肩のラインの監査（正面・背面） | 首幅÷顔幅・肩幅÷頭幅・肩傾斜角・首→僧帽筋→肩先の滑らかな曲線・素体と服ありの2層比較・左右対称 | [頭と体をつなぐ](head-neck-join.md#4-首から肩への線を整える) | [PNG](../assets/neck-shoulder-line.png) / [SVG](../assets/neck-shoulder-line.svg) |
| パーツ分割境界の溶接・曲げ空洞監査＆開口時顎プロファイル | 腰・肩腕・足首・首等の未結合分割による曲げ空洞、UV保持溶接とレイヤー境界重ね代、5関節曲げ監査、および開口時の下唇〜顎先連続 C² 減衰＋90°真横段差監査 | [修復と補完](mesh-repair-completion.md#パーツ分割境界の溶接空洞防止と曲げ空洞監査リグ前リグ後必須)、[口型](mouth-shapes.md) | [PNG](../assets/part-seam-weld-audit.png) / [SVG](../assets/part-seam-weld-audit.svg) |
| 母音の輪郭とVRM再生 | 「い・え」「う・お」の違い、途中の開口、顔と上下歯の連動 | [口型](mouth-shapes.md) | [PNG](../assets/vowel-playback.png) / [SVG](../assets/vowel-playback.svg) |

## 口線と開口の図の読み方

①赤い破線は通常顔に描かれた口線、②青い実線は開口時の上下のメッシュ境界、③白丸は支点・確認位置を示します。左は口角側がつながり中央だけ開く再検討例、右は支点より外へ切り広げず口角付近まで開口を対応させる設計例です。下段の青い実線は表側、橙の破線は口角裏の折り返しを示します。通常顔・顎・口外を保持し、通常・途中・最大・口型の組合せを実モデルで確認してください。形や頂点数は固定値ではありません。

## 口縁スムージングと2段裏袋の図の読み方

上段Aは正面・斜めから見た開口輪郭と周囲メッシュの比較です。左は①折れ目補助ベベル点の取り残しと端の急勾配による鋸歯状のガタつき、および②`sin`型幅縮小による口角直外の局所圧縮ジワと1階膜補間（$\Delta u = 0$）のテント折れジワ（再検討例）、右は①主縁＋補助点＋第2列唇端を一括整列した曲線と②ガウス畳み込みワープ＋最終実変位を渡す薄板スプライン重調和補間（$\Delta^2 u = 0$）で口外固定境界まで$C^1$連続にならす設計例です。中段Bは上から見た口裏袋の水平断面（上が口腔奥・下が表肌）で、左は③暗色1段直結の閉口透け・開口幅内残りの三日月露出と④奥だけ急角度で外へ引いた際の2階調トゥーン縦筋、右は③手前に肌／唇材質の折り返し帯を挟み④暗色奥壁を開口幅＋小余白へ浅い角度でドーム退避させる2段裏袋＋立体ドーム舌の設計例です。下段Cのとおり3D眉とおでこ眉影の一体補間・立体まつ毛の閉眼軸回転・開口感情の`overrideMouth="blend"`・実材質＋Solid多視点と途中値検品を併用します。

## 手の輪郭補正と対向動作の図の読み方

上段Aは外縁を直線に整える際の面列間隔の比較です。①青丸は内側の支点、②緑線は目標の外縁線を示し、左は基準線への定数クランプで外側の四角面列が狭い急壁に密集する再検討例、右は支点からの比例圧縮で列幅を残し、フェアリング後の凍結表面へ最近接投影しながら面間隔を均等化する設計例です。下段Bは小指対向・チョキでの手のひら側模式図で、③は親指チューブの重み、④紺破線は掌の固定アンカー範囲、②緑実線は人差し指外縁の保護遷移帯です。Cのとおり爪床皮膚の末節純化と、掌側の粘土表示・全補間フレーム干渉検査を併用します。

## 4指の手首中央収束と漸増ロールの図の読み方

上段Aは手のひら側から見た4指の屈曲軌道の比較です。①青丸は手首中央の収束目標、②緑実線は手首中央からの横ずれを指の長さで割って配分した収束軸を示し、左は全指ロール0°で小指側が掌の外へ浮く再検討例、右は全4指が扇状に手首中央へ向かう設計例です。下段Bは1本の指の3節軌道と付け根の外開き（spread）の比較で、左は③定数ロールで180°握り込み時に横寄りが0へ戻る例と④深い曲げに残った外開きで外へ跳ね出す例、右は③｜基節｜＜｜中節｜＜｜末節｜の漸増ロールと④深い曲げでの外開き減衰を組み合わせる設計例です。Cのとおり最終パスでロール角だけを更新して静止頂点差0を保ち、全補間フレームで隣接指ペアの非干渉を検査します。

## AIに渡すとき

1. 必要な図を一枚選び、対象部位の実画像・基準素材と一緒に渡す。
2. 「図のどの番号・線が、実モデルのどこに対応するか」を指定する。画面の左右とモデルの左右、移動軸と単位もそろえる。
3. 変える部位、固定する部位、途中姿勢、終了条件を添える。[依頼の型](ai-instructions.md)を使う。

全48組の図版のうち、旧膝の実例2枚は以前の実メッシュの診断で、現在の完成や合格を示す図ではありません。他は自作模式図です。模式図の形・列数・寸法をそのまま実モデルへ移す指示にはせず、実際の形と必要な動作で決め直してください。

身体と服を段階別に生成する方法は次回の予防案です。複数角度を先に用意した顔の改善は今回の制作経験です。図の出所と確認範囲は[同梱図版](../assets/README.md)にも記載しています。
