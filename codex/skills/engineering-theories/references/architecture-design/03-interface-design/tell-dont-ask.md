# Tell, Don't Ask（Tell, Don't Ask）

> オブジェクトの状態を尋ねて呼び出し側で判断してから指示するのではなく、やりたいことをオブジェクトに「命じる」ことで、データと振る舞いを同じ場所に置け、という原則。

## 概要
Tell, Don't Ask は、オブジェクト指向設計における呼び出し側とオブジェクトの関係を表す原則である。Alec Sharp が *Smalltalk by Example*（McGraw-Hill, 1997）で述べた「手続き型のコードは情報を取得してから判断する。オブジェクト指向のコードはオブジェクトに仕事を命じる」という対比が出発点で、Andy Hunt と Dave Thomas（The Pragmatic Programmers）が 1998 年の記事 "Tell, Don't Ask" と 2003 年の IEEE Software 誌コラム "The Art of Enbugging" で普及させた。Martin Fowler は 2013 年に bliki "TellDontAsk" で解説しつつ、「getter を一切使わない」という極端な解釈には懐疑的な立場を示している。getter で状態を取り出し、`if` で判断し、setter で書き戻す、というコードは、本来オブジェクトの中にあるべきロジックが外に漏れているサインである。

## 提唱者と出典
- Alec Sharp: *Smalltalk by Example: The Developer's Guide* (McGraw-Hill, 1997)。「Procedural code gets information then makes decisions. Object-oriented code tells objects to do things.」の出典。
- Andy Hunt: "Tell, Don't Ask" (Toolshed Newsletter, 1998 年 7 月)。Sharp の言葉を引用し、デメテルの法則と並べて「結合を減らす戦略」として紹介した。
- Andy Hunt, Dave Thomas: "The Art of Enbugging," *IEEE Software*, January/February 2003, Software Construction コラム。「shy code（内気なコード）」の概念とともに Tell, Don't Ask を説明。
- Martin Fowler: bliki "TellDontAsk" (2013 年 9 月 5 日)、および "GetterEradicator" (2006 年 2 月 22 日)。原則の意義と、絶対視することへの留保を述べている。

## 中核となる考え方
- **データと振る舞いを同じ場所に置く**: オブジェクト指向の要点は、データと、そのデータに基づく判断を同じクラスに束ねることにある。呼び出し側が状態を取り出して判断するなら、その判断はオブジェクトの内側に移せるはずである。
- **「尋ねて、判断して、指示する」は臭い**: `if (obj.getX() > obj.getLimit()) obj.doSomething()` という形は、判断のためのルールが呼び出し側に散らばり、複数の呼び出し側で同じ判断が複製される原因になる。
- **shy code**: Hunt と Thomas は、自分の内部を見せず、必要以上に他者と話さないコードを「内気なコード」と呼んだ。Tell, Don't Ask は「どう話すか」、デメテルの法則は「誰と話すか」を制限する、相補的な 2 つのルールである。
- **命じる相手を正しく選ぶ**: 命令を受ける側は、その判断に必要な情報を自分で持っているオブジェクトであるべきである。GRASP の Information Expert と同じ着眼点に立つ。
- **クエリは悪ではない**: Fowler は、オブジェクトが情報を変換して提供する役割を持つことは正当であり、問題は「同じオブジェクトに複数のメソッドを呼んで判断している箇所」であると整理した。すべての getter を消すことが目的ではない。

## 設計での使いどころ
### いつ使うか（トリガー）
- サービスクラスやコントローラに、エンティティの getter を並べた `if` 文が増え、同じ判断ロジックが複数箇所にコピーされている。
- ドメインオブジェクトが getter と setter だけで構成され、ビジネスルールがすべて外側にある（貧血ドメインモデル）。
- 状態遷移のルール（「発送済みなら取消不可」など）を変更するとき、どこを直せばよいか一目で分からない。
- 単体テストで、対象クラスをテストするために大量の getter をモックで固定している。

### 何が得られるか
- ビジネスルールがそれを判断できるオブジェクトに集約され、変更箇所が 1 か所になる。
- 呼び出し側がオブジェクトの内部構造を知らなくてよくなり、結合が下がる。
- オブジェクトが自分の不変条件を守れるようになる（外から setter で壊されない）。
- メソッド名が「何をするか」を語るようになり、コードが仕様として読める。

