# 運用・保守の理論マップ: いつ、どの理論を使うか

SDLC の運用・保守工程、つまり「本番で動き続けさせ、壊れたら戻し、日々の手間を減らし、保守を経営する」段階に関わる理論を、5 つの場面に分けて整理したものです。アーキテクチャ集の可観測性・安定性パターン・非難なきポストモーテムと、リリース集の DORA 指標の下流にあたります。

各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

関連する理論集: [アーキテクチャ・設計](../architecture-design/README.md)、[基本設計](../basic-design/README.md)、[リリース・デプロイ](../release-and-deployment/README.md)、[進化](../evolution/README.md)。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

## 目次

1. [信頼性の目標を決める](#場面-1-信頼性の目標を決める)
2. [インシデントに対応する](#場面-2-インシデントに対応する)
3. [定常運用を軽くする](#場面-3-定常運用を軽くする)
4. [容量と継続性を確保する](#場面-4-容量と継続性を確保する)
5. [保守を経営する](#場面-5-保守を経営する)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

## 場面 1: 信頼性の目標を決める

**トリガー:** 「可用性の目標がない、または 100% と言われる」「アラートが 1 日 50 件で誰も見ない」「何を監視すればいいか分からない」「デプロイ中にリクエストが落ちる」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [SLI / SLO とエラーバジェット（Google SRE）](01-reliability-targets/slo-and-error-budget.md) | 可用性目標と機能開発のバランスを決めるとき | 測れる目標と、超過時に開発を止める合意 |
| ★ [4 つのゴールデンシグナルと RED / USE（SRE, Wilkie, Gregg）](01-reliability-targets/golden-signals-and-red-use.md) | 何を監視すべきか決めるとき | レイテンシ・トラフィック・エラー・飽和の 4 つと、サービス / リソースの視点 |
| ★ [アラート設計の哲学（Ewaschuk）](01-reliability-targets/alerting-philosophy.md) | アラートが多すぎて無視されるとき | 症状で起こし、原因で起こさない、緊急でなければチケットへ |
| [ヘルスチェックと graceful shutdown](01-reliability-targets/health-checks-and-graceful-shutdown.md) | デプロイや再起動のたびにエラーが出るとき | liveness / readiness の設計と、停止時の処理完了 |
| [設計に組み込む可観測性（Majors ほか）](../architecture-design/07-quality-attributes/observability-by-design.md) | 障害の原因が「ログがなくて分からない」で終わるとき | 相関 ID・構造化ログ・トレース |
| [テールレイテンシ（Dean & Barroso）](../architecture-design/07-quality-attributes/tail-latency.md) | 平均は速いのに遅い体験の苦情が来るとき | p99 で語る計測 |

## 場面 2: インシデントに対応する

**トリガー:** 「障害時に誰が指揮するか決まっていない」「深夜対応が特定の 1 人に集中」「障害の原因が『人為ミス』で終わる」「リリース直後の障害が多い」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [インシデント管理と指揮系統（SRE, ICS）](02-incidents/incident-management.md) | 障害対応が場当たりで、全員が同じ画面を見ているとき | 指揮者・対応・広報の役割分担と重大度の定義 |
| ★ [オンコールの設計（SRE）](02-incidents/on-call-design.md) | 深夜対応が特定の人に集中しているとき | 負荷の上限・ローテーション・補償の設計 |
| ★ [複雑システムはなぜ失敗するか（Cook）と Safety-II（Hollnagel）](02-incidents/how-complex-systems-fail.md) | 原因が「人為ミス」「注意不足」で終わるとき | 根本原因は 1 つでない、という前提と、うまくいっている理由を学ぶ視点 |
| [変更起因の障害と凍結期間の是非](02-incidents/change-related-outages.md) | 「リリースを減らせば障害が減る」と言われたとき | 変更が障害の主因である事実と、凍結でなく小さな変更で対処する根拠 |
| [非難なきポストモーテム（Google SRE, Allspaw）](../architecture-design/10-governance-and-review/blameless-postmortem.md) | 障害の再発防止を設計課題に翻訳するとき | 非難せずに学ぶ振り返りの型 |
| [Chaos Engineering と Game Day](../architecture-design/10-governance-and-review/chaos-engineering.md) | 障害対応を訓練したいとき | 定常状態を定義して障害を注入する手順 |

## 場面 3: 定常運用を軽くする

**トリガー:** 「毎朝のバッチ確認と手動リランで午前が消える」「問い合わせが開発者に直接来る」「同じ障害が何度も起きて毎回調べ直す」「脆弱性通知が放置される」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [Toil の削減とランブック（SRE）](03-toil-and-runbooks/toil-and-runbooks.md) | 手作業の繰り返しが運用時間の半分を超えるとき | Toil の定義・上限と、手順書から自動化への段階 |
| [運用サポートの階層とエスカレーション（ITIL）](03-toil-and-runbooks/support-tiers-and-escalation.md) | 問い合わせが開発者に直接来るとき | 一次・二次・三次の分担と応答目標 |
| [問題管理と既知エラー（ITIL）](03-toil-and-runbooks/problem-management-known-errors.md) | 同じ障害が繰り返され、毎回調べ直しているとき | インシデントと問題の区別、既知エラーの記録と回避策 |
| [パッチ管理と脆弱性対応（NIST）](03-toil-and-runbooks/patch-management.md) | 脆弱性通知への対応が担当者任せのとき | 深刻度別の対応期限と定期適用の運用 |
| [バッチ処理の設計パターン（Spring Batch）](../basic-design/04-batch-and-transaction/batch-processing-patterns.md) | 夜間バッチの再実行が手作業のとき | 再実行可能性とチェックポイント |

## 場面 4: 容量と継続性を確保する

**トリガー:** 「年度末に毎年落ちる」「バックアップは取っているが戻したことがない」「DR の計画が紙だけ」「クラウド費用が毎月増える」「ログを何年残すか決まっていない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [容量計画（Allspaw, SRE）](04-capacity-and-continuity/capacity-planning.md) | 繁忙期に毎年落ちるとき | 需要予測・余裕率・負荷テストによる計画 |
| ★ [バックアップとリストア、RPO / RTO](04-capacity-and-continuity/backup-and-restore-rpo-rto.md) | バックアップを戻したことがないとき | 目標復旧時点・時間の合意と、リストア訓練 |
| [ディザスタリカバリと BCP 演習](04-capacity-and-continuity/disaster-recovery.md) | DR が計画書だけで演習していないとき | 段階（パイロットライト〜マルチサイト）と演習の設計 |
| [データ・ログの保持期間とライフサイクル](04-capacity-and-continuity/data-retention-lifecycle.md) | 保持期間が決まらず容量が増え続けるとき | 法令・業務・コストで決める保持と削除の方針 |
| [クラウドコストの運用（FinOps）](04-capacity-and-continuity/finops.md) | クラウド費用が把握されず増え続けるとき | 可視化・配賦・最適化の運用と単位経済 |
| [冗長性と単一障害点](../architecture-design/07-quality-attributes/redundancy-and-spof.md) | 可用性目標が決まったとき | 落ちてはいけない箇所の特定と冗長化 |
| [リトルの法則と待ち行列理論](../architecture-design/07-quality-attributes/littles-law-and-queueing.md) | プールやキューの大きさを決めるとき | 容量の根拠 |

## 場面 5: 保守を経営する

**トリガー:** 「保守は『直すだけ』と思われて予算がない」「作った人と運用する人が分かれて責任が曖昧」「保守の内訳が説明できない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [保守の 4 分類（Lientz & Swanson, ISO 14764）](05-maintenance/maintenance-taxonomy.md) | 保守の内訳を説明したいとき | 是正・適応・完全化・予防の区別と比率 |
| [保守の経済学（Glass）](05-maintenance/maintenance-economics.md) | 保守予算を経営側に説明するとき | 総コストの 6 割が保守、その 6 割が機能追加という事実 |
| ★ [You build it, you run it（Vogels）](05-maintenance/you-build-it-you-run-it.md) | 開発と運用が分かれて責任が曖昧なとき | 作ったチームが運用する所有モデルと、その条件 |
| [Lehman のソフトウェア進化の法則](../architecture-design/08-change-and-evolution/lehmans-laws.md) | 「一度直せば終わり」の前提で予算が組まれているとき | 使われるシステムは変わり続ける根拠 |
| [技術的負債の四象限（Fowler）](../architecture-design/08-change-and-evolution/technical-debt-quadrant.md) | 見直しの優先順位を付けるとき | 負債の分類 |

## 場面をまたぐ使い方の目安

- **SLO が全体の物差し**: アラート（場面 1）、インシデントの重大度（場面 2）、容量の余裕（場面 4）、保守への投資（場面 5）はすべて SLO からの逆算で決まる。
- **Toil の削減はインシデントを減らす**: 手作業が減れば変更起因の障害も減る。場面 2 と 3 は同じ投資。
- **バックアップは戻せて初めて存在する**: 場面 4 の RPO / RTO は、リストア演習をした日付とセットで語る。
- **最初の 3 ヶ月** なら、SLO、ゴールデンシグナル、アラート設計、インシデント管理、リストア訓練の 5 つで「本番が怖くない」状態に近づく。

## フォルダ構成

| フォルダ | 主題 |
|---|---|
| `01-reliability-targets/` | SLO・監視・アラート・ヘルスチェック |
| `02-incidents/` | インシデント・オンコール・失敗の理解 |
| `03-toil-and-runbooks/` | Toil・サポート・問題管理・パッチ |
| `04-capacity-and-continuity/` | 容量・バックアップ・DR・保持・コスト |
| `05-maintenance/` | 保守の分類・経済・所有 |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／実務での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Betsy Beyer ほか『SRE サイトリライアビリティエンジニアリング』『サイトリライアビリティワークブック』: 場面 1〜4 の大半。
- Alex Hidalgo『SLO サービスレベル目標』: 場面 1。
- Richard Cook "How Complex Systems Fail"、Sidney Dekker『ヒューマンエラーは裁けるか』: 場面 2。
- John Allspaw『The Art of Capacity Planning』: 場面 4。
- Robert L. Glass『ソフトウェア開発 55 の真実と 10 のウソ』: 場面 5。
