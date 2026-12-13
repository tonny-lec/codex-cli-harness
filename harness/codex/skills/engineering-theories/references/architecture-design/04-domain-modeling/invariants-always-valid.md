# 不変条件と常に正しいドメインモデル（Invariants / Always-Valid Domain Model）

> ドメインオブジェクトは自分の不変条件（常に成立すべき業務ルール）を自ら守り、不正な状態のインスタンスがそもそも存在できないように設計せよ——検証は外側の層の仕事ではなく、モデル自身の定義の一部である、という指針。

## 概要
不変条件（invariant）は、Eric Evans が *Domain-Driven Design* (2003) で集約の設計基準として位置づけた概念で、「データが変化しても常に維持されなければならない一貫性のルール」を指す。これをオブジェクトのライフサイクル全体に徹底したものが「常に正しいドメインモデル（Always-Valid Domain Model）」であり、Jeffrey Palermo らの「検証はコンテキスト依存だからオブジェクトの外に置くべきだ」という立場（not-always-valid）と、Greg Young らの「不正なエンティティが存在できる時点で設計が誤っている」という立場の論争を経て定式化された。近年は Vladimir Khorikov が一連の記事でこの指針を整理し、コンストラクタ・ファクトリ・メソッドで不変条件を守り、外部入力の検証と内部の不変条件保護を区別する実践としてまとめている。

## 提唱者と出典
- Eric Evans: *Domain-Driven-Design* (2003)。集約を「不変条件を維持する整合性境界」とし、生成時の複雑さはファクトリに、生涯を通じた整合性は集約ルートに担わせるとした。
- Greg Young: "Always Valid"（CodeBetter ブログ、元サイトは現在閉鎖）。妥当性には不変条件とクライアント入力検証の 2 種類があると指摘し、「常に正しい」立場を明確化した論争上の代表的な文章。Khorikov の記事群が参照している。
- Vladimir Khorikov: "Always-Valid Domain Model" (2021), "Always-valid vs not-always-valid domain model" (2017), "Validation and DDD" (2016), "Validations vs invariants" (2022) ほか、enterprisecraftsmanship.com / khorikov.org の一連の記事。現在参照しやすい体系的な整理。Jeffrey Palermo の not-always-valid 側の主張への反論を含む。
- Bertrand Meyer: *Object-Oriented Software Construction* (1988) の契約による設計。クラス不変条件（class invariant）という概念の源流。

## 中核となる考え方
- **不変条件はクラスの定義そのもの**: 不変条件とは「そのクラスがそのクラスであるための条件」である。Khorikov は「角のないユニコーンは馬であってユニコーンではない」と表現した。3 辺でない三角形が三角形でないのと同様、注文合計が明細合計と食い違う `Order` は、もはやモデルが意図した `Order` ではない。
- **不正なインスタンスを作らせない**: 検証済みかどうかをフラグ（`isValid`）や外部のバリデータで管理するのではなく、コンストラクタ／ファクトリが不変条件を満たさない生成を拒否し、状態を変えるメソッドが遷移のたびに不変条件を守る。これにより「このオブジェクトは検証済みか?」という問いがコードベースから消える。
- **入力検証と不変条件保護は別物（だがルールは同じ）**: 外部からの入力（フォーム、API リクエスト）が不正なのは日常の出来事であり、Result 型やエラー一覧で丁寧に返す。一方、ドメインモデル内部で不変条件が破れるのは例外的事態であり、即座に例外を投げて処理を止める（fail fast）。同じ業務ルールが、境界の外では「検証」、内では「不変条件」として現れる。
- **コンテキスト依存性への回答**: not-always-valid 派は「検証は操作の文脈に依存する（下書きでは許される状態が確定時には許されない）」と主張した。always-valid 派の回答は、文脈の違いはモデルの型で表現せよ、である。下書きと確定済み注文は不変条件が異なる別の型（`DraftOrder` と `PlacedOrder`）にすれば、両方が常に正しくいられる。
- **Execute / CanExecute パターン**: 操作できるかの判定（`canCancel()`）と操作（`cancel()`）を分けて公開すると、UI は事前に可否を尋ねられ、ドメインは実行時に再チェックして不変条件を守れる。判定知識をドメインに残したまま、丁寧なエラー表示と防御を両立できる。
- **型システムを味方にする**: 「null かもしれない」「未検証かもしれない」を型で排除する（値オブジェクト、Optional、ファクトリのみ公開）ほど、不変条件はコンパイル時保証に近づく。プリミティブのまま持ち回る文字列や数値は、検証をすり抜ける穴になる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「保存前に必ず `validate()` を呼ぶこと」のような口約束の規約があり、呼び忘れによる不正データ混入が起きたとき。
- 同じ検証ロジックがコントローラ・サービス・バッチに重複していて、修正漏れで挙動が食い違ったとき。
- DB に不正なデータ（負の数量、遷移不可能な状態の組み合わせ）が見つかり、原因箇所を特定できなかったとき。
- 新しいエンティティ・値オブジェクトを設計するとき、コンストラクタと setter の公開範囲を決める場面。

### 何が得られるか
- 「このオブジェクトは正しいか?」を確認するコードの消滅と、防御的プログラミングの削減。
- 業務ルールの一元化（DRY）。ルール変更時の修正箇所が 1 か所になる。
- 不正データの混入経路の遮断と、バグの早期検出（不変条件違反は発生箇所で例外になる）。
- 「どこまでが入力検証で、どこからが不変条件か」という設計会話の共通語彙。

