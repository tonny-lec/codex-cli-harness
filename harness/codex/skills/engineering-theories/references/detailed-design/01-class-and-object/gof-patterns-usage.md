# GoF デザインパターンの使いどころと乱用（Design Patterns: Use and Abuse）

> デザインパターンは「繰り返し現れる設計問題とその解」に名前を与えた共通語彙であり、パターン名を先に決めて設計に押し込むのではなく、コードの臭い（重複、分岐の増殖、変更のたびに複数箇所を触る痛み）を観察してからパターンへ向かう、という規律。

## 概要
Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides（通称 GoF: Gang of Four）は『Design Patterns: Elements of Reusable Object-Oriented Software』(1994) で、C++ と Smalltalk によるオブジェクト指向設計で繰り返し現れていた 23 の解法を、生成・構造・振る舞いの 3 分類でカタログ化した。彼らの目的は新しい発明ではなく、熟練した設計者が経験的に使っていた解法に共通の名前を与え、設計についての会話を短くすることにあった。10 年後、Joshua Kerievsky は『Refactoring to Patterns』(2004) で、パターンは最初から適用するものではなく、既存コードの臭いを見てからリファクタリングによってパターンへ「向かう」、逆に過剰になったパターンから「離れる」という運用規律を示した。Java の業務システムでは Strategy・Template Method・Factory Method・Observer・Decorator・State が特に頻出する一方、Java 8 以降のラムダ式・enum・record・Stream によって、クラス階層として実装する必要が薄れたパターンも多い。

## 提唱者と出典
- Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides: 『Design Patterns: Elements of Reusable Object-Oriented Software』, Addison-Wesley (1994)。
- Joshua Kerievsky: 『Refactoring to Patterns』, Addison-Wesley (2004)。
- Kerievsky が創業した Industrial Logic 社は、リファクタリングによるパターン導入を訓練するコースを提供しており、本書の考え方の実務展開として参照されることが多い。

## 中核となる考え方
- **パターンは語彙であって処方箋ではない**: 「ここは Observer だ」と一言で意図を伝えられることがパターンの価値であり、適用そのものを目的化する規則ではない。
- **パターンへ向かう（refactor toward patterns）**: 重複コード、条件分岐の増殖、変更のたびに複数箇所を触る痛みが実際に発生してから、最小限のリファクタリングでパターンを導入する。先に骨組みを作ると、まだ存在しない要件のための抽象化になる。
- **パターンから離れる（refactor away from patterns）**: 要件が安定し、可変性の軸が実質 1 つしか使われていないパターンは、単純な条件分岐や static メソッドに戻したほうが読みやすいことがある。Kerievsky はこの逆方向のリファクタリングも同格に扱った。
- **Java 8 以降で不要になった実装**: Strategy の多くはラムダ式 1 行に、Iterator は拡張 for 文と Stream に、単純な Singleton は enum やコンテナのスコープ管理に置き換わる。パターンの「意図」は残るが、専用クラスを増やして実装する必要はない。
- **頻出 6 パターンの適用条件**: Strategy（アルゴリズムの切り替えを if/switch ではなく型で表す）、Template Method（共通手順の骨格を親に、可変部を子に）、Factory Method（生成をサブクラスや呼び出し側の判断に委ねる）、Observer（状態変化を疎結合な購読者に通知する）、Decorator（責務を動的に積み重ねる）、State（状態ごとの振る舞いをオブジェクトへ分離する）。

## 設計での使いどころ
### いつ使うか（トリガー）
- 同じ構造の if/switch 分岐が複数の場所にコピーされ、新しい種類を追加するたびにすべてを直す必要が生じているとき。
- 「ここは Strategy パターンで」のようにパターン名から会話が始まり、実装すべき具体的な問題がまだ 1 つしかないとき。
- クラス階層が 3 段を超え、サブクラスがコンストラクタと 1 つのメソッドの上書きだけで構成されているとき。
- 新しいライブラリやフレームワークの拡張点（コールバック、フック）を設計するとき、Observer や Template Method の適用条件を判断する必要があるとき。

### 何が得られるか
- 「パターンを適用すべきか」をコードの臭いという具体的な事実から判断する基準。
- チームで共有できる設計語彙（「ここは Decorator で積む」）によるレビューとドキュメントの短縮。
- Java 8 以降の言語機能で代替できるパターンを見分け、不要なクラス数の増加を避ける判断力。

