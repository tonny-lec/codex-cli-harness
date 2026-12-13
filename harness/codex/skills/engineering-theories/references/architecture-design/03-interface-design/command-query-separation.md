# コマンド・クエリ分離（Command-Query Separation, CQS）

> メソッドは「状態を変えるが値を返さないコマンド」か「値を返すが状態を変えないクエリ」のどちらかにせよ、質問をしても答えが変わってはならない、という Bertrand Meyer の設計原則。

## 概要
コマンド・クエリ分離（CQS）は、Bertrand Meyer が Eiffel 言語の設計と *Object-Oriented Software Construction*（初版 1988 年、第 2 版 1997 年、Prentice Hall）の中で提示した原則である。オブジェクトのメソッドを、システムの状態を変更するコマンド（procedure）と、結果を返すが観測可能な状態を変えないクエリ（function）の 2 種類に厳密に分け、両方を兼ねるメソッドを作らない。Meyer の言葉では「質問をすることが答えを変えてはならない（asking a question should not change the answer）」。Eiffel では言語のスタイル規則として組み込まれ、EiffelStudio のコード解析器は「関数が状態を変えている」ことを違反として検出する。Martin Fowler は 2005 年の bliki で、クエリに副作用がなければ「どこでも、どの順序でも」安心して呼べるという実用上の価値を強調した。

## 提唱者と出典
- Bertrand Meyer: *Object-Oriented Software Construction* (Prentice Hall, 初版 1988 年, 第 2 版 1997 年)。CQS の原典。第 2 版の全文は著者サイトで PDF 公開されている。
- Eiffel Software: EiffelStudio Code Analyzer ルール "CA004 - Command-Query Separation"。「関数はオブジェクトの状態を変えてはならない」を静的検査として実装。
- Martin Fowler: bliki "CommandQuerySeparation" (2005 年 12 月 5 日)。用語の整理と、`pop()` の例外、C++ の `const` への言及。
- 契約による設計（Design by Contract）との関係: 事前条件・事後条件・不変条件の表明の中でクエリを呼んでも状態が変わらないことが、表明が「設計の注釈」であるための前提になる。

## 中核となる考え方
- **2 種類のメソッド**: クエリは結果を返し、観測可能な状態を変えない（副作用なし）。コマンドは状態を変えるが値を返さない。1 つのメソッドが両方を担うことを禁じる。
- **観測可能な状態**: 禁じられるのは「抽象的な副作用」、すなわち呼び出し側から見える状態の変化である。キャッシュや遅延初期化のような、外から観測できない内部状態の変更は原則の対象外とみなせる（EiffelStudio の解説も、外部から見える状態が変わらない稀なケースを認めている）。
- **クエリの参照透過性**: クエリが副作用を持たなければ、デバッガで評価しても、表明の中で呼んでも、順序を入れ替えても結果が変わらない。Fowler はこれを「安心して、どこにでも、どんな順序でも」と表現した。
- **契約との親和性**: 事前条件・事後条件・不変条件はクエリの組み合わせで書かれる。表明の評価が状態を変えるなら、表明の有無でプログラムの振る舞いが変わってしまう。CQS は Design by Contract を成り立たせる土台である。
- **API の可読性**: メソッド名を見ただけで「読むだけか、変えるのか」が分かる。戻り値のあるメソッドは安全、`void` のメソッドは状態を変える、という規約をチーム内で共有できる。
- **CQRS との区別**: CQRS（Command Query Responsibility Segregation）は CQS をサービス・データモデルのレベルに拡張し、読み取りと書き込みで別々のモデルを持つアーキテクチャパターンである。CQS はメソッド単位の設計規約であり、CQRS を採用しなくても適用できる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「値を取得するだけ」のつもりで呼んだメソッドが、実は状態を更新していてバグの原因になった。
- 同じメソッドを 2 回呼ぶと結果が変わる（呼び出し回数に依存する）テストが存在する。
- ログ出力やデバッガの式評価でメソッドを呼んだところ、業務データが変わった。
- ドメインモデルやサービスの公開メソッドを設計しており、命名規約を決めたい。

### 何が得られるか
- メソッドの意図（読む/変える）がシグネチャから読み取れ、呼び出し側のレビューが速くなる。
- クエリを自由に組み合わせて表明、ログ、テストの検証に使える。
- コマンドの数が絞られ、「状態が変わる箇所」を一覧できる。
- CQRS やイベントソーシングへ進む場合の、メソッド単位での下地。

