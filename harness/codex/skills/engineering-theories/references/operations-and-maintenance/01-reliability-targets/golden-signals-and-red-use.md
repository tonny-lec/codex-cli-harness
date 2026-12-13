# 4 つのゴールデンシグナルと RED / USE（Four Golden Signals, RED, USE）

> サービスを利用者視点で見るなら「レイテンシ・トラフィック・エラー・飽和」の 4 指標（Golden Signals）、リクエスト単位で見るなら Rate / Errors / Duration（RED）、資源単位で見るなら Utilization / Saturation / Errors（USE）を揃えよ、という「何を監視するか」の体系である。

## 概要
Golden Signals・RED・USE は、いずれも「監視対象が多すぎて何を見ればよいか分からない」という問題に対する指標選定のフレームワークである。Golden Signals は Google の SRE 本第 6 章 "Monitoring Distributed Systems"（著者 Rob Ewaschuk）で示された、利用者向けシステムを監視する際に最低限揃えるべき 4 種の指標である。RED メソッドは Weaveworks の Tom Wilkie が 2015 年ごろに提唱した、マイクロサービスのリクエスト処理を対象にした 3 指標の型であり、USE メソッドは Brendan Gregg が 2012〜2013 年ごろに提唱した、CPU・ディスク・ネットワークなどのハードウェア資源を対象にした 3 指標の型である。3 つは対象が異なるだけで、根底の発想は同じく「行き当たりばったりにメトリクスを眺めるのではなく、決まった型でダッシュボードを組む」ことにある。

## 提唱者と出典
- Rob Ewaschuk（編集 Betsy Beyer）: Google *Site Reliability Engineering*（2016）第 6 章 "Monitoring Distributed Systems"。Golden Signals（Latency, Traffic, Errors, Saturation）を提示した章。
- Tom Wilkie: "The RED Method: How to Instrument Your Services"（2015 年ごろの講演がもと。Grafana Labs のブログで解説）。USE メソッドをマイクロサービスのリクエスト処理向けに再構成したものとして紹介される。
- Brendan Gregg: "The USE Method"（2012〜2013 年ごろ、brendangregg.com）。ハードウェア資源のボトルネックを系統的に洗い出すためのチェックリストとして提唱。

## 中核となる考え方
- **Golden Signals はサービス全体を 4 指標で見る**: レイテンシ（応答時間。成功と失敗を分けて見る）、トラフィック（単位時間あたりの需要）、エラー（失敗の割合）、飽和（システムがどれだけ「いっぱい」か）。この 4 つで利用者向けサービスの健全性はおおむね把握できる、という主張。
- **RED はリクエスト視点の 3 指標**: Rate（単位時間あたりのリクエスト数）、Errors（失敗の数・割合）、Duration（処理時間の分布）。マイクロサービスのように「リクエストを受けて処理する」形のサービスに向く。
- **USE は資源視点の 3 指標**: Utilization（資源が使用されている時間の割合）、Saturation（処理しきれずに溜まっている量。キューの長さなど）、Errors（資源のエラー数）。CPU・メモリ・ディスク I/O・コネクションプールなど、有限な資源を総当たりで点検するのに向く。
- **視点の違いが使い分けを決める**: 「利用者は困っていないか」を知りたいなら RED、「どの資源が原因か」を知りたいなら USE、という切り分けができる。両者は対立せず補完し合う。
- **飽和とキャパシティの関係**: Golden Signals の飽和と USE の Saturation は同じ概念で、CPU 使用率のような「今どれだけ忙しいか」だけでなく、キューの長さや接続待ちのように「余裕がどれだけ残っているか」を含む点が特徴である。
- **体系がダッシュボードの設計指針になる**: 「サービスごとに RED」「インスタンスごとに USE」のように型に沿って構成すると、初見のサービスでも同じ手順で調査できる。

## 実務での使いどころ
### いつ使うか（トリガー）
- 新しいサービスやマイクロサービスを本番投入する前に、監視ダッシュボードを何もない状態から設計するとき。
- 障害調査のたびに「何を見ればいいか」が個人の勘に頼っており、担当者が変わると調査手順が変わってしまうとき。
- 既存のダッシュボードが CPU・メモリなどインフラ指標だけで、利用者が体感する遅延やエラー率が見えていないとき。
- SLI を定義する際に、何を測るべきかの候補を洗い出したいとき。

### 何が得られるか
- 「このサービスは今健全か」を数分で判断できる、最小限で網羅的なダッシュボードの型。
- 障害調査の初動を「まず RED で利用者影響を確認し、次に USE で資源のボトルネックを探す」という決まった手順に落とし込める。
- 同じ型のダッシュボードを別サービスにも複製でき、担当が変わっても学習コストが下がる。
- SLI 候補（エラー率、レイテンシ p99 など）をこのフレームワークからそのまま抽出できる。

