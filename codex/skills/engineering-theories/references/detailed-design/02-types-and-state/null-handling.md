# Null の扱い（Null Handling: Billion-Dollar Mistake, Null Object, Optional）

> null は「未設定」「該当なし」「まだ計算されていない」「エラー」のどれも表現できてしまうため、その意味を型と設計パターン（Optional、Null Object、静的な null 安全注釈）で区別し、NullPointerException を実行時ではなく設計段階で潰しておく、という規律。

## 概要
null 参照は 1965 年に Tony Hoare が ALGOL W の設計に導入した機能で、Hoare 自身は 2009 年の QCon San Francisco での講演 "Null References: The Billion Dollar Mistake" の中で、「実装が簡単だったから」という理由だけで採用したことを悔い、以後数十年にわたって無数のバグと障害を生んだ「10 億ドルの過ち」と呼んだ。問題の核心は、null が型システムの外側にある特別な値でありながら、あらゆる参照型に暗黙に混入できる点にある。呼び出し側は、戻り値や引数が null になり得るかどうかをシグネチャだけからは判断できず、実行時の NullPointerException（NPE）で初めて気づくことになる。Java はこの問題に対して段階的に手当てをしてきた。Bobby Woolf は 1997 年の *Pattern Languages of Program Design 3*（PLoPD3）に収録された論文で Null Object パターンを示し、「何もしない」振る舞いを持つ代替オブジェクトで null チェックの分岐を消す方法を提案した。Java 8 では `java.util.Optional` が導入され、Brian Goetz らは「戻り値専用の道具であり、フィールドや引数には使わない」という利用方針を明確にした。さらに 2024 年には JSpecify 1.0 がリリースされ、`@Nullable` / `@NonNull` などのツール非依存な注釈により、静的解析で null 安全性を型に近づける標準的な語彙が整った。

## 提唱者と出典
- Tony Hoare: "Null References: The Billion Dollar Mistake"（QCon San Francisco, 2009 年 8 月 25 日の講演）。
- Bobby Woolf: "The Null Object Pattern"（*Pattern Languages of Program Design 3*, 1997 年）。
- Java 8 `java.util.Optional`（Brian Goetz らによる設計。戻り値限定という利用方針は Goetz が繰り返し明言している）。
- JSpecify: バージョン 1.0（2024 年 7 月リリース）。`@Nullable`、`@NonNull`、`@NullMarked`、`@NullUnmarked` の 4 注釈をツール非依存の標準として確定した。

## 中核となる考え方
- **null は複数の意味を持つ**: 「未設定」「該当なし」「まだ計算されていない」「エラー」を一つの null に押し込めると、呼び出し側はどの意味かを文脈やドキュメントから推測するしかなくなる。
- **NullPointerException はコンパイル時に検出できない**: 型システムが「この値は null かもしれない」を表現しないため、漏れは実行時、しかも往々にして本番環境まで残る。これが Hoare の言う「10 億ドルの過ち」の実害である。
- **Optional は戻り値専用の道具**: フィールド、引数、コレクションの要素に `Optional` を使うと、シリアライズ、等価性比較、JPA のマッピングで余計な複雑さを生む。Effective Java でも戻り値限定が推奨される。
- **Null Object は分岐を消す**: 「該当なしの場合は何もしない」という振る舞いを持つオブジェクトを返すことで、呼び出し側に散らばる null チェックの if 文を、ポリモーフィズムで置き換える。
- **静的解析で null 安全性を型に近づける**: JSpecify の注釈は言語仕様そのものを変えるわけではないが、境界（公開 API）に絞って導入し、NullAway のようなツールで CI に組み込むと、実行時まで残っていた漏れの多くを早期に検出できる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しいメソッドのシグネチャを決めるとき、戻り値や引数が「ない」場合をどう表現するかを最初に決めていないとき。
- NullPointerException による障害やバグ報告が繰り返し起きているとき。
- レビューで、エンティティや DTO のフィールドに `Optional<T>` 型が使われているのを見つけたとき。
- 外部システムやレガシーコードとの境界で、null の意味がチーム内で揃っていないとき。

### 何が得られるか
- 「値がない」ことを表現する一貫した語彙（Optional、Null Object、例外のどれを使うか）をチームで共有できる。
- API 設計の時点で、呼び出し側が書くべき null チェックの量を減らせる。
- 境界にだけ静的解析を導入することで、コストを抑えつつ NPE の作り込みを早期に検出できる。

