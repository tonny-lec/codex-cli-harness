# Lehman のソフトウェア進化の法則（Lehman's Laws of Software Evolution）

> 現実世界の業務に組み込まれたソフトウェア（E-type システム）は、使われ続ける限り変更を要求され、意図的に手を打たない限り複雑さが増し品質が下がっていく——という、ソフトウェアの経年変化に関する 8 つの経験則。

## 概要
Lehman の法則は、Meir M. (Manny) Lehman が IBM での OS/360 の成長データの観測を起点に、1974 年から 1996 年にかけて定式化したソフトウェア進化の経験則である。1974 年に 3 法則として始まり、1978 年に 5 法則、最終的に 1996 年に 8 法則へと拡張された。前提となるのがプログラムの SPE 分類で、仕様から正しさが決まる S-type、現実世界の問題をモデル化する P-type に対し、現実世界の活動に組み込まれ環境と相互作用する E-type は、環境自体がソフトウェアの導入によって変わるため、進化が本質的に避けられないとした。「保守」を例外的な後始末ではなくソフトウェアの本質的な性質として扱ったこの視点は、リファクタリング・技術的負債・進化的アーキテクチャといった後の概念の土台になっている。

## 提唱者と出典
- Meir M. Lehman: "Programs, Life Cycles, and Laws of Software Evolution", *Proceedings of the IEEE*, Vol. 68, No. 9 (1980)。SPE 分類と初期の法則群を整理した代表論文。
- Lehman, M. M., Ramil, J. F., Wernick, P. D., Perry, D. E., Turski, W. M.: "Metrics and Laws of Software Evolution – The Nineties View", *Proceedings of the 4th International Software Metrics Symposium* (1997)。8 法則の定式化を含む。
- Meir M. Lehman: "Laws of Software Evolution Revisited", *European Workshop on Software Process Technology (EWSPT)* (1996)。法則群の見直しと FEAST プロジェクトへの接続。
- Lehman & Belady: *Program Evolution: Processes of Software Change* (Academic Press, 1985)。OS/360 の観測データに基づく初期研究の集成。

## 中核となる考え方
8 法則（括弧内は初出年）は以下の通り。いずれも E-type システムを対象とする。

- **I. 継続的変更（Continuing Change, 1974）**: E-type システムは継続的に適応させ続けなければ、次第に満足度が下がっていく。環境が変わり続けるため「完成」は存在しない。
- **II. 複雑性増大（Increasing Complexity, 1974）**: E-type システムは進化するにつれ、複雑さを維持・削減する作業を意図的に行わない限り複雑さが増大する。リファクタリングや負債返済の理論的根拠。
- **III. 自己制御（Self Regulation, 1974）**: E-type システムの進化プロセスは自己制御的であり、成果物やプロセスの測定値は統計的に規則的な分布を示す。組織の力学が成長速度を一定範囲に収束させる。
- **IV. 組織的安定性の保存（Conservation of Organisational Stability, 1978）**: システムの生涯を通じて、平均の実効的な活動率（仕事の進む速さ）はほぼ一定に保たれる。人を増やしても進捗が線形には増えない。
- **V. 慣れの保存（Conservation of Familiarity, 1978）**: 開発者・利用者ら関係者がシステムの内容を把握し続けるため、1 リリースあたりの平均的な増分成長はほぼ一定に保たれる。一度に大きく変えすぎると品質と習熟が崩れる。
- **VI. 継続的成長（Continuing Growth, 1991）**: 利用者の満足を生涯にわたり維持するには、機能内容を増やし続けなければならない。当初除外した要求が後から必ず戻ってくる。
- **VII. 品質低下（Declining Quality, 1996）**: 運用環境の変化に合わせて厳格に保守・適応させない限り、E-type システムの品質は低下していくように見える。コードは変わっていなくても、環境との相対で劣化する。
- **VIII. フィードバックシステム（Feedback System, 1974 提示・1996 法則化）**: E-type の進化プロセスは多重レベル・多重ループ・多主体のフィードバックシステムであり、そのように扱わなければ大幅な改善は達成できない。個別のプラクティス改善が効かない理由をプロセス全体の構造に求める。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「リリースしたら開発は終わり」という前提で保守体制・予算が組まれており、継続的な改善の工数が確保されていないとき。
- リファクタリングや負債返済の時間を確保する必要性を、経営層や他チームに原理から説明したいとき。
- 機能追加のペースが年々落ちている理由を、個人の能力ではなく構造の問題として説明したいとき。
- 一度に大規模な刷新・大量の機能追加を計画しており、そのリスクを評価したいとき（第 V 法則）。

### 何が得られるか
- 「複雑性は放っておけば必ず増える。減らすのは明示的な作業だ」という、リファクタリング工数を正当化する共通言語。
- 保守・進化をライフサイクルの本体として扱う計画・体制の根拠。
- リリースごとの変更量を一定に保つ（大きすぎる変更を分割する）という、経験則に裏づけられたリリース戦略。
- 「コードを変えていないのに劣化する」（依存ライブラリ、セキュリティ、周辺システムの変化）という現象への説明。

