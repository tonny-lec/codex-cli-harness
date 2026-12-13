# WSJF と遅延コスト（Weighted Shortest Job First / Cost of Delay）

> 「遅らせると 1 単位時間あたりいくら失うか（遅延コスト）」を「所要期間」で割り、値の大きい順に着手すると総損失が最小になる、という経済的順序付けの原理。

## 概要
WSJF（Weighted Shortest Job First）は、複数の仕事が 1 つの制約リソースを奪い合うときに、遅延コスト（Cost of Delay, CoD）を所要期間で割った値が大きい順に処理すると、総遅延コストが最小になるというスケジューリング原理である。Don Reinertsen は製品開発の待ち行列理論として体系化し、「1 つだけ定量化するなら遅延コストを定量化せよ」と説いた。SAFe（Scaled Agile Framework）はこれを「WSJF = Cost of Delay ÷ Job Size」という相対見積もりの式に落とし込み、フィーチャーやエピックの順序付けに用いている。要求工学では、要求の「重要度」ではなく「時間価値」で順序を決めたいときに使う。

## 提唱者と出典
- Donald G. Reinertsen『The Principles of Product Development Flow: Second Generation Lean Product Development』(Celeritas Publishing, 2009)。遅延コストと WSJF を製品開発の経済フレームワークとして提示。
- Dean Leffingwell が SAFe（2012 年頃〜）に WSJF を組み込み、CoD を「ユーザー・ビジネス価値」「時間的緊急性」「リスク低減・機会創出」の 3 要素の和として近似する定義を普及させた。
- Joshua Arnold らは CD3（Cost of Delay Divided by Duration）と呼び、金額ベースの定量化を推奨している。

## 中核となる考え方
- **遅延コスト（CoD）**: ある要求の実現を 1 週間遅らせたときに失う価値（売上、コスト削減、機会、リスク回避）。「価値」を時間軸に乗せた概念。
- **順序が総損失を決める**: 個々の優先度ではなく処理順が総遅延コストを左右する。CoD が同じなら短い仕事を先に、期間が同じなら CoD が大きい仕事を先に。
- **WSJF = CoD ÷ 所要期間（Job Size）**: 両方を同時に考慮する比率。値が大きいほど先。
- **SAFe の相対評価**: CoD = ユーザー・ビジネス価値 + 時間的緊急性 + リスク低減・機会創出、各項目とジョブサイズを修正フィボナッチ（1,2,3,5,8,13,20）で相対評価する。
- **小さく分割する誘因**: 分母が小さいほど WSJF が上がるため、要求を小さく分割し早く価値を出す行動を促す。
- **埋没費用の無視**: 残りの仕事量だけで再計算するため、過去の投資に引きずられない。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求の実現順序が収益、罰金、機会損失に直結するとき（キャンペーン期限、法令施行日、競合の動き）。
- MoSCoW の同一段内で「どれから着手するか」を決めたいとき。
- 複数チームや部門が同じ開発キャパシティを奪い合い、声の大きさで順序が決まってしまうとき。

### 何が得られるか
- 「なぜこの順序か」を経済的に説明できる根拠。
- 期限付き要求（時間的緊急性）を自然に前倒しする仕組み。
- 大きな要求を分割して早く価値を回収するインセンティブ。

### 使い方の手順
1. 順序付けの対象（フィーチャー、エピック、要求群）を揃え、粒度をある程度そろえる。
2. 各項目の CoD を見積もる。可能なら「週あたりの金額」で、難しければ SAFe の 3 要素を相対スケールで採点する。
3. 各項目の所要期間（またはジョブサイズ）を相対見積もりする。
4. WSJF = CoD ÷ 所要期間 を算出し、降順に並べる。
5. 上位項目でサイズが大きいものは、分割して独立に価値を出せる単位に切れないか検討する。
6. 結果をステークホルダーとレビューし、CoD の前提（どの収益・期限を根拠にしたか）を記録する。
7. 新しい要求が入るたびに再計算し、順序を動的に更新する。

## 具体例
EC サイトの次四半期に 3 つの要求候補がある。
- A: 決済手段の追加（CoD: 週 300 万円の機会損失、期間 6 週）→ WSJF = 50
- B: 改正法対応（施行まで 8 週。施行後は週 500 万円の罰金相当、期間 4 週）→ WSJF = 125
- C: 商品レコメンド改善（CoD: 週 100 万円、期間 2 週）→ WSJF = 50

B → C → A の順が最も総遅延コストが小さい。A と C は同点だが、C は 2 週で終わるため先に片づけると A の待ち時間を含めた総損失が減る。さらに A を「主要 1 手段のみ先行リリース」に分割できれば、期間が 3 週になり WSJF が 100 に上がる。

## 注意点と限界
- CoD の見積もりは主観的になりやすい。SAFe の相対スコアは扱いやすい反面、金額との対応が失われ「点数遊び」に陥る批判がある（Black Swan Farming）。
- 独立して価値を出せない要求（基盤整備、リファクタリング）は CoD を直接測れない。「機会創出」として扱うか、価値を出す要求に束ねて評価する。
- 分母を小さくする誘因が強いため、分割が不自然になったり、大きくても不可欠な要求が後回しになり続けるおそれがある。
- 非機能要求や技術的負債は時間的緊急性が見えにくく、意識的に CoD を言語化しないと常に下位に沈む。

## 関連する理論
- [MoSCoW](moscow.md) — 段の粗い分類の後、段内順序を WSJF で決める。
- [リアルオプションと最終責任時点](real-options-last-responsible-moment.md) — 「遅らせるコスト」と「遅らせる価値」を対で考える。
- [インパクトマッピング](../01-problem-framing/impact-mapping.md) — CoD の根拠となるビジネス目標との対応付け。
- [品質特性シナリオ](../04-analysis/quality-attribute-scenarios.md) — 非機能要求の CoD を言語化する材料。
- [変更コスト曲線](../06-validation/cost-of-change-curve.md) — 時間と損失の関係を扱う点で補完的。
- [要求の変動性](../08-management/requirements-volatility.md) — 再計算の前提となる変化の把握。

## 参考文献・リンク
- Scaled Agile Framework, "WSJF" (Extended Guidance): https://framework.scaledagile.com/wsjf
- Black Swan Farming (Joshua Arnold), "WSJF – Weighted Shortest Job First": https://blackswanfarming.com/wsjf-weighted-shortest-job-first/
- Black Swan Farming, "SAFe and Weighted Shortest Job First (WSJF)": https://blackswanfarming.com/safe-and-weighted-shortest-job-first-wsjf/
- PMI Disciplined Agile, "Improving WSJF": https://www.pmi.org/disciplined-agile/improving-wsjf
- ProductPlan, "Weighted Shortest Job First (WSJF)": https://www.productplan.com/glossary/weighted-shortest-job-first
- Donald G. Reinertsen, *The Principles of Product Development Flow*, Celeritas Publishing, 2009（書籍）
