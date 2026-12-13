# N+1 問題（N+1 Query Problem）

> 一覧を 1 回のクエリで取得した後、各行の関連データを 1 行ずつ N 回のクエリで取りに行ってしまい、1 回で済むはずの読み取りが N+1 回の往復に膨らむ、ORM 利用時の代表的な性能アンチパターン。

## 概要
N+1 問題は、ORM（JPA/Hibernate、ActiveRecord など）の遅延ロード（Lazy Load）機構が引き起こす典型的な性能問題である。親エンティティの一覧を 1 クエリで取得（1）した後、ループ内で各親の関連エンティティへアクセスするたびに追加クエリが発行され（N）、合計 N+1 回の DB 往復が発生する。個々のクエリは高速なためスロークエリログには現れず、監視をすり抜けて本番のレイテンシと DB 負荷を悪化させる点が厄介である。遅延ロード自体は Fowler の *Patterns of Enterprise Application Architecture*（2002）に載る正当なパターンだが、必要な関連が事前に分かっている場面で使うと読み取りが増幅する。JPA/Hibernate では fetch join、バッチフェッチ（@BatchSize）、Entity Graph が標準的な対策として整備されている。

## 提唱者と出典
- 特定の提唱者を持つ「理論」ではなく、ORM コミュニティで広く共有されてきたアンチパターンの通称。遅延ロードパターン自体の出典は Martin Fowler, *Patterns of Enterprise Application Architecture* (2002) の "Lazy Load"。
- Vlad Mihalcea（Hibernate 開発者）: "N+1 query problem with JPA and Hibernate"。問題の機構と検出・解決策を体系的に解説した代表的記事。
- Hibernate ORM User Guide 第 12 章 "Fetching"。lazy/eager、fetch join、バッチフェッチ、Jakarta Persistence Entity Graph の公式解説。

## 中核となる考え方
- **読み取り増幅の構造**: `SELECT * FROM order`（1 回）の後、`order.getCustomer().getName()` のたびに `SELECT * FROM customer WHERE id = ?` が走る（N 回）。100 件の一覧なら 101 クエリ。ページングやネストした関連があると乗算的に増える。
- **1 本ずつは速いから気づけない**: 各クエリは数ミリ秒で完了するため、スロークエリ監視には引っかからない。症状は「一覧画面だけ遅い」「DB の同種クエリ実行回数が異常に多い」として現れる。検出には SQL ログ（Hibernate の `show_sql` や datasource-proxy）、APM のクエリ回数メトリクス、テストでのクエリ数アサーションが要る。
- **eager にすれば直るわけではない**: JPA では `@ManyToOne`/`@OneToOne` のデフォルトが EAGER だが、EAGER は「常に一緒に取る」という宣言であり、JPQL クエリ経由では逆に余計な追加クエリを生むことがある。基本方針は「マッピングはすべて LAZY にし、必要なクエリごとに取得方法を明示する」である。
- **fetch join**: JPQL の `SELECT o FROM Order o JOIN FETCH o.customer` のように、必要な関連を 1 本の JOIN で同時取得する。ユースケースごとに必要な関連が分かっている場合の第一選択。
- **バッチフェッチ**: `@BatchSize(size = 50)` や `default_batch_fetch_size` により、遅延ロードを 1 件ずつではなく `WHERE id IN (?, ?, ...)` でまとめて発行する。N+1 を N/バッチサイズ+1 に減らす緩和策で、コードを変えずに効く。
- **Entity Graph**: Jakarta Persistence の `@EntityGraph` で「このクエリではどの関連まで取得するか」を宣言的に指定する。同じエンティティをユースケースごとに違う深さで取得できる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 一覧系 API・画面のレイテンシが件数に比例して伸びる、DB の QPS が画面 PV に対して不自然に多い、という症状が出たとき。
- ORM を採用したプロジェクトで、レビュー時に「ループ内で関連エンティティに触るコード」を見つけたとき。
- 性能テストや本番導入前に、読み取り増幅の有無を検査項目として組み込みたいとき。
- DTO 変換やシリアライズ（JSON 化）で意図せず遅延ロードが連鎖している疑いがあるとき。

### 何が得られるか
- クエリ回数という測定可能な指標に基づく、一覧系機能の性能改善（往復回数の桁が変わる）。
- 「マッピングは LAZY、取得はクエリで明示」という、チームで共有できるフェッチ戦略の規約。
- クエリ数アサーションによる、性能退行の自動検出（機能テストと同じ枠組みで性能特性を守れる）。
- キャッシュやハードウェア増強でごまかす前に、まず読み取り自体を減らすという改善順序。

