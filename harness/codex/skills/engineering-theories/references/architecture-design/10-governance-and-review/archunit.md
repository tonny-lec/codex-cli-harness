# アーキテクチャテスト（ArchUnit）

> パッケージ間の依存の向き・循環・命名規則といったアーキテクチャ上の合意を、普通の Java ユニットテストとして書き、CI で自動検査し続けるためのライブラリと手法。

## 概要
ArchUnit は、Java コードのアーキテクチャを検査するためのオープンソースライブラリで、ドイツの TNG Technology Consulting が開発・公開している（Apache License 2.0、archunit.org）。バイトコードを解析してクラス構造を読み込み、パッケージ・クラス間の依存関係、層構造、循環依存、命名規則などを、JUnit などの標準的なテストフレームワーク上で流暢な（fluent）API により表明できる。背景にあるのは「最初は整っていたアーキテクチャ図が、成長とチーム交代の中でコードと乖離し、やがてすべてがすべてに依存するようになる」というアーキテクチャ腐敗の問題であり、アーキテクトの散発的なレビューではなく、コード化された規則の継続的な自動検査で防ごうとする。進化的アーキテクチャにおける triggered/atomic な適応度関数の代表的な実装手段である。

## 提唱者と出典
- TNG Technology Consulting GmbH: ArchUnit（archunit.org / GitHub TNG/ArchUnit）。主開発者は Peter Gafert。
- 公式サイト "Why test your architecture?"（motivation ページ）: アーキテクチャ腐敗と自動検査の動機を説明。
- ArchUnit User Guide（archunit.org/userguide）: ライブラリの公式リファレンス。
- Ford, Parsons, Kua, Sadalage, *Building Evolutionary Architectures* (2017/2022): 適応度関数の実装手段として同種のアーキテクチャテストを位置付ける。

## 中核となる考え方
- **アーキテクチャ規則をコードで表明する**: 「Controller は Repository を直接呼ばない」のような合意を、スライドや口頭ではなく実行可能なテストとして書く。規則がビルドの一部になるため、違反はレビュー前に機械が検出する。
- **バイトコード解析 + 普通のユニットテスト**: 専用ツールや独自言語（AspectJ、独自 DSL ファイル等）を学ぶ必要がなく、Java の Reflection に似た語彙の fluent API で規則を書き、JUnit のテストとして実行する。導入障壁が低く、拡張も Java で書ける。
- **典型規則の組み込みサポート**: パッケージ依存（`noClasses().that()...should().dependOnClassesThat()...`）、層構造（`layeredArchitecture()`）、循環依存（`slices().should().beFreeOfCycles()`）、命名・アノテーション規則など、定番の検査があらかじめ用意されている。
- **共通言語としてのテスト**: 規則がコードにあることで、分散したチームや新規参入者に対して「コンポーネントとその関係の共通の言語と理解」を与える。規則の変更もプルリクエストとして議論できる。
- **規則も進化させる**: プロジェクトの進化に合わせて規則を更新することが前提であり、古い規則を残して回避コードを生むのではなく、規則自体を変更・削除する。

## 設計での使いどころ
### いつ使うか（トリガー）
- レビューで層違反・パッケージ依存違反の指摘が繰り返され、人力での監視に限界を感じたとき。
- モジュラーモノリスやヘキサゴナルアーキテクチャを採用し、境界の維持を仕組みで保証したいとき。
- レガシーコードの依存関係を整理し始め、「これ以上悪化させない」ラインを固定したいとき。
- チームにアーキテクチャの合意を明文化して引き継ぐ手段が欲しいとき。

### 何が得られるか
- 依存の向き・循環・命名に関する違反の、コミット単位での自動検出。
- アーキテクチャ上の合意の実行可能なドキュメント。新メンバーはテストを読めば規則が分かる。
- リファクタリングへの安全網。大規模なパッケージ再編後も規則が守られていることを機械が保証する。
- `FreezingArchRule` により、既存の違反を凍結して新規違反だけを禁止する漸進的な導入。

### 使い方の手順
1. 守りたい規則を 3〜5 個の文章で書き出す（例: ドメイン層はフレームワークに依存しない）。
2. `archunit`（または JUnit 5 連携の `archunit-junit5`）をテスト依存に追加する。
3. 規則を ArchUnit のテストとして実装し、まずローカルで実行して現状の違反を把握する。
4. 既存違反が多い場合は `FreezingArchRule.freeze(...)` で凍結し、新規違反のみ失敗させる。
5. CI パイプラインに組み込み、規則の追加・変更はプルリクエストでレビューする。

