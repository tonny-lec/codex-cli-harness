# Transactional Outbox パターン（Transactional Outbox Pattern）

> 「DB を更新し、かつメッセージを送る」という二重書き込みを直接行わず、メッセージを同じ DB トランザクション内の Outbox テーブルに書き、別プロセスが後からブローカーへ中継することで、更新と送信の原子性を保証するパターン。

## 概要
Transactional Outbox は、マイクロサービスやイベント駆動システムで頻出する「二重書き込み（dual write）問題」への標準的な解法である。サービスが業務データを DB に保存し、続けてメッセージブローカーへイベントを発行する場合、2 つの操作の間で障害が起きると「保存されたのに通知されない」「ロールバックされたのに通知だけ飛ぶ」という不整合が生じる。分散トランザクション（2PC）はブローカー側の対応や運用の面で現実的でないため、代わりにメッセージを業務データと同じローカルトランザクションで Outbox テーブルに書き込み、メッセージリレーが Outbox を読んでブローカーへ発行する。Chris Richardson が microservices.io のパターンカタログで体系化し、Debezium による CDC（Change Data Capture）実装を Gunnar Morling が広めた。Saga、ドメインイベント発行、CQRS の読み取りモデル同期など、多くのパターンの土台となる実装部品である。

## 提唱者と出典
- Chris Richardson: "Pattern: Transactional outbox", microservices.io。*Microservices Patterns* (2018, Manning) の著者によるパターンカタログの一項目。リレーの 2 方式（Polling publisher / Transaction log tailing）も同カタログで対のパターンとして定義されている。
- Gunnar Morling: "Reliable Microservices Data Exchange With The Outbox Pattern", Debezium Blog (2019)。二重書き込みの危険性と、Debezium の CDC + Outbox Event Router による実装を示し、パターンの実務普及を後押しした。
- Debezium ドキュメント "Outbox Event Router"。Outbox テーブルの行を Kafka のイベントへ変換する公式トランスフォーム。
- AWS Prescriptive Guidance "Transactional outbox pattern"。Outbox テーブル方式と CDC 方式の比較、順序保証・重複配信・ロールバック時の考慮点を整理した実務ガイド。

## 中核となる考え方
- **二重書き込みは必ずどこかで破れる**: 「DB コミット後に送信」ではコミット直後のクラッシュで送信が失われ、「送信後にコミット」ではロールバック時に偽イベントが残る。アプリケーションコードの工夫だけでは、DB とブローカーという 2 つの独立したシステムへの書き込みを原子的にはできない。
- **ローカルトランザクションに閉じ込める**: 送るべきメッセージを、業務エンティティの更新と同じ DB トランザクションで Outbox テーブル（イベント ID、集約 ID、イベント種別、ペイロード、タイムスタンプ）に INSERT する。トランザクションがコミットされればメッセージも必ず存在し、ロールバックされればメッセージも消える。
- **メッセージリレーが非同期に発行する**: 別コンポーネントが Outbox からメッセージを取り出しブローカーへ発行する。方式は 2 つあり、(1) Polling publisher: 定期的に Outbox テーブルをポーリングして送信・削除する、(2) Transaction log tailing: DB のトランザクションログ（WAL、binlog）を CDC ツール（Debezium など）で追跡して発行する。後者は DB への追加負荷が小さく遅延も短いが、CDC 基盤の運用が要る。
- **保証は at-least-once**: リレーが「発行後・記録前」に落ちると同じメッセージが再発行される。exactly-once は保証されないため、コンシューマ側の冪等化（イベント ID による重複排除）とセットで初めて成立する。
- **順序の保証**: Outbox にシーケンス番号や集約 ID を持たせ、同一集約のイベントは書き込まれた順に発行する。順序が崩れると下流のプロジェクションや Saga の整合性が壊れる。
- **イベントの形は明示的に設計する**: CDC で業務テーブルの変更をそのまま流すのではなく、Outbox に「公開してよい契約としてのイベント」を書く。これにより内部スキーマと公開イベントが分離され、腐敗防止層的な効果も得られる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「注文を保存したら在庫サービスへイベントを送る」のように、DB 更新と非同期通知が 1 つの業務操作として原子的であるべきとき。
- 「たまにイベントが飛んでいない」「ロールバックしたはずの通知が下流に届いた」という不整合障害が起きた、または起きうる構造だと気づいたとき。
- Saga（コレオグラフィ / オーケストレーション）や CQRS の読み取りモデル更新など、イベントの確実な発行を前提とするパターンを導入するとき。
- 2PC / XA トランザクションが使えない、または運用したくない構成（Kafka、SQS、RabbitMQ と RDB の組み合わせ）で信頼できるイベント発行が必要なとき。

### 何が得られるか
- 「コミットされた変更のイベントは必ずいつか発行され、ロールバックされた変更のイベントは決して発行されない」という保証。
- ブローカー障害時の耐性。ブローカーが落ちていてもローカルトランザクションは成功し、メッセージは Outbox に溜まって復旧後に送られる。
- 同一集約内でのイベント順序の保持。
- 未送信メッセージがテーブルとして可視化されることによる、監視・リカバリの容易さ（滞留件数のメトリクス化など）。

