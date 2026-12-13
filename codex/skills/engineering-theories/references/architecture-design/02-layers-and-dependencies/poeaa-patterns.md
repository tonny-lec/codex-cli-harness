# PoEAA のパターン（Patterns of Enterprise Application Architecture）

> 業務アプリケーションを「プレゼンテーション・ドメイン・データソース」の三層に分け、各層の責務を Service Layer・Repository・Unit of Work・Data Mapper などの名前の付いたパターンで実装せよ——設計の勘所を語彙にして、チームの会話とコードレビューを揃える定石集。

## 概要
PoEAA は Martin Fowler が『Patterns of Enterprise Application Architecture』（2002 年）でまとめた、エンタープライズアプリケーション設計のパターンカタログである。ドメインロジックの組み方（Transaction Script / Domain Model / Table Module）、データベースとオブジェクトの橋渡し（Active Record / Data Mapper / Unit of Work / Identity Map）、Web プレゼンテーション（MVC / Front Controller）など 40 以上のパターンを収録する。単体のフレームワークではなく「名前の付いた解決策の語彙」であり、多くは Spring・Hibernate・JPA など現在のフレームワークの内部構造としてそのまま生きている。本稿では層とオブジェクト・リレーショナルマッピングに関わる代表パターン（Service Layer、Repository、Unit of Work、Data Mapper）を中心に扱う。

## 提唱者と出典
- Martin Fowler（with David Rice, Matthew Foemmel他）: *Patterns of Enterprise Application Architecture*, Addison-Wesley (2002)。
- カタログの要約は martinfowler.com の eaaCatalog にも公開されている。
- Repository パターンは Eric Evans『Domain-Driven Design』(2003) でも集約単位のコレクション抽象として再定義され、PoEAA 版と合わせて広く定着した。
- Unit of Work・Identity Map は ORM 全般（Hibernate、JPA、ActiveRecord）の内部実装の基礎になっている。

## 中核となる考え方
- **Service Layer（サービス層）**: 外部に提供するユースケース単位の操作をまとめる層。トランザクション境界、認可、複数ドメインオブジェクトへの処理の調整をここに置き、プレゼンテーション層とドメイン層を疎結合にする。Spring の `@Service` はこのパターンの直接の実装で、`@Transactional` の境界も通常この層に張る。
- **Repository（リポジトリ）**: ドメインオブジェクトの集合を、あたかもメモリ上のコレクションであるかのように見せる抽象。永続化技術（SQL、テーブル構造）をドメイン層から隠す。Spring Data JPA の `JpaRepository<T, ID>` はこのパターンをインターフェース化し、実装をフレームワークが自動生成する形になっている。
- **Data Mapper（データマッパー）**: ドメインオブジェクトとデータベースの間でデータをやり取りする専用の層で、両者を互いに独立に変更できるようにする。JPA の `EntityManager` とエンティティマッピング（`@Entity`、`@Column`）はこの実装であり、ドメインオブジェクト自身は永続化の知識を持たない。
- **Unit of Work（作業単位）**: 一連のビジネストランザクション中に生じた変更（挿入・更新・削除）を記録し、最後にまとめてコミットする責務を持つ。JPA の `EntityManager`（永続化コンテキスト）は変更検知（dirty checking）と `flush` によってこれを実装しており、明示的な `save()` 呼び出しがなくても変更がフラッシュ時に反映される。
- **Domain Model / Transaction Script との組み合わせ**: PoEAA はドメインロジックの置き方自体は Transaction Script（手続き的に 1 ユースケース 1 メソッド）と Domain Model（オブジェクトに振る舞いを持たせる）の選択を別軸として扱う。Service Layer・Repository・Data Mapper はどちらの選択とも組み合わせられるインフラ層のパターンである。
- **Remote Facade / DTO**: 分散・API 境界を越える呼び出しは粒度の細かいオブジェクトのやり取りを避け、粗粒度のファサードとデータ転送専用オブジェクト（DTO）でまとめる。Spring MVC の `@RestController` が返す JSON 用のレスポンスクラスは DTO の実務上の姿である。

## 設計での使いどころ
### いつ使うか（トリガー）
- Spring や JPA のコードで「なぜこのアノテーションをこの層に付けるのか」を新しいメンバーに説明する必要があるとき。
- コントローラーに直接 SQL やエンティティ操作が書かれ、層の境界が崩れ始めているとき。
- トランザクション境界がどこにあるか曖昧で、複数の Repository 呼び出しの途中で例外が起きたときの挙動を誰も説明できないとき。
- Transaction Script から Domain Model への移行を検討するとき、両者が依存するインフラ層の語彙を揃えたいとき。

