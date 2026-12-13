# GRASP（General Responsibility Assignment Software Patterns）

> 「この責務をどのクラスに割り当てるべきか」という設計の最頻出の問いに答えるための、責務割り当ての 9 つの基本パターン（原則）集。

## 概要
GRASP は、Craig Larman が 1997 年の著書 *Applying UML and Patterns* 初版で提唱した、オブジェクト指向設計における責務割り当て（responsibility assignment）の原則集である。Larman は「メソッドをどのクラスに置くか」という判断こそがオブジェクト指向設計の中核スキルであり、熟練者が暗黙に使っている判断基準を初学者にも学べる形で言語化した。GoF のデザインパターンが特定の問題への具体的な解であるのに対し、GRASP はそれらの根底にあるより一般的な原理を示す。同書は第 2 版（2001）、第 3 版（2004）と改訂され、世界中で OO 設計の標準的教科書として使われている。

## 提唱者と出典
- Craig Larman: *Applying UML and Patterns: An Introduction to Object-Oriented Analysis and Design and Iterative Development* (1st ed. 1997, 2nd ed. 2001, 3rd ed. 2004), Prentice Hall。GRASP を体系的に解説した原典。
- Craig Larman: "Protected Variation: The Importance of Being Closed", *IEEE Software*, Vol. 18, No. 3, pp. 89–91 (2001)。9 番目のパターン Protected Variations を OCP と関連付けて論じた記事。
- GRASP は "General Responsibility Assignment Software Patterns"（または Principles）の頭字語で、パターンというよりも原則の集合であると Larman 自身が述べている。

## 中核となる考え方
9 パターンの全リストは以下の通り。前半 5 つが基本、後半 4 つが応用とされる。

- **Information Expert（情報エキスパート）**: 責務の遂行に必要な情報を持っているクラスに、その責務を割り当てる。「合計金額の計算は、明細を持つ注文クラスへ」が典型。責務割り当ての最初の問いに使う最基本パターン。
- **Creator（生成者）**: オブジェクト B を生成する責務は、B を包含・集約する、B を密接に使う、B の初期化情報を持つクラス A に割り当てる。「注文明細は注文が生成する」。
- **Controller（コントローラ）**: UI 層からのシステムイベントを最初に受け取る責務は、システム全体を表すクラスか、ユースケースシナリオを表すクラス（ユースケースコントローラ）に割り当てる。UI にドメインロジックを置かないための境界。
- **Low Coupling（低結合）**: 割り当ての選択肢が複数あるとき、クラス間の依存が少なくなる案を選ぶ。変更の波及と再利用性を評価する横断的な評価基準。
- **High Cohesion（高凝集）**: 各クラスの責務が焦点の定まった関連あるものだけになるように割り当てる。低結合と対で使う評価基準。
- **Polymorphism（多態性）**: 型によって振る舞いが変わる場合、if/switch による型判定ではなく、変化する振る舞いをその型自身にポリモーフィックな操作として割り当てる。
- **Pure Fabrication（純粋な人工物）**: ドメイン概念に対応させると低結合・高凝集が崩れる場合、ドメインに存在しない人工的なクラス（例: Repository、Mapper）を作って責務を割り当てる。Information Expert の意図的な例外。
- **Indirection（間接化）**: 2 つの要素を直接結合させたくないとき、仲介オブジェクトに責務を割り当てて間接的に結ぶ。「間接層を挟めば大抵の問題は解ける」という格言の定式化。
- **Protected Variations（保護された変動性）**: 変動や不安定さが予測される点を特定し、その周りに安定したインターフェースを作って他の要素を変化から守る。情報隠蔽・OCP と同じ系譜の統合原理。

## 設計での使いどころ
### いつ使うか（トリガー）
- コードレビューで「このメソッドはどのクラスにあるべきか」という議論が起き、判断基準が人によってバラバラなとき。
- Controller や Service クラスにロジックが集中し、ドメインクラスが getter/setter だけになっている（貧血ドメインモデル）とき。
- 型判定の if/switch が複数箇所に散らばり、型追加のたびに全部を修正しているとき。
- 設計の議論やモブプログラミングで、責務配置の選択肢を比較する共通語彙が欲しいとき。

### 何が得られるか
- 「なぜそのクラスに置くのか」を説明できる、名前付きの判断基準。レビューコメントが「好みの問題」から「Information Expert に反する」という根拠付きの指摘に変わる。
- 低結合・高凝集という評価軸で複数案を比較する習慣。
- GoF パターンを「Polymorphism や Indirection の具体例」として理解し直す土台。

