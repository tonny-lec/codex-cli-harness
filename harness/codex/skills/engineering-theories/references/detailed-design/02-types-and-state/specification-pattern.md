# Specification パターン（Specification Pattern）

> 業務ルール（この注文は割引対象か）を `isSatisfiedBy` を持つオブジェクトとして名前をつけ、and / or / not で合成できるようにすることで、if 文に埋もれがちなルールをテスト可能な単位に切り出す、というドメインモデリングの手法。

## 概要
Specification パターンは、Eric Evans と Martin Fowler が 1997 年に PLoP（Pattern Languages of Programs）に投稿した論文 "Specifications" で提示した考え方で、後に Evans の 2003 年の著書 *Domain-Driven Design* 第 9〜10 章に取り込まれ広く知られるようになった。核心は、業務ルールをドメインオブジェクトのメソッドやサービスの if 文に直接書くのではなく、「対象がこの条件を満たすかどうか」を判定する単一メソッドを持つ独立したオブジェクトとして表現することにある。この独立したオブジェクトには「割引対象顧客」のような業務の言葉で名前がつき、and / or / not で合成できるため、条件の追加・変更が既存クラスの修正ではなく新しいオブジェクトの追加として行える。Spring Data JPA はこの考え方を JPA の Criteria API に橋渡しする `Specification<T>` インターフェースを提供しており、公式リファレンスでも「Eric Evans の *Domain-Driven Design* の specification の概念に基づく」と明記されている。

## 提唱者と出典
- Eric Evans, Martin Fowler: "Specifications"（PLoP, 1997 年）。
- Eric Evans: *Domain-Driven Design*（2003 年）第 9〜10 章。

## 中核となる考え方
- **`isSatisfiedBy(candidate)` という単一メソッド**: 業務ルールを「対象がこの条件を満たすか」を判定するオブジェクトとして表現する。ルールそのものが名前を持つ第一級のオブジェクトになる。
- **and / or / not で合成できる**: 複合ルールを既存の Specification の組み合わせとして表現でき、条件の追加・変更が新しい Specification クラスの追加・入れ替えで済み、既存クラスの修正を避けられる。
- **3 つの用途がある**: 検証（このオブジェクトは条件を満たすか）、選択（条件を満たす候補をコレクションやクエリから選ぶ）、生成（この条件を満たす新しいオブジェクトを作る際の仕様として使う）の 3 通りに使える。
- **ルールをユビキタスランゲージに昇格させる**: if 文に埋もれていた業務ルールに業務側と共通の名前がつき、ドメインエキスパートとの会話でそのままクラス名を使える。
- **メモリ上の判定とクエリへの変換は別物**: Java オブジェクトに対して `isSatisfiedBy` を評価する素朴な Specification と、SQL の `WHERE` 句に変換される Criteria API ベースの Specification は実装が異なり、後者は判定ロジックを SQL に翻訳できる範囲に制限される。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「〜対象かどうか」を判定する if 文が複数のクラスにコピーされているとき。
- 検索条件（絞り込み）が画面や API のパラメータに応じて動的に組み合わされるとき。
- 業務ルールの追加・変更のたびに既存クラスの修正が必要になり、開放閉鎖の原則に反しているとき。
- ドメインエキスパートが口にするルールの名前と、コード上の分岐条件が一致していないとき。

### 何が得られるか
- 業務ルールに名前がつき、そのルール単体に対するユニットテストが書ける。
- 検索条件の組み合わせ爆発を、Specification の合成で吸収できる。
- Spring Data JPA の `Specification<T>` インターフェースにそのまま接続できる、実装まで一貫した語彙。

### 使い方の手順
1. 対象の型 `T` に対して真偽を判定する `isSatisfiedBy(T candidate)` を持つ `Specification<T>` インターフェースを定義する。
2. `and` / `or` / `not` のデフォルトメソッドを用意し、Specification 同士を合成できるようにする。
3. 個々の業務ルールを Specification の実装クラス、または単純なものはラムダとして書く。
4. メモリ上のコレクションに適用するなら `stream().filter(spec::isSatisfiedBy)`、DB クエリとして使うなら Spring Data JPA の `Specification<T>` に変換する。
5. SQL に翻訳できない複雑な判定（外部 API 呼び出しを伴うものなど）は、クエリ用の Specification とメモリ判定用の Specification を分けて持つ。