## 具体例
Spring Boot + JPA の受発注システムを開発する 8 人チームには、レビュー基準が文書化されておらず、「サービス層を飛ばして Controller から Repository を呼ぶ」実装が新メンバーのたびに混入していた。チームは合意を次のような ArchUnit テストとして固定した。

```java
@AnalyzeClasses(packages = "com.example.orders")
class ArchitectureTest {

    @ArchTest
    static final ArchRule 層の依存規則 = layeredArchitecture()
            .consideringAllDependencies()
            .layer("Controller").definedBy("..controller..")
            .layer("Service").definedBy("..service..")
            .layer("Persistence").definedBy("..repository..")
            .whereLayer("Controller").mayNotBeAccessedByAnyLayer()
            .whereLayer("Persistence").mayOnlyBeAccessedByLayers("Service");

    @ArchTest
    static final ArchRule ドメインはSpring非依存 = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat()
            .resideInAnyPackage("org.springframework..");

    @ArchTest
    static final ArchRule 循環依存の禁止 = slices()
            .matching("com.example.orders.(*)..")
            .should().beFreeOfCycles();
}
```

導入時に既存違反が 23 件見つかったため FreezingArchRule で凍結し、新規違反のみ CI で失敗させた。以後、層違反はプルリクエストの段階で自動的に検出され、レビューは設計判断の議論に集中できるようになった。凍結した違反も四半期ごとのリファクタリングで解消していった。

## 注意点と限界
- **規則の意図が伝わらないと回避される**: なぜその規則かを説明せず CI で落とすだけでは、開発者は規則をすり抜ける構造（不要な中継クラスなど）を作りがちである。ADR やテスト名・コメントで意図を残す必要がある。
- **静的な依存しか見えない**: バイトコード解析であるため、リフレクション、DI コンテナの設定、実行時のメッセージングを介した依存は検出できない。分散システムのサービス間依存も対象外である。
- **規則の過剰と硬直化**: 細かい規則を大量に書くと、正当な設計変更のたびにテスト修正が必要になり、規則が変更の妨げになる。守る価値のある少数の規則に絞るべきである。
- **アーキテクチャ設計の代替ではない**: ArchUnit は決めた規則を守らせる道具であり、どんな境界を引くべきかは教えてくれない。分割の判断が誤っていれば、誤った構造を強制することになる。
- **Java エコシステム限定**: 対象は JVM 言語である。他言語では ArchUnitNET（.NET）、ts-arch（TypeScript）など類似ツールを使うか、依存解析ツールを別途整備する必要がある。

## 関連する理論
- [適応度関数と進化的アーキテクチャ](fitness-functions.md) — ArchUnit は triggered/atomic な適応度関数の代表的実装。
- [依存グラフの可視化](dependency-graph-visualization.md) — 規則を書く前に現状の依存を把握する補完手段。
- [割れ窓理論](broken-windows.md) — 違反を放置しない文化を仕組みで支える。
- [安定依存の原則と安定抽象の原則（SDP / SAP）](../02-layers-and-dependencies/stable-dependencies-and-abstractions.md) — ArchUnit で検査する依存の向きの理論的根拠。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](../02-layers-and-dependencies/hexagonal-and-clean-architecture.md) — ArchUnit には Onion/ヘキサゴナル構造を検査する組み込みサポートがある。
- [厳格な層と緩やかな層](../02-layers-and-dependencies/strict-and-relaxed-layering.md) — `layeredArchitecture()` で表明する層規則の背景。

## 参考文献・リンク
- ArchUnit 公式サイト "Unit test your Java architecture": https://www.archunit.org/
- ArchUnit "Why test your architecture?": https://www.archunit.org/motivation
- ArchUnit "Getting Started": https://www.archunit.org/getting-started
- ArchUnit User Guide: https://www.archunit.org/userguide/html/000_Index.html
- GitHub TNG/ArchUnit: https://github.com/TNG/ArchUnit
- Baeldung "Introduction to ArchUnit": https://www.baeldung.com/java-archunit-intro
