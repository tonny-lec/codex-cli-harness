# 要求クリープ / スコープクリープの分析（Requirements Creep）

> 小さな追加が積み重なって範囲が膨らむ現象を、出所別に分類して根本原因（多くは獲得段階の抜け）へ戻す。

## 概要
要求クリープ（requirements creep、scope creep、feature creep とも）は、合意した範囲に対して、正式な評価や再交渉を経ないまま機能や要求が少しずつ増え続ける現象である。一つひとつは「ついでに」「これくらいなら」という小さな追加でも、累積すると見積り・納期・品質の前提を崩す。Karl Wiegers は『Software Requirements』で、クリープを「制御されていない要求の成長」と定義し、変更管理プロセスの整備と並んで、変更要求の出所を分析して要求獲得の抜けに戻る根本原因分析を勧めている。Capers Jones の経験則では、要求は設計〜コーディング期間に平均月 2% 成長するため、クリープはゼロにはできず「管理されているか」が問題になる。なお、顧客が求めていない機能を開発側が善意で追加するゴールドプレーティング（gold plating）は、出所が異なるので区別して扱う。

## 提唱者と出典
- Karl E. Wiegers, "Software Requirements"（Microsoft Press、第 3 版 2013、Joy Beatty 共著）。「Managing scope creep」「Change control policy」「Change impact analysis」の章。
- Karl Wiegers, "Control Scope Creep Before It Controls You"（Medium, Analyst's corner）。要求のあいまいさ・ビジョンとスコープの不在・変更管理の欠如がクリープの主因であるとする。
- Capers Jones の見積り経験則（月平均 2% の要求成長）。
- プロジェクトマネジメント（PMBOK 系）では scope creep と gold plating の区別が標準的に教えられている。

## 中核となる考え方
- **クリープは「制御の不在」であって「変更そのもの」ではない**: 変更管理を通った追加は成長であり、通らない追加がクリープである。
- **出所の分類**: 変更要求を「誰が・なぜ」で分類する。典型は (a) 獲得漏れ（最初から必要だったが聞き出せなかった）、(b) 理解の食い違い（書いてあったが解釈が違った）、(c) 外部環境の変化（法規制、市場、競合）、(d) ステークホルダの追加・交代、(e) 開発側の善意の追加（ゴールドプレーティング）。
- **根本原因への遡及**: (a)(b) が多いなら問題は変更管理ではなく獲得・分析工程にある。ビジョンとスコープ文書、ステークホルダ分析、プロトタイプなど、上流の手法に戻る。
- **ゴールドプレーティングとの区別**: スコープクリープは顧客側からの要望による膨張、ゴールドプレーティングは開発側が要望されていない付加価値を勝手に加えること。前者は交渉と獲得改善で、後者は「要求に紐づかない作業をしない」規律で対処する。
- **スコープ文書と優先順位**: 「入っていないもの（out of scope）」を明示したビジョン/スコープ文書と優先順位付きの要求があれば、追加要求は「どれと入れ替えるか」の交渉になる。
- **月 2% を前提に予備を持つ**: クリープをゼロにする計画は非現実的であり、見積りに成長分を織り込む。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- リリース直前に「これも無いと使えない」という小さな追加が相次ぐ。
- 「仕様変更ではなく仕様の明確化だ」という言い方で無償の追加が続く。
- 実装済み機能のうち、誰が求めたか説明できないものがある。
- 見積りと実績の差の原因が「要求が増えた」以外に説明できない。

### 何が得られるか
- 追加要求の出所内訳（獲得漏れか、環境変化か、開発側の善意か）と、それに対応した改善先。
- スコープ交渉の土台（out-of-scope リスト、優先順位、入れ替え候補）。
- 「クリープ率」という共通言語による、顧客・経営との前提合意。

### 使い方の手順
1. **ベースラインとスコープ文書を確認する**: 範囲の境界が無ければ「クリープ」も定義できない。無ければ先に作る。
2. **追加要求を一件ずつ記録する**: 発生日、提出者、理由、「なぜ最初に出なかったか」を必ず聞く。
3. **出所で分類する**: 獲得漏れ / 解釈違い / 外部変化 / ステークホルダ変化 / 開発側追加 の各分類に振り分け、件数と工数を集計する。
4. **根本原因を掘る**: 上位の分類に対して五つのなぜ等で原因を特定する（例: 獲得漏れ → 現場担当者がインタビュー対象に入っていなかった）。
5. **上流工程を修正する**: ステークホルダ分析のやり直し、コンテキスト調査、プロトタイプ、受け入れ条件の具体化など、原因に対応する獲得・分析手法を追加する。
6. **交渉のルールを決める**: 追加を受けるときは、納期・人員・入れ替えのいずれかを必ず交渉する。ゴールドプレーティングは要求 ID の無い作業を禁止して抑える。
7. **クリープ率を継続監視する**: 月次の追加率を追い、基準（月 1〜3%）と比較して早期に気づく。

