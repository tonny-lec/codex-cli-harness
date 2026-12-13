# 代数的データ型とデータ指向プログラミング（Algebraic Data Types / Data-Oriented Programming in Java）

> 直積（record）と直和（sealed interface）で「取りうる状態だけ」を型として表し、switch の網羅性チェックにコンパイラを使って分岐漏れを実行前に検出させる、という Java 17〜21 時代のモデリング手法。

## 概要
代数的データ型（Algebraic Data Type, ADT）は、複数のフィールドをすべて同時に持つ「直積型（product type）」と、複数の選択肢のうちどれか一つだけを表す「直和型（sum type）」の組み合わせで値の取りうる形を定義する、関数型言語で古くから使われてきた考え方である。Java は Java 16 で record（直積型、JEP 395）、Java 17 で sealed classes / interfaces（直和型、JEP 409）、Java 21 で pattern matching for switch（JEP 441）を導入したことで、この考え方をエコシステムの主流言語で実践しやすくなった。Brian Goetz は 2022 年の InfoQ 記事 "Data Oriented Programming in Java" で、これらの機能を組み合わせた設計スタイルを「データ指向プログラミング（Data-Oriented Programming）」と呼び、データと振る舞いを一体化させる従来のオブジェクト指向とは対照的に、データはただのデータ（record）として透過的に表現し、振る舞いは別の場所（switch 式）に集約するアプローチを示した。同様の思想は Scott Wlaschin が F# を題材にした著書 *Domain Modeling Made Functional*（2018 年）で "Make illegal states unrepresentable"（不正な状態を表現不可能にする）という標語で広めており、Java 版の実践として位置づけられる。

## 提唱者と出典
- Brian Goetz: "Data Oriented Programming in Java"（InfoQ, 2022 年 6 月 20 日）。
- Scott Wlaschin: *Domain Modeling Made Functional*, Pragmatic Bookshelf（2018 年）。F# を題材にした関数型ドメインモデリングの解説書。
- JEP 395: Records（Java 16 で正式化）。
- JEP 409: Sealed Classes（Java 17 で正式化）。
- JEP 441: Pattern Matching for switch（Java 21 で正式化）。

## 中核となる考え方
- **直積型（product type）**: record は複数のフィールドをすべて同時に持つ値を表す。フィールドの組み合わせのすべてが意味を持つ場合に適する。
- **直和型（sum type）**: sealed interface の実装群は「このうちどれか一つ」を表す。状態や種別が有限個の選択肢からなる場合に適する。
- **不正な状態を表現不可能にする**: 「ステータス列＋そのステータスのときだけ埋まる nullable フィールド」の組み合わせ爆発を、状態ごとに専用の record を作ることで解体し、あり得ない組み合わせをコンパイラに排除させる。
- **switch の網羅性チェック**: sealed 型に対する pattern matching for switch は、すべての派生型に対応していないとコンパイルエラーになる（exhaustiveness）。新しい状態を追加したとき、対応漏れの switch 式が自動的に洗い出される。
- **データと振る舞いの分離**: データ指向プログラミングでは、record はデータの入れ物に徹し、振る舞い（分岐処理）は switch 式に集約する。従来の OOP がデータと振る舞いを 1 つのクラスにカプセル化するのとは異なる設計判断であり、常に優れているわけではない。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「ステータス列＋そのステータスのときだけ埋まる nullable 列」が 3 つ以上あるエンティティを設計・レビューするとき。
- `instanceof` の連鎖や、種別ごとの分岐が if-else で書かれたコードをリファクタリングするとき。
- 外部 API やメッセージのペイロードが種類ごとに異なる形を持つとき（イベント種別、通知種別など）。
- 本番データで「あり得ないはずのフィールドの組み合わせ」が実際に見つかったとき。

### 何が得られるか
- switch の網羅性チェックにより、新しい状態の追加漏れをコンパイル時に検出できる。
- ドキュメントを読まなくても、型定義そのものが「取りうる状態の一覧」になる。
- 状態ごとにテストケースが自然に分かれ、境界値の考慮漏れが減る。

### 使い方の手順
1. 対象のデータが取りうる「状態」や「種別」を業務の言葉で列挙する。
2. 各状態を record として定義し、その状態のときだけ意味を持つフィールドだけを持たせる。
3. 全状態をまとめる sealed interface を定義し、`permits` で実装を限定する。
4. 処理は switch 式で sealed interface をパターンマッチし、`default` 節を書かずに網羅性チェックに頼る。
5. 新しい状態を追加したら、コンパイルエラーになった箇所を一つずつ対応する。これが「分岐漏れの自動検出」として機能する。

