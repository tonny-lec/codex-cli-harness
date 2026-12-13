# オブジェクト生成のパターン（Object Creation: Static Factory and Builder）

> コンストラクタには名前がなく、引数が増えるとテレスコーピング（引数の数だけオーバーロードが並ぶ）に陥り、サブタイプやインスタンスの再利用を返せないという限界があるため、意味のある名前を持つ static factory メソッドと、任意項目の多いオブジェクトには Builder を使い分けよ、という設計規律。

## 概要
Joshua Bloch は『Effective Java 第 3 版』(2018) の Item 1「コンストラクタの代わりに static ファクトリーメソッドを検討する」で、コンストラクタの限界を「名前を持てない」「呼ぶたびに新しいインスタンスを生成するとは限らないことを表現できない」「戻り値の型のサブタイプを返せない」の 3 点に整理し、`Optional.of`・`List.of` のような static factory メソッドで補う方法を示した。続く Item 2「多くのコンストラクタパラメーターに対してはビルダーを検討する」は、必須引数が数個、任意引数がさらに数個ある場合に、引数の全組み合わせ分のコンストラクタを用意する「テレスコーピングコンストラクタパターン」がいかに読みにくく間違えやすいかを示し、GoF の Builder パターンを Java 向けに具体化した。これらは GoF の Factory Method・Builder パターンを、Java の言語機能（static メソッド、可変長引数、メソッドチェーン）に沿って実務的に整理し直したものである。Java の業務システムでは、Lombok の `@Builder` アノテーションによる自動生成や、record のコンパクトコンストラクタとの役割分担が実務上の判断点になる。

## 提唱者と出典
- Joshua Bloch: 『Effective Java 第 3 版』(2018) Item 1「コンストラクタの代わりに static ファクトリーメソッドを検討する」、Item 2「多くのコンストラクタパラメーターに対してはビルダーを検討する」。
- Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides: 『Design Patterns』(1994) の Factory Method パターン、Builder パターン。

## 中核となる考え方
- **コンストラクタには名前がない**: `new Money(1000, "JPY")` と `new Money(1000, true)` を見分けるのは難しいが、`Money.yen(1000)` や `Money.fromMinorUnit(1000)` のような static factory メソッドは、引数の意味を名前で伝えられる。
- **インスタンス生成を制御できる**: static factory は呼ぶたびに新しいインスタンスを作るとは限らない。キャッシュ済みインスタンスを返す、シングルトンを保証するといった制御をコンストラクタでは表現できない。
- **戻り値の型のサブタイプを返せる**: `List.of()` は実際には非公開の実装クラスのインスタンスを返す。呼び出し側はインターフェースだけを知っていればよく、実装の詳細を公開 API から隠せる。
- **テレスコーピングコンストラクタパターンの害**: 必須 2 個・任意 4 個の引数を持つクラスに、組み合わせごとのコンストラクタを用意すると、呼び出し側は「この引数はどの意味だったか」を毎回オーバーロードの定義に戻って確認する必要が生じる。
- **Builder は任意項目の多いオブジェクトに向く**: 必須引数をコンストラクタで受け取り、任意項目をメソッドチェーンで設定し、`build()` で不変オブジェクトを生成する。可読性が高く、引数の順序を間違えるミスも起きない。
- **Lombok の `@Builder` と record の使い分け**: 任意項目が多く生成後の検証や派生プロパティの計算が必要なクラスは Builder が向き、フィールドがすべて必須でシンプルな値の集まりであれば record とコンパクトコンストラクタの方が定型コードが少ない。

## 設計での使いどころ
### いつ使うか（トリガー）
- コンストラクタのオーバーロードが 3 つ以上に増え、呼び出し側で引数の意味を取り違えるバグが起きたとき。
- 任意項目が多く、大半の呼び出しで `null` や既定値を大量に渡しているコンストラクタを見つけたとき。
- 生成時にキャッシュ、インスタンスの共有、条件によるサブタイプの出し分けが必要なとき。
- テストコードでオブジェクトを組み立てるたびに長いコンストラクタ呼び出しが重複しているとき。

### 何が得られるか
- 引数の意味を名前で伝える、読み間違えにくい生成コード。
- 任意項目を省略できる柔軟な組み立て方法と、生成過程での検証の一本化。
- サブタイプの出し分けやインスタンス制御を公開 API の変更なしに行える余地。

