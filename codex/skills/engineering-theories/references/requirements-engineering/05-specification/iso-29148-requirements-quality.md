# 要求の品質特性（ISO/IEC/IEEE 29148 Requirements Quality Characteristics）

> 個々の要求文と要求集合が満たすべき特性を国際規格として定義し、要求レビューの共通チェックリストにする。

## 概要
ISO/IEC/IEEE 29148 は、システム・ソフトウェアのライフサイクルにおける要求工学のプロセス、成果物、その内容を定める国際規格である。2011 年に IEEE 830（ソフトウェア要求仕様書の推奨プラクティス）、IEEE 1233、IEEE 1362 を統合して初版が発行され、2018 年に第 2 版へ改訂された。規格は「良い要求とは何か」を、個々の要求が備えるべき 9 特性と、要求集合が備えるべき特性に分けて定義している。これらは要求レビューやインスペクションの観点として直接使え、EARS や実例による仕様といった記述法は、これらの特性を満たすための手段として位置づけられる。

## 提唱者と出典
- ISO/IEC/IEEE 29148:2018, *Systems and software engineering — Life cycle processes — Requirements engineering*（初版 2011、第 2 版 2018、2024 年に確認）
- 前身: IEEE Std 830-1998, *Recommended Practice for Software Requirements Specifications*（正確・曖昧でない・完全・一貫・順位付け・検証可能・変更可能・追跡可能の 8 特性）
- 関連: INCOSE, *Guide for Writing Requirements*

## 中核となる考え方
個々の要求の特性（29148:2018）:
- **Necessary（必要）**: 削除すると欠陥が生じる。削除しても影響がない要求は不要。
- **Appropriate（適切）**: 対象とする階層（システム／サブシステム／ソフトウェア）に見合った詳細度で、実装を不当に制約しない。
- **Unambiguous（曖昧でない）**: 一通りにしか解釈できない。
- **Complete（完全）**: 追加情報なしで、必要な能力・制約を過不足なく定義している。
- **Singular（単一）**: 一つの能力・特性・制約・品質因子だけを述べる。
- **Feasible（実現可能）**: 技術・コスト・スケジュール・法規制などの制約内で実現できる。
- **Verifiable（検証可能）**: 検査、分析、実証、テストのいずれかで満たしたことを示せる。
- **Correct（正確）**: 変換元のニーズを正しく表している。
- **Conforming（適合）**: 組織で承認された書式・テンプレートに従っている。

要求集合の特性:
- **Complete（完全）**: 必要な要求がすべて含まれ、TBD が残っていない。
- **Consistent（一貫）**: 要求間に矛盾がなく、用語が統一されている。
- **Feasible / Affordable（実現可能）**: 集合全体としてコスト・期間内に実現できる。
- **Bounded（境界づけられた）**: 対象システムの範囲を超えていない。
- **Comprehensible / Able to be validated（理解可能・妥当性確認可能）**: 利害関係者が読んで妥当性を判断できる。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求仕様書のレビュー観点を定めるとき、あるいは監査・規制対応で「良い要求」の根拠が必要なとき
- 要求文が「速い」「使いやすい」など検証不能な語で書かれているとき
- 要求集合の矛盾や TBD の残存を組織的に検出したいとき

### 何が得られるか
- 要求単位・要求集合単位のチェックリスト。レビュー指摘の根拠が規格に紐づく
- 記述法（EARS、実例、契約）を選ぶ際の判断軸（どの特性を強化したいか）
- 要求の成熟度を測る指標（TBD 件数、検証方法未定の要求数など）

### 使い方の手順
1. 組織のテンプレートと用語集を定め、Conforming の基準を作る。
2. 要求文ごとに 9 特性を確認する。特に Singular（and / or で複数要求が混ざっていないか）と Verifiable（検証方法を書けるか）は機械的に検出しやすい。
3. 曖昧語のリスト（「適切に」「十分な」「など」「可能な限り」）を用意し、検索で洗い出す。
4. 各要求に検証方法（Inspection / Analysis / Demonstration / Test）と根拠（変換元ニーズ）を属性として付与し、Correct と Verifiable を追跡可能にする。
5. 要求集合について相互矛盾、重複、TBD、範囲逸脱を確認する。
6. レビュー結果を記録し、指摘の分布から記述ガイドや訓練に反映する。

## 具体例
改善前:
```
REQ-12: システムは大量のユーザーを高速に処理し、障害時は適切に復旧すること。
```
問題点: 「大量」「高速」「適切に」が曖昧（Unambiguous 違反）、性能と復旧の 2 要求が混在（Singular 違反）、検証方法が定義できない（Verifiable 違反）。

改善後:
```
REQ-12a: システムは、同時接続ユーザー 5,000 人の状態で、検索 API の応答時間を
         95 パーセンタイルで 500 ms 以下に保つこと。
         検証方法: 負荷テスト（Test）　根拠: BR-04 ピーク時利用者数
REQ-12b: 単一のアプリケーションサーバ障害が発生した場合、システムは 30 秒以内に
         残存サーバでサービスを再開すること。
         検証方法: 障害注入による実証（Demonstration）　根拠: SLA 第 3 条
```

## 注意点と限界
- 特性は判断基準であって手順ではない。「曖昧でない」文を書く方法は EARS や実例など別の手法が担う。
- すべての要求に厳密な検証可能性を求めると、探索的な初期段階では過剰になる。要求の成熟度に応じて適用の強さを変える。
- 規格本文は有償であり、組織内で共有する際は要約やテンプレートへの落とし込みが必要。
- 個々の文が完璧でも、要求集合としての抜け（利害関係者の見落とし）は検出できない。獲得段階の手法と併用する。

## 関連する理論
- [EARS 記法](ears-notation.md) — Unambiguous / Singular / Verifiable を実現する記法
- [実例による仕様](specification-by-example.md) — Verifiable を実例で担保
- [前提と制約の明示](assumptions-and-constraints.md) — Complete / Feasible の根拠
- [FURPS / ISO 25010](../03-elicitation/furps-iso25010.md) — 品質要求の分類
- [Fagan インスペクション](../06-validation/fagan-inspection.md) / [観点に基づく読解](../06-validation/perspective-based-reading.md) — 特性をレビュー観点に使う
- [トレーサビリティ](../08-management/traceability.md)

## 参考文献・リンク
- ISO, "ISO/IEC/IEEE 29148:2018": https://www.iso.org/standard/72089.html
- ReqView, "ISO/IEC/IEEE 29148 Requirements Specification Templates": https://www.reqview.com/doc/iso-iec-ieee-29148-templates/
- Modern Requirements, "ISO 29148 Explained": https://www.modernrequirements.com/blogs/iso-29148-explained/
- CWNP, "IEEE 29148-2018 Standard for Requirements Engineering": https://www.cwnp.com/req-eng/
