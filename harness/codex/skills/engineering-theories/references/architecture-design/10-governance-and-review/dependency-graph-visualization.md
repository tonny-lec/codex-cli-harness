# 依存グラフの可視化（Dependency Graph Visualization）

> パッケージ・モジュール・ライブラリ間の依存関係をツールでグラフとして抽出・可視化し、循環や意図しない依存を「議論できる事実」に変えることで、アーキテクチャの現状把握・違反の説明・改善の合意形成を支える実践。

## 概要
依存グラフの可視化は、単一の提唱者を持つ理論ではなく、アーキテクチャガバナンスの基盤となる実践の総称である。コードベースが成長すると、頭の中の設計図と実際の依存関係は乖離していく。jdeps（JDK 標準のクラス依存解析ツール）、Maven の `dependency:tree` や Gradle の `dependencies` タスク（ライブラリ依存）、jQAssistant（構造を Neo4j グラフ DB に取り込んで問い合わせる）、Structure101（依存構造の可視化・管理の先駆的製品。2022 年に Sonar が買収）、CodeScene（バージョン管理履歴に基づく振る舞い分析）といったツール群が、この乖離を機械的に検出可能にする。可視化された依存グラフは、循環依存の検出、層違反の説明、分割計画の立案において「個人の意見」を「観測された事実」に変える役割を果たし、ArchUnit などによる自動検査（適応度関数）の前段となる。

## 提唱者と出典
- Oracle: jdeps — JDK 付属の Java クラス依存解析ツール。パッケージ・クラス・モジュールレベルの依存を表示し、DOT 形式でのグラフ出力（`-dotoutput`）に対応。
- Apache Maven: maven-dependency-plugin の `dependency:tree` ゴール — ライブラリ依存ツリーを text/DOT/GraphML/JSON 等で出力。
- Gradle: `dependencies` / `dependencyInsight` タスクと Build Scan — 依存解決の可視化とデバッグ。
- jQAssistant（buschmais / jQAssistant GmbH）: コード・設定・ビルド情報を Neo4j に取り込み、Cypher クエリで概念定義と制約検査を行うオープンソースツール。
- Structure101（Headway Software → 2022 年 Sonar が買収）: 依存構造の可視化と管理（tangle 検出、構造マップ）の先駆的商用製品。単体製品としての販売は終了。
- Adam Tornhill / CodeScene: *Your Code as a Crime Scene* (2015) に基づく、履歴データを使ったホットスポット・変更結合・アーキテクチャ可視化の商用ツール。

## 中核となる考え方
- **設計図ではなく実測値を見る**: アーキテクチャ図は意図を描くが、依存グラフはバイトコード・ビルド定義・履歴から機械抽出された現実を示す。ガバナンスは意図と現実の差分を見ることから始まる。
- **2 種類の依存を区別する**: ライブラリ（アーティファクト）間の依存（Maven/Gradle が扱う。バージョン競合や推移的依存の問題）と、自分のコード内のパッケージ・クラス間の依存（jdeps、ArchUnit、jQAssistant が扱う。層違反や循環の問題）は、ツールも対処も異なる。
- **循環（cycle / tangle）は最重要の検出対象**: 循環依存があると、その一群は事実上ひとつの塊になり、独立したリリース・テスト・理解ができなくなる。パッケージ間の循環検出は可視化の最初の成果になりやすい。
- **可視化は説明と合意形成の道具**: 「この参照はやめてください」という指摘は、グラフ上で違反の矢印を示せると納得を得やすい。とくにレビュー基準が未整備のチームでは、規則を導入する前の現状共有として機能する。
- **問い合わせ可能なグラフへ**: jQAssistant のように構造をグラフ DB に入れると、「Controller から Repository へ直接届く経路をすべて列挙」のような独自の問いを Cypher で書ける。可視化は静止画ではなく、探索とルール化の入口になる。
- **静的依存と変更結合の併用**: 静的な依存グラフに現れない「いつも一緒に変更されるファイル」（change coupling）は、CodeScene のような履歴分析で補足する。両方を見て初めて、隠れた結合が浮かび上がる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 小さな修正のはずが想定外のモジュールに波及することが続き、依存の現状を誰も正確に説明できないとき。
- モジュラーモノリス化・マイクロサービス切り出しの計画で、どこで切れるか（切れないか）を判断する材料が要るとき。
- ArchUnit などで規則を自動化する前に、現状の違反の量と分布を把握したいとき。
- ライブラリのバージョン競合や、意図しない推移的依存（重複した JSON ライブラリ等）を調査するとき。
- レビューで依存に関する指摘をしても「なぜダメか」が伝わらず、視覚的な根拠が欲しいとき。

### 何が得られるか
- 循環依存・層違反・神パッケージ（すべてから参照される巨大パッケージ）の一覧という、改善の出発点。
- アーキテクチャ議論の共通の土台。図は個人の記憶や役職に依存しない。
- 分割・切り出し計画の実現可能性評価（切りたい境界をまたぐ矢印の本数と向き）。
- 自動検査（適応度関数）に昇格させるべき規則の候補。

