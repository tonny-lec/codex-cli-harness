# 要求のトレーサビリティ（Requirements Traceability）

> 要求が「どこから来て、どこへ行ったか」を前後双方向にたどれる状態を保ち、変更影響とテスト漏れを追跡可能にする。

## 概要
要求のトレーサビリティとは、ある要求の出所（誰が・なぜ求めたか）から、設計・実装・テスト・運用に至るまでの「一生」を記述し、たどれる能力である。Gotel と Finkelstein は 1994 年の論文で、要求仕様書（RS）を境に「pre-RS（仕様化以前）」と「post-RS（仕様化以後）」に問題を切り分け、実務上の不満の多くが pre-RS 側、つまり要求の出所や根拠が失われることに起因すると指摘した。実務では要求とテストケース、要求と設計要素などを対応づけたトレーサビリティマトリクス（RTM）として運用されることが多い。変更が起きたとき「何が影響を受けるか」、リリース前に「どの要求が未検証か」を根拠をもって答えられることが目的である。

## 提唱者と出典
- Orlena C. Z. Gotel, Anthony C. W. Finkelstein, "An Analysis of the Requirements Traceability Problem", Proceedings of the 1st IEEE International Conference on Requirements Engineering (ICRE '94), 1994, pp. 94–101。100 名超の実務者への実証調査に基づく。
- 同論文の定義「要求の一生を前方・後方の両方向に記述し追跡できる能力」は、以後もっとも引用される定義となっている。
- 実務手法としては Karl Wiegers『Software Requirements』（Microsoft Press、第 3 版 2013）がトレーサビリティ・マトリクスと変更影響分析を扱う。

## 中核となる考え方
- **pre-RS と post-RS の区別**: 仕様書に書かれる前（発生源、ステークホルダ、根拠、議論の経緯）と、書かれた後（設計、コード、テスト、文書への展開）では、必要な情報も難しさも異なる。多くのツールは post-RS しか支援しない。
- **前方（forward）トレース**: 要求 → 設計 → 実装 → テスト。「この要求はどこで実現・検証されているか」に答える。
- **後方（backward）トレース**: テスト・コード → 要求 → 出所。「この成果物はなぜ存在するのか」に答え、要求に根拠のない作業（ゴールドプレーティング）を見つける。
- **双方向（bidirectional）**: 両方向を保つことで、変更影響分析と網羅性確認の両方が成立する。
- **トレーサビリティマトリクス**: 行に要求、列にテストや設計要素を置き、対応の有無を記録した表。数千件規模では表が破綻するため、ツールでリンクとして保持する。
- **粒度とコストのトレードオフ**: すべてを追跡するのは高コストであり、追跡対象と粒度は目的（安全性、規制、変更頻度）に応じて決める。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求変更のたびに「どこを直せばよいか」を人の記憶に頼っている。
- リリース時に「この要求はテストされたのか」と問われて即答できない。
- 「なぜこの機能があるのか」を誰も説明できず、削除も改修も判断できない。
- 医療・車載・金融など、規制や監査で証跡を求められる。

### 何が得られるか
- 変更影響分析の根拠（影響を受ける設計・コード・テストの一覧）。
- 要求カバレッジ（テスト漏れ、実装漏れ）の可視化。
- 要求の出所と根拠の保存による、優先順位づけや削除判断の材料。

### 使い方の手順
1. **目的を決める**: 監査対応か、変更影響か、テスト網羅か。目的により追跡対象が変わる。
2. **要求に一意の ID を付ける**: ID がなければリンクは張れない。
3. **pre-RS 情報を記録する**: 要求ごとに発生源（ステークホルダ、会議、根拠資料）を残す。
4. **post-RS リンクを定義する**: 要求 ↔ 設計要素 ↔ テストケースのリンク種別と粒度を決める。
5. **マトリクスまたはツールで維持する**: 変更手続きの終了条件に「RTM 更新」を含める。
6. **定期的に欠落を検出する**: 出所のない要求、テストのない要求、要求のないテストを一覧化して処理する。

## 具体例
ECサイトの要求 REQ-042「ゲスト購入時にもメールで注文確認を送る」に対し、出所として「CS 部門ヒアリング 2024-03、問い合わせ削減が目的」を記録し、設計要素 NotificationService、テスト TC-118/TC-119 をリンクする。後日、法務から「メール送信前に同意取得が必要」という変更が入ったとき、REQ-042 から前方トレースして影響範囲（NotificationService と 2 件のテスト）を即座に特定できる。また後方トレースで、CS 部門の目的が「問い合わせ削減」だと分かるため、同意取得 UI を追加した場合の目的との整合も議論できる。

## 注意点と限界
- リンクを張るコストは高く、更新されなくなったマトリクスは誤った安心感を生む。維持コストを予算化すること。
- ツールが支援するのは主に post-RS であり、Gotel らが最大の問題とした pre-RS（出所・根拠・経緯）は意識的に記録しないと残らない。
- リンクの存在は品質を保証しない。「テストが紐づいている」ことと「テストが妥当である」ことは別である。
- アジャイル開発では、重い RTM より、ストーリーとテスト（ATDD/BDD）の直接対応でトレースを軽量に保つ方が現実的な場合がある。

## 関連する理論
- [要求ベースラインと変更管理委員会](./baseline-and-change-control.md) — 変更影響分析の入力としてトレース情報を使う。
- [要求クリープの分析](./requirements-creep.md) — 出所のない要求を後方トレースで発見する。
- [ATDD / BDD](../09-acceptance/atdd-bdd.md) — 要求とテストの軽量なトレース。
- [検証と妥当性確認](../06-validation/verification-and-validation.md) — カバレッジの根拠。
- [ISO 29148 の要求品質](../05-specification/iso-29148-requirements-quality.md) — 「追跡可能」は要求品質特性の一つ。

## 参考文献・リンク
- Gotel & Finkelstein (1994), "An analysis of the requirements traceability problem" — UCL Discovery: https://discovery.ucl.ac.uk/749/
- 同論文の書誌（dblp）: https://dblp.uni-trier.de/rec/conf/re/GotelF94.html
- 同論文（Semantic Scholar）: https://www.semanticscholar.org/paper/An-analysis-of-the-requirements-traceability-Gotel-Finkelstein/ebc86c81ace4607f3f59a9053ec542cf323140a2
- Wikipedia "Requirements traceability"（pre-RS / post-RS、前方・後方、マトリクスの解説）: https://en.wikipedia.org/wiki/Requirements_traceability
- Perforce, "Requirements Traceability Matrix: Definition, Benefits, and Examples": https://www.perforce.com/resources/alm/requirements-traceability-matrix
- Wiegers & Beatty, Software Requirements, 3rd Edition（O'Reilly 書籍ページ）: https://www.oreilly.com/library/view/software-requirements-3rd/9780735679658/
