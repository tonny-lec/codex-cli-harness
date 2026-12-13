# 変更コストの曲線（Cost of Change Curve）とシフトレフト

> 欠陥や変更は発見・対応が遅いほど高くつく。だから要求段階で見つけよ——ただし「1:10:100」の数字は鵜呑みにしない。

## 概要
変更コストの曲線は、要求・設計・実装・テスト・運用と工程が進むにつれ、欠陥の修正や要求の変更にかかる費用が急激に増えるという経験則を図にしたものである。Barry Boehm が 1981 年の *Software Engineering Economics* で TRW などのデータをもとに示し、要求段階での検証・妥当性確認への投資を正当化する根拠として広く引用されてきた。この考え方は、品質活動を工程の前方（左側）へ寄せる「シフトレフト」の背景でもある。一方で、Kent Beck は XP の技術的前提として「曲線は平坦化できる」と主張し、Laurent Bossavit は流布している数値の出典を検証して多くが根拠薄弱であると指摘した。要求工学では、曲線の趣旨を活かしつつ、数字を根拠として振りかざさない姿勢が求められる。

## 提唱者と出典
- Boehm, B. W., *Software Engineering Economics*, Prentice-Hall, 1981. 工程ごとの相対修正コストを大規模プロジェクトのデータから示した。
- Boehm, B. W. and Basili, V. R., "Software Defect Reduction Top 10 List," *IEEE Computer*, Vol. 34, No. 1, pp. 135-137, 2001. 「納品後の修正は要求・設計段階の約 100 倍」（小規模・非重要システムでは 5 倍程度）と整理した。
- Beck, K., *Extreme Programming Explained: Embrace Change*, 1999（初版）。曲線の平坦化を XP の前提として提示。
- Bossavit, L., *The Leprechauns of Software Engineering*, Leanpub, 2013-2015. 「1:10:100」などの数値の出典を追跡し批判した。

## 中核となる考え方
- **遅い発見ほど高い**: 要求の誤りが実装後に見つかると、要求文書だけでなく設計・コード・テスト・教育資料まで直すことになる。修正範囲が工程を経るごとに広がるため、コストが累積的に増える。
- **要求段階の欠陥が最も安く直せる**: 文書を書き換えるだけで済むのは要求段階だけである。ここでの検証・妥当性確認に工数を割く根拠になる。
- **シフトレフト**: レビュー、テスト設計、利用者確認といった品質活動を工程の早い側に寄せ、欠陥を発生源の近くで捕まえる方針。
- **平坦化の主張（Beck）**: 短い反復、自動テスト、継続的統合、シンプルな設計によってフィードバックの周期を数分〜数日に縮めれば、後から変更しても高くつかない状態を作れる。それゆえ決定を遅らせてよい、という XP の論理。
- **数字への懐疑（Bossavit）**: 広く引用される「IBM Systems Sciences Institute の 1:6.5:15:100」は一次データが存在せず、教科書の孫引きに遡る。Boehm 自身のデータも幅（1:5 から 1:200 程度）が大きく、プロジェクト規模や種類に依存する。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求レビューやプロトタイピングの工数を確保するために、経営や PM に投資の理由を説明するとき。
- 「要求は後で直せばよい」という進め方に対し、どの種類の要求は後回しにできてどれはできないかを議論するとき。
- 変更管理の方針（どの段階までなら自由に変えられるか）を決めるとき。

### 何が得られるか
- 要求段階の V&V 活動に対する説明可能な根拠。
- 「早く固めるべき要求」（アーキテクチャや外部契約に影響するもの）と「遅く決めてよい要求」（画面文言や細かな業務ルール）を区別する視点。
- シフトレフトの具体策（要求段階でのテストケース作成、受け入れ基準の先行定義）の位置づけ。

### 使い方の手順
1. 自分の案件で「後から変えると高くつく要求」を洗い出す。データモデル、外部インタフェース、法規制対応、性能目標などが典型。
2. それらは要求段階で検証・妥当性確認を重点的に行い、早めにベースライン化する。
3. 「後から変えても安い要求」は、プロトタイプや反復開発でフィードバックを得ながら決める余地を残す。
4. 曲線を説明に使うときは、Boehm-Basili 2001 のような出典と条件（規模・種類）を明示し、1:10:100 のような数字を断定的に使わない。
5. 自組織の欠陥データ（発見工程と修正工数）を記録し、自分たちの曲線の形を把握する。
6. 曲線を平坦にする投資（自動テスト、継続的統合、モジュール化）と、早期 V&V への投資のバランスを決める。

