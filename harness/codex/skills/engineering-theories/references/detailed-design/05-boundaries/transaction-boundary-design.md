# トランザクション境界の設計（Transaction Boundary Design）

> トランザクションはユースケース 1 つに対して 1 つ、更新は集約 1 つに対応させる——境界を広げればロックが長引き、狭めれば整合性が崩れる、という業務システムの基本設計判断。

## 概要
トランザクション境界の設計は「どこで `BEGIN` し、どこで `COMMIT` するか」という単純な問いに見えて、実際には整合性の範囲、ロックの持続時間、外部呼び出しの扱いという 3 つの関心事が絡み合う設計判断である。Martin Fowler は『Patterns of Enterprise Application Architecture』で Unit of Work パターンとして、ビジネストランザクションの間に変更対象のオブジェクトを集め、まとめて書き出す仕組みを整理した。Eric Evans はドメイン駆動設計の中で「集約 = トランザクション整合性の境界」という原則を示し、1 回のトランザクションで更新してよいのは 1 つの集約に限るべきだとした。Java 業務システムでは Spring の `@Transactional` がこの境界を宣言的に表現する標準手段であり、その伝播属性・ロールバック規則・プロキシによる制約を正確に理解しないと、意図しない境界が生まれる。

## 提唱者と出典
- Martin Fowler『Patterns of Enterprise Application Architecture』(Addison-Wesley, 2002)。Unit of Work パターン。
- Eric Evans『Domain-Driven Design』(Addison-Wesley, 2003)。集約（Aggregate）をトランザクション整合性の単位として扱う考え方。
- Spring Framework 公式リファレンス "Using @Transactional"、"Transaction Propagation"（URL は参考文献欄）。

## 中核となる考え方
- **トランザクションはユースケース単位で 1 つ**: アプリケーションサービス（ユースケースを表すメソッド）の入り口で開始し、出口でコミットする。複数のリポジトリ呼び出しをまたいでも、1 つのユースケースは 1 トランザクションで完結させる。
- **更新は集約 1 つに対応させる**: Evans の原則に従い、1 回のトランザクションで整合性を保証する範囲は 1 つの集約に限るのが原則。複数の集約を同一トランザクションで更新したくなったら、それらが本当に 1 つの整合性単位かを疑う。
- **外部呼び出しをトランザクション内に含めない**: 外部 API 呼び出しやメール送信はロールバックできない副作用である。DB トランザクションの中で行うと、失敗しても外部への影響は取り消せず、逆に呼び出しの遅延がロック保持時間を延ばして DB を圧迫する。
- **Spring の既定のロールバック規則**: `@Transactional` は既定で `RuntimeException` と `Error` ではロールバックし、checked な `Exception` ではロールバックしない。Spring 6.2 以降は `rollbackOn = ALL_EXCEPTIONS` で変更できるが、既定を知らずに「勝手にコミットされた」という事故が起きやすい。
- **プロキシによる自己呼び出しの罠**: デフォルトのプロキシベース `@Transactional` は外部からプロキシ経由で呼ばれたメソッドにしか適用されない。同一クラス内で `this.method()` と呼ぶ自己呼び出しは、プロキシを経由しないため効かない。
- **伝播属性は境界の作り方の選択**: `REQUIRED`（既定、あれば参加、なければ新規作成）、`REQUIRES_NEW`（常に独立した新規トランザクション）、`NESTED`（セーブポイントによる部分ロールバック）、`MANDATORY`（既存必須）、`SUPPORTS`（あれば参加）、`NOT_SUPPORTED`（非トランザクションで実行し既存は一時停止）、`NEVER`（既存があれば例外）の 7 種類があり、それぞれ境界の作り方を変える。

## 設計での使いどころ
### いつ使うか（トリガー）
- アプリケーションサービス（ユースケースの実装クラス）を新規に書くとき、複数のリポジトリ呼び出しを含むメソッドを設計するとき。
- 「監査ログは失敗しても残したい」という要望が出て、`REQUIRES_NEW` や `NESTED` の使用を検討するとき。
- checked 例外を投げるメソッドが `@Transactional` の中にあり、ロールバックされるべきか判断に迷うとき。
- 同一クラス内のメソッドから `@Transactional` メソッドを呼ぶコードをレビューし、実際に開始されているか確認したいとき。

### 何が得られるか
- 「このトランザクションはどのユースケース・どの集約に対応しているか」をレビューで問う語彙。
- ロールバック規則と伝播属性を正確に理解していることで、「本番でだけロールバックされない」という調査困難な障害を防げる。
- `@Transactional` をどの層に付け、どの層には付けないかという、レイヤー設計上の一貫した方針。

