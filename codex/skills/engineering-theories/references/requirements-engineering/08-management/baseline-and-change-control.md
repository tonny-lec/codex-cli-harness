# 要求ベースラインと変更管理委員会（Requirements Baseline & Change Control Board）

> 合意済みの要求をベースラインとして固定し、以後の変更は定義された手順と決定権限（CCB）を通してのみ受け入れる。

## 概要
要求ベースラインとは、ステークホルダがある時点で「これを作る」と合意し、以降の変更を正式な手続きの対象とする要求集合のスナップショットである。ベースラインが無いと、変更は口頭や個別のチャットで「非公式に」入り込み、見積り・スケジュール・テストの前提が静かに崩れる。Karl Wiegers は変更管理を「ベースラインを凍結すること」ではなく「変更を可視化し、影響を評価し、権限ある者が決める仕組み」と位置づけ、変更要求の状態遷移、役割、変更管理委員会（Change Control Board、CCB）を定めるプロセスを示した。IEEE 828 は構成管理（configuration management）の標準として、構成識別・変更管理・状態記録・監査という枠組みを与える。

## 提唱者と出典
- Karl E. Wiegers, "Software Requirements"（Microsoft Press、第 2 版 2003、Joy Beatty との第 3 版 2013）。変更管理方針、変更管理プロセス、CCB 憲章、変更影響分析を体系化。
- IEEE Std 828-2012, "IEEE Standard for Configuration Management in Systems and Software Engineering"（前身は 828-1990 / 828-1998 のソフトウェア構成管理計画標準）。ベースラインの確立、変更のレビュー・承認・管理、状態報告を CM 活動として規定。
- CCB という概念自体は防衛・航空宇宙分野の構成管理に由来し、ソフトウェア工学では上記標準と Wiegers の著作を通して普及した。

## 中核となる考え方
- **ベースライン ≠ 凍結**: ベースラインは「ここから先の変更は手続きを通す」という境界であり、変更を禁止するものではない。
- **単一の受付窓口と状態管理**: 変更要求は一意の ID を持ち、Submitted → Evaluated → Approved / Rejected → Changed → Verified → Closed のような状態を、定義された基準を満たしたときだけ遷移する。
- **影響分析を先に行う**: 評価者（Evaluator）が工数・スケジュール・リスク・他要求への影響を見積り、CCB はその結果を根拠に判断する。トレーサビリティ情報が入力になる。
- **CCB の権限と構成**: 開発、テスト、プロダクト/BA、PM など必要な視点を最小人数で集め、憲章（目的、権限範囲、メンバー、開催頻度、定足数、合意か投票か、上位承認が必要な条件）を文書化する。決定は拘束力を持つ。
- **コミットメントの再交渉**: 大きな変更を受け入れるなら、納期延長・人員追加・低優先要求の延期のいずれかを交渉する。「固定の枠に機能だけ追加する」ことを許さない。
- **終了条件に成果物の更新を含める**: 仕様書・RTM・関係者通知が済んで初めて Closed とする。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 「先週の打合せで言ったはず」という理由で仕様が変わり、見積りと実態が乖離している。
- 誰が変更を承認したのか、誰も答えられない。
- 契約・規制・監査で、要求の履歴と承認記録が求められる。
- 複数チーム・複数ベンダーが同じ要求集合に依存している。

### 何が得られるか
- 「何を作るか」の合意時点が明確になり、見積りとテストの前提が安定する。
- 変更の可視化と履歴により、要求ボラティリティの計測やクリープ分析が可能になる。
- 決定の責任と根拠が残り、後からの「言った・言わない」を減らせる。

### 使い方の手順
1. **変更管理方針を決める**: 何をベースライン対象とするか、誰が変更を提出でき、誰が決めるか、緊急変更の例外を文書化する。
2. **ベースラインを確立する**: レビュー済み要求集合に版番号を付け、承認者と日付を記録する（構成識別）。
3. **変更要求テンプレートと受付窓口を用意する**: 提出者、理由、希望時期、影響範囲の初期見立てを必須項目にする。
4. **影響分析を行う**: トレース情報を使い、影響する設計・コード・テスト・他要求と工数を見積る。
5. **CCB で判断する**: 憲章に従い承認・却下・延期を決め、承認時はコミットメントを再交渉する。
6. **成果物を更新し通知する**: 仕様書・RTM・計画を更新し、関係者に通知してから状態を Closed にする。
7. **定期的に振り返る**: 変更件数・承認率・平均処理時間を見て、プロセスが重すぎないか軽すぎないかを調整する。

## 具体例
社内の経費精算システムで、要求 v1.0（120 件）を経理部長・情シス部長・開発リーダーが承認しベースライン化した。2 か月後、経理担当者から開発者へ直接「領収書は 1 申請に複数枚添付できるようにして」と依頼が来た。開発者は着手せず変更要求 CR-017 として登録。評価者は影響分析で、添付データモデルの変更、既存の 3 画面、テスト 8 件、工数約 6 人日と見積った。CCB は「監査要件で必要」と判断して承認し、代わりに優先度の低い「申請一覧の CSV 出力」を次版へ延期することで納期を維持した。仕様書は v1.1 に更新され、RTM に CR-017 との対応が追記された。

## 注意点と限界
- 手続きが重すぎると、人はそれを迂回して非公式な変更に戻る。小さな変更には軽量な承認経路（例: PO 一人で決められる範囲）を設ける。
- 早すぎるベースライン化は、まだ学習途中の要求を固定してしまう。探索フェーズでは頻繁に小さく更新できる運用にする。
- CCB は「拒否する組織」ではない。却下率だけを成果にすると、価値ある変更まで潰す。
- アジャイル開発では、プロダクトバックログとスプリント境界がベースラインと変更管理の役割を担うことが多く、形式的な CCB が不要な場合もある。

## 関連する理論
- [要求のトレーサビリティ](./traceability.md) — 影響分析の入力。
- [要求ボラティリティの計測](./requirements-volatility.md) — 変更要求の記録が計測の基礎データになる。
- [要求クリープの分析](./requirements-creep.md) — 非公式な変更の混入を防ぐ。
- [変更コスト曲線](../06-validation/cost-of-change-curve.md) — 変更の時期と影響の関係。
- [リアルオプションと最終責任時点](../07-prioritization/real-options-last-responsible-moment.md) — いつ固定すべきかの判断。
- [MoSCoW](../07-prioritization/moscow.md) — 再交渉時の延期候補の選定。

## 参考文献・リンク
- Karl Wiegers, "Software Requirements Change Management 101"（Medium, Analyst's corner）: https://medium.com/analysts-corner/software-requirements-change-management-101-55fa17f61ef4
- Karl Wiegers / Jama Software, "The Change Control Board": https://www.jamasoftware.com/blog/the-change-control-board/
- Karl Wiegers / Jama Software, "A Change Control Process Description"（役割・状態遷移・終了条件）: https://www.jamasoftware.com/blog/a-change-control-process-description/
- IEEE Std 828-2012, IEEE Standard for Configuration Management in Systems and Software Engineering（IEEE Xplore）: https://ieeexplore.ieee.org/document/6170935
- Wikipedia "Change control board": https://en.wikipedia.org/wiki/Change_control_board
- Wiegers & Beatty, Software Requirements, 3rd Edition（O'Reilly 書籍ページ、目次に "Change control policy" 等）: https://www.oreilly.com/library/view/software-requirements-3rd/9780735679658/
- 反対意見の参考: ArgonDigital, "Don't Baseline and Change Control Requirements": https://argondigital.com/blog/product-management/dont-baseline-and-change-control-requirements/