### 使い方の手順
1. 目的を決める（循環の検出、層違反の確認、切り出し可能性の評価、ライブラリ競合の調査）。目的なしに全体グラフを描くと「毛玉」ができるだけで終わる。
2. 適切な粒度とツールを選ぶ。ライブラリ依存なら `mvn dependency:tree` / `gradle dependencies`、コード内部ならまず jdeps の `-dotoutput` で DOT を出し Graphviz で描画、継続的に問い合わせるなら jQAssistant。
3. 粒度はパッケージ（またはモジュール）から始める。クラス粒度の全体図は大規模コードでは読めない。
4. 循環と「意図に反する矢印」に印を付け、チームで共有して事実認識を揃える。
5. 直せるものは直し、直せないものは凍結したうえで、守りたい規則を ArchUnit / jQAssistant の制約として CI に組み込み、可視化を一度きりのイベントから継続的なガバナンスへ移行する。

## 具体例
Java + Spring Boot の生産管理システム（約 15 万行）を保守する 8 人チームでは、`common` パッケージが肥大化し、どこを直しても `common` 経由で影響が波及する状態だった。だがレビューで依存を指摘し合う基準がなく、議論は水掛け論になりがちだった。そこでまず `jdeps -dotoutput deps/ build/classes` でパッケージ依存を DOT 出力し、Graphviz で描画したところ、`order` ⇄ `inventory` ⇄ `common` の 3 すくみの循環と、`common` に向かう 40 本超の矢印が一目で共有できた。並行して `mvn dependency:tree` で JSON ライブラリが Jackson と Gson の二重取り込みになっていることも発見した。チームは図を前に「`common` を `shared-kernel`（安定・抽象）と各ドメインへの移譲分に分ける」方針を合意し、移行中の後戻りを防ぐため ArchUnit の `slices().should().beFreeOfCycles()` を CI に追加した。以後、依存に関するレビュー指摘は「図とテストが根拠」となり、属人的な議論が減った。

## 注意点と限界
- **全体図は読めない（毛玉問題）**: 数百ノードの全体グラフは視覚的ノイズにしかならない。目的を絞り、粒度を上げ（パッケージ・モジュール単位）、対象をスライスして描くこと。
- **静的解析の盲点**: リフレクション、DI 設定、イベント・メッセージング経由の結合、REST 呼び出しは静的な依存グラフに現れない。変更結合分析や実行時トレースで補う必要がある。
- **可視化しただけでは何も変わらない**: 図を作って満足し、改善もルール化もされないまま図が陳腐化するのは典型的な失敗である。可視化は ArchUnit などの継続的検査と改善計画に接続して初めて意味を持つ。
- **メトリクスの誤用**: 依存数や循環数を個人評価や機械的な合否基準にすると、数値を回避する歪んだ構造（見かけ上の分割）を生む。数値は会話の入口であって成績表ではない。
- **ツールの持続性**: 商用ツールには買収・販売終了のリスクがある（Structure101 は Sonar 買収後、単体販売を終了）。ガバナンスの中核は特定製品ではなく、jdeps や ArchUnit のような標準的・オープンな手段と、チームの運用習慣に置くほうが安全である。

## 関連する理論
- [アーキテクチャテスト（ArchUnit）](archunit.md) — 可視化で発見した規則を継続的な自動検査に昇格させる。
- [適応度関数と進化的アーキテクチャ](fitness-functions.md) — 依存検査をガバナンス全体の中に位置付ける枠組み。
- [安定依存の原則と安定抽象の原則（SDP / SAP）](../02-layers-and-dependencies/stable-dependencies-and-abstractions.md) — グラフ上の矢印の「あるべき向き」を与える理論。
- [ホットスポット分析](../08-change-and-evolution/hotspot-analysis.md) — 静的グラフに履歴（変更頻度）を重ねて優先順位を付ける。
- [変更結合（temporal / change coupling）](../08-change-and-evolution/temporal-coupling.md) — 静的依存グラフに現れない結合を検出する補完手法。
- [Monolith First とモジュラーモノリス](../08-change-and-evolution/monolith-first-modular-monolith.md) — 切り出し判断の材料として依存グラフを使う文脈。

## 参考文献・リンク
- Oracle "The jdeps Command"（JDK 21 ツール仕様）: https://docs.oracle.com/en/java/javase/21/docs/specs/man/jdeps.html
- Apache Maven "dependency:tree"（maven-dependency-plugin）: https://maven.apache.org/plugins/maven-dependency-plugin/tree-mojo.html
- Gradle "Viewing and debugging dependencies": https://docs.gradle.org/current/userguide/viewing_debugging_dependencies.html
- jQAssistant（GitHub organization）: https://github.com/jqassistant
- Sonar "Structure101 joins Sonar"（買収告知と製品状況）: https://sonarsource.com/structure101/
- CodeScene: https://codescene.com/
