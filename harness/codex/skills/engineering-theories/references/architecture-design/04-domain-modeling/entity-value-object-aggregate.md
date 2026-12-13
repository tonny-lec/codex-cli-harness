# エンティティ・値オブジェクト・集約（Entity / Value Object / Aggregate）

> ドメインの対象物を「同一性で追うもの（エンティティ）」「属性値そのもの（値オブジェクト）」「変更と整合性の単位（集約）」に分類することで、モデルの表現力と整合性の境界を同時に設計する、DDD の基本構成要素。

## 概要
エンティティ・値オブジェクト・集約は、Eric Evans が 2003 年の *Domain-Driven Design: Tackling Complexity in the Heart of Software* の第 II 部「モデル駆動設計の構成要素」（第 5〜6 章）で体系化した、ドメインモデルの基本構成要素（building blocks）である。ドメインに登場するオブジェクトを、時間を通じた同一性が本質のエンティティと、属性の組み合わせだけで定まる値オブジェクトに区別し、さらに整合性を保ちながら一体で変更すべきオブジェクト群を集約としてまとめ、その入口を集約ルートに限定する。この三分類は、O/R マッピングやトランザクション境界の設計、equals/hashCode の実装方針といった実装判断に直接つながるため、DDD の戦術的設計の中で最も広く使われている語彙である。

## 提唱者と出典
- Eric Evans: *Domain-Driven Design: Tackling Complexity in the Heart of Software* (Addison-Wesley, 2003)。第 5 章で Entity と Value Object、第 6 章で Aggregate・Factory・Repository を定義。
- Martin Fowler: bliki "EvansClassification" (2005)。Evans の Entity / Value Object / Service の分類を解説し、DB のエンティティや SOA のサービスと用語が混同されやすい点を注意。
- Martin Fowler: bliki "ValueObject" (2016 改訂) と "DDD_Aggregate" (2013)。値オブジェクトの不変性とエイリアシングバグ、集約が「データ変更のために一体として扱うオブジェクトのまとまり」であることを解説。
- Vaughn Vernon: *Implementing Domain-Driven Design* (2013)。実装面からの詳細化（集約設計は [集約設計の 4 原則](aggregate-design-rules.md) を参照）。

## 中核となる考え方
- **エンティティ = 同一性と連続性**: 顧客、注文、口座のように、属性が変わっても「同じもの」として追跡し続けたい対象。同一性は ID で表し、等価性は ID で判定する。ライフサイクル（生成〜変更〜削除）を持ち、その間の状態遷移がモデリングの中心になる。
- **値オブジェクト = 属性がすべて**: 金額、住所、期間のように、「どれであるか」ではなく「何であるか」だけが問題になる対象。属性が同じなら等しい。不変（immutable）にすべきであり、変更したいときは新しいインスタンスで置き換える。Fowler は可変にすると共有参照を通じた意図しない書き換え（エイリアシングバグ）が起きることを示した。
- **同じ概念でもコンテキストで分類が変わる**: EC サイトでは住所は顧客プロファイルの属性（値オブジェクト）だが、電力会社では請求先として同一性を持つエンティティになりうる。分類は普遍的な性質ではなく、その境界づけられたコンテキストでの関心で決まる。
- **集約 = 変更と整合性の単位**: 集約は「データ変更のために一体として扱うオブジェクトのまとまり」であり、注文と注文明細のように、不変条件（合計金額の整合など）を一緒に守るべきオブジェクト群をひとつの境界に入れる。ロードも保存も集約単位で行い、トランザクション境界を集約に揃える。
- **集約ルートが唯一の入口**: 集約には必ずルートとなるエンティティがあり、外部からの参照とすべての変更はルートを経由する。子エンティティや値オブジェクトを外から直接操作させないことで、ルートが集約全体の不変条件を保証できる。
- **プリミティブ型の置き換え**: 電話番号を String、金額を BigDecimal のまま扱う代わりに専用の値オブジェクトを作ると、検証と演算がその型に集まり、引数の取り違えもコンパイル時に防げる。値オブジェクトはリッチなドメインモデルへの最も費用対効果の高い一歩である。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しいドメインモデルやテーブル設計を始めるとき。クラス図の各ボックスに「これは ID で追うのか、値で十分か」を問う。
- equals/hashCode の実装方針、JPA の `@Embeddable` と `@Entity` の使い分け、DB の主キー設計で迷ったとき。
- 巨大なオブジェクトグラフを丸ごとロード・保存していて、性能問題やロック競合が起きているとき（集約境界の見直し）。
- 金額・数量・期間などのプリミティブ型の扱いを誤るバグ（通貨の混在、単位の取り違え）が続いたとき。

### 何が得られるか
- 「同一性が要るか」「一緒に変更すべきか」という 2 つの問いに基づく、モデル分割の判断基準。
- 不変な値オブジェクトによる、副作用とエイリアシングバグの排除、およびテスト容易性。
- 集約境界とトランザクション境界の一致による、整合性保証の範囲の明確化。
- リポジトリを集約ルート単位に限定できることによる、永続化層の単純化。

