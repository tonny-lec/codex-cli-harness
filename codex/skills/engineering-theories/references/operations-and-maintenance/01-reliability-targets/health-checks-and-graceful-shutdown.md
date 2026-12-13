# ヘルスチェックと graceful shutdown（Health Checks and Graceful Shutdown）

> 「生きているか（liveness）」と「処理を受け付けられるか（readiness）」は別の問いであり、停止時は新規受付を止めて処理中を完了してから終了せよ、というデプロイ・スケーリング・自動復旧を安全に行うための基本規律。

## 概要
ヘルスチェックと graceful shutdown（優雅な停止）は、プロセスの生死や受付可否を外部から判定可能にし、停止シーケンスを制御することで、デプロイやスケーリングの際に利用者影響を出さないための仕組みである。Kubernetes の liveness / readiness / startup probe、Microsoft Azure Architecture Center の "Health Endpoint Monitoring" パターン、Twelve-Factor App の第 9 因子 "Disposability"、Spring Boot Actuator の health エンドポイントは、いずれもこの発想を異なる層で実装したものである。核心は、プラットフォーム（オーケストレーターやロードバランサー）が「このインスタンスに新しいリクエストを送ってよいか」「再起動すべきか」を、アプリケーション自身に問い合わせて判断できるようにすることにある。

## 提唱者と出典
- Kubernetes 公式ドキュメント "Configure Liveness, Readiness and Startup Probes"。3 種類のプローブを定義する。
- Microsoft Azure Architecture Center "Health Endpoint Monitoring pattern"。外部から確認できるヘルスチェック用エンドポイントを実装するパターン。
- Adam Wiggins ほか: "The Twelve-Factor App" 第 9 因子 "Disposability"。プロセスが SIGTERM を受けたら優雅に終了すべきという原則を示す。
- Spring Boot Actuator ドキュメント（`/actuator/health`、liveness / readiness の health group、Kubernetes probe との連携）。Java + Spring Boot での実装の標準的な入口になっている。

## 中核となる考え方
- **liveness は「生きているか」**: プロセスが応答不能なデッドロックなどに陥っていないかを見る。失敗と判定されたら、プラットフォームはインスタンスを再起動する。
- **readiness は「受け付けられるか」**: 今このインスタンスに新規リクエストを送ってよいかを見る。失敗と判定されたら、再起動はせずロードバランサーの振り先から一時的に外すだけにする。
- **依存先の状態を liveness に含めると危険**: DB や外部 API への接続不可を liveness の失敗条件にすると、依存先が落ちた瞬間に全インスタンスが再起動を始め、再起動の嵐（連鎖的な再起動）で復旧をさらに遅らせる。依存先の不調は readiness の失敗として扱い、再起動ではなくルーティングから外す対応にとどめる。
- **起動の遅いアプリには startup probe**: JVM のクラスロードや初期キャッシュ構築に時間がかかるアプリケーションでは、起動中に liveness の失敗と誤判定されて再起動され続けることが起きる。startup probe で起動完了まで liveness の判定を待たせる。
- **graceful shutdown は SIGTERM から始まる**: プラットフォームは即座にプロセスを消すのではなく、まず SIGTERM を送る。アプリケーションはこれを受けて readiness を先に不健全にし、新規リクエストの受付を止め、処理中のリクエストを完了させ、リソースを解放してから終了する。
- **強制終了までの猶予期間の設計が要る**: SIGTERM から強制終了（SIGKILL）までの猶予（Kubernetes の `terminationGracePeriodSeconds` など）を、最も時間のかかる処理より長く設定しないと、優雅な停止の仕組み自体が機能しない。

## 実務での使いどころ
### いつ使うか（トリガー）
- Kubernetes やコンテナオーケストレーターにアプリケーションを載せる、あるいは既存のヘルスチェック設定を見直すとき。
- デプロイやスケールイン（インスタンス削減）のたびに、処理中だったリクエストがエラーになる問題が起きているとき。
- 依存先の障害時に、自サービスまで連鎖的に再起動してしまう障害が起きたとき。
- ローリングアップデートやカナリアリリースで、旧インスタンスから新インスタンスへの切り替えを無停止で行いたいとき。

### 何が得られるか
- デプロイ・スケーリング・自動復旧のあいだ、利用者からエラーが見えない「無停止」に近い運用。
- 依存先の障害が自サービス全体の再起動に波及しない、安定性パターンとの整合。
- プラットフォームが不健全なインスタンスを自動的に切り離し・再起動してくれるため、オンコール対応の負荷が下がる。
- ロードバランサーやオーケストレーターとアプリケーションのあいだの、状態に関する共通言語。