### 使い方の手順
1. 対象サービスの入口（HTTP エンドポイント、キューコンシューマーなど）ごとに RED（Rate, Errors, Duration）を計測する。Spring Boot なら Micrometer が自動計測する `http.server.requests` を Prometheus にエクスポートするのが標準的な方法である。
2. サービスが依存する資源（JVM ヒープ、DB コネクションプール、スレッドプール、ディスク、ネットワーク）ごとに USE（Utilization, Saturation, Errors）を計測する。JVM は Micrometer の JVM メトリクス、DB プールは HikariCP のメトリクスがそのまま使える。
3. Golden Signals の 4 指標（レイテンシ・トラフィック・エラー・飽和）をサービス単位のダッシュボードの最上段に固定表示する。
4. ダッシュボードのレイアウトをサービス間で統一し、新しいサービスを追加するときは同じテンプレートから複製する。
5. RED の Errors・Duration や USE の Saturation を、SLI・アラートの候補として次工程（SLO 設定、アラート設計）に引き渡す。
6. 障害対応の初動手順書に「まず RED、次に USE」という順序を明記し、オンコール担当が誰でも同じ手順で追えるようにする。

## 具体例
8 人チームが担当する在庫管理システムは、ダッシュボードが「各サーバーの CPU とメモリのグラフが 20 枚並んでいるだけ」で、注文が詰まっているかを見るには開発者がログを grep するしかなかった。テックリードが新規サービス（出荷指示 API）の立ち上げを機に Golden Signals と RED / USE を導入した。Spring Boot Actuator と Micrometer を組み込み、出荷指示 API の Rate（毎秒リクエスト数）・Errors（5xx とビジネスエラーの割合）・Duration（p50/p95/p99）を Prometheus と Grafana で可視化し、あわせて DB コネクションプール（HikariCP）と出荷指示キューの滞留数を USE で並べた 1 枚のダッシュボードを作った。導入から 3 週間後、月末の一斉出荷で処理が遅延した際、担当者はまず RED の Duration の p99 が跳ねていることに 2 分で気づき、次に USE で出荷指示キューの Saturation（滞留件数）が閾値を超えていることを特定、コンシューマーのスレッド数を一時的に増やして 15 分で復旧させた。以前ならこの切り分けだけで 1 時間はかかっていた。

## 注意点と限界
- **指標を揃えただけでは異常に気づけない**: Golden Signals や RED / USE はダッシュボードの型であって、しきい値やアラートを別に設計しない限り、誰かが見ていなければ異常は見過ごされる。アラート設計と対にして初めて機能する。
- **飽和（Saturation）は測るのが難しい**: CPU 使用率のような Utilization は簡単に取れるが、Saturation はキューの長さやスレッドプールの待ち行列など、システムごとに何を見るべきかの見極めが要る。ここを飛ばして Utilization だけで済ませるダッシュボードは多い。
- **すべての資源・サービスに機械的に適用すると過剰になる**: 8 人チームで数個のサービスしか運用していないなら、末端のバッチジョブや低頻度の管理画面にまで USE のフルセットを揃える必要はない。利用者影響が大きいサービスから優先して整備する。
- **RED と USE は対象が異なるため混同しない**: リクエスト処理の指標（RED）と資源の指標（USE）を同じグラフに雑に混ぜると、原因と症状の区別がつかなくなる。ダッシュボードの区画を分けて設計する。
- **ダッシュボードを作ること自体が目的化する**: 見た目の整った包括的なダッシュボードの作り込みに時間を使いすぎ、実際の障害対応や SLO 設定に活用されない例がある。まず最重要サービス 1〜2 個から始め、実運用で磨くほうが投資対効果が高い。

## 関連する理論
- [SLI / SLO とエラーバジェット](slo-and-error-budget.md) — ここで洗い出した指標候補から SLI を選び、目標値を定める次の工程。
- [アラート設計の哲学](alerting-philosophy.md) — Golden Signals / RED / USE で可視化した指標のうち、どれを実際にアラート対象にするかを決める判断基準。
- [観測可能性を設計に組み込む](../../architecture-design/07-quality-attributes/observability-by-design.md) — 監視指標を後付けでなく設計段階から組み込むという、より広い視点の理論。
- [リトルの法則と待ち行列理論](../../architecture-design/07-quality-attributes/littles-law-and-queueing.md) — Saturation（キューの滞留）が発生する仕組みを定量的に説明する理論的裏付け。
- [容量計画](../04-capacity-and-continuity/capacity-planning.md) — USE で可視化した資源の余裕を、将来の需要予測に接続する工程。

## 参考文献・リンク
- Google "Monitoring Distributed Systems"（SRE 本 第 6 章、Rob Ewaschuk）: https://sre.google/sre-book/monitoring-distributed-systems/
- Grafana Labs "The RED Method: How to Instrument Your Services"（Tom Wilkie の RED メソッド解説）: https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/
- Brendan Gregg "The USE Method": https://www.brendangregg.com/usemethod.html
