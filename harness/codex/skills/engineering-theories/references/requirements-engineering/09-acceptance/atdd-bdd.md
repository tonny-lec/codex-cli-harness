# 受け入れテスト駆動開発と振る舞い駆動開発（ATDD / BDD: Acceptance Test-Driven Development / Behavior-Driven Development）

> 受け入れ基準を実装前に「実行可能な例」として書き、それが通ることを完了条件（Definition of Done）にする協働手法。

## 概要
ATDD は、顧客・開発者・テスターが実装前に共同で受け入れテストを書き、それを自動化してから開発を進める手法である。BDD は Dan North が TDD の教育で「test」という語が招く誤解を解くために提唱したもので、テストを「振る舞い（behaviour）の記述」として捉え直し、Given / When / Then の形式で受け入れ基準を書く。両者はほぼ同じ実践を指し、要求（ストーリー）→ 具体例（シナリオ）→ 自動テスト → 実装 → 通過 = 完了、という流れで要求とテストと実装を一本の線でつなぐ。要求工学から見れば、受け入れ基準を曖昧な散文から検証可能な仕様へ変換し、そのまま回帰テストと生きたドキュメントに転用する技法といえる。

## 提唱者と出典
- Dan North（Daniel Terhorst-North）, "Introducing BDD", *Better Software* 誌 2006 年 3 月号（現在は dannorth.net で公開）。JBehave（2003）を起点に、Chris Matts、Liz Keogh とともに Given/When/Then 形式を整備した。
- Aslak Hellesøy が RSpec の派生として 2008 年に Cucumber を作り、シナリオ記述言語 Gherkin が普及した。
- Ken Pugh, *Lean-Agile Acceptance Test-Driven Development: Better Software Through Collaboration*, Addison-Wesley, 2011（Net Objectives Lean-Agile Series）。顧客・開発者・テスターの対話形式で ATDD の what/why/how を解説。

## 中核となる考え方
- **テストではなく振る舞いの記述**: 「〜すべき（should）」で始まる文にすると、設計の責務が一つに絞られ、要求の意図が読める。
- **Given / When / Then**: 前提（文脈）・出来事（操作）・結果（期待）の三部構成で受け入れ基準を書く。1 ストーリーに複数シナリオがぶら下がる。
- **三者協働（Three Amigos）**: ビジネス・開発・テストが同じ具体例を見ながら要求を確定する。仕様の曖昧さはこの会話で発見される。
- **実装前に自動化し、赤 → 緑を完了条件にする**: 受け入れテストが通ることを「完了」の定義に据え、「動くが要求と違う」を防ぐ。
- **ユビキタス言語**: シナリオの語彙がそのままドメイン語彙・コード上の名前になり、要求と実装の乖離を抑える。
- **生きたドキュメント**: 通過し続けるシナリオ集が、常に最新の仕様書として機能する。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- ユーザーストーリーの受け入れ基準が「ちゃんと動くこと」程度で、完了判定が人によってぶれるとき。
- 業務ルール・境界値・例外系が多く、散文仕様では抜けが出る領域（料金計算、権限、ワークフロー）。
- 要求の理解を顧客・開発・テストで揃えたい、あるいは受け入れの証跡を自動で残したいとき。

### 何が得られるか
- 検証可能で反証可能な受け入れ基準（曖昧語の排除）。
- 実装前の会話による欠陥の早期発見（手戻りコストの削減）。
- 要求 ↔ テスト ↔ コードのトレーサビリティと、回帰テストを兼ねた生きた仕様。

### 使い方の手順
1. ストーリーとその「価値」を確認し、受け入れ基準の候補を洗い出す（Three Amigos の対話）。
2. 各基準を Given / When / Then の具体例に落とす。正常系・境界・例外を必ず含める。
3. 例の妥当性をビジネス側がレビューし、語彙をユビキタス言語に揃える。
4. シナリオを Gherkin 等で記述し、ステップ定義を用意して自動テストとして実行（この時点では失敗する）。
5. テストが通るように実装し、通過をもって「完了」とする。
6. シナリオ集を継続的に実行・保守し、仕様変更時はまずシナリオを書き換える。

## 具体例
オンライン書店の「クーポン適用」ストーリー。散文では「有効なクーポンを適用すると割引される」だったが、Three Amigos で「期限切れは？」「最低購入額未満は？」「併用は？」が問われ、次のシナリオが確定した。

```gherkin
Feature: クーポン適用
  Scenario: 有効なクーポンで 10% 割引される
    Given カートの小計が 5,000 円で、有効期限内の 10% クーポン "SPRING10" がある
    When "SPRING10" を適用する
    Then 割引額は 500 円で、支払額は 4,500 円になる

  Scenario: 期限切れクーポンは拒否される
    Given 有効期限が昨日のクーポン "OLD10" がある
    When "OLD10" を適用する
    Then 「クーポンの有効期限が切れています」と表示され、割引は 0 円のまま
```
「最低購入額」は誰も決めておらず、要求の欠落として発見された。これが実装前に判明するのが ATDD の価値である。

## 注意点と限界
- シナリオが UI 操作手順の羅列になると、脆く保守コストの高いテストになる。振る舞いの意図（何が起きるか）を書き、操作の詳細（どのボタンか）は避ける。
- ビジネス側が例作りに参加しないと、開発者だけの「テスト自動化」に退化し、要求上の誤解は残る。
- 非機能要求（性能・セキュリティ）は Given/When/Then に収まりにくい。品質属性シナリオなど別の手法で補う。
- 受け入れテストが通ること = 要求が正しいこと、ではない。仕様への適合（verification）であり、目的達成の確認（validation）は UAT や仮説検証に委ねる。

## 関連する理論
- [実例による仕様（Specification by Example）](../05-specification/specification-by-example.md) — 同じ実践を仕様化の側面から扱う。
- [ユーザーストーリーと INVEST](../05-specification/user-stories-invest.md) — シナリオがぶら下がる単位。
- [ユビキタス言語](../04-analysis/ubiquitous-language.md) — シナリオの語彙を統一する基盤。
- [検証と妥当性確認](../06-validation/verification-and-validation.md) — ATDD が担うのは主に検証側。
- [ユーザー受け入れテスト](./user-acceptance-testing.md) — 目的達成の確認を担う対。
- [トレーサビリティ](../08-management/traceability.md)

## 参考文献・リンク
- Dan North, "Introducing BDD" — https://dannorth.net/blog/introducing-bdd/
- Cucumber, "History of BDD" — https://cucumber.io/docs/bdd/history/
- Cucumber, "Gherkin Reference" — https://cucumber.io/docs/gherkin/reference/
- Agile Alliance, "What is BDD" — https://agilealliance.org/glossary/bdd/
- Ken Pugh, *Lean-Agile Acceptance Test-Driven Development* (Addison-Wesley, 2011) — https://www.amazon.com/Lean-Agile-Acceptance-Test-Driven-Development-Collaboration/dp/0321714083