## 具体例
物流会社の配送管理システムで、要求段階に「配送先は 1 注文につき 1 か所」と定めた。設計はこの前提でデータモデルを組み、実装とテストが進んだ。リリース直前の受け入れテストで営業部門が「法人顧客は 1 注文を複数拠点に分割配送するのが普通」と指摘し、注文と配送先の関係を 1 対多に変える必要が生じた。データベース、API、画面、帳票、テストデータの全てが影響を受け、修正に 6 週間を要した。要求段階で営業部門を交えた妥当性確認（例: 実際の注文書を使ったウォークスルー）を行っていれば、文書の 1 行を直すだけで済んだ問題である。一方、同じシステムの「配送完了通知の文面」は後から何度も変えたが、テンプレートの差し替えだけで済み、コストはほとんど増えなかった。要求の種類によって曲線の傾きが異なる例でもある。

## 注意点と限界
- 曲線は経験則であり、法則ではない。数字はプロジェクトの規模・種類・開発手法で大きく変わる。Bossavit の指摘のとおり、出典不明の比率を引用しない。
- 「全てを早く決めるべき」という誤読につながりやすい。早期に決めるコスト（情報不足のまま決める誤りのコスト）も存在する。リアルオプションの考え方と併せて使う。
- Beck の平坦化主張には実証研究の裏付けが乏しく、Beck 自身も第 2 版では曲線の議論を落としている。Ambler は「完全には平坦にならず緩やかに上昇する」と補正している。
- シフトレフトを「要求段階で全てのテストを書く」と解釈すると要求文書が肥大化する。何を左に寄せるかは選ぶ。

## 関連する理論
- [検証と妥当性確認](verification-and-validation.md) — 早期 V&V の目的設定。
- [Fagan インスペクション](fagan-inspection.md) / [観点別リーディング](perspective-based-reading.md) — 要求段階で欠陥を見つける具体手法。
- [プロトタイピング](prototyping.md) — 高くつく誤りを早期に発見する手段。
- [不確実性のコーン](../01-problem-framing/cone-of-uncertainty.md) — 同じく Bossavit が検証対象にした Boehm 由来の図。
- [リアルオプションと最終責任時点](../07-prioritization/real-options-last-responsible-moment.md) — 「遅く決める」側の論理。
- [要求の変動性](../08-management/requirements-volatility.md) / [ベースラインと変更管理](../08-management/baseline-and-change-control.md) — 変更コストを管理する仕組み。
- [ATDD/BDD](../09-acceptance/atdd-bdd.md) — シフトレフトの実践形。

## 参考文献・リンク
- Boehm, B. W. and Basili, V. R., "Software Defect Reduction Top 10 List," IEEE Computer, 2001 (ACM DL): https://dl.acm.org/doi/10.1109/2.962984
- Boehm, B. W., *Software Engineering Economics*, 1981（ResearchGate 書誌）: https://www.researchgate.net/publication/269199785_Software_engineering_economics
- Bossavit, L., *The Leprechauns of Software Engineering*（Google Books）: https://books.google.com/books/about/The_Leprechauns_of_Software_Engineering.html?id=6LcpBgAAQBAJ
- BudgetOverrun.com, "Boehm's Cost-of-Change Curve: Does a Bug Really Cost 100x More Late?"（1:6.5:15:100 の出典追跡）: https://budgetoverrun.com/cost-of-change-curve
- Ambler, S., "Examining the Agile Cost of Change Curve"（Beck の平坦化主張の解説と補正）: https://agilemodeling.com/essays/costOfChange.htm
- Mountain Goat Software, "The Cost of Change Curve Is Outdated": https://www.mountaingoatsoftware.com/blog/the-cost-of-change-curve-is-outdated
- Menzies et al., "Are Delayed Issues Harder to Resolve? Revisiting Cost-to-Fix of Defects throughout the Lifecycle" (arXiv): https://arxiv.org/pdf/1609.04886
