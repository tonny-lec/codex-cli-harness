# テスト・受け入れの理論マップ: いつ、どの理論を使うか

SDLC のテスト・受け入れ工程、つまり「何をどれだけ、どう検証するか」を決める段階に関わる理論を、4 つの場面に分けて整理したものです。要求工学集の受け入れ（ATDD / BDD、UAT）とアーキテクチャ集の検査（適応度関数、ArchUnit、Consumer-Driven Contracts、Chaos Engineering）の間を埋めます。

各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

関連する理論集: [要求工学](../requirements-engineering/README.md)、[アーキテクチャ・設計](../architecture-design/README.md)、[基本設計](../basic-design/README.md)、[詳細設計](../detailed-design/README.md)、[実装](../implementation/README.md)。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

## 目次

1. [テスト戦略を決める](#場面-1-テスト戦略を決める)
2. [テストケースを設計する](#場面-2-テストケースを設計する)
3. [ユニットテストを書く](#場面-3-ユニットテストを書く)
4. [統合・非機能を検証しスイートを保つ](#場面-4-統合非機能を検証しスイートを保つ)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

## 場面 1: テスト戦略を決める

**トリガー:** 「E2E テストが 3 時間かかる」「カバレッジ 80% を目標にしたら意味のないテストが増えた」「テストは通るのにバグが出る」「何をどこまでテストするか決まっていない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [テストピラミッドと Test Sizes（Cohn, Google）](01-strategy/test-pyramid-and-sizes.md) | 単体・統合・E2E の比率を決めるとき | 速いテストを厚く、遅いテストを薄くする根拠と、Small / Medium / Large の定義 |
| ★ [リスクベーステスト（Bach, Gerrard）](01-strategy/risk-based-testing.md) | 全部はテストできない中で優先順位を付けるとき | 影響 × 発生確率で配分するテスト工数 |
| [カバレッジの意味と限界（Marick）](01-strategy/coverage-meaning-and-limits.md) | カバレッジ率が目標になっているとき | 「テストされていない場所を見つける道具」としての使い方 |
| [ミューテーションテスト（DeMillo, PIT）](01-strategy/mutation-testing.md) | テストは通るのにバグが出るとき | テスト自体の検出力を測る手段 |
| [受け入れテスト駆動開発（ATDD、BDD）](../requirements-engineering/09-acceptance/atdd-bdd.md) | 受け入れ基準を実装前に自動化したいとき | 業務・開発・テストで共有する実例 |
| [Consumer-Driven Contracts（Robinson）](../architecture-design/03-interface-design/consumer-driven-contracts.md) | 提供側の変更で利用側が壊れたことに本番で気付いたとき | 利用側の期待を CI で検証する契約 |
| [適応度関数（Ford ほか）](../architecture-design/10-governance-and-review/fitness-functions.md) | 守りたい制約を CI で自動検査に変えるとき | アーキテクチャの自動テスト |

## 場面 2: テストケースを設計する

**トリガー:** 「テストケースが思いつきで並んでいる」「境界のバグが本番で出る」「組合せが多すぎて網羅できない」「期待値が分からない処理をどうテストするか」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [同値分割・境界値分析・デシジョンテーブル（Myers）](02-design-techniques/equivalence-partitioning-boundary-values.md) | 入力の組合せからテストケースを導くとき | 少ないケースで欠陥を見つける古典的技法 |
| [組合せテストとペアワイズ（Kuhn, NIST）](02-design-techniques/combinatorial-and-pairwise-testing.md) | パラメータの組合せが数千通りになるとき | 2 因子間の網羅で大半の欠陥を捉える根拠と道具 |
| [プロパティベーステスト（Claessen & Hughes）](02-design-techniques/property-based-testing.md) | 例示テストでは思いつかない入力で壊れるとき | 性質を書いて入力を生成させ、反例を縮小する |
| [テストオラクルとメタモルフィックテスト（Weyuker, Chen）](02-design-techniques/test-oracles-and-metamorphic-testing.md) | 正解が分からない計算（集計、最適化、検索）をテストするとき | 入力の関係から出力の関係を検証する方法 |
| [探索的テスト（Kaner, Bach, Hendrickson）](02-design-techniques/exploratory-testing.md) | スクリプト通りのテストでは見つからない欠陥が出るとき | セッションベースの探索と記録の方法 |
| [実例による仕様（Specification by Example）](../requirements-engineering/05-specification/specification-by-example.md) | 受け入れ基準を業務・開発・テストで合意するとき | 実例を仕様にする |

## 場面 3: ユニットテストを書く

**トリガー:** 「モックの設定がテストの 8 割」「リファクタリングするとテストが全部壊れる」「テストデータの準備が 50 行」「テスト名から何を検証しているか分からない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [良いユニットテストの 4 本柱（Khorikov）](03-unit-tests/four-pillars-of-good-tests.md) | テストの良し悪しを判断する基準が欲しいとき | 回帰保護・リファクタリング耐性・速さ・保守性のトレードオフ |
| ★ [テストダブルの分類（Meszaros）](03-unit-tests/test-doubles.md) | 「モック」という言葉が何でも指しているとき | Dummy / Stub / Spy / Mock / Fake の使い分け |
| [古典派とモック派（Fowler, Freeman & Pryce）](03-unit-tests/classical-vs-mockist.md) | 依存を全部モックにすべきか迷うとき | 状態検証と振る舞い検証の選択基準 |
| [Arrange-Act-Assert と命名（Wake, Osherove）](03-unit-tests/arrange-act-assert.md) | テストの構造と名前がばらばらのとき | 3 段構造、1 テスト 1 概念、振る舞いを表す名前 |
| ★ [テストデータビルダー（Pryce, Schuh）](03-unit-tests/test-data-builders.md) | テストデータの準備が長く、変更で全テストが壊れるとき | Object Mother とビルダーによる可読で頑健なデータ生成 |
| [学習用テスト（Beck, Newkirk）](03-unit-tests/learning-tests.md) | 初めて使うライブラリの挙動を確かめたいとき | ライブラリの理解をテストとして残す |
| [承認テストとゴールデンマスター（Falco, Feathers）](03-unit-tests/approval-testing.md) | 帳票や大きな出力の期待値を手で書けないとき | 出力を承認して差分で検出する |
| [テスト容易性の設計（Feathers, Meszaros）](../detailed-design/05-boundaries/testability-design.md) | テストを書くために本番コードを歪めているとき | 時計と乱数の注入、Humble Object |

## 場面 4: 統合・非機能を検証しスイートを保つ

**トリガー:** 「H2 では通るのに本番 DB で落ちる」「性能テストを本番リリース直前に初めてやる」「セキュリティ診断で毎回同じ指摘」「たまに落ちるテストを再実行して通す」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [統合テストの実行環境（Testcontainers）](04-integration-and-nonfunctional/integration-test-environments.md) | インメモリ DB と本番 DB の差で障害が出たとき | 本番相当のミドルウェアをテストで使う方法とコスト |
| ★ [性能テストの設計（Molyneaux, Tene）](04-integration-and-nonfunctional/performance-testing.md) | 「速さ」の要件を検証する計画がないとき | 負荷・ストレス・ソークの区別、パーセンタイル、協調的省略 |
| [セキュリティテストの層（OWASP）](04-integration-and-nonfunctional/security-testing-layers.md) | 診断を年 1 回の外注に頼っているとき | SAST / SCA / DAST / ペネトレーションの分担 |
| ★ [フレーキーテスト（Micco, Luo）](01-strategy/flaky-tests.md) | 「再実行すれば通る」が常態化しているとき | 非決定性の原因分類と隔離・修復の運用 |
| [ユーザー受け入れテスト（妥当性確認）](../requirements-engineering/09-acceptance/user-acceptance-testing.md) | 利用者が実際の業務で使えるか確認するとき | 妥当性確認の計画 |
| [Chaos Engineering と Game Day](../architecture-design/10-governance-and-review/chaos-engineering.md) | 入れた安定性パターンが本当に効くか確かめたいとき | 障害を注入する検証手順 |
| [テールレイテンシ（Dean & Barroso）](../architecture-design/07-quality-attributes/tail-latency.md) | 平均は速いのに遅い体験の苦情が来るとき | p99 で語る計測 |

## 場面をまたぐ使い方の目安

- **ピラミッドと 4 本柱は同じ判断**: 速く・壊れにくいテストを厚くするのがピラミッドで、それを 1 テスト単位で判断するのが 4 本柱。
- **場面 2 の技法はどの層にも使える**: 同値分割や境界値はユニットでも E2E でも使う。層を決めるのは場面 1、ケースを決めるのは場面 2。
- **フレーキーテストは信頼の問題**: 1 つでも「再実行すれば通る」を許すと、赤いビルドが無視され始める。場面 4 の最優先事項。
- **最初の 3 ヶ月** なら、テストピラミッド、テストダブルの分類、4 本柱、境界値分析、Testcontainers の 5 つでテストのレビュー基準が揃う。

## フォルダ構成

| フォルダ | 主題 |
|---|---|
| `01-strategy/` | 戦略・配分・指標・スイートの健全性 |
| `02-design-techniques/` | テストケース設計技法 |
| `03-unit-tests/` | ユニットテストの書き方 |
| `04-integration-and-nonfunctional/` | 統合・性能・セキュリティ |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／実務での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Vladimir Khorikov『単体テストの考え方 / 使い方』: 場面 3 の 4 本柱とテストダブル。
- Gerard Meszaros『xUnit Test Patterns』: 場面 3 のパターン語彙。
- Glenford Myers『ソフトウェア・テストの技法』: 場面 2 の古典技法。
- Titus Winters ほか『Google のソフトウェアエンジニアリング』第 11〜14 章: 場面 1・4。
- Elisabeth Hendrickson『Explore It!』: 場面 2 の探索的テスト。
- Ian Molyneaux『The Art of Application Performance Testing』: 場面 4。
