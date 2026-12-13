# 実例による仕様（Specification by Example）

> 抽象的な要求文ではなく、具体的な入力と期待出力の「実例」を関係者と共同で作り、それをそのまま自動テストと生きた文書にする。

## 概要
Specification by Example（SbE）は、Gojko Adzic が世界各地のチームへの取材をもとに 2011 年に体系化した、要求の明確化と受入テストを一体化する手法である。「割引率は会員種別に応じて変わる」のような抽象文は人によって解釈が分かれるが、「ゴールド会員が 10,000 円購入すると 500 円引き」という実例は一意に検証できる。SbE は、ビジネス側・開発者・テスターが一緒に実例を作り、精錬し、自動化して、ドキュメントとして育てるプロセスパターンの集合である。Gherkin（Given-When-Then）は実例を記述する最も普及した形式で、Cucumber などのツールで実行可能になる。

## 提唱者と出典
- Gojko Adzic, *Specification by Example: How Successful Teams Deliver the Right Software*, Manning, 2011
- Given-When-Then の考案: Dan North, Liz Keogh, Chris Matts（ThoughtWorks、JBehave の開発過程）
- Gherkin リファレンス: Cucumber 公式ドキュメント

## 中核となる考え方
Adzic は成功チームに共通する 7 つのプロセスパターンを挙げている。
- **Deriving scope from goals**: ビジネス目標からスコープを導く（機能の一覧から始めない）。
- **Specifying collaboratively**: ビジネス・開発・テストが一緒に仕様を作る。
- **Illustrating using examples**: 要求を具体例で説明する。
- **Refining the specification**: 実例から冗長・技術的詳細を取り除き、本質的な例だけに絞る。
- **Automating validation without changing specifications**: 仕様の文面を変えずに自動検証する。
- **Validating frequently**: 継続的に検証し、仕様と実装のずれを早期に検出する。
- **Evolving a documentation system**: 検証済みの実例を「生きた文書」として育てる。

Adzic 自身の 10 年後の振り返り（2020）では、「会話が最も重要で、会話を記録することはその次、自動化はさらにその次」という優先順位が強調され、また実例を使うチームほど品質評価が高いという調査結果が示されている。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- ビジネスルール（料金計算、権限、状態遷移）に境界値や組合せが多く、文章では認識齟齬が起きているとき
- 受入基準を「動くかどうか」で判定できる形にしたいとき
- 仕様書とテストと実装が乖離しやすいプロダクトを長期間保守するとき

### 何が得られるか
- 関係者間で一意に解釈できる受入基準
- 仕様変更時に「どの例が壊れたか」で影響が分かる回帰テスト
- 実装と常に同期している仕様文書（Living Documentation）

### 使い方の手順
1. ストーリーやユースケースから、ルールが絡む箇所を特定する。
2. 三者（ビジネス、開発、テスト）で実例ワークショップ（Three Amigos 等）を開き、典型例・境界値・例外例を出す。
3. 例を精錬する。UI 操作や実装詳細を削り、ビジネス語彙だけで書き直す。1 つのルールにつき数例に絞る。
4. Gherkin で `Feature / Scenario / Given-When-Then` として記述し、バージョン管理に入れる。
5. ステップ定義を実装し、自動実行する。仕様文面は技術都合で書き換えない。
6. CI で継続実行し、失敗した例は「仕様変更か、バグか」を関係者で判断する。
7. 例を機能単位で整理し、新メンバーが読む仕様書として維持する。

## 具体例
```gherkin
Feature: 会員ランク別の送料計算

  Rule: ゴールド会員は送料無料

    Example: ゴールド会員の少額注文
      Given 会員ランクが "ゴールド" の会員がログインしている
      When 合計 1,200 円の商品を注文する
      Then 送料は 0 円である

  Rule: 一般会員は 5,000 円以上で送料無料

    Scenario Outline: 一般会員の送料
      Given 会員ランクが "一般" の会員がログインしている
      When 合計 <合計金額> 円の商品を注文する
      Then 送料は <送料> 円である

      Examples:
        | 合計金額 | 送料 |
        | 4999     | 500  |
        | 5000     | 0    |
        | 5001     | 0    |
```
境界値（4999 / 5000 / 5001）が実例として明示されているため、「5,000 円以上」の「以上」の解釈が一意に固定される。

## 注意点と限界
- 実例は「代表」であって網羅ではない。例が通っても、例の外側の仕様は保証されない。組合せが爆発する領域は [形式仕様](formal-specification.md) や性質ベーステストで補う。
- Gherkin を「テストスクリプト置き場」にして UI 操作を書き込むと、脆く読めない仕様になる。ビジネス語彙で書くことを徹底する。
- 会話を省いて開発者だけで例を書くと、SbE の最大の価値（共通理解）が失われる。
- 非機能要求（性能、可用性）は Given-When-Then になじみにくい。[品質属性シナリオ](../04-analysis/quality-attribute-scenarios.md) の形式が適する。

## 関連する理論
- [ATDD / BDD](../09-acceptance/atdd-bdd.md) — SbE を実践する開発プロセス側の名称
- [ユーザーストーリーと INVEST](user-stories-invest.md) — Confirmation を実例で書く
- [ユースケース](use-cases.md) — 拡張シナリオが実例の源泉になる
- [ユビキタス言語](../04-analysis/ubiquitous-language.md) — 実例を書く語彙
- [検証と妥当性確認](../06-validation/verification-and-validation.md)

## 参考文献・リンク
- Gojko Adzic, *Specification by Example* (Manning): https://www.manning.com/books/specification-by-example
- Gojko Adzic, "Specification by Example, 10 years later" (2020): https://gojko.net/2020/03/17/sbe-10-years.html
- Cucumber, "Gherkin Reference": https://cucumber.io/docs/gherkin/reference/
- Cucumber Blog, "Gherkin Rules": https://cucumber.io/blog/bdd/gherkin-rules/