### 使い方の手順
1. コンストラクタの引数が 4 個を超えるか、同じ型の引数が連続していないかを確認する。
2. 必須引数と任意引数を分ける。必須が少なく任意が多いなら Builder を検討する。
3. 生成時の意味を表す static factory メソッド名（`of`、`from`、`valueOf` など Java の慣習に沿った名前）を検討する。
4. Builder を導入する場合、`build()` の内部で不変条件の検証を行い、検証を通ったオブジェクトだけを返す。
5. Lombok の `@Builder` を使うか手書きにするかは、検証ロジックの複雑さとチームの Lombok 習熟度で判断する。
6. record で表現できる単純な値であれば、Builder より先に record 化を検討する。

## 具体例
8 人チームが担当する見積システムの `Estimate` クラスには、必須項目 3 個（顧客ID、商品ID、数量）に加えて任意項目 6 個（割引率、備考、有効期限、担当者、送付先、支払条件）があり、コンストラクタが引数の組み合わせごとに 5 種類オーバーロードされていた。新人が送付先と支払条件の引数順序を取り違えて渡すコードをレビューで 2 回連続見逃し、そのうち 1 回は本番の見積書に誤った支払条件が印字されて顧客に送付される事故になった。テックリード役はこれを Builder パターンへの書き換えで解消した。

```java
public final class Estimate {
    private final CustomerId customerId;
    private final ProductId productId;
    private final int quantity;
    private final BigDecimal discountRate;
    private final String remarks;

    public static Builder builder(CustomerId customerId, ProductId productId, int quantity) {
        return new Builder(customerId, productId, quantity);
    }

    public static final class Builder {
        private BigDecimal discountRate = BigDecimal.ZERO;
        private String remarks = "";
        // 必須引数はコンストラクタで、任意項目はメソッドチェーンで設定する
        public Builder discountRate(BigDecimal rate) { this.discountRate = rate; return this; }
        public Builder remarks(String remarks) { this.remarks = remarks; return this; }
        public Estimate build() { return new Estimate(this); }
    }
}
```

書き換え後は `Estimate.builder(customerId, productId, 3).discountRate(rate).remarks(note).build()` のように、各引数がメソッド名で意味を持つ形になった。導入から 4 か月間、引数の取り違えによる不具合は再発していない。

## 注意点と限界
- **static factory は継承のためにサブクラス化できない**: static factory メソッドしか持たないクラス（コンストラクタを private にした場合）は、そのままでは継承できない。継承より合成を選ぶ設計方針と整合するが、意図せず継承を封じてしまうことに気づかないまま設計しがちである。
- **Builder は定型コードが多い**: 手書きの Builder はフィールド数に比例してコード量が増える。Lombok の `@Builder` はこの負担を減らすが、コンパクトな検証ロジックを書きたい場合には手書きのほうが読みやすいこともある。
- **必須引数と任意引数の境界が曖昧だと Builder の利点が薄れる**: すべての項目を任意項目としてメソッドチェーンで設定できるようにすると、本来必須の項目を渡し忘れたまま `build()` が呼べてしまう。必須項目はコンストラクタ引数として残す。
- **8 人チームで小さなクラスにまで機械的に Builder を導入すると過剰**: 引数が 2〜3 個で、すべて必須のクラスに Builder を導入すると、コンストラクタ 1 行で済む生成が数行のメソッドチェーンに膨らみ、かえって読みにくくなる。record の直接生成で十分な場合はそちらを優先する。
- **static factory の命名規則がチーム内でばらつくと逆効果**: `of`・`from`・`create`・`newInstance` を場当たり的に混在させると、名前から意味を読み取るという本来の利点が失われる。命名規則をチームで 1 つに決めておく。

## 関連する理論
- [不変オブジェクトと防御的コピー](immutable-objects.md) — Builder が最終的に生成する不変オブジェクトの設計と対になる。
- [GoF デザインパターンの使いどころと乱用](gof-patterns-usage.md) — Factory Method・Builder という GoF パターンの Java での具体化としての位置づけ。
- [Parse, don't validate](../../architecture-design/04-domain-modeling/parse-dont-validate.md) — 生成時に検証を通った値だけをオブジェクトとして存在させる考え方との接続。
- [不変条件は常に成立させる](../../architecture-design/04-domain-modeling/invariants-always-valid.md) — `build()` や static factory の内部で行う検証が保証すべき対象。
- [依存性の注入](../../architecture-design/02-layers-and-dependencies/dependency-injection.md) — 生成の責務を呼び出し側から切り離すという発想の、コンテナレベルでの対応物。

## 参考文献・リンク
- Joshua Bloch『Effective Java 第 3 版』(2018) Item 1・2
- Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides『Design Patterns: Elements of Reusable Object-Oriented Software』(1994)
- Wikipedia "Design Patterns"（Factory Method・Builder の出典）: https://en.wikipedia.org/wiki/Design_Patterns