### 使い方の手順
1. 自チームのシステムが E-type であること（業務に組み込まれ、環境が変わり続けること）を確認し、「完成後は保守のみ」という計画前提を見直す。
2. 複雑性の増大を観測する指標（変更リードタイム、ホットスポットの複雑度、障害率など）を定点観測に載せる。
3. スプリントやロードマップに、複雑性を減らす明示的な作業（リファクタリング、依存更新、ドキュメント整備）の枠を恒常的に確保する。第 II・VII 法則を根拠として説明する。
4. リリース計画では 1 回あたりの変更量を平準化し、慣れの保存（第 V 法則）を超える巨大リリースは分割する。
5. 開発速度の低下が起きたら、個人ではなくフィードバック構造（レビュー、リリースプロセス、組織間調整）に原因を求めて改善する（第 VIII 法則）。

## 具体例
8 人チームが 6 年運用してきた Java + Spring の販売管理システムで、「新機能はもう頼んでいないのに、なぜ改修に時間がかかるようになったのか」と営業部門から問われた。テックリード役が不在のチームは「担当者のスキル不足」と自己評価していたが、リポジトリの履歴を集計すると、リリースあたりの変更行数はほぼ一定な一方（第 III・V 法則の観測通り）、中心的な `OrderService` の循環的複雑度とクラス間依存は年 20% ずつ増えていた（第 II 法則）。さらにコードを変えていない箇所でも、Java 8 のままの実行環境や旧バージョンの Spring への依存が監査指摘やライブラリ脆弱性として顕在化していた（第 VII 法則）。チームは Lehman の法則を引いて「複雑性の削減は明示的な作業であり、放置の結果は法則通りの速度低下である」と説明し、四半期ごとに開発工数の 20% を複雑性削減（ホットスポットのリファクタリング、依存更新、ArchUnit による依存ルールの固定）に充てる合意を業務部門と取り付けた。

## 注意点と限界
- **経験則であって物理法則ではない**: 元データは 1970〜90 年代の大規模・中央集権的な開発（OS/360 など）の観測に基づく。オープンソース開発を対象とした後年の実証研究では、第 II 法則（複雑性増大）や第 IV・V 法則が当てはまらない事例が報告されており、開発形態によって成立度が異なる。
- **E-type 以外には適用されない**: 仕様が固定的なライブラリやアルゴリズム実装（S-type 寄り）には継続的変更の圧力は同じようには働かない。自分のシステムがどの型かの見極めが先に要る。
- **定量的な予測には使いにくい**: 法則は傾向を述べるもので、「複雑性が年何 % 増える」といった予測値を与えない。実務ではホットスポット分析などの計測と組み合わせて初めて行動につながる。
- **宿命論への誤用**: 「どうせ複雑になるのだから設計しても無駄」という読み方は逆である。第 II・VII 法則はいずれも「明示的な作業をしない限り」という条件付きであり、意図的な保守投資の必要性こそが主張の中心である。
- **組織の測定への安易な適用**: 第 III・IV 法則を「人を増やしても無駄」の根拠として単純化すると、Brooks の法則との混同や、改善可能なプロセス上の制約の放置につながる。フィードバック構造（第 VIII 法則）の分析とセットで使うべきである。

## 関連する理論
- [技術的負債の比喩と四象限](technical-debt-quadrant.md) — 第 II 法則が述べる複雑性増大を、返済すべき負債として経済の言葉に翻訳した比喩。
- [ホットスポット分析](hotspot-analysis.md) — 複雑性増大がコードベースのどこで起きているかを変更履歴から特定する計測手法。
- [YAGNI と投機的汎用性](yagni-and-speculative-generality.md) — 第 VI 法則（要求は増え続ける）に対し、将来要求の先取り実装ではなく変更容易性で備えるという応答。
- [ストラングラーフィグ](strangler-fig.md) — 複雑性増大と品質低下が限界に達したシステムを段階的に置き換える出口戦略。
- [適応度関数と進化的アーキテクチャ](../10-governance-and-review/fitness-functions.md) — 「意図的に手を打たない限り劣化する」への現代的な対策としての継続的な自動検証。
- [割れ窓理論](../10-governance-and-review/broken-windows.md) — 品質低下（第 VII 法則）が加速する社会的メカニズムの説明。

## 参考文献・リンク
- Wikipedia "Lehman's laws of software evolution": https://en.wikipedia.org/wiki/Lehman%27s_laws_of_software_evolution
- M. M. Lehman "Laws of Software Evolution Revisited" (1996, EWSPT)（Rose-Hulman 講義掲載 PDF）: https://www.rose-hulman.edu/Class/csse/csse490/cs490-const-and-evol/LawsOfSoftwareEvolutionRevisited.pdf
- Chris Richardson (microservices.io) "Ancient lore: Lehman's laws of software evolution" (2023): https://microservices.io/post/architecture/2023/08/06/lehmans-laws-of-software-evolution.html
- Daniele Teti "Lehman's Laws of Software Evolution: Why Code Quietly Rots (and How to Fight Back)": https://www.danieleteti.it/post/lehmans-laws-software-evolution-en/
- ScienceDirect: "Evaluating Lehman's Laws of software evolution within software product lines industrial projects" (2016): https://www.sciencedirect.com/science/article/abs/pii/S0164121216301339