### 使い方の手順
1. 重複、分岐の増殖、変更のたびに複数箇所を触る痛みなど、実際に発生しているコードの臭いを 1 つ特定する。
2. その臭いに対応するパターンを 1 つ選び、最小の差分でリファクタリングする。いきなり抽象基底クラスと専用パッケージを作らない。
3. 導入後にテストが通ることを確認し、可変性の軸が本当に必要だったかをコードレビューで問う。
4. ラムダ式・enum・record・Stream で同じ意図をより少ないクラス数で表現できないかを検討する。
5. 要件が安定し、パターンの柔軟性が実質使われなくなったら、単純な実装へ戻すリファクタリングを候補に挙げる。

## 具体例
8 人チームが担当する受注管理システムでは、会員種別（一般・シルバー・ゴールド・法人）ごとの割引率計算が、注文確定・見積表示・請求書生成・返品計算など 7 箇所に同じ switch 文としてコピーされていた。新しい会員種別「サブスクリプション会員」を追加する改修で、7 箇所すべてを直し忘れて請求書生成だけ旧割引率のままリリースする事故が起きた。テックリード役が Kerievsky の「パターンへ向かう」手順に沿い、まず 7 箇所の switch 文を 1 つの `DiscountPolicy` インターフェースの `apply(Order order)` に集約し、5 種類の会員区分ごとに実装クラスを用意する Strategy パターンへ 3 日でリファクタリングした。区分の判定自体は単純だったため、実装は無名クラスではなく `Map<MemberType, DiscountPolicy>` への登録とラムダ式で済ませ、専用のクラスファイルは増やさなかった。半年後にサブスクリプション会員の割引条件が変わった際は、7 箇所ではなく `Map` への 1 エントリの差し替えだけで対応でき、レビューは 10 分で終わった。

```java
sealed interface DiscountPolicy permits PercentageDiscount, FixedAmountDiscount {
    Money apply(Order order);
}

record PercentageDiscount(BigDecimal rate) implements DiscountPolicy {
    public Money apply(Order order) {
        return order.subtotal().multiply(rate);
    }
}
```

## 注意点と限界
- **パターン先行の設計は過剰設計を招く**: まだ 1 種類しかない実装のために Strategy インターフェースを用意すると、抽象化のコストだけがかかり利益は出ない。実装が 2 つ目に増えるまで待つという Rule of Three の考え方と合わせて判断する。
- **パターン名の暗記がゴールになる**: 23 個のパターンを暗記して当てはめる訓練は、問題を観察する習慣を育てない。8 人チームでは、まず臭いを言語化する練習の方が投資対効果が高い。
- **クラス数の増加はレビューと理解のコストを増やす**: Decorator の多段適用や Observer の購読者が増えると、実行時の振る舞いを追うためにクラス間を何度も行き来する必要が生じる。デバッガでのステップ実行が難しくなる点は事前に周知する。
- **Java の言語進化を無視した適用は時代遅れになる**: enum の Strategy 実装や record を使わない Value Object 相当のクラスなど、GoF 発表時の C++/Smalltalk の制約を前提にした実装をそのまま踏襲すると、Java の現行機能より冗長になる。
- **8 人チームでは共通言語の共有コストにも注意する**: パターン名を使った会話は、全員が同じ理解をしていて初めて機能する。新しいメンバーが加わるたびに、暗黙の前提になっているパターンの意図を明文化する必要がある。

## 関連する理論
- [継承より合成](composition-over-inheritance.md) — Strategy や Decorator が委譲で実現する「合成」の考え方そのものを扱う。
- [YAGNI と投機的汎用性](../../architecture-design/08-change-and-evolution/yagni-and-speculative-generality.md) — パターン先行の抽象化を戒める、同じ方向の規律。
- [3 度目の法則（Rule of Three）](../../architecture-design/08-change-and-evolution/rule-of-three.md) — パターン導入を「2 つ目の実装が現れてから」判断する基準の裏付け。
- [コードの臭い](../../architecture-design/10-governance-and-review/code-smells.md) — パターンへ向かうきっかけになる重複や分岐増殖の分類。
- [状態機械の実装](../02-types-and-state/state-machine-implementation.md) — State パターンを状態遷移表から実装に落とす際の詳細な判断基準。

## 参考文献・リンク
- Wikipedia "Design Patterns"（GoF 本の概要と出版情報）: https://en.wikipedia.org/wiki/Design_Patterns
- Joshua Kerievsky『Refactoring to Patterns』(2004)
- Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides『Design Patterns: Elements of Reusable Object-Oriented Software』(1994)