### 使い方の手順
1. ドメインの名詞を洗い出し、それぞれについて「属性がすべて変わっても同じものとして追跡するか」を問う。Yes ならエンティティ、No なら値オブジェクト候補。
2. 値オブジェクトは不変に実装する（final フィールド、setter なし、等価性は全属性で判定。Java なら record が適する）。
3. 「一緒に変更しないと整合性が壊れる」オブジェクト群を特定し、集約としてまとめ、ルートを決める。トランザクションで守るべき不変条件が判断基準になる。
4. 集約間の参照は、オブジェクト参照ではなくルートの ID で持たせ、リポジトリは集約ルートにだけ用意する。
5. 分類はコンテキストごとに見直す。別のコンテキストでは同じ概念が別の分類になってよい。

## 具体例
Java + Spring + JPA で受注管理システムを作る 8 人チームでは、当初 `Order`、`OrderLine`、`Customer`、金額はすべて `BigDecimal`、住所は `String` 5 本で表現され、`Order` から `Customer` へ JPA の双方向関連が張られていた。あるとき送料計算で税抜額と税込額の `BigDecimal` を取り違えるバグが出たのを機に、チームは Evans の分類で見直しを行った。金額は `record Money(BigDecimal amount, Currency currency)`（加算時に通貨不一致なら例外）、住所は `@Embeddable` な `Address` 値オブジェクトにし、注文と注文明細は「明細合計と注文合計の一致」という不変条件を共有するため `Order` をルートとする集約にまとめ、`OrderLine` の追加・削除は `Order#addLine`/`removeLine` 経由に限定した。`Customer` は別集約とし、`Order` には `CustomerId` だけを持たせて双方向関連を廃止した。リポジトリは `OrderRepository` と `CustomerRepository` の 2 つに整理され、レビューでは「新しいクラスはエンティティか値か、どの集約に属するか」を最初に確認する習慣が定着した。

## 注意点と限界
- **分類に正解を求めすぎない**: Fowler が注意する通り、この分類は厳密に定義しきれない面があり、DB の「エンティティ」や SOA の「サービス」と用語も衝突する。議論するときは Evans の定義を共有した上で、コンテキスト内での役に立つかどうかで決める。
- **エンティティ偏重**: JPA の `@Entity` を機械的に付けていくと、すべてが同一性を持つエンティティになり、値オブジェクトの利点（不変性、等価性、検証の集約）を失う。「本当に ID で追う必要があるか」を毎回問う必要がある。
- **集約の肥大化**: 関連するものを全部ひとつの集約に入れると、ロードが重くなり、ロック競合と同時更新の失敗が増える。集約は「トランザクションで守るべき不変条件」の単位であって「関連の単位」ではない。大きくなりすぎたら [集約設計の 4 原則](aggregate-design-rules.md) に従って小さくする。
- **値オブジェクトの ORM コスト**: リレーショナル DB と JPA では値オブジェクトの扱い（`@Embeddable`、コレクションのマッピング）に手間がかかる場面があり、ドキュメント DB の方が素直に表現できることもある。実装コストと表現力のトレードオフを認識しておく。
- **単純な領域では過剰**: CRUD 中心のコンテキストでは、この三分類を厳密に適用するより素朴なデータモデルで十分なことがある。コンテキストごとに適用の濃淡を付ける。

## 関連する理論
- [集約設計の 4 原則](aggregate-design-rules.md) — 集約をどう小さく保ち、集約間をどうつなぐかの実践指針。
- [不変条件と常に正しいドメインモデル](invariants-always-valid.md) — 集約境界を決める基準である不変条件を、常に成立させる実装技法。
- [貧血ドメインモデル](anemic-domain-model.md) — エンティティ・値オブジェクトに振る舞いがない状態への警告。
- [境界づけられたコンテキスト](../../requirements-engineering/04-analysis/bounded-context.md) — 同じ概念の分類（エンティティか値か）が変わる単位。
- [ユビキタス言語](../../requirements-engineering/04-analysis/ubiquitous-language.md) — クラス名・メソッド名が業務の言葉と一致しているかの判定基準。
- [楽観ロックと悲観ロック](../05-data-and-state/optimistic-and-pessimistic-locking.md) — 集約単位の同時更新制御の実装手段。

## 参考文献・リンク
- Martin Fowler "EvansClassification": https://martinfowler.com/bliki/EvansClassification.html
- Martin Fowler "DDD_Aggregate": https://martinfowler.com/bliki/DDD_Aggregate.html
- Martin Fowler "ValueObject": https://martinfowler.com/bliki/ValueObject.html
- Microsoft Learn "Designing a microservice domain model"（Entity / Value Object / Aggregate パターンの解説）: https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/microservice-domain-model
- Eric Evans *Domain-Driven Design* (Addison-Wesley, 2003): https://www.informit.com/store/domain-driven-design-tackling-complexity-in-the-heart-9780321125217