### 使い方の手順
1. 「値がない」状態が正常系の一部（該当データが単に存在しない）か、異常系（本来あるはずなのにない）かを区別する。前者は Optional か Null Object、後者は例外で表現する。
2. 戻り値として `Optional<T>` を使う場合は、そのフィールドや引数への横流しをせず、呼び出し側でできるだけ早くアンラップする。
3. コレクションを返すメソッドは、要素がない場合に null ではなく空のコレクションを返す。
4. 公開 API のクラス・メソッドに `@Nullable` / `@NonNull`（JSpecify）を注釈し、NullAway などの静的解析を CI に組み込む。まずは境界だけに絞る。
5. Null Object を導入する場合、「何もしない」振る舞いが本当に安全か（本来ログに残すべきエラーが握りつぶされないか）を検証する。
6. DB の NULL 許容カラムとドメイン層の Optional の対応を、永続化層のマッピングコードに閉じ込めて明示する。

## 具体例
8 人チームで運用する受注管理システムでは、`Customer` エンティティの `preferredWarehouseId` フィールドが `Optional<WarehouseId>` 型として定義されていた。フィールドに Optional を使ったことで、Jackson のシリアライズ設定が煩雑になり、JPA のエンティティマッピングでは `Optional` を直接カラムに対応させられずラッパーが必要になり、さらに `Customer` オブジェクトを `HashMap` のキーにする既存コードで等価性比較が壊れるという副作用が半年で 3 件報告された。テックリード役のメンバーがコードレビューの基準を作り、「Optional はメソッドの戻り値だけに使う」というルールに統一した結果、フィールドは `@Nullable WarehouseId preferredWarehouseId` に戻し、参照する側では次のような戻り値限定の Optional に置き換えた。

```java
public record ShippingAddress(String postalCode, String prefecture, String line1) {}

public Optional<ShippingAddress> findDefaultAddress(CustomerId id) {
    return addressRepository.findByCustomerIdAndDefaultTrue(id)
            .map(AddressEntity::toDomain);
}

// 呼び出し側
ShippingAddress address = findDefaultAddress(customerId)
        .orElseThrow(() -> new IllegalStateException("既定の配送先が未設定: " + customerId));
```

あわせて公開 API に JSpecify の `@NullMarked` を付けて NullAway を CI に導入したところ、2 週間の整理で NPE 候補が 11 件見つかり、うち 4 件は過去の本番障害箇所と一致した。

## 注意点と限界
- **Optional の誤用が新しい複雑さを生む**: フィールド・引数・コレクション要素への Optional の適用は、シリアライズや ORM マッピング、パフォーマンス（追加のオブジェクト生成）の面でむしろ問題を増やす。戻り値限定というルールを外れないことが重要。
- **Null Object のやりすぎは異常を隠す**: 本来は例外にすべき「あってはならない不在」まで Null Object の「何もしない」振る舞いで吸収すると、障害の発見が遅れる。正常系の不在にだけ使う。
- **静的解析の全面導入は 8 人チームには過剰になりやすい**: すべてのフィールド・メソッドに `@Nullable`/`@NonNull` を付けて回る全面移行は、大規模なレガシーコードほど注釈の保守コストが導入効果を上回る。まずは新規コードと公開境界に絞るのが現実的。
- **null を完全に排除することが目的ではない**: 実装の詳細として使う分には null が最も単純な場合もある（内部の private フィールドで、常にコンストラクタで初期化される等）。API 契約として外部に見える null と、実装内部の null を混同しない。
- **JSpecify はまだ普及の途上**: 2024 年にようやく 1.0 が確定した仕様であり、Spring や JPA などの主要フレームワークの対応状況はライブラリのバージョンに左右される。導入前に依存ライブラリの対応状況を確認する必要がある。

## 関連する理論
- [代数的データ型とデータ指向プログラミング](algebraic-data-types.md) — 「あり得ない組み合わせ」を型で排除するという、null 処理と同じ方向の規律。
- [Parse, Don't Validate](../../architecture-design/04-domain-modeling/parse-dont-validate.md) — 不正な値（null を含む）を境界で弾き、内部では正しい値だけを扱えるようにする考え方。
- [例外設計](../../architecture-design/03-interface-design/exception-design.md) — 「異常な不在」をどう表現するかの、null 以外の選択肢。
- [最小驚きの原則](../../architecture-design/03-interface-design/principle-of-least-astonishment.md) — null を返すか例外を投げるかが API ごとにばらつくと、この原則に反する。
- [不変オブジェクトと防御的コピー](../01-class-and-object/immutable-objects.md) — フィールドを不変にすることで、null による予期しない状態変化のリスクも同時に減らせる。

## 参考文献・リンク
- Tony Hoare "Null References: The Billion Dollar Mistake"（QCon San Francisco, 2009）: https://www.infoq.com/presentations/Null-References-The-Billion-Dollar-Mistake-Tony-Hoare/
- Bobby Woolf "The Null Object Pattern"（PLoPD3, 1997）: http://www.cs.uni.edu/~wallingf/patterns/elementary/papers/null-object.pdf
- `java.util.Optional`（Java SE 21 API ドキュメント）: https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Optional.html
- JSpecify "Release 1.0.0"（2024）: https://jspecify.dev/blog/release-1.0.0/
