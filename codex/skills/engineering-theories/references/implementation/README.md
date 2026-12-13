# 実装の理論マップ: いつ、どの理論を使うか

SDLC の実装工程、つまり「コードを書き、統合し、品質の門を通し、チームの流れを保つ」段階に関わる理論を、4 つの場面に分けて整理したものです。詳細設計集がコードの形を扱うのに対し、ここは書き方・進め方・チームの規律を扱います。

各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

関連する理論集: [要求工学](../requirements-engineering/README.md)、[アーキテクチャ・設計](../architecture-design/README.md)、[基本設計](../basic-design/README.md)、[詳細設計](../detailed-design/README.md)。小さな変更、ボーイスカウトルール、割れ窓理論、フィーチャートグル、Expand-Contract、認知負荷などはそちらのドキュメントへリンクしています。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

## 目次

1. [コードを書く](#場面-1-コードを書く)
2. [統合する](#場面-2-統合する)
3. [品質の門を通す](#場面-3-品質の門を通す)
4. [流れと人を保つ](#場面-4-流れと人を保つ)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

## 場面 1: コードを書く

**トリガー:** 「テストは後で書く、が定着している」「リファクタリングの時間が取れない」「デバッグが当てずっぽう」「コメントが処理の言い換えだけ」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [テスト駆動開発（Beck）](01-practices/tdd.md) | 「テストは後で」が常態化しているとき | Red-Green-Refactor の手順と、設計への効き方 |
| ★ [リファクタリングのカタログ（Fowler）](01-practices/refactoring-catalog.md) | 「直したいが壊しそう」で手が止まるとき | 名前の付いた小さな手順と、テストで守る進め方 |
| [動かす・正しくする・速くする（Beck, Knuth）](01-practices/make-it-work-right-fast.md) | 最初から性能を気にして書き始めているとき | 順序の規律と、早すぎる最適化の判定 |
| [科学的デバッグ（Zeller）](01-practices/scientific-debugging.md) | 再現しないバグに何日も費やしているとき | 仮説・予測・実験・観察の手順と、二分探索 |
| [コメントの原則（Ousterhout）](01-practices/comments.md) | コメントが処理の言い換えか、古くて嘘になっているとき | 「なぜ」と抽象を書くコメントの基準 |
| [ペアプログラミングとモブプログラミング（Williams, Zuill）](01-practices/pair-and-mob-programming.md) | 知識が一人に偏り、レビューで手戻りが多いとき | 常時レビューと知識共有の進め方、疲労と適用範囲 |
| [ボーイスカウトルール](../architecture-design/10-governance-and-review/boy-scout-rule.md) | 大規模リファクタの時間が取れないとき | 触ったところを少しだけ良くする規律 |

## 場面 2: 統合する

**トリガー:** 「マージで毎週半日消える」「ビルドが壊れたまま放置」「自分の PC では動く」「DB の変更を手で流している」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [トランクベース開発（Hammant）](02-integration/trunk-based-development.md) | 長寿ブランチのマージ地獄が繰り返されるとき | 短命ブランチと毎日の統合、GitFlow との比較 |
| ★ [継続的インテグレーションの実践（Fowler）](02-integration/continuous-integration.md) | CI ツールはあるが壊れたビルドが放置されるとき | 毎日コミット・10 分ビルド・壊れたら最優先、の規律 |
| [コミットの粒度とメッセージ（Conventional Commits）](02-integration/commit-granularity.md) | 「WIP」「修正」だけのコミットが並ぶとき | 1 コミット 1 意図と、履歴を資産にする書き方 |
| [再現可能なビルド（Reproducible Builds）](02-integration/reproducible-builds.md) | 「自分の PC では動く」が起きるとき | 依存の固定・ロックファイル・環境の同一性 |
| ★ [依存ライブラリの管理と更新方針（Dependabot, SBOM）](02-integration/dependency-management.md) | 依存が 3 年更新されていない、脆弱性通知が放置されるとき | 更新の頻度・自動化・検証の方針 |
| [DB マイグレーションのバージョン管理（Ambler & Sadalage, Flyway）](02-integration/database-migration-versioning.md) | DB 変更を手で流し、環境ごとにスキーマが違うとき | コードと同じくバージョン管理される冪等な移行 |
| [フィーチャートグル（Hodgson）](../architecture-design/08-change-and-evolution/feature-toggles.md) | 未完成の変更を本番に出したいとき | トグルの分類と寿命の管理 |

## 場面 3: 品質の門を通す

**トリガー:** 「レビューがフォーマット指摘で埋まる」「レビューに 3 日待つ」「静的解析の警告が 2,000 件で誰も見ない」「完成の基準が人によって違う」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [コードレビューの手引き（Google）](03-quality-gates/code-review-guide.md) | レビューの基準が人によって違い、待ち時間が長いとき | 何を見るか・速さ・コメントの作法・承認の基準 |
| ★ [コーディング規約の自動化（Checkstyle, Spotless）](03-quality-gates/coding-standards-automation.md) | レビューがフォーマット指摘で埋まるとき | 規約は機械に任せ、人は設計を見る分業 |
| [静的解析の段階的導入（SpotBugs, Error Prone, SonarQube）](03-quality-gates/static-analysis.md) | 警告が大量で誰も見ないとき | 新規コードだけゲートにする導入手順 |
| [完成の定義（Scrum）](03-quality-gates/definition-of-done.md) | 「できました」の意味が人によって違うとき | チームで合意した完成の条件 |
| [小さな変更（Small CLs）](../architecture-design/10-governance-and-review/small-changes.md) | PR が大きすぎて設計まで目が届かないとき | レビュー可能な変更サイズ |
| [アーキテクチャテスト（ArchUnit）](../architecture-design/10-governance-and-review/archunit.md) | 依存の向き・循環・命名規則を検査したいとき | CI で落ちるアーキテクチャの規則 |

## 場面 4: 流れと人を保つ

**トリガー:** 「遅れているので人を足す」「見積もりが毎回外れる」「仕掛かりが 10 件並行」「割り込みで集中できない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [Brooks の法則](04-flow-and-people/brooks-law.md) | 遅延したプロジェクトに人を足す判断が出たとき | 追加要員が遅らせる仕組みと、例外条件 |
| [相対見積もりとプランニングポーカー（Grenning, Cohn）](04-flow-and-people/relative-estimation.md) | 見積もりが毎回外れ、時間単位で約束させられるとき | 相対サイズと実績速度で予測する方法 |
| ★ [WIP 制限と流れ効率（Anderson, Kanban）](04-flow-and-people/wip-limits-and-flow.md) | 仕掛かりが多く、何も完成しないとき | 仕掛かりを絞って完成を増やす根拠（リトルの法則） |
| [Peopleware: フローと割り込み（DeMarco & Lister）](04-flow-and-people/peopleware-flow.md) | 会議と割り込みで集中時間がないとき | 集中時間の確保と環境の設計 |
| [認知負荷（Sweller / Team Topologies）](../architecture-design/01-decomposition/cognitive-load.md) | 一人が抱える文脈が多すぎて品質が落ちているとき | 負荷の種類と減らし方 |
| [コードオーナーシップの 3 類型（Fowler）](../architecture-design/01-decomposition/code-ownership.md) | 誰が直してよいかで揉めるとき | 強い・弱い・集団所有の選択 |

## 場面をまたぐ使い方の目安

- **TDD・リファクタリング・CI は一組**: 小さく書いて、常に統合し、壊れたら止める。どれか一つだけ入れても効きにくい。
- **規約と静的解析は人のレビューを軽くするため**: 場面 3 の自動化は場面 3 の人のレビューを設計に集中させる手段であり、それ自体が目的ではない。
- **WIP 制限は場面 2・3 にも効く**: 仕掛かりが減ればマージも減り、レビューの待ち行列も短くなる。
- **最初の 3 ヶ月** なら、CI の規律、規約の自動化、レビューの手引き、トランクベース開発、WIP 制限の 5 つでチームの日常が変わる。

## フォルダ構成

| フォルダ | 主題 |
|---|---|
| `01-practices/` | 書き方の規律 |
| `02-integration/` | 統合・ビルド・依存 |
| `03-quality-gates/` | レビュー・規約・解析・完成の定義 |
| `04-flow-and-people/` | 流れ・見積もり・人 |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／実務での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Kent Beck『テスト駆動開発』: 場面 1。
- Martin Fowler『リファクタリング 第 2 版』: 場面 1。
- Paul Hammant『Trunk-Based Development And Branch By Abstraction』: 場面 2。
- Jez Humble, David Farley『継続的デリバリー』: 場面 2 の CI の章。
- Frederick P. Brooks Jr.『人月の神話』、Tom DeMarco & Timothy Lister『ピープルウエア』: 場面 4。
- David J. Anderson『カンバン』: 場面 4 の WIP 制限。