### 使い方の手順
1. クラスの公開メソッドを列挙し、それぞれが「状態を変えるか」「値を返すか」の 2 軸で分類する。
2. 両方を満たすメソッドを見つけたら、コマンド（`void` または結果通知のみ）とクエリ（副作用なし）に分割する。分割後のクエリは、コマンドの後に呼ぶことで以前の戻り値を得られるようにする。
3. 命名規約を決める。クエリは名詞または `is/has/get`、コマンドは動詞（`register`, `cancel`, `apply`）とする。
4. 意図的に例外とするメソッド（`Stack.pop()`、`Iterator.next()`、`compareAndSet` のような原子操作）は、その理由をコメントや設計文書に残す。
5. 可能ならレビューチェックリストや静的解析に「戻り値のあるメソッドがフィールドを書き換えていないか」を加える。

## 具体例
8 人チームで運用する会員ポイント管理システムに、`PointAccount.getBalance()` が「残高を返す前に、期限切れポイントを失効させる」処理を内包しているメソッドがあった。残高照会画面を開くたびに失効処理が走り、レポートバッチが月末残高を集計する際に「照会したユーザーだけ数字が変わる」不整合が発生した。

```java
// before: クエリのふりをしたコマンド
public Money getBalance() {
    expirePoints(clock.today());   // 状態変更
    return balance;
}

// after: コマンドとクエリを分離
public void expirePointsAsOf(LocalDate date) { /* 失効処理のみ */ }
public Money balance() { return balance; }               // 副作用なし
public Money balanceAsOf(LocalDate date) {               // 参照用の計算クエリ
    return balance.minus(expiringOnOrBefore(date));
}
```

分離後は、失効処理を日次バッチ（コマンド）に集約し、照会画面とレポートは `balance()` / `balanceAsOf()` だけを呼ぶようにした。単体テストでも、`balanceAsOf()` を何度呼んでも結果が変わらないことを前提にできるようになった。

## 注意点と限界
- 厳密に適用できない典型例として、Meyer 自身も Fowler も `Stack.pop()` を挙げている。取り除いた要素を返す操作は、分離すると `top()` と `remove()` の 2 回呼び出しになり、便利さを損なう。
- マルチスレッド環境では、「読んでから書く」を 2 つのメソッドに分けると、その間に他スレッドが介入する競合状態が生じる。`incrementAndGet()` や `compareAndSet()` のような原子操作は CQS に反するが、正当性のために必要である。
- 遅延初期化、メモ化、ログ記録のような「観測不能な副作用」をどこまで許すかは判断が要る。「観測可能な状態」の定義をチームで揃えておかないと、原則の適用がぶれる。
- 言語による支援は限られる。C++ の `const` メンバ関数は近い仕組みだが、Java にはクエリを言語レベルで保証する手段がない。規約と検査で守ることになる。
- CQS を守っただけでは、コマンドの戻り値をどう扱うか（ID の返却、結果通知、例外）は決まらない。「コマンドは値を返さない」を字義どおりに守ると、生成した ID を返せないなどの不便が生じるため、多くの実務では「新しい状態を変える情報を返さない」程度に緩めて運用する。

## 関連する理論
- [Tell, Don't Ask](tell-dont-ask.md) — 「命じる」メソッドをコマンドとして設計する際の指針。
- [最小驚きの原則](principle-of-least-astonishment.md) — 「取得メソッドが状態を変えない」という期待に応えることは驚きを減らす。
- [契約による設計](../../requirements-engineering/05-specification/design-by-contract.md) — 表明の中でクエリを安全に呼べることが CQS の主要な動機。
- [イベントソーシングと CQRS](../05-data-and-state/event-sourcing-and-cqrs.md) — CQS をアーキテクチャレベルに拡張したパターン。
- [冪等性](../05-data-and-state/idempotency.md) — クエリの副作用なしと、コマンドの繰り返し安全性は補完関係にある。
- [結合度と凝集度](coupling-and-cohesion.md) — コマンドとクエリを分けることで、メソッドの凝集が高まる。

## 参考文献・リンク
- Bertrand Meyer "Object-Oriented Software Construction, 2nd edition"（著者サイトの全文 PDF）: https://bertrandmeyer.com/wp-content/upLoads/OOSC2.pdf
- Eiffel Software "CA004 - Command-Query Separation"（EiffelStudio Code Analyzer）: https://www.eiffel.org/doc/eiffelstudio/CA004_-_Command-Query_Separation
- Martin Fowler bliki "CommandQuerySeparation" (2005): https://martinfowler.com/bliki/CommandQuerySeparation.html
- Martin Fowler bliki "CQRS" (2011): https://martinfowler.com/bliki/CQRS.html
- Wikipedia "Command–query separation": https://en.wikipedia.org/wiki/Command%E2%80%93query_separation
- Wikipedia "Object-Oriented Software Construction": https://en.wikipedia.org/wiki/Object-Oriented_Software_Construction
