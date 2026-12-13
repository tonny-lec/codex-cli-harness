# リリース・デプロイの理論マップ: いつ、どの理論を使うか

SDLC のリリース・デプロイ工程、つまり「作ったものを安全に速く本番へ届ける」段階に関わる理論を、4 つの場面に分けて整理したものです。実装集の CI・トランクベース開発の下流にあり、運用集の SLO・インシデント対応の上流にあたります。

各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

関連する理論集: [アーキテクチャ・設計](../architecture-design/README.md)、[基本設計](../basic-design/README.md)、[実装](../implementation/README.md)、[テスト・受け入れ](../testing-and-acceptance/README.md)。フィーチャートグル、Expand-Contract、セマンティックバージョニング、Twelve-Factor、Branch by Abstraction、データ移行はそちらのドキュメントへリンクしています。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

## 目次

1. [パイプラインを作る](#場面-1-パイプラインを作る)
2. [デプロイの方式を選ぶ](#場面-2-デプロイの方式を選ぶ)
3. [リリースを統治する](#場面-3-リリースを統治する)
4. [検証と保護](#場面-4-検証と保護)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

## 場面 1: パイプラインを作る

**トリガー:** 「リリースが月 1 回の儀式で、前日は徹夜」「本番用に再ビルドしている」「環境構築の手順書が 40 ページ」「デプロイの速さをどう測ればいいか分からない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [継続的デリバリーとデプロイメントパイプライン（Humble & Farley）](01-pipeline/continuous-delivery-pipeline.md) | リリースが手作業の儀式になっているとき | コミットから本番までを自動化した段階的パイプライン |
| ★ [DORA の 4 指標（Forsgren, Humble, Kim）](01-pipeline/dora-metrics.md) | 「速く安全に」をどう測るか決めるとき | デプロイ頻度・リードタイム・変更失敗率・復旧時間 |
| [小さなバッチの経済学（Reinertsen）](01-pipeline/small-batches.md) | 「まとめてリリースした方が効率的」と言われたとき | バッチサイズがリスクと遅延を増やす理論的根拠 |
| ★ [成果物の不変性と昇格（Build Once, Deploy Many）](01-pipeline/artifact-promotion.md) | 環境ごとにビルドし直しているとき | 1 回ビルドした成果物を環境間で昇格させる原則 |
| [Infrastructure as Code（Morris）](01-pipeline/infrastructure-as-code.md) | 環境構築が手順書と手作業のとき | 環境をコードで定義しレビューとバージョン管理に載せる |
| [GitOps（Weaveworks）](01-pipeline/gitops.md) | 本番の状態が「誰かがいつか変えた」になっているとき | Git を唯一の真実源とし、宣言的に収束させる運用 |
| [トランクベース開発（Hammant）](../implementation/02-integration/trunk-based-development.md) | 長寿ブランチのマージ地獄が繰り返されるとき | 短命ブランチと毎日の統合 |

## 場面 2: デプロイの方式を選ぶ

**トリガー:** 「デプロイのたびに 30 分止まる」「切り戻しに 2 時間かかる」「新機能を一部の利用者にだけ出したい」「サーバーの状態が 1 台ずつ違う」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [デプロイとリリースの分離（Humble, Fowler）](02-strategies/decouple-deploy-from-release.md) | 「本番に出す = 利用者に見せる」になっているとき | コードを置く行為と機能を有効にする行為を分ける |
| [ブルーグリーンデプロイ（Fowler, Humble）](02-strategies/blue-green-deployment.md) | 停止なしで切り替え、即座に戻したいとき | 2 系統を切り替える方式と DB の扱い |
| ★ [カナリアリリースと段階的ロールアウト（Fowler, Google SRE）](02-strategies/canary-release.md) | 全利用者に一斉に出すのが怖いとき | 一部から広げ、指標で判断する手順 |
| [N-1 互換性とローリング更新](02-strategies/n-minus-one-compatibility.md) | 新旧バージョンが同時に動く時間があるとき | 1 世代前と互換に保つ規律 |
| [ロールバックとロールフォワード](02-strategies/rollback-and-roll-forward.md) | 「戻せるから大丈夫」が前提になっているとき | 戻せる条件と、戻さず前に直す判断 |
| ★ [イミュータブルインフラと環境の同一性（Fowler）](02-strategies/immutable-infrastructure.md) | サーバーに手で入って直しているとき | Snowflake を捨て Phoenix にする考え方 |
| [フィーチャートグル（Hodgson）](../architecture-design/08-change-and-evolution/feature-toggles.md) | 未完成の変更を本番に出したいとき | トグルの分類と寿命の管理 |
| [Expand-Contract（Parallel Change）](../architecture-design/08-change-and-evolution/expand-contract.md) | DB スキーマや API を無停止で変えるとき | 追加→移行→削除の手順 |

## 場面 3: リリースを統治する

**トリガー:** 「変更諮問委員会の承認待ちで 2 週間」「リリース日が決まらない」「何が出たか誰も知らない」「深夜の計画停止が前提」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [変更承認プロセスの設計（ITIL vs Accelerate）](03-governance/change-approval-process.md) | 外部承認が遅延の主因になっているとき | ピアレビューと自動化で承認を置き換える根拠 |
| [本番投入準備レビュー（Google SRE の PRR）](03-governance/production-readiness-review.md) | 新サービスを初めて本番に出すとき | 監視・オンコール・容量・ロールバックの準備の検査項目 |
| [リリース頻度とリリーストレイン](03-governance/release-cadence.md) | リリース日が毎回交渉になるとき | 固定リズムで「乗れなかったら次」の運用 |
| [CHANGELOG とリリースノート（Keep a Changelog）](03-governance/changelog-and-release-notes.md) | 何が出たかを利用者や運用に伝えられないとき | 人が読む変更記録の書き方と自動生成 |
| [計画停止と無停止リリースの判断](03-governance/planned-downtime.md) | 深夜作業が前提になっているとき | 停止が要る変更と要らない変更の切り分け |
| [セマンティックバージョニング](../architecture-design/08-change-and-evolution/semantic-versioning.md) | ライブラリや API の互換性を利用者に約束するとき | 互換性の約束の形式 |

## 場面 4: 検証と保護

**トリガー:** 「デプロイ後に動いているか誰も確認しない」「パスワードが設定ファイルに平文」「使っているライブラリの一覧が出せない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [スモークテストとデプロイ後検証](04-verification-and-security/post-deployment-verification.md) | デプロイ後の確認が「画面を開いてみる」だけのとき | 自動スモーク、合成監視、指標比較 |
| ★ [シークレットと設定の管理（Twelve-Factor, Vault）](04-verification-and-security/secrets-and-configuration.md) | 秘密情報がリポジトリや設定ファイルにあるとき | 環境ごとの注入と秘密の分離 |
| [ソフトウェアサプライチェーンの保護（SLSA, SBOM, Sigstore）](04-verification-and-security/supply-chain-security.md) | 「何が入っているか」を出せないとき | 成果物の来歴と署名 |
| [データ移行の設計（Morris）](../basic-design/06-migration/data-migration.md) | 旧システムからデータを持ち込む計画を立てるとき | リハーサル・照合・並行稼働 |
| [Twelve-Factor App](../architecture-design/08-change-and-evolution/twelve-factor-app.md) | クラウドやコンテナで動かす前提が決まったとき | 設定・ログ・状態の置き場の標準 |

## 場面をまたぐ使い方の目安

- **DORA の 4 指標が全体の物差し**: パイプライン（場面 1）、方式（場面 2）、統治（場面 3）のどれを変えても、効果は 4 指標で測る。
- **デプロイとリリースの分離が場面 2 の中心**: トグル、カナリア、ブルーグリーンはすべて「置く」と「見せる」を分けた上での手段。
- **承認プロセスと小さなバッチは表裏**: バッチが小さいほど承認は軽くできる。承認を軽くしたければ先にバッチを小さくする。
- **最初の 3 ヶ月** なら、デプロイメントパイプライン、成果物の昇格、デプロイとリリースの分離、スモークテスト、シークレット管理の 5 つで「リリースが怖くない」状態に近づく。

## フォルダ構成

| フォルダ | 主題 |
|---|---|
| `01-pipeline/` | パイプライン・指標・成果物・IaC |
| `02-strategies/` | デプロイ方式・切り戻し・インフラ |
| `03-governance/` | 承認・準備・頻度・記録 |
| `04-verification-and-security/` | デプロイ後検証・シークレット・サプライチェーン |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／実務での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Jez Humble, David Farley『継続的デリバリー』: 場面 1・2 の全体。
- Nicole Forsgren, Jez Humble, Gene Kim『LeanとDevOpsの科学』: 場面 1・3 の指標と承認プロセス。
- Donald Reinertsen『The Principles of Product Development Flow』: 場面 1 のバッチサイズ。
- Kief Morris『Infrastructure as Code 第 2 版』: 場面 1・2。
- Betsy Beyer ほか『SRE サイトリライアビリティエンジニアリング』: 場面 2・3 のカナリアと PRR。
