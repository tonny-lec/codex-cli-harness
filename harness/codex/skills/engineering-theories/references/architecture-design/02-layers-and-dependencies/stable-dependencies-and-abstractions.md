# 安定依存の原則と安定抽象の原則（Stable Dependencies Principle / Stable Abstractions Principle, SDP / SAP）

> パッケージ間の依存は「安定している方向」へ向けるべきであり（SDP）、安定したパッケージほど抽象的であるべき（SAP）という、コンポーネント結合を扱う 2 つの原則。不安定度 I と抽象度 A を測り、両者の和が 1 に近い「主系列」上にあるかで設計の健全さを診断する。

## 概要
安定依存の原則（SDP）と安定抽象の原則（SAP）は、Robert C. Martin が 1997 年 2 月の *C++ Report* 誌「Engineering Notebook」連載第 6 回 "Stability" で発表した、パッケージ（コンポーネント）間の結合に関する原則である。Martin は 5 万行を超え複数人のチームで書かれる大規模 C++ アプリケーションを念頭に、クラス単位の原則（OCP、LSP、DIP）をパッケージ単位に拡張した。同じ系列の非循環依存の原則（ADP）と合わせて「コンポーネント結合の原則」と呼ばれ、後に *Agile Software Development* (2002) と *Clean Architecture* (2017) で再整理された。特徴は、原則に加えて不安定度 I・抽象度 A・主系列からの距離 D という計測可能な指標を伴う点で、JDepend や PHP Depend などのツールに実装されている。

## 提唱者と出典
- Robert C. Martin: "Stability", *C++ Report*, 1997 年 2 月号。SDP、SAP、不安定度・抽象度・主系列・距離 D の初出。
- Robert C. Martin: "Design Principles and Design Patterns" (2000)。ADP・SDP・SAP をパッケージ設計原則としてまとめた論文。
- Robert C. Martin: *Agile Software Development, Principles, Patterns, and Practices* (2002), Prentice Hall。パッケージメトリクスの標準的な参照元。
- Robert C. Martin: *Clean Architecture* (2017), Prentice Hall。第 14 章「コンポーネントの結合」で ADP/SDP/SAP と「苦痛ゾーン」「無用ゾーン」を解説。
- 実装ツール: JDepend（Java）、PHP Depend、CppDepend、NDepend などが同じ指標を算出する。

## 中核となる考え方
- **安定性は「変更しにくさ」**: Martin の定義する安定性は品質ではなく、多くのパッケージから依存されているため変更に大きな労力を要する性質である。多くに依存される（責任が重い）パッケージは安定で、他に多く依存し依存されない（独立で無責任な）パッケージは不安定である。
- **不安定度 I**: 求心結合 Ca（そのパッケージに依存する外部クラス数）と遠心結合 Ce（そのパッケージが依存する外部クラス数）から、`I = Ce / (Ca + Ce)` と定義する。I = 0 が最も安定、I = 1 が最も不安定である。
- **安定依存の原則（SDP）**: 「安定の方向に依存せよ」。パッケージは自分より不安定なパッケージに依存してはならない。変わりやすいことを意図したパッケージが、変えにくいパッケージから依存されてはならない。
- **抽象度 A と安定抽象の原則（SAP）**: `A = 抽象クラス数 / 全クラス数` と定義し、「パッケージは安定であるのと同じ程度に抽象的であるべき」とする。安定なパッケージが具象だと変更できなくなり、逆に不安定なパッケージが抽象だと意味がない。SAP と SDP を合わせると、依存は抽象の方向へ向くことになり、これはパッケージ版の DIP である。
- **主系列と距離 D**: A を縦軸、I を横軸に取ると、(A=1, I=0) と (A=0, I=1) を結ぶ直線が理想の位置「主系列（Main Sequence）」であり、Martin は天文学の HR 図になぞらえて命名した。`D = |A + I - 1|` が主系列からの距離で、0 に近いほどよい。
- **苦痛ゾーンと無用ゾーン**: (A=0, I=0) 付近は「具象で安定」、すなわち多くに依存されているのに変更困難な苦痛ゾーン（Zone of Pain）。(A=1, I=1) 付近は「抽象なのに誰も依存しない」無用ゾーン（Zone of Uselessness）である。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「共通」「util」「core」といったパッケージを変更するたびに、アプリケーション全体の再ビルド・再テストが必要になっている。
- モジュール分割を行ったが、どのモジュールが土台でどれが末端なのかの合意がなく、依存の向きが場当たり的になっている。
- モジュラーモノリスやマルチモジュール Gradle プロジェクトで、モジュール間依存のルールを客観的な指標で運用したい。
- インターフェースだけのパッケージを作ったものの、誰も使っておらず保守だけが残っている。

### 何が得られるか
- 「どのパッケージを変更しにくく（安定に）し、どれを変えやすく（不安定に）保つか」という設計方針を、依存の向きとして表現できる。
- I と A という数値で、レビュー時の「なんとなく悪い」を「安定なのに具象で苦痛ゾーンにある」と説明できる。
- 抽象を置く場所の指針（安定側に置く）が得られ、DIP をパッケージ単位で実行できる。
- CI で計測すれば、依存構造の劣化を早期に検知できる。