### 使い方の手順
1. エンティティ・値オブジェクトごとに不変条件を文章で列挙する（「数量は 1 以上」「確定後は明細変更不可」「合計 = 明細合計」）。集約の境界決定と同時に行うとよい。
2. デフォルトコンストラクタと public setter を廃止し、不変条件を検査するコンストラクタまたは静的ファクトリ（`Order.place(...)`）だけを公開する。
3. 状態遷移はメソッドに閉じ、各メソッドの末尾で不変条件が保たれることを保証する。違反は例外（`IllegalStateException` など）で即座に失敗させる。
4. 境界（コントローラ、アプリケーションサービス）では DTO を受け取り、入力検証の失敗は Result／エラー一覧としてユーザーに返す。検証を通った値だけでドメインオブジェクトを生成する。
5. UI の事前判定が必要な操作には CanExecute 相当のメソッドを用意し、判定ロジックの重複を防ぐ。
6. ArchUnit やコードレビューで「ドメイン層に public setter を作らない」「エンティティを new で直接生成しない」を検査する。

## 具体例
Java + Spring の受注管理システムを作る 8 人チームでは、`Order` に Bean Validation の `@NotNull` を付け、サービス層で `validator.validate(order)` を呼ぶ規約だったが、夜間バッチの取込処理だけ呼び忘れており、数量 0 の明細を持つ注文が数百件 DB に混入した。復旧後、チームは always-valid の方針に切り替えた。`OrderLine` のコンストラクタは数量が 1 未満なら `IllegalArgumentException` を投げ、`Order` は `Order.place(CustomerId, List<OrderLine>)` ファクトリのみ公開、確定後の明細変更は `IllegalStateException` で拒否する。JPA 用のデフォルトコンストラクタは `protected` にし、REST 層では `OrderRequest` DTO を Bean Validation で検証してエラーは 400 応答で返し、検証を通った値だけで `Order.place` を呼ぶ。画面のキャンセルボタン制御には `order.canCancel()` を使い、`cancel()` 内でも同条件を再検査する。以後「不正な注文がメモリ上に存在しうるか」という観点がレビュー基準になり、バッチと API で検証の食い違いが起きなくなった。

## 注意点と限界
- **例外の乱用と混同**: 外部入力の不備まで例外で扱うと、正常系の一部である入力ミスがログを埋め、制御フローが例外だらけになる。境界での検証（Result で返す）と内部の不変条件（例外で止める）の区別が本質であり、「全部例外」も「全部 Result」も誤りである。
- **ORM・シリアライザとの摩擦**: JPA や Jackson はデフォルトコンストラクタや setter を要求しがちで、素朴に従うと穴が開く。protected コンストラクタ、フィールドアクセス、専用の永続化モデルなどで折り合いを付けるコストは払う必要がある。
- **歴史データ・ルール変更の問題**: 不変条件を厳しくした後、旧ルール時代のデータがロードできなくなることがある。not-always-valid 派が指摘したこの問題には、マイグレーション、バージョン付きの型、緩い読み取り専用モデルなどで対処する設計判断が別途要る。
- **集約の外の整合性には無力**: always-valid が守れるのは単一集約内の不変条件までである。集約や サービスをまたぐルールは結果整合性やプロセスとして別途設計する必要があり、何でもコンストラクタに詰めれば解決するわけではない。
- **過剰適用**: 単純な CRUD やレポート用の読み取りモデルにまで厳格な不変条件保護を適用すると、コストが利益を上回る。守る価値のある業務ルールがある場所に集中投資する。

## 関連する理論
- [エンティティ・値オブジェクト・集約](entity-value-object-aggregate.md) — 不変条件を守る主体となる構成要素。値オブジェクトの不変性は always-valid の最小単位。
- [集約設計の 4 原則](aggregate-design-rules.md) — 「真の不変条件」を単位に集約境界を引く。always-valid が守る範囲を決める。
- [貧血ドメインモデル](anemic-domain-model.md) — 検証がモデルの外に散在する典型的な帰結。always-valid はその処方箋。
- [契約による設計](../../requirements-engineering/05-specification/design-by-contract.md) — クラス不変条件・事前条件・事後条件という概念の源流。
- [Tell, Don't Ask](../03-interface-design/tell-dont-ask.md) — 状態を尋ねて外で判断せず、オブジェクトに操作を指示することで不変条件保護が成立する。
- [結果整合性](../06-distributed-systems/eventual-consistency.md) — 集約の外に出たルールの整合性を扱う枠組み。

## 参考文献・リンク
- Vladimir Khorikov "Always-Valid Domain Model": https://enterprisecraftsmanship.com/posts/always-valid-domain-model/
- Vladimir Khorikov "Always-valid vs not-always-valid domain model": https://enterprisecraftsmanship.com/posts/always-valid-vs-not-always-valid-domain-model/
- Vladimir Khorikov "Validation and DDD": https://enterprisecraftsmanship.com/posts/validation-and-ddd/
- Vladimir Khorikov "Validations vs invariants": https://khorikov.org/posts/2022-06-06-validation-vs-invariants/
- Microsoft Learn "Designing a microservice domain model"（エンティティのメソッドが不変条件とルールを担うという指針）: https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/microservice-domain-model