## 具体例
勤怠管理 SaaS の初期リリース（要求 150 件）で、開発中 4 か月間に 38 件の追加要求が入り、追加率は月約 6% に達した。分類すると、22 件が「シフト勤務の現場では日跨ぎ勤務・休憩分割が必須」といった獲得漏れ、8 件が「承認」の意味が部門ごとに違う解釈違い、5 件が労働基準法改正による外部変化、3 件が開発者が便利だと考えて追加したダッシュボード機能（ゴールドプレーティング）だった。根本原因を掘ると、要求獲得のインタビュー対象が本社人事のみで、工場のシフト管理者が含まれていなかった。対策として工場でコンテキスト調査を行い、用語集で「承認」を定義し直し、要求 ID の無い作業を禁止した。翌フェーズの追加率は月 1.5% に下がり、追加の大半は外部変化由来となった。

## 注意点と限界
- クリープの抑制が目的化すると、本当に必要な変更を拒む「変更拒否組織」になる。目的は範囲の固定ではなく、変更を見える形で交渉可能にすることである。
- 獲得漏れの分類は事後的に「最初から分かったはず」と決めつけやすい。当時の情報で本当に獲得可能だったかを冷静に判断する。
- アジャイル開発では範囲が変わることが前提であり、クリープの概念はイテレーション内（スプリント中の追加）やリリース目標に対して適用する方が有効である。
- ゴールドプレーティングは悪意ではなく善意から生じるため、罰するより「要求に紐づいていない作業を可視化する」仕組み（トレーサビリティ）で対処する。

## 関連する理論
- [要求ベースラインと変更管理委員会](./baseline-and-change-control.md) — 非公式な追加を正式な経路に乗せる。
- [要求ボラティリティの計測](./requirements-volatility.md) — クリープ率の計測。
- [要求のトレーサビリティ](./traceability.md) — 要求に紐づかない作業（ゴールドプレーティング）の検出。
- [五つのなぜ（5 Whys）](../03-elicitation/five-whys.md) — 出所分類からの根本原因分析。
- [ステークホルダ分析](../02-stakeholders/stakeholder-analysis.md) / [コンテキスト調査](../03-elicitation/contextual-inquiry.md) — 獲得漏れの是正。
- [狩野モデル](../03-elicitation/kano-model.md) — 「言われなかった当たり前品質」が獲得漏れとして現れる。
- [MoSCoW](../07-prioritization/moscow.md) — 追加時の入れ替え交渉。

## 参考文献・リンク
- Karl Wiegers, "Control Scope Creep Before It Controls You"（Medium, Analyst's corner）: https://medium.com/analysts-corner/control-scope-creep-before-it-controls-you-177b277fceb0
- Karl Wiegers, "Software Requirements Change Management 101"（Medium）: https://medium.com/analysts-corner/software-requirements-change-management-101-55fa17f61ef4
- Wiegers & Beatty, Software Requirements, 3rd Edition（O'Reilly 書籍ページ、目次に "Managing scope creep"）: https://www.oreilly.com/library/view/software-requirements-3rd/9780735679658/
- 同書の書評（PM World Journal）: https://pmworldlibrary.net/wp-content/uploads/2014/01/pmwj18-jan2014-Soncodi-Software-Requirements-BookReview.pdf
- Capers Jones の見積り経験則（要求クリープ月 2%）: https://www.scribd.com/presentation/295738435/Caper-Jones-Rule-of-Thumb
- PM Study Circle, "Scope Creep Vs Gold Plating": https://pmstudycircle.com/scope-creep-vs-gold-plating/
- Project Management Academy, "Gold Plating vs. Scope Creep": https://projectmanagementacademy.net/resources/blog/gold-plating-vs-scope-creep/
- Nurmuliani, Zowghi, Powell (2004), 変更の出所・理由のタクソノミー: https://www.researchgate.net/publication/4071292_Analysis_of_requirements_volatility_during_software_development_life_cycle