## 具体例
8 人チームが担当する EC サイトの販売管理システムでは、「会員歴 3 年以上かつ累計購入額 50 万円以上」という上位顧客向け割引の判定ロジックが、注文サービス・クーポン発行バッチ・会員向けダッシュボードの 3 か所にほぼ同じ if 文としてコピーされていた。営業部門から「割引条件に誕生月キャンペーンを追加してほしい」という依頼が来たとき、3 か所すべての修正漏れで 1 週間の障害対応が発生した。これを機にテックリード役のメンバーが Specification パターンを導入し、次のように条件を合成可能なオブジェクトへ切り出した。

```java
public interface Specification<T> {
    boolean isSatisfiedBy(T candidate);

    default Specification<T> and(Specification<T> other) {
        return candidate -> this.isSatisfiedBy(candidate) && other.isSatisfiedBy(candidate);
    }
}

public class LoyalCustomerSpec implements Specification<Customer> {
    public boolean isSatisfiedBy(Customer c) {
        return c.membershipYears() >= 3 && c.totalPurchaseAmount().isGreaterThanOrEqual(Money.yen(500_000));
    }
}

Specification<Customer> discountEligible = new LoyalCustomerSpec().and(new BirthdayMonthSpec());
```

3 か所の if 文はすべて `discountEligible.isSatisfiedBy(customer)` に置き換わり、以後の条件追加は新しい Specification クラス 1 つの追加で完結するようになった。DB 側の絞り込みが必要なクーポン発行バッチについては、同じ条件を Spring Data JPA の `Specification<Customer>` として書き直し、業務ルールの記述はドメイン層に残しつつクエリへの翻訳だけをインフラ層に閉じ込めた。

## 注意点と限界
- **メモリ判定とクエリの二重実装になりやすい**: `isSatisfiedBy` で書いたロジックを JPA の Criteria API でも書き直す必要があり、両者が食い違う（二重管理の乖離）リスクがある。
- **合成しすぎると読みにくい**: `and` / `or` を何段も重ねた Specification は、個々の意味は明確でも全体として何を判定しているのかが読み取りにくくなることがある。
- **ドメイン層がインフラに依存する危険**: Spring Data JPA の `Specification<T>` は `jakarta.persistence.criteria` パッケージに依存するため、これをそのままドメイン層に置くと、依存の向きが逆流し層構造が崩れる。
- **8 人チームでは過剰になる条件**: 条件分岐が 1〜2 か所にしかなく、今後増える見込みもない単純な if 文に Specification インターフェースを導入するのはオーバーエンジニアリングになりやすい。重複と変更頻度が実際に問題になってから導入するのが現実的である。
- **パフォーマンス**: メモリ上での Specification 評価を大量データにそのまま適用すると、DB のインデックスを使ったクエリより遅くなる。件数が大きい場合はクエリへの変換を前提に設計する。

## 関連する理論
- [貧血ドメインモデル](../../architecture-design/04-domain-modeling/anemic-domain-model.md) — 業務ルールをどこに置くかという同じ問題意識。Specification はルールをドメイン層に残す選択肢の一つ。
- [不変条件は常に真であれ](../../architecture-design/04-domain-modeling/invariants-always-valid.md) — 検証用途の Specification は、不変条件をオブジェクトとして表現したものと見なせる。
- [代数的データ型とデータ指向プログラミング](algebraic-data-types.md) — ルールの対象となる状態を型で表現しておくと、Specification の判定ロジックも単純になる。
- [RBAC・ABAC・ReBAC](../../basic-design/05-workflow-and-authorization/rbac-abac-rebac.md) — ABAC の属性ベース許可判定は Specification と同じ「条件オブジェクトの合成」の考え方を使う。
- [GoF デザインパターンの使いどころと乱用](../01-class-and-object/gof-patterns-usage.md) — Specification は GoF のカタログには含まれないが、同じ「振る舞いをオブジェクト化する」系譜のパターンとして位置づけられる。

## 参考文献・リンク
- Eric Evans, Martin Fowler "Specifications"（PLoP, 1997）: https://www.martinfowler.com/apsupp/spec.pdf
- Eric Evans *Domain-Driven Design*（2003 年）第 9〜10 章（書名のみ）。
- Spring Data JPA "Specifications": https://docs.spring.io/spring-data/jpa/reference/jpa/specifications.html