## 具体例
8 人チームで開発する受注管理システムの `Order` エンティティには、`status`（enum）に加えて `trackingNumber`、`shippedAt`、`cancelReason`、`refundAmount` など nullable なフィールドが 7 個あり、本番データを調査したところ「status が SHIPPED なのに trackingNumber が null」という不整合が 32 件見つかった。テックリード役のメンバーが状態ごとの record への解体を提案し、次のように sealed interface で書き直した。

```java
public sealed interface OrderState
        permits Draft, Placed, Shipped, Cancelled {}

public record Draft(CartId cartId) implements OrderState {}
public record Placed(OrderId orderId, Instant placedAt) implements OrderState {}
public record Shipped(OrderId orderId, TrackingNumber trackingNumber) implements OrderState {}
public record Cancelled(OrderId orderId, String reason) implements OrderState {}

String describe(OrderState state) {
    return switch (state) {
        case Draft d -> "カート " + d.cartId() + " は未確定";
        case Placed p -> "注文 " + p.orderId() + " を受付";
        case Shipped s -> "注文 " + s.orderId() + " を発送済み: " + s.trackingNumber();
        case Cancelled c -> "注文 " + c.orderId() + " をキャンセル: " + c.reason();
    };
}
```

書き直しは 3 週間かけて既存の 6 テーブル・4 サービスクラスにまたがったが、移行完了後は「発送済みなのに追跡番号がない」という不整合はデータの形として作れなくなり、以後 4 か月間で同種の不具合報告はゼロになった。

## 注意点と限界
- **sealed の網羅性は同一モジュール内でしか保証されない**: 外部から実装クラスを追加させたい拡張点には向かない。プラグイン機構のような開放的な拡張には、従来のインターフェース＋実装クラスの方が適する。
- **switch が巨大になりやすい**: 状態の種類が 10 を超えると、1 箇所の switch 式が肥大化し、かえって見通しが悪くなることがある。振る舞いの差が大きいなら State パターンでオブジェクトごとに分散させる選択肢も検討する。
- **既存資産との相性コスト**: JPA のエンティティマッピングや Jackson によるシリアライズは sealed interface + record への対応がライブラリのバージョンに依存し、素朴に使うと `@JsonTypeInfo` 等の追加設定が必要になる。
- **8 人チームでは過剰になる条件**: 状態が 2〜3 種類で今後も増える見込みがない小さなドメインに、sealed interface の階層をフルに適用するのはオーバーエンジニアリングになりやすい。enum と if 文で十分なことも多い。
- **移行の一括性を求めない**: 既存の enum 中心の設計をすべて一度に置き換える必要はなく、不整合が実際に問題を起こしている箇所から優先的に解体するのが現実的である。

## 関連する理論
- [Null の扱い](null-handling.md) — 「取りうる状態だけを型にする」という同じ方向の規律を null に適用したもの。
- [Parse, Don't Validate](../../architecture-design/04-domain-modeling/parse-dont-validate.md) — 不正な値を境界で型に変換し、内部では正しい形だけを扱うという考え方の理論的基盤。
- [不変条件は常に真であれ](../../architecture-design/04-domain-modeling/invariants-always-valid.md) — 状態ごとの record 化は、不変条件を型で保証する具体的な手段の一つ。
- [状態機械の実装](state-machine-implementation.md) — 状態遷移そのものの設計と、sealed + switch による実装の接点。
- [エンティティ・値オブジェクト・集約](../../architecture-design/04-domain-modeling/entity-value-object-aggregate.md) — record で表現した状態がドメインモデルのどの要素に対応するかの整理。

## 参考文献・リンク
- Brian Goetz "Data Oriented Programming in Java"（InfoQ, 2022）: https://www.infoq.com/articles/data-oriented-programming-java/
- Scott Wlaschin *Domain Modeling Made Functional*（Pragmatic Bookshelf, 2018）: https://fsharpforfunandprofit.com/books/
- JEP 395: Records: https://openjdk.org/jeps/395
- JEP 409: Sealed Classes: https://openjdk.org/jeps/409
- JEP 441: Pattern Matching for switch: https://openjdk.org/jeps/441