### 何が得られるか
- Spring/JPA の各アノテーションと責務が「何パターンの実装か」で説明でき、フレームワークの挙動を魔法ではなく設計原則として理解できる。
- レビューで「これは Service Layer の責務では」「Repository にドメインロジックが漏れている」といった具体的な指摘ができる語彙。
- 層の責務を固定することで、永続化技術（RDB からドキュメント DB へなど）の変更をドメイン層に波及させにくくする設計の指針。

### 使い方の手順
1. ユースケース単位の入口を Service Layer として明示し、トランザクション境界（`@Transactional`）をこの層に一本化する。
2. 永続化アクセスは Repository インターフェースの背後に隠し、コントローラーから `EntityManager` や SQL を直接叩かせない。
3. ドメインオブジェクトに永続化の詳細を持ち込まない。Data Mapper（JPA）はマッピング設定に閉じる。
4. Unit of Work の単位（1 リクエスト = 1 トランザクション = 1 永続化コンテキストが基本形）を明確にし、伝播を変えるときは `@Transactional(propagation = ...)` の意図をコメントで残す。
5. API・外部境界では DTO を明示的に定義し、エンティティをそのままシリアライズして返さない。

## 具体例
8 人チームが担当する受発注システムで、新人 2 人が「コントローラーに `EntityManager` を直接注入して JPQL を書く」コードを 3 週間で 12 箇所に増やしていた。トランザクション範囲がコントローラー外の HTTP フィルタに漏れており、2 つの Repository 呼び出しの間で例外が起きても片方だけコミットされる不具合が本番で 2 件発生した。テックリード役が PoEAA の語彙でレビュー基準を作り、「永続化アクセスは Repository 経由のみ」「トランザクション境界は `@Service` の `@Transactional` に一本化」「エンティティを API レスポンスに直接返さず DTO に詰め替える」の 3 点をチェックリスト化。4 週間で 12 箇所を Spring Data JPA の `OrderRepository extends JpaRepository<Order, Long>` と `OrderService` に置き換え、以後 3 か月間は同種のトランザクション不整合は 0 件だった。

## 注意点と限界
- **名前だけ輸入して中身が伴わないと形骸化する**: `@Repository` を付けているだけで実際はドメインロジックまみれ、`@Service` が薄い委譲層になっている、という「名前先行」はよくある失敗で、レビューで実質を見る必要がある。
- **単純な CRUD 中心のシステムでは過剰になりうる**: 業務ロジックがほぼ画面 1 対 1 の CRUD という規模に、Service Layer・Repository・Data Mapper をフルセットで導入すると間接層が増えるだけで速度を落とす。8 人チームの小規模な社内ツールでは、Spring Data JPA のリポジトリと薄いコントローラーで十分なことが多く、独自の Unit of Work 実装まで手書きする必要はまずない。
- **Unit of Work の暗黙性がバグの温床になる**: JPA の変更検知は「いつ flush されるか」が直感的でなく、遅延ロードやトランザクション境界外でのエンティティ操作（`LazyInitializationException` など）は初学者がはまりやすい。フレームワークの実装詳細（永続化コンテキストのライフサイクル）を理解しないままパターン名だけ知っていても事故る。
- **層を厳密にしすぎると変更が重くなる**: 1 フィールド追加でもエンティティ・DTO・Repository・Service の 4 箇所を触る必要が出て、ボイラープレートが増える。層の粒度は業務の複雑さに応じて調整し、DTO を省いてエンティティを直接返す判断も文脈次第では許容できる。
- **Domain Model か Transaction Script かは別問題**: PoEAA の層パターンを入れたからといってドメインロジックが自動的に整理されるわけではない。ドメインが複雑ならこれらのパターンだけでは足りず、集約設計やドメインイベントなど DDD 側の理論と組み合わせる必要がある。

## 関連する理論
- [Transaction Script vs Domain Model](transaction-script-vs-domain-model.md) — Service Layer が支える「ドメインロジックをどう組むか」の選択軸。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](hexagonal-and-clean-architecture.md) — Repository をポート/アダプタとして一般化した、より広い層分離の考え方。
- [関心の分離](separation-of-concerns.md) — 三層分割そのものが依拠する原則。
- [貧血ドメインモデル](../04-domain-modeling/anemic-domain-model.md) — Service Layer にロジックを寄せすぎるとドメインモデルが貧血化する、という副作用への注意。
- [依存性注入と IoC コンテナ](dependency-injection.md) — Service Layer や Repository を実際に組み立て、注入する仕組み。

## 参考文献・リンク
- Martin Fowler『Patterns of Enterprise Application Architecture』(Addison-Wesley, 2002): https://martinfowler.com/books/eaa.html
- martinfowler.com "Enterprise Application Architecture" カタログ: https://martinfowler.com/eaaCatalog/
- Spring Framework Reference Documentation "Dependencies"（IoC コンテナと Bean の協調の解説）: https://docs.spring.io/spring-framework/reference/core/beans/dependencies.html
