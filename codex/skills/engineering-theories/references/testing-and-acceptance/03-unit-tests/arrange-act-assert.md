# Arrange-Act-Assert と命名（AAA / Given-When-Then and Test Naming）

> 1 つのテストを「準備（Arrange）・実行（Act）・検証（Assert）」の 3 段に空行で区切り、Act は 1 行、テスト名は「何をしたら何になるか」を業務の言葉で書く、という良いユニットテストの最小限の形式規律である。

## 概要
Bill Wake は 2001 年の記事 "3A – Arrange, Act, Assert" で、テストの構造を準備・実行・検証の 3 段階に分けて書く型を示した。同じ構造は Gerard Meszaros が *xUnit Test Patterns*（2007 年）で Four-Phase Test（Setup, Exercise, Verify, Teardown）として、また Dan North が 2006 年の記事 "Introducing BDD" で Given-When-Then として、それぞれ別の言葉で提示している。どれも骨格は同じで、「状況を整え、何かを起こし、結果を確かめる」という順序をコードの見た目にそのまま反映させる。これに、Roy Osherove が著書 *The Art of Unit Testing*（2009 年）やブログ記事（2005 年）で示した命名規則（`対象メソッド_状況_期待される結果`）を組み合わせると、テストコード自体が仕様のドキュメントとして機能するようになる。形式だけの規律に見えるが、Act が複数行に広がるテストや、名前から何を確認しているか分からないテストは、たいてい 1 つのテストが複数の振る舞いを検証しようとしているという設計上の問題を隠している。

## 提唱者と出典
- Bill Wake "3A – Arrange, Act, Assert"（xp123.com、2011 年 4 月 26 日）— Arrange-Act-Assert という呼び名と、Assert を先に書いて考えるという助言の原典。
- Dan North "Introducing BDD"（dannorth.net、初出 *Better Software* 誌 2006 年 3 月、Web 版 2006 年 9 月）— Given-When-Then という言い換えと、振る舞い駆動開発（BDD）での位置づけ。
- Roy Osherove『The Art of Unit Testing』(Manning, 2009) およびブログ記事 "Naming standards for unit tests"（osherove.com、2005 年 4 月 3 日）— `UnitOfWork_StateUnderTest_ExpectedBehavior` という命名規則。
- Gerard Meszaros『xUnit Test Patterns: Refactoring Test Code』(Addison-Wesley, 2007) — Four-Phase Test（Setup, Exercise, Verify, Teardown）としての同型の整理。

## 中核となる考え方
- **3 段を空行で区切る**: Arrange（準備）・Act（実行）・Assert（検証）を空行で視覚的に分け、どこからどこまでが何の役割かを一目で分かるようにする。
- **Act は原則 1 行**: テスト対象への呼び出しが 2 行、3 行と増えるなら、そのテストは 1 つの振る舞いではなく複数の操作をまとめて検証しようとしている合図である。
- **1 テスト 1 振る舞い（assert の数ではなく概念で数える）**: 複数の `assertEquals` があっても、それが 1 つの振る舞いの異なる側面（例: 注文確定後の合計金額と在庫数）を確認しているなら 1 テストでよい。逆に、異なる条件分岐や異なる操作を 1 つのテストに詰め込むのは避ける。
- **Assert を先に書く**: Wake が助言するように、「もし正しく動いたら、どうやってそれを確認できるか」を先に自問して Assert を書き、そこから逆算して Arrange と Act を決めると、テストの目的がぶれにくい。
- **テスト名は業務の言葉で書く**: `UnitOfWork_StateUnderTest_ExpectedBehavior`（対象・状況・期待結果）の形式で、実装の詳細ではなくドメインの言葉を使う。非技術者が読んでも、何を保証しているテストかが分かることを目指す。
- **テストがドキュメントになる条件**: 構造とテスト名が業務の言葉で揃って初めて、テストコード自体が「このシステムは何を保証しているか」を示す生きたドキュメントになる。どちらか片方が崩れると、テストは実行可能だが読めないコードに戻る。

## 実務での使いどころ
### いつ使うか（トリガー）
- テストメソッドの中で Arrange・Act・Assert が入り混じり、どこからが検証なのか読み取るのに時間がかかるとき。
- テスト名が `test1`、`testConfirmOrder`、`shouldWork` のように、何を確認しているか名前から分からないとき。
- レビューで「このテストは何のために失敗したのか」をテスト名と本体を両方読まないと分からない、という指摘が繰り返し出るとき。
- 新しいメンバーがテストコードを読んで、仕様を理解するのに苦労しているとき。

### 何が得られるか
- テストコードのレビューにかかる時間の短縮。構造が統一されていれば、レビュアーは Assert のブロックだけを重点的に読める。
- テスト名だけを一覧にすれば（IDE のテストランナーやレポートで）、そのクラスが保証している仕様の一覧になる。
- Act が複数行になったりテスト名が長くなりすぎたりすることを、設計上の問題（1 つのテストに複数の関心が混ざっている）を検知する簡易センサーとして使える。