### 使い方の手順
1. パッケージ（Java ならモジュールまたはトップレベルパッケージ）を単位に、依存グラフを描く。まず循環がないこと（ADP）を確認する。
2. 各パッケージの Ca・Ce を数え、不安定度 I を求める。ツール（JDepend、jQAssistant、ArchUnit のメトリクス機能など）を使ってよい。
3. 依存の向きを確認し、不安定な側から安定な側へ向いているか（依存先の I が依存元の I 以下か）を検査する。違反があれば、依存される側からインターフェースを抽出して安定側に置き、依存を反転する。
4. 各パッケージの抽象度 A を求め、A と I を散布図に置く。主系列から遠いパッケージを特定する。
5. 苦痛ゾーンにあるパッケージは、変わりにくい具象（例: ユーティリティ、値オブジェクト）なら許容し、変わりやすい具象なら抽象を抽出する。無用ゾーンにあるパッケージは削除または統合を検討する。
6. 指標を CI で継続計測し、閾値ではなく傾向で判断する。

## 具体例
Java の販売管理システムを 8 人のチームが `common`、`domain`、`application`、`web`、`batch`、`jdbc` の 6 モジュールに分けて開発している。ある時期から `common` の小さな修正がすべてのモジュールのビルドを誘発し、リリース前の回帰テストが毎回全量になっていた。JDepend で計測すると `common` は Ca = 48、Ce = 0 で I = 0 の完全に安定なパッケージだったが、中身は `DateUtils` や `CsvWriter` などの具象クラスばかりで A = 0.05、つまり苦痛ゾーンにあった。一方で `domain` に置かれた `PricingPolicy` インターフェースは、実装が `application` にあり、依存の向きが `domain -> application` と不安定側へ向いていた（SDP 違反）。チームは `common` を「変わらない値オブジェクト（`Money`, `Period`）」と「変わりやすいユーティリティ」に分割し、後者は利用側に寄せた。`PricingPolicy` の実装は `domain` 内に戻し、外部レートの取得だけを `domain` が定義するインターフェース経由で `jdbc` が実装する形にした。結果として `domain` は I = 0.1、A = 0.6 で主系列付近に移動し、`common` の変更が誘発する再ビルドは 2 モジュールに減った。

## 注意点と限界
- **安定＝善ではない**: Martin 自身が強調するように、システム全体が最大限安定なら変更不能である。不安定なパッケージ（UI、アプリケーション固有の処理）は意図的に不安定に保つべきで、目標は「適切な向き」であって「全部安定」ではない。
- **指標の粗さ**: Ca・Ce はクラス数を数えるだけで、依存の強さや変更の実際の頻度を反映しない。Martin の指標に対しては、責任や実際の変更履歴を考慮すべきだという改良提案も研究で出ている。
- **苦痛ゾーンにあってよいもの**: `String` や DB スキーマのように「安定かつ具象」でも、実際に変化しない、あるいは変化してもコンパイル依存を生まないものは問題にならない。数値だけでリファクタリングを決めない。
- **抽象度の測り方の限界**: A は抽象クラス・インターフェースの比率であり、Java の `record` や不変値オブジェクトのように「具象だが変わらない」型を安定な土台として使う設計を過小評価する。
- **粒度の選択に依存する**: パッケージの切り方を変えれば I も A も変わる。指標はまず切り方（凝集）を決めたうえで、その結合を診断する道具として使う。

## 関連する理論
- [依存関係逆転の原則](dependency-inversion-principle.md) — SDP と SAP を合わせると、パッケージ版の DIP になる。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](hexagonal-and-clean-architecture.md) — 安定・抽象なドメインを中心に置き、不安定・具象な外側から依存させる構造の具体形。
- [共通閉鎖の原則（CCP）](../01-decomposition/common-closure-principle.md) — 同じ Martin のコンポーネント凝集の原則。何をパッケージにまとめるかを決めてから、結合の原則を適用する。
- [依存グラフの可視化](../10-governance-and-review/dependency-graph-visualization.md) — Ca・Ce・I・A を算出し、主系列図を描くためのツール群。
- [アーキテクチャテスト（ArchUnit）](../10-governance-and-review/archunit.md) — 依存の向きの違反を CI で検出する手段。
- [Monolith First とモジュラーモノリス](../08-change-and-evolution/monolith-first-modular-monolith.md) — モジュール境界の運用に SDP/SAP の指標が使える。

## 参考文献・リンク
- Robert C. Martin "Stability" (C++ Report, 1997, Object Mentor のアーカイブ PDF): https://web.archive.org/web/2015/http://www.objectmentor.com/resources/articles/stability.pdf
- Robert C. Martin "Design Principles and Design Patterns" (2000, PDF): https://staff.cs.utu.fi/~jounsmed/doos_06/material/DesignPrinciplesAndPatterns.pdf
- Wikipedia "Software package metrics": https://en.wikipedia.org/wiki/Software_package_metrics
- PHP Depend "Abstraction Instability Chart": https://pdepend.org/documentation/handbook/reports/abstraction-instability-chart.html
- CppDepend Blog "The Key to Successful OOP C++ Project: Stable Abstractions": https://cppdepend.com/blog/?p=361
- Wikipedia "Acyclic dependencies principle": https://en.wikipedia.org/wiki/Acyclic_dependencies_principle