### 使い方の手順
1. 新しい責務（計算、生成、判定、変換など）を 1 つ特定する。
2. まず Information Expert を問う。必要な情報を持つクラスはどれか。
3. 生成の責務なら Creator を、UI からの入口なら Controller を適用する。
4. 候補が複数あれば Low Coupling と High Cohesion で比較する。どの候補も凝集を崩すなら Pure Fabrication を検討する。
5. 振る舞いが型によって変わるなら Polymorphism を、変動の予測される点には Protected Variations（インターフェース + Indirection）を適用する。
6. レビュー時は「どのパターンに基づく配置か」を一言添え、チームの判断基準として蓄積する。

## 具体例
Java + Spring の受発注システムを開発する 8 人チームで、割引計算のロジックが `OrderController` と `OrderService` と JSP 相当の画面層に重複して書かれていた。レビュー基準がなく「動けばよい」で通っていたため、割引率変更のたびに 3 箇所を直していた。GRASP を導入したチームは、まず Information Expert に従い、明細と顧客ランクを知る `Order` に `calculateDiscount()` を移した。次に顧客ランク別の割引方式（定率・定額・ポイント併用）が増える見込みだったため、Polymorphism と Protected Variations を適用して `DiscountPolicy` インターフェースを切り、`RateDiscountPolicy` などの実装に分けた。永続化は Information Expert では置き場所がないため、Pure Fabrication として `OrderRepository` を導入した。以後のレビューでは「この責務は Expert に反していないか」「結合を上げていないか」が定型の観点になり、責務配置の議論が個人の好みから原則ベースに変わった。

```java
public class Order {
    private List<OrderLine> lines;
    private DiscountPolicy discountPolicy; // Protected Variations

    public Money calculateTotal() {          // Information Expert
        Money sum = lines.stream().map(OrderLine::subtotal)
                         .reduce(Money.ZERO, Money::add);
        return discountPolicy.apply(sum);    // Polymorphism
    }
}
```

## 注意点と限界
- **機械的適用の危険**: Information Expert に従うと 1 クラスに責務が集中しすぎることがある。Expert はあくまで出発点で、High Cohesion / Low Coupling による評価と組み合わせて初めて機能する。
- **Controller の肥大化**: ユースケースコントローラは放置すると「何でも屋」の God Class になりやすい。Larman 自身が bloated controller を警告しており、責務は速やかにドメイン層へ委譲する必要がある。
- **Pure Fabrication の乱用**: 「とりあえず Service / Manager / Helper を作る」を Pure Fabrication と称すると、ドメインクラスが貧血化する。人工物は Expert で置き場所がない場合の例外と位置づけるべきである。
- **Protected Variations と YAGNI の緊張**: 変動を予測してインターフェースを切るコストは、予測が外れれば無駄になる。Larman も投機的な一般化を戒めており、確度の高い変動点に絞る判断が要る。
- **パターン名の独り歩き**: 9 つの名前を暗記しても、結合・凝集の感覚が伴わなければ判断はできない。GRASP は語彙であって、設計力そのものの代替ではない。

## 関連する理論
- [SOLID](solid.md) — 同時期に整理された設計原則群。Protected Variations は OCP と、Polymorphism は LSP/DIP と重なる。
- [保護された変動性](../08-change-and-evolution/protected-variations.md) — GRASP の 9 番目のパターンを単独で掘り下げた解説。
- [結合度と凝集度](../03-interface-design/coupling-and-cohesion.md) — Low Coupling / High Cohesion の評価基準の原典。
- [情報隠蔽](../01-decomposition/information-hiding.md) — Protected Variations の源流にある Parnas の分割原理。
- [貧血ドメインモデル](../04-domain-modeling/anemic-domain-model.md) — Information Expert に反した設計の典型的な帰結。
- [Tell, Don't Ask](../03-interface-design/tell-dont-ask.md) — 情報を持つオブジェクトに処理を任せるという同じ発想の格言。

## 参考文献・リンク
- Wikipedia "GRASP (object-oriented design)": https://en.wikipedia.org/wiki/GRASP_(object-oriented_design)
- Craig Larman "Protected Variation: The Importance of Being Closed" (IEEE Software 2001, martinfowler.com 掲載 PDF): https://martinfowler.com/ieeeSoftware/protectedVariation.pdf
- IEEE Xplore "Protected variation: the importance of being closed": https://ieeexplore.ieee.org/document/922731/
- Craig Larman 公式サイト Books（*Applying UML and Patterns*）: https://www.craiglarman.com/wiki/index.php?title=Books