### 使い方の手順
1. 開発環境で SQL ログまたは datasource-proxy を有効にし、代表的な一覧処理のクエリ回数を数える。
2. `@ManyToOne`/`@OneToOne` を含む全関連を `FetchType.LAZY` に統一し、EAGER 依存のコードを洗い出す。
3. ユースケースごとに必要な関連を特定し、fetch join または Entity Graph で 1〜2 本のクエリに寄せる。コレクションを複数 fetch join すると結果が直積で膨らむため、その場合はバッチフェッチに切り替える。
4. 一覧 + ページングでは、コレクションの fetch join がメモリ上ページングを引き起こすため、ID を先に取ってから IN で本体を取る 2 段構えなどを検討する。
5. 重要な処理に「このメソッドはクエリ N 本以内」というテスト（Hibernate Statistics や datasource-proxy のカウンタ）を書き、CI で退行を検出する。
6. レビューチェックリストに「ループ内の関連アクセス」「新規クエリのフェッチ指定」を追加する。

## 具体例
Java + Spring Boot + JPA の受注管理システムを開発する 8 人チームで、注文一覧 API が本番で 3 秒かかるという苦情が出た。実装は `orderRepository.findAll()` の後、DTO 変換で `order.getCustomer().getName()` と `order.getItems().size()` を呼んでおり、注文 200 件に対しクエリが 401 本発行されていた。レビュー基準がなかったため、誰もクエリ回数を見ていなかった。調査したメンバーは、リポジトリに `@Query("SELECT o FROM Order o JOIN FETCH o.customer WHERE o.status = :status")` を追加して顧客を同時取得し、明細は `spring.jpa.properties.hibernate.default_batch_fetch_size=100` でバッチフェッチ化して、クエリを 4 本・応答を 120 ミリ秒に短縮した。さらに datasource-proxy を使い「一覧 API はクエリ 10 本以内」を検証するテストを追加し、フェッチ戦略の規約（マッピングは LAZY、取得はクエリごとに明示）を CONTRIBUTING.md に明文化した。

## 注意点と限界
- **fetch join の乱用は別の問題を生む**: 複数のコレクションを 1 クエリで fetch join すると結果セットが直積で爆発する。また常に全関連を取る「何でも JOIN」は、今度は 1 本の重いクエリと不要なデータ転送を生む。ユースケースごとの適量が原則である。
- **ページングとの相性**: コレクションの fetch join とページングを併用すると、Hibernate は全件をメモリに読んでからページングする。件数の多い一覧では設計を分ける必要がある。
- **N+1 は ORM 固有ではない**: マイクロサービス間で「一覧 API の後に詳細 API を N 回呼ぶ」形でも同じ増幅が起きる。対策も同型で、バルク取得 API や集約エンドポイントを用意する。
- **早すぎる最適化への注意**: 呼び出し頻度が低く件数も少ない処理まで一律に fetch join 化すると、コードが複雑になるだけで効果がない。測定（クエリ回数・レイテンシ）に基づいて直す箇所を選ぶ。
- **二次キャッシュでは解決しない場合がある**: クエリキャッシュはエンティティ ID しか持たないため、エンティティ本体が二次キャッシュにないと結局 N 本の追加クエリが走る。キャッシュは N+1 の代替策ではなく別の道具である。

## 関連する理論
- [キャッシュの階層と無効化](caching-and-invalidation.md) — 読み取り負荷対策の隣接手段。ただし N+1 はキャッシュで隠す前にクエリ設計で直すのが先。
- [アムダールの法則](amdahls-law.md) — 一覧処理の時間の大半が DB 往復なら、そこを直す効果が最も大きいことを式で示せる。
- [リトルの法則と待ち行列理論](littles-law-and-queueing.md) — クエリ回数の増幅が DB コネクションプールの滞在数をどう押し上げるかを見積もれる。
- [遅延ロードを含むドメインロジックパターン（Transaction Script と Domain Model の使い分け）](../02-layers-and-dependencies/transaction-script-vs-domain-model.md) — ORM とドメインモデルの採用判断の文脈。
- [分散コンピューティングの 8 つの誤信](../06-distributed-systems/fallacies-of-distributed-computing.md) — 「往復はタダではない」という前提の一般形。サービス間 N+1 にも通じる。

## 参考文献・リンク
- Vlad Mihalcea "N+1 query problem with JPA and Hibernate": https://vladmihalcea.com/n-plus-1-query-problem/
- Vlad Mihalcea "A beginner's guide to Hibernate fetching strategies": https://vladmihalcea.com/hibernate-facts-the-importance-of-fetch-strategy/
- Hibernate ORM User Guide（第 12 章 Fetching）: https://docs.hibernate.org/orm/6.6/userguide/html_single/Hibernate_User_Guide.html
- Martin Fowler "Lazy Load"（PoEAA パターンカタログ）: https://martinfowler.com/eaaCatalog/lazyLoad.html
