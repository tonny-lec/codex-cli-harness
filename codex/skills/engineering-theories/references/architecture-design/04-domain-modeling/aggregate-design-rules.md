# 集約設計の 4 原則（Effective Aggregate Design）

> 集約は「本物の不変条件」を単一トランザクションで守る最小の境界として設計せよ——真の不変条件でモデル化し、小さく作り、他集約は ID で参照し、集約間は結果整合性で更新する、という 4 つの経験則。

## 概要
集約設計の 4 原則は、Vaughn Vernon が 2011 年に dddcommunity.org で公開した 3 部作のエッセイ "Effective Aggregate Design" で示した、DDD の集約（Aggregate）を実践的に設計するための経験則である。Evans の原著で集約は定義されたものの、「どの範囲をひとつの集約にするか」の指針が乏しく、便利さを理由に巨大な集約を作ってトランザクション失敗や性能問題を招く事例が多発していた。Vernon は Scrum 管理ツール ProjectOvation を題材に、大きすぎる集約が引き起こす同時更新の失敗を示し、真の業務不変条件だけを境界の根拠にする設計手順をまとめた。このエッセイは同氏の *Implementing Domain-Driven Design* (2013) 第 10 章の土台となり、DDD 実践者の間で集約設計のデファクトの指針になっている。

## 提唱者と出典
- Vaughn Vernon: "Effective Aggregate Design" Part I: Modeling a Single Aggregate / Part II: Making Aggregates Work Together / Part III: Gaining Insight Through Discovery (2011–2012, dddcommunity.org)。Creative Commons ライセンスで PDF が公開されている。
- Vaughn Vernon: *Implementing Domain-Driven Design* (Addison-Wesley, 2013)。通称「Red Book」。エッセイの内容が第 10 章 "Aggregates" として収録された。
- Eric Evans: *Domain-Driven Design* (2003) 第 6 章。集約と集約ルートの原型の定義。

## 中核となる考え方
- **原則 1: 真の不変条件を整合性境界の中でモデル化する**: 集約の境界は、業務上「単一トランザクション内で完全に整合していなければならない」ルール（真の不変条件）だけを根拠に引く。「関連しているから」「一緒に表示するから」という理由で入れた要素は偽の不変条件（false invariants)であり、境界を不必要に大きくする。適切な集約は、業務が要求するどんな変更でも 1 トランザクションで不変条件を保てるものである。
- **原則 2: 集約を小さく設計する**: 可能な限りルートエンティティと少数の属性・値オブジェクトだけに限定する。Vernon の経験則では、集約の約 70% はルートエンティティ＋値プロパティだけで構成でき、残り 30% も 2〜3 エンティティ程度で済む。大きな集約はロードが重く、同時更新で楽観ロックの競合が多発し、スケールしない。
- **原則 3: 他の集約は ID だけで参照する**: 他の集約へは直接のオブジェクト参照ではなく、グローバルに一意な ID（型付き ID が望ましい）で参照する。参照を持たなければ誤って他集約を同一トランザクションで変更することができず、境界が構造的に守られる。メモリ使用量とロード時間も減る。
- **原則 4: 境界の外は結果整合性で更新する**: ひとつの集約へのコマンド実行が他の集約の業務ルールの実行を必要とするなら、同一トランザクションで両方を更新するのではなく、ドメインイベントを発行して非同期に他集約を更新し、結果整合性（eventual consistency）で追いつかせる。「誰の仕事か」を問い、そのユースケースの実行者の仕事なら即時整合、別の関係者・システムの仕事なら結果整合、というのが判断の目安である。
- **1 トランザクション = 1 集約**: 上記の帰結として、1 つのトランザクションで変更する集約インスタンスは原則 1 つに限る。これは絶対規則ではなく経験則だが、破るときはその理由を明示的に正当化する。
- **発見的プロセス**: 集約境界は一発では決まらない。Part III が示すように、ユースケースを分析し、同時更新のシナリオを検討し、設計を反復して境界を見直すことが前提である。

## 設計での使いどころ
### いつ使うか（トリガー）
- 集約（またはエンティティのまとまり）の境界を決めるとき、特に「Order に Customer も Product も入れるべきか」といった議論が起きたとき。
- 楽観ロックの競合や deadlock が多発し、複数ユーザーの同時操作が失敗しているとき（集約が大きすぎるサイン）。
- 一覧表示のために巨大なオブジェクトグラフをロードしていて、メモリと応答時間が問題になっているとき。
- 1 つのユースケースで複数の集約を同一トランザクションで更新するコードが書かれたとき。

### 何が得られるか
- 「不変条件」という業務要件に根ざした、恣意的でない境界決定の基準。
- 小さな集約による、トランザクションの成功率・性能・スケーラビリティの向上。
- ID 参照による集約間の疎結合と、モジュール分割・マイクロサービス分割への発展余地。
- 即時整合と結果整合の使い分けを業務の言葉（誰の仕事か）で議論できる枠組み。