### 使い方の手順
1. 発行すべきイベントを列挙し、公開契約としてのスキーマ（イベント種別、ペイロード、バージョン）を決める。
2. Outbox テーブルを設計する（id、aggregate_type、aggregate_id、event_type、payload、created_at、シーケンス）。イベント ID はコンシューマの重複排除キーになるので必須。
3. 業務ロジック側で、エンティティ更新と Outbox への INSERT を同一トランザクションにまとめる。発行漏れを防ぐため、ドメインイベント → Outbox 書き込みを共通機構（リポジトリやイベントパブリッシャの実装）に集約する。
4. リレー方式を選ぶ。小規模・低頻度ならスケジューラによるポーリングで十分。低遅延・高スループットが要るなら Debezium などの log tailing を導入する。
5. コンシューマを冪等にする（処理済みイベント ID テーブル、または自然に冪等な更新）。
6. 送信済みレコードの削除またはアーカイブのポリシーと、滞留監視（未送信件数・最古の未送信の経過時間）を用意する。
7. テストで「コミット直後にリレーを止めても復旧後に必ず届く」「ロールバック時に何も届かない」「二重配信してもコンシューマの結果が変わらない」ことを確認する。

## 具体例
Java + Spring Boot の受注管理システムを開発する 8 人チームで、注文確定時に `orderRepository.save()` の直後に `kafkaTemplate.send()` で出荷サービスへイベントを送っていたところ、月に数件「注文は登録されているのに出荷指示が存在しない」欠落が発生し、原因調査のたびに手作業でイベントを再送していた。設計レビューの仕組みがなく、二重書き込みの危うさを指摘できる人がいなかった。チームは Transactional Outbox を導入し、`order_outbox` テーブル（id UUID、aggregate_id、event_type、payload JSONB、created_at）を追加、注文確定のユースケースでは `@Transactional` の中で注文の保存と Outbox への INSERT を行う形に改めた。リレーはまず Spring の `@Scheduled` による 1 秒間隔のポーリングで実装し、送信成功した行を削除する単純な Polling publisher とした。出荷サービス側は受信イベントの ID を処理済みテーブルで確認してから処理する冪等コンシューマにした。さらに「トランザクション内から `KafkaTemplate` を直接呼ばない」というルールを ArchUnit テストで強制し、レビューに依存せず再発を防いだ。将来スループットが問題になれば Debezium の log tailing へ置き換える、という判断も ADR に記録した。

## 注意点と限界
- **exactly-once ではない**: Outbox が保証するのは at-least-once であり、重複配信は前提である。コンシューマの冪等化を省くと「欠落」が「二重処理」に置き換わっただけになる。パターンは常に冪等コンシューマとセットで導入する。
- **書き込むのを忘れたら保証はない**: 開発者が Outbox への書き込みを経由せず直接ブローカーへ送るコードを書けば、パターンは無力である。発行経路を共通機構に一本化し、ArchUnit やレビューで直接送信を禁じる統制が要る。
- **遅延と DB 負荷のトレードオフ**: ポーリング方式は間隔分の遅延と DB への定常負荷が生じ、間隔を詰めるほど負荷が増す。log tailing は低遅延だが、Debezium・Kafka Connect といった CDC 基盤の構築・監視・障害対応という運用コストが加わる。規模に対して過剰な方式を選ばない。
- **Outbox テーブルの肥大化**: 送信済みレコードを削除・アーカイブしないとテーブルが成長し続け、ポーリングも遅くなる。保持期間と削除ジョブを最初から設計に含める。
- **同期的な応答が必要な連携には向かない**: Outbox は本質的に非同期であり、呼び出し結果を即座に必要とする同期 API 連携の代替にはならない。また、単一 DB 内で完結する処理や、多少のイベント欠落が業務上許容される通知（例: 参考情報のプッシュ通知）にまで一律に導入するのは過剰設計である。

## 関連する理論
- [冪等性](idempotency.md) — Outbox の at-least-once 配信を受けるコンシューマ側の必須条件。
- [イベントソーシングと CQRS](event-sourcing-and-cqrs.md) — 読み取りモデルの同期やイベント発行の信頼性確保に Outbox が使われる。
- [Saga パターン](../06-distributed-systems/saga-pattern.md) — 各ステップのイベント・コマンド送信の信頼性を Outbox が支える。
- [結果整合性](../06-distributed-systems/eventual-consistency.md) — Outbox 経由の連携が下流にもたらす整合性モデル。
- [同期呼び出しと非同期メッセージング](../06-distributed-systems/sync-vs-async-messaging.md) — Outbox が前提とする非同期メッセージングの位置づけ。
- [分散コンピューティングの 8 つの誤信](../06-distributed-systems/fallacies-of-distributed-computing.md) — 「ネットワークは信頼できる」を前提にした二重書き込みが壊れる理由。

## 参考文献・リンク
- Chris Richardson / microservices.io "Pattern: Transactional outbox": https://microservices.io/patterns/data/transactional-outbox.html
- Chris Richardson / microservices.io "Pattern: Transaction log tailing": https://microservices.io/patterns/data/transaction-log-tailing.html
- Chris Richardson / microservices.io "Pattern: Polling publisher": https://microservices.io/patterns/data/polling-publisher.html
- Gunnar Morling / Debezium Blog "Reliable Microservices Data Exchange With The Outbox Pattern" (2019): https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/
- Debezium Documentation "Outbox Event Router": https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html
- AWS Prescriptive Guidance "Transactional outbox pattern": https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html