### 使い方の手順
1. Assert したいこと（「もし正しく動いたらどうなるか」）を先に決め、そこから逆算して Arrange と Act を組み立てる。
2. Arrange・Act・Assert のブロックを空行で区切り、必要ならコメントで `// arrange` などと明示してもよい（チームの規約次第）。
3. Act が 1 行に収まらない場合、テスト対象の API 自体が使いにくい（複数ステップを要求している）可能性を疑い、設計を見直す余地がないか検討する。
4. テスト名を `対象メソッドや機能_状況_期待される結果` の形式で、ドメインの言葉を使って書く。
5. 1 つのテストで検証している「概念」が複数になっていないかを確認し、複数なら分割する。
6. チームの命名規則をコーディング規約に明文化し、コードレビューのチェック項目に加える。

## 具体例
8 人チームが開発する会員ポイントシステムで、次のような JUnit 5 のテストがあった。

```java
@Test
void grantsBonusPointsWhenOrderExceedsThreshold() {
    // Arrange
    Member member = aMember().withPointBalance(100).build();
    Order order = anOrder().withMember(member).withTotalAmount(12_000).build();

    // Act
    PointGrantResult result = pointService.grant(order);

    // Assert
    assertThat(result.grantedPoints()).isEqualTo(1_200);
    assertThat(member.pointBalance()).isEqualTo(1_300);
}
```

このテストが書かれる以前、同じ機能のテストは `test3()` という名前で、準備・実行・検証が 1 つの塊になっており、失敗の原因調査にログを遡る手間がかかっていた。テックリード役が AAA と命名規則を規約化した後の最初のスプリントで、8 人が担当した合計 34 個の新規テストをレビューしたところ、Act が 2 行以上のテストが 6 個あり、うち 4 個は「注文を作成してから確定する」という 2 操作を 1 テストに詰め込んでいたと判明した。分割後、テスト名を読むだけで失敗原因の見当がつく割合が体感で大きく増えた、とふりかえりで報告された。

## 注意点と限界
- **形式を守るだけでは良いテストにならない**: AAA と命名規則は「良いテストの必要条件」であって「十分条件」ではない。何を検証すべきかという設計判断（良いユニットテストの 4 本柱、テストダブルの選び方）が伴わなければ、形式が整っていても価値の低いテストになる。
- **Assert が複数行になることを機械的に禁止しない**: 1 つの振る舞いの複数の側面を確認するための Assert の複数行化は正常であり、行数だけで分割を強制すると、関連する検証がテストをまたいで散らばる。
- **命名規則の押しつけは形骸化しやすい**: `対象_状況_期待結果` の型を機械的に埋めるだけで、何を検証しているか曖昧な名前をつける例も出てくる。名前がドメインの言葉になっているかをレビューで確認しないと、規則だけが残る。
- **BDD スタイル（Given-When-Then）との使い分け**: Given-When-Then は受け入れテストや仕様の共有に向き、AAA は開発者向けのユニットテストに向くという住み分けがある。すべてのテストを Given-When-Then の完全な文章にしようとすると、ユニットテストレベルでは冗長になりやすい。
- **8 人チームでの過剰**: `// arrange` などのコメントを毎回書かせる厳格な運用は、慣れたチームには冗長になりやすい。空行での区切りと命名規則の徹底で十分な効果が得られるなら、コメントの強制までは不要である。

## 関連する理論
- [良いユニットテストの 4 本柱](four-pillars-of-good-tests.md) — AAA と命名規則が支える保守性は、4 本柱のうちの 1 つに直接対応する。
- [テストデータビルダーと Object Mother](test-data-builders.md) — Arrange を簡潔に保つための、テストデータ組み立ての具体的な手法。
- [受け入れテスト駆動開発（ATDD、BDD）](../../requirements-engineering/09-acceptance/atdd-bdd.md) — Given-When-Then を受け入れテストのレベルで使う、AAA の姉妹形式。
- [命名](../../detailed-design/04-functions-and-complexity/naming.md) — テスト名に限らず、コード全体でドメインの言葉を使うという命名原則の一般形。
- [実例による仕様（Specification by Example）](../../requirements-engineering/05-specification/specification-by-example.md) — テスト名と構造が業務の言葉で書かれることで、テストが仕様の実例として機能するという考え方の土台。

## 参考文献・リンク
- Bill Wake "3A – Arrange, Act, Assert"（xp123.com, 2011）: http://xp123.com/articles/3a-arrange-act-assert/
- Dan North "Introducing BDD"（dannorth.net, 2006）: https://dannorth.net/blog/introducing-bdd/
- Roy Osherove "Naming standards for unit tests"（osherove.com, 2005）: https://osherove.com/blog/2005/4/3/naming-standards-for-unit-tests.html
- Martin Fowler "GivenWhenThen"（martinfowler.com bliki, 2013、Meszaros の Four-Phase Test と Wake の AAA への言及を含む）: https://martinfowler.com/bliki/GivenWhenThen.html