### 使い方の手順
1. ユースケースごとに「このトランザクションで必ず同時に成立していなければならない業務ルール」を列挙する。表示や利便性の要求は除外する。
2. その不変条件を守るのに必要な最小のエンティティ・値オブジェクトの組を集約とし、ルートを決める。まず「ルート＋値オブジェクトだけ」で構成できないか試す。
3. 集約間の関連はオブジェクト参照をやめ、`OrderId` のような型付き ID に置き換える。必要なデータはリポジトリやクエリで別途取得する。
4. 集約をまたぐ更新が必要なユースケースは、ドメインイベント＋リスナー（またはメッセージング）で結果整合に書き換える。ユーザーに見える遅延が許容できるかを業務側と確認する。
5. 同時更新シナリオ（2 人が同じ集約を同時に触るか）を机上で検証し、競合が多そうなら境界をさらに小さくできないか見直す。

## 具体例
Java + Spring + JPA の受注管理システムを作る 8 人チームは、当初 `Order` 集約に顧客情報・全注文明細・出荷指示・請求情報まで `@OneToMany(cascade = ALL)` で抱え込ませていた。キャンペーン期間中、同じ大口顧客の注文を営業と倉庫担当が同時に更新すると `@Version` による楽観ロック競合が頻発し、「保存に失敗しました」が 1 日数十件発生した。テックリード役を置いていなかったチームは Vernon のエッセイを輪読し、真の不変条件を洗い出したところ、「注文合計 = 明細合計」「出荷済み明細は変更不可」だけが 1 トランザクションで守るべきルールで、出荷指示や請求は別の担当者の仕事だと分かった。そこで `Order`（ルート＋明細＋ `Money` 値オブジェクト）、`Shipment`、`Invoice` の 3 集約に分割し、相互参照は `OrderId` に変更、注文確定時に `OrderPlaced` イベントを発行して `Shipment` 側が非同期に出荷指示を作る構成（Spring の `@TransactionalEventListener` 経由）に改めた。競合エラーはほぼ消え、「新しい要素を集約に足すときは守るべき不変条件を PR に書く」がレビュー基準に加わった。

## 注意点と限界
- **経験則であって法律ではない**: 「1 トランザクション 1 集約」も「小さく」も rule of thumb である。UI の都合やレガシー制約でやむを得ず複数集約を 1 トランザクションで更新する場合もあり、Vernon 自身も逸脱には正当化を求めるという立場を取る。
- **結果整合性のコスト**: イベント駆動の集約間連携は、メッセージの重複・順序・失敗時の補償という新しい複雑さを持ち込む。業務が本当に遅延を許容するかの確認を怠ると、技術都合で業務要件を曲げることになる。
- **小さくしすぎる逆振れ**: 真の不変条件が複数エンティティにまたがるのに集約を分割すると、守るべき整合性がアプリケーション層に漏れ、貧血モデルと同じ問題が起きる。基準はあくまでサイズではなく不変条件である。
- **クエリ要件と混同しない**: 一覧や帳票のための読み取りは集約経由である必要はない。読み取りモデル（CQRS の Query 側や専用ビュー）で解決すべき問題を集約の肥大化で解決しようとしない。
- **分散トランザクションの代替ではない**: 集約間の結果整合性はプロセス内イベントでも成立するが、サービスをまたぐ場合は Outbox や Saga などの信頼性の仕組みが別途必要になる。

## 関連する理論
- [エンティティ・値オブジェクト・集約](entity-value-object-aggregate.md) — 4 原則が対象とする集約の定義と原型。
- [不変条件と常に正しいドメインモデル](invariants-always-valid.md) — 原則 1 の「真の不変条件」を集約内で常に成立させる実装技法。
- [結果整合性](../06-distributed-systems/eventual-consistency.md) — 原則 4 の理論的背景。
- [Transactional Outbox パターン](../05-data-and-state/outbox-pattern.md) — 集約の更新とイベント発行を確実に両立させる実装手段。
- [Saga パターン](../06-distributed-systems/saga-pattern.md) — 集約・サービスをまたぐ一連の更新を補償付きで進める方法。
- [楽観ロックと悲観ロック](../05-data-and-state/optimistic-and-pessimistic-locking.md) — 集約単位の同時更新制御。大きな集約が競合を招く仕組みの理解に必要。

## 参考文献・リンク
- DDD Community "Effective Aggregate Design by Vaughn Vernon"（3 部作の目次）: https://www.dddcommunity.org/library/vernon_2011/
- Vaughn Vernon "Effective Aggregate Design Part I: Modeling a Single Aggregate" (PDF): https://www.dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_1.pdf
- Kalele (Vaughn Vernon) "Effective Aggregate Design"（著者サイトでの公開ページ）: https://kalele.io/effective-aggregate-design/
- ArchiLab "Aggregate Design Rules according to Vaughn Vernon's Red Book"（4 原則の整理）: https://www.archi-lab.io/infopages/ddd/aggregate-design-rules-vernon.html
- Microsoft Learn "Designing a microservice domain model"（Aggregate / Aggregate Root パターンと Vernon 論文への参照）: https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/microservice-domain-model
