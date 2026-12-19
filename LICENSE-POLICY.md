# 配布条件と対象範囲

[日本語](LICENSE-POLICY.md) · [English](LICENSE-POLICY.en.md)

このパックの文書・自作図解・指示・別条件を明記していない補助コードには[LICENSE](LICENSE)（Lida Attribution License 1.0）を適用します。商用・非商用の利用、改変、再配布を、その出典保持条件付きで許諾します。独自条件でありMITやOSI認定ライセンスとは表示しません。

## Blender用の制作補助スクリプト

`skills/lida-avatar-workflow/scripts/lida_model_tools.py`・`lida_accessory_fit.py`・`lida_accessory_fit_panel.py`・`lida_penetration_check.py`・`lida_vrm_check.py`・`lida_rigid_group_check.py`・`lida_shape_key_sweep.py`・`lida_evidence_manifest.py`・`lida_reference_check.py` は **GPL-3.0-or-later** で提供します。[適用するGPL本文](skills/lida-avatar-workflow/scripts/LICENSE-GPL-3.0-or-later.txt)とファイル冒頭の表示を保持してください。このコードへLida Attribution Licenseの追加条件を課すものではありません。制作するモデル・画像・動画の利用と、コード自体の再配布は分けて扱います。[Blender公式のPythonスクリプトに関する説明](https://www.blender.org/about/license/)も参照しています。

本パックに移植した `lida_dental_arch.py` と `lida_face_weights.py` は © 2026 Lida、GPL-3.0-or-later です。GPL本文はスキルの scripts フォルダに同梱しています。この許諾は本パックの移植版に限ります。 新規のBlender動作検査 `lida_rig_motion.py` も GPL-3.0-or-later（© 2026 Lida）です。

**商用利用を制限しません。** モデルの販売・受託制作、商用の画像・動画、商用アプリやSkillsへの組込みも可能です。以下の条件は商用・非商用で同じです。Tripoなど外部の生成サービスや第三者素材の利用条件は、本パックの許諾とは別に確認してください。

- 読んで手順を使って作ったモデル・画像・動画には、本パックのクレジットは不要です。
- 本資料の文章・図解・指示・補助コードを組み込み、改変したアプリや新Skillsを公開・配布する場合は、取得者が読める場所へ名称、Lida、元URL、利用／改変内容を記載します。
- 本資料そのものを再配布する時はLICENSEとNOTICEを保持します。利用先全体を本ライセンスへ変える条件ではありません。

方法を参考にしただけの公開アプリや新Skillsにも、AIの制作・公開手順では出典を残します。ただし一般的な手法・事実・アイデアへの独占権を主張するものではなく、法律上の転載・改変条件とAIの出典保持運用を区別します。[利用区分と表記例](skills/lida-avatar-workflow/references/usage-and-attribution.md)を使ってください。

## Skillsに同梱する制作参照モデル

チャイナ和服新キャラ r35は、ユーザーの明示指示によりSkillsの構成要素として公式一式ZIPへ同梱します。制作参照のための閲覧・解析・手元での調整に使えますが、**モデル本体の再配布・改変による販売は禁止**です。[モデル専用条件](model-reference/china-wafuku/MODEL-TERMS.md)を適用します。モデルを含む一式ZIPは利用者が再配布できません。モデルを除いた文書・図解・コードの許諾とGPLコードの条件は変更しません。 エリースの参照モデル（フェイシャルリグ付きのBlend）も同じ条件で同梱し、[専用条件](model-reference/elyse/MODEL-TERMS.md)を適用します。

## 含めないもの

キャラクターデザインや3Dモデルの一般利用許可、受領原本、第三者素材の権利、各サービスの利用権を付与するパックではありません。指定した参照モデル（r35のVRMとエリースのBlend）以外のモデル本体、編集原本、APIログ、認証情報、外部比較資料、参考ダンスFBXとその改名コピー・変換参考モーションを同梱しません。検証動作は利用者自身が利用権を持つものを用意します。

## シェーダー

[LidaAngelToon](https://github.com/Lida-V/LidaAngelToon)は別配布です。Blender APIを使うアドオン部分は同リポジトリのGPL表記を、文書・自作素材等はファイル別の利用条件を確認してください。通常のモデル・描画成果とPythonコードの配布を区別します。[Blender公式のライセンス説明](https://www.blender.org/about/license/)に基づきます。

## 条件の設計で参照した公式説明

[Creative Commons FAQ](https://creativecommons.org/faq/)の著作権対象と出典の説明、[GitHub Choose a License](https://choosealicense.com/no-permission/)の無指定ライセンスに関する説明を参照し、許諾範囲を明文化しました。これらの標準ライセンスを本パックへ適用したという意味ではありません。