### 使い方の手順
1. Spring Boot Actuator を導入し、`management.endpoint.health.probes.enabled=true` で liveness / readiness の health group を有効化する。
2. liveness の判定にはプロセス内部の状態（デッドロック検知など）だけを使い、DB や外部 API の可否を含めない。
3. readiness の判定には DB コネクション、必須の外部依存、起動時の初期化完了状態を含める。依存先が不調なら readiness を落として振り先から外す。
4. Kubernetes の Deployment に liveness probe・readiness probe（必要なら startup probe）を設定し、`/actuator/health/liveness` と `/actuator/health/readiness` をそれぞれ指す。
5. SIGTERM 受信時に新規リクエスト拒否 → 処理中のリクエスト完了待ち → コネクションプールのクローズ、という順序のシャットダウンを実装する。Spring Boot 2.3 以降は `server.shutdown=graceful` で標準対応される。
6. `terminationGracePeriodSeconds` を最も時間のかかる処理の想定時間より長く設定し、実デプロイで処理中リクエストがエラーにならないことを確認する。

## 具体例
8 人チームが運用する受発注システムは Kubernetes 上で稼働していたが、liveness probe が DB への接続確認を含む実装になっていた。ある日、DB のフェイルオーバーで数秒間接続できない時間が発生した際、6 台あるポッドすべてが同時に liveness の失敗と判定されて再起動を始め、DB が復旧してもアプリケーションの起動が重なって CPU を食い合い、復旧までに 20 分を要した。振り返りの結果、テックリードは liveness をプロセス内部の簡易チェックのみに絞り、DB 接続確認は readiness 側に移した。さらに `server.shutdown=graceful` を有効化し、`terminationGracePeriodSeconds` を 30 秒に設定、デプロイ時に処理中の注文確定リクエストが完了するまで新しいポッドへの切り替えを待つようにした。翌月、同様に DB が数秒不安定になった際は readiness だけが一時的に落ちてロードバランサーから外れ、liveness は健全なままで再起動は一件も発生せず、利用者からは気づかれずに済んだ。8 週間で 40 回のデプロイを行ったが、処理中リクエストのエラーはゼロだった。

## 注意点と限界
- **readiness を厳しくしすぎると全インスタンスが同時に外れる**: 依存先の一時的な揺らぎに readiness が過敏に反応すると、全台が同時に振り先から外れてサービス全体が受付不能になる。しきい値と再試行回数に適度な余裕を持たせる。
- **graceful shutdown だけでは冪等性の問題は解決しない**: 停止シーケンスを整えても、再試行やタイムアウトによる二重処理は別問題として冪等性の設計が必要である。ヘルスチェックの整備を「安全性が確保された」と過信しない。
- **ヘルスチェック自体が重くなる害**: ヘルスチェックのたびに DB へフルクエリを投げるような実装は、チェック自体が負荷源になる。軽量な接続確認で十分な場合が多い。
- **8 人チームでは probe の種類を絞ってよい**: 3 種類すべてを最初から精緻に作り込む必要はない。起動が数秒で終わる Spring Boot アプリなら liveness と readiness の 2 種類から始め、起動の遅いバッチ系サービスに限って startup probe を追加すれば足りる。
- **停止時間の設計を後回しにする害**: `terminationGracePeriodSeconds` の初期値をそのまま使い、実際の処理時間を検証しないと、長いバッチ処理や大きなトランザクションが強制終了され、データ不整合につながる。

## 関連する理論
- [安定性パターン](../../architecture-design/06-distributed-systems/stability-patterns.md) — 依存先の障害を自サービスに波及させないという、readiness の設計と同じ発想の姉妹パターン群。
- [カナリアリリース](../../release-and-deployment/02-strategies/canary-release.md) — ヘルスチェックを前提に、新旧インスタンスを段階的に切り替える手法。
- [Twelve-Factor App](../../architecture-design/08-change-and-evolution/twelve-factor-app.md) — Disposability を含む、クラウドで運用しやすいアプリケーションの原則集。
- [デプロイ後の検証](../../release-and-deployment/04-verification-and-security/post-deployment-verification.md) — ヘルスチェックが緑になったことを、デプロイ成功の判定条件に組み込む工程。
- [冗長性と単一障害点](../../architecture-design/07-quality-attributes/redundancy-and-spof.md) — ヘルスチェックによって不健全なインスタンスを切り離せることが前提とする、複数台構成の設計。

## 参考文献・リンク
- Kubernetes "Configure Liveness, Readiness and Startup Probes": https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
- Microsoft Azure Architecture Center "Health Endpoint Monitoring pattern": https://learn.microsoft.com/en-us/azure/architecture/patterns/health-endpoint-monitoring
- The Twelve-Factor App "IX. Disposability": https://12factor.net/disposability
- Spring Boot "Actuator Endpoints"（health エンドポイントと liveness / readiness）: https://docs.spring.io/spring-boot/reference/actuator/endpoints.html
