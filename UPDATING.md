# 導入後の更新と、配布原稿の保守

[English](UPDATING.en.md)

## 利用者の更新

1. 配布元のVERSIONと変更履歴を確認し、自分が入れた版を控える。
2. 自分で加えた指示・画像・設定があれば退避する。
3. 新しいZIPを展開し、`skills/lida-avatar-workflow`を中身ごと差し替える。参照文書・画像・LICENSE・NOTICE・scriptsを残す。
4. スキルを読み込ませ、工程索引から必要な章と画像へ進めることを確認する。旧版の自分の変更は必要な部分だけ戻す。

読むだけのモデル制作では、Python・Git・シェーダーは必須ではありません。初回は[READMEの導入確認](README.md#入手して使う)を使ってください。


公式の通常導入は[参照モデルを含む一式ZIP](https://github.com/Lida-V/3DCharaMakeSkills-Lida/releases/download/v1.21.1-preview/3DCharaMakeSkills-Lida-1.21.1-preview.zip)を使います。スキルフォルダの`assets/model-reference/china-wafuku/`にVRMとモデル専用条件があることを確認し、フォルダを丸ごと引き継いでください。モデルを含む一式を利用者が再配布することはできません。

## 作者とコントリビューターの更新

1. 制作側で素材の版、実際の依頼、原因、変更・固定範囲、比較、採否・残件を記録する。
2. 再利用できる方法を既存の専用章へ集約し、工程索引から参照する。私的なログやモデルを丸ごとコピーしない。日本語/英語の対応章を同時に保守し、翻訳元の変更は意味と条件を照合してからmanifestのsource_sha256を更新する。対応欠落や未確認の旧版をハッシュ更新だけで隠さない。
3. 自作図のみ追加し、出所・文字・比較条件・採否を目視で確認する。参考ダンスFBX・改名／変換した参考モーションは収録しない。
4. VERSION・CHANGELOG・manifest.versionを合わせ、新しい収録物と画像ハッシュをmanifestへ明示する。LICENSE・NOTICEはrootとスキル内の同文を保つ。
5. READMEの検査・単体テスト・ZIP作成を実行する。出力ZIPは収録一覧、重複・欠落・余分なファイル、元ファイルとの内容一致も検査する。
6. 自分の権限で作業ブランチへ更新し、PRの差分・CIを確認してmainへまとめる。認証情報を文書やコマンド本文へ書かない。

作者本人のアカウントへのログインを第三者に求める手順ではありません。Gitを使う場合は自分のcloneまたはforkで作業します。GitHub画面なら対象フォルダのUpload filesを使い、制作フォルダ全体を選ばないでください。

## アプリや派生Skillsを公開する前に

[出典の保持](skills/lida-avatar-workflow/references/usage-and-attribution.md)に従い、README・About・NOTICE等へ参照元名、Lida、元URL、利用・改変内容を記載します。転載・組込みした資料とともに適用LICENSEも保持します。スキル単体コピーでもこの条件へ到達できることを確認します。

シェーダーは[LidaAngelToon](https://github.com/Lida-V/LidaAngelToon)の版と対応環境・ライセンスを別に確認します。モデルだけを作った成果物へクレジットを要求する工程ではありません。

リポジトリの公開範囲変更と公開リリースは、管理者が別途決めてから行います。今回の梱包・ZIP生成だけで公開操作を行いません。

## ソースから完成ZIPを作る場合

GitHubのCode ZIPは保守用ソースで、モデル本体は含みません。`python scripts/build_package.py --fetch-reference-model`を明示的に実行すると、固定した公式モデルZIPを取得し、容量・SHA・取出すファイルを検証してモデルを同梱します。既定のbuildはネット接続せず、モデルがなければ失敗します。取得済みモデルが違う場合は上書きしません。

モデルを同梱した完成ZIPは作者の公式配布用です。利用者によるモデルの再配布許諾を与えるコマンドではありません。