### 使い方の手順
1. ユースケースを実装するアプリケーションサービスのメソッドに `@Transactional` を付ける。リポジトリやドメインオブジェクトには付けない。
2. そのユースケースが更新する集約が 1 つに収まっているかを確認する。複数集約にまたがるなら、結果整合性（ドメインイベントや Outbox）で足りるかを検討する。
3. 外部 API 呼び出しやメール送信をトランザクションの外へ追い出す。DB 更新確定後に実行するか、Outbox パターンで非同期化する。
4. ロールバックさせたい失敗は `RuntimeException` の階層で表現し、既定のロールバック規則と整合させる。
5. `REQUIRES_NEW` や `readOnly = true` を使う箇所は、そうすべき理由をコメントに残す。
6. 同一クラス内の自己呼び出しで `@Transactional` を期待している箇所がないか確認し、あれば別クラスに切り出す。

## 具体例
8 人チームの Java + Spring Boot の受注管理システムで、注文確定処理の `OrderService#confirmOrder` が `@Transactional` で「在庫引当」「注文確定」「確定メールの送信」を一つのメソッドにまとめていた。ある日、メール送信 API が数秒遅延する障害が起き、DB コネクションプールが確定処理待ちで枯渇し、無関係な注文照会まで巻き込んで停止する事態になった。原因は、外部呼び出しであるメール送信をトランザクション境界の内側に含めていたため、DB のロックとコネクションがメール送信の完了まで保持され続けていたことだった。さらに調査の過程で、同じクラス内から `this.applyDiscount(order)` という形で自己呼び出しされていた `@Transactional` 付きメソッドが実際にはトランザクションに参加しておらず、割引適用の失敗が注文確定のロールバックに巻き込まれない不具合が過去に 1 件あったことも分かった。修正として、メール送信をトランザクションの外に出して非同期キューに積む形に変更し、`applyDiscount` は別コンポーネントに切り出してプロキシ経由で呼ばれるようにした。これにより確定処理のトランザクションは在庫引当と注文確定という 1 集約分に近い範囲に収まり、メール送信の遅延がコネクションプールを圧迫することもなくなった。

## 注意点と限界
- **境界を広げすぎる害**: 複数の集約やリモート呼び出しを 1 つのトランザクションに詰め込むと、ロック保持時間が延び、DB コネクションが枯渇しやすくなる。無関係な処理まで巻き込んで停止する障害の典型的な原因になる。
- **境界を狭めすぎる害**: 1 つのユースケースを複数の小さなトランザクションに分割すると、途中で失敗したとき一部だけ更新された不整合な状態が残る。`REQUIRES_NEW` の濫用は特にこの害を生みやすい。
- **checked 例外とロールバックの誤解**: 既定では checked `Exception` はロールバックされない。知らずに失敗を表現すると「例外は出たのにデータは更新されたまま」という気づきにくい不具合になる。
- **8 人チームでの過剰適用**: あらゆるメソッドに `readOnly = true` や独自の伝播属性を機械的に付けて回るのは保守性を下げる。既定の `REQUIRED` で足りる場面が大半で、特別な属性は理由を説明できるときだけ使う。
- **分散トランザクションの代替にはならない**: 複数サービス・複数 DB にまたがる整合性は `@Transactional` では解決できず、Saga や Outbox による結果整合性の設計に切り替える必要がある。

## 関連する理論
- [PoEAA のパターン群](../../architecture-design/02-layers-and-dependencies/poeaa-patterns.md) — Unit of Work を含む Fowler のエンタープライズパターン全体の文脈。
- [集約設計の原則](../../architecture-design/04-domain-modeling/aggregate-design-rules.md) — 「更新は集約 1 つに対応させる」という本設計の裏付けとなるドメインモデリング側の原則。
- [トランザクション分離レベル](../../basic-design/04-batch-and-transaction/transaction-isolation-levels.md) — 境界の中で他のトランザクションとどこまで干渉するかという、境界の「太さ」に関わる基本設計。
- [Outbox パターン](../../architecture-design/05-data-and-state/outbox-pattern.md) — トランザクション内に含めるべきでない外部通知を結果整合性で安全に行うための補完パターン。
- [例外設計](../../architecture-design/03-interface-design/exception-design.md) — ロールバック規則と直結する、チェック例外と非チェック例外の使い分け方針。

## 参考文献・リンク
- Martin Fowler『Patterns of Enterprise Application Architecture』(Addison-Wesley, 2002)
- Martin Fowler "Unit of Work": https://martinfowler.com/eaaCatalog/unitOfWork.html
- Eric Evans『Domain-Driven Design』(Addison-Wesley, 2003)
- Spring Framework Reference "Using @Transactional": https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html
- Spring Framework Reference "Transaction Propagation": https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-propagation.html