### 使い方の手順
1. コードレビューやリファクタリングで、「同じオブジェクトの getter を 2 つ以上呼んで `if` で判断している箇所」を探す。
2. その判断が、対象オブジェクト自身が持つ情報だけで下せるかを確認する。下せるなら、判断と後続の処理をまとめて 1 つのメソッドとしてオブジェクト側に移す。
3. メソッド名は「命令」の形（`cancel()`, `applyDiscount()`, `recordValue()`）にし、結果の通知が必要なら戻り値やイベントで返す。
4. 移動後、呼び出し側から不要になった getter/setter を削除する。ただし表示や永続化のために必要なクエリは残す。
5. 判断に複数オブジェクトの情報が必要な場合は無理に 1 つに寄せず、ドメインサービスや値オブジェクトへの抽出を検討する。

## 具体例
8 人チームで開発している会員制 EC の業務システムで、注文取消の可否判定が `OrderController` と `BatchCancelJob` の 2 か所に別々に書かれており、「発送準備中も取消可能にする」という仕様変更で片方だけ直して障害を起こした。

```java
// before: 尋ねて、判断して、指示する
if (order.getStatus() == Status.PAID
        && !order.getShipment().isDispatched()
        && order.getCancelRequests().isEmpty()) {
    order.setStatus(Status.CANCELLED);
    order.setCancelledAt(clock.now());
}

// after: 命じる
order.cancel(clock.now());   // 可否判定と状態変更は Order の中

public final class Order {
    public void cancel(Instant at) {
        if (!isCancellable()) throw new OrderNotCancellableException(id);
        this.status = Status.CANCELLED;
        this.cancelledAt = at;
    }
    private boolean isCancellable() { /* 状態と出荷状況から判断 */ }
}
```

`Order.cancel()` に判断を寄せた後は、仕様変更が `isCancellable()` の 1 か所で済み、`OrderController` と `BatchCancelJob` は同じメソッドを呼ぶだけになった。`getStatus()` は画面表示のために残したが、setter は削除した。

## 注意点と限界
- Fowler が指摘するように、Tell, Don't Ask を「getter 禁止」と読むのは行き過ぎである。情報を返すことが役割のオブジェクト（レポート、DTO、値オブジェクト）は、当然クエリを提供する。
- 判断に必要な情報が複数オブジェクトにまたがる場合、1 つのオブジェクトに無理に命令を寄せると、そのオブジェクトが他のオブジェクトへの依存を抱え込み、かえって結合が増える。
- 命令メソッドの戻り値をなくしすぎると、呼び出し側が結果を知る手段を失う。CQS と組み合わせ、「命令は状態を変え、結果は別のクエリかイベントで知る」設計を明示する必要がある。
- 層をまたぐ場合（プレゼンテーション層が表示のためにドメインの状態を読む）は「尋ねる」のが正当であり、原則の適用範囲はドメインロジックの置き場所に限るべきである。
- Fowler は自身のプログラミングではこの原則を強く意識していないとも述べており、設計判断の一手段であって普遍的な規則ではない。

## 関連する理論
- [デメテルの法則](law-of-demeter.md) — 「誰と話すか」を制限する相補的ルール。Hunt が 1998 年の記事で並べて紹介。
- [コマンド・クエリ分離（CQS）](command-query-separation.md) — 「命じる」メソッドと「尋ねる」メソッドを分ける設計規約。
- [結合度と凝集度](coupling-and-cohesion.md) — 判断ロジックをデータの持ち主に寄せることは凝集度を高める。
- [貧血ドメインモデル](../04-domain-modeling/anemic-domain-model.md) — Tell, Don't Ask が守られていないドメインモデルの典型。
- [不変条件と常に正しいドメインモデル](../04-domain-modeling/invariants-always-valid.md) — オブジェクト自身が状態変更を担うことで不変条件を守る。
- [GRASP](../10-governance-and-review/grasp.md) — Information Expert は「判断に必要な情報を持つ者に責務を割り当てる」という同じ発想。

## 参考文献・リンク
- Martin Fowler bliki "TellDontAsk" (2013): https://martinfowler.com/bliki/TellDontAsk.html
- Martin Fowler bliki "GetterEradicator" (2006): https://martinfowler.com/bliki/GetterEradicator.html
- Andy Hunt "Tell, Don't Ask" (Toolshed Newsletter, 1998): https://toolshed.com/articles/1998-07-01-TellDontAsk.html
- Andy Hunt, Dave Thomas "The Art of Enbugging" (IEEE Software, Jan/Feb 2003, PDF): https://media.pragprog.com/articles/jan_03_enbug.pdf
- Alec Sharp "Smalltalk by Example: The Developer's Guide" (Google Books): https://books.google.com/books?vid=ISBN0079130364&hl=en
