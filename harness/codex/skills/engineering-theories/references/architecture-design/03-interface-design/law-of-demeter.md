# デメテルの法則（Law of Demeter）

> メソッドは「直接の友人」（自分自身、引数、自分が生成したオブジェクト、自分の部品）のメソッドだけを呼び、他人から受け取ったオブジェクトの内部にまで手を伸ばすな、という結合を限定するスタイルルール。

## 概要
デメテルの法則（Law of Demeter、LoD）は、オブジェクト指向プログラムにおいて「あるメソッドがどのオブジェクトにメッセージを送ってよいか」を制限するスタイルルールである。1987 年秋、Northeastern University の Demeter Project で Ian Holland が発見し、Karl Lieberherr、Holland、Arthur Riel の論文 "Object-Oriented Programming: An Objective Sense of Style"（OOPSLA 1988）と、Lieberherr と Holland の "Assuring Good Style for Object-Oriented Programs"（IEEE Software, 1989）で公表された。名前は、開発中だったツール群「Demeter」に由来する。標語は「Only talk to your immediate friends（直接の友人とだけ話せ）」、別名は「最小知識の原則（Principle of Least Knowledge）」。Lieberherr 自身は、これを一般的な低結合原則を具体化し、不必要な結合を明示的に判定可能にしたものと位置付けている。

## 提唱者と出典
- Ian Holland: 1987 年秋に Northeastern University の Demeter Project でスタイルルールを発見。
- Karl J. Lieberherr, Ian Holland, Arthur J. Riel: "Object-Oriented Programming: An Objective Sense of Style," OOPSLA '88, San Diego, pp. 323–334 (1988)。短縮版が IEEE Computer, June 1988 に掲載。
- Karl J. Lieberherr, Ian Holland: "Assuring Good Style for Object-Oriented Programs," *IEEE Software*, September 1989, pp. 38–48。クラス形式と、クライアント/サプライヤー、acquaintance/preferred supplier という語彙で再定式化した。
- Karl J. Lieberherr: *Adaptive Object-Oriented Software: The Demeter Method with Propagation Patterns* (1996)。法則を Adaptive Programming へ拡張。
- Northeastern University Demeter Project のサイトが法則の一般形式・オブジェクト形式を公開している。

## 中核となる考え方
- **クラス形式の定式化**: オブジェクト O のメソッド M が呼んでよいのは、次のオブジェクトのメソッドに限る。(1) O 自身、(2) M の引数、(3) M の中で生成したオブジェクト、(4) O の直接の部品（フィールド、および自クラスのメソッドが返す型）、(5) スコープ内のグローバル変数。「他のメソッド呼び出しの戻り値」に対してさらにメソッドを呼ぶことが禁じられる。
- **オブジェクト形式とクラス形式**: Lieberherr は、本当に欲しいのは実行時のオブジェクト間関係についての「オブジェクト形式」だが、その静的判定は決定不能なので、効率的に検査できる「クラス形式」を用いると説明している。オブジェクト形式は実行時検査（アスペクト指向で実装できる）で違反を検出する。
- **構造への仮定を減らす**: `a.getB().getC().doIt()` は、A が B を持ち B が C を持つという構造を呼び出し側が知っていることを意味する。構造が変わるとこの呼び出し側がすべて壊れる。法則は、その知識を A の中に閉じ込めよ、と要求する。
- **メソッド単位で狭く、クラス単位で広く**: Lieberherr は、法則を守るとメソッドのインターフェースは狭くなる一方、委譲メソッドが増えてクラスのインターフェースは広くなる、というトレードオフを明示している。Demeter Project はこれを Adaptive Programming で解決しようとした。
- **情報過負荷の制御が動機**: 短期記憶に保持できる項目数は限られる。「密接に関係するもの」だけを扱うことで、1 つのメソッドを理解するために必要な知識を減らす。

## 設計での使いどころ
### いつ使うか（トリガー）
- `order.getCustomer().getAddress().getPostalCode()` のようなメソッドチェーン（train wreck）が複数箇所に現れ、モデル構造の変更が広範囲に波及する。
- あるクラスの内部構造（コレクションの型、関連の持ち方）を変えたら、無関係に見えるクラスのテストが大量に落ちた。
- モックを使った単体テストで、モックがモックを返す入れ子の設定が必要になっている。
- 結合度レビューで「どこまでが許容範囲か」の線引きが人によってぶれる。

### 何が得られるか
- 「呼んでよい相手」の明確な判定基準。結合度の議論を「感覚」から「チェック可能なルール」へ変えられる。
- 内部構造の変更が、その構造を所有するクラスに閉じる（変更の局所化）。
- テストで用意すべき協調オブジェクトが「直接の友人」だけになり、テストの準備が簡単になる。
- 委譲メソッドの追加を通じて、クラスの責務（何を代行して答えるか）が明示される。

### 使い方の手順
1. レビュー対象のメソッドで、メソッド呼び出しの戻り値に対してさらにメソッドを呼んでいる箇所（`x.m().n()`）を列挙する。
2. 各箇所について、戻り値の型が「値オブジェクト・不変データ（文字列、数値、コレクションの読み取り）」か「構造を持つ協調オブジェクト」かを区別する。前者は法則の対象外として扱ってよい（流暢な API や Stream も同様）。
3. 後者について、呼び出し側が本当に必要としている「問い」を一言で表し（「配送先の郵便番号は？」）、その問いに答える委譲メソッドを直接の友人に追加する。
4. 委譲メソッドが単なる転送だらけになる場合は、責務の置き場所自体を見直す（Tell, Don't Ask の適用、値オブジェクトの導入）。
5. ArchUnit などの静的検査やレビューチェックリストに「戻り値に対するチェーン呼び出し」の観点を組み込む。

## 具体例
8 人チームが保守する物流管理システムで、配送料計算が `order.getCustomer().getShippingAddress().getPrefecture().getRegion()` を各所で辿っていた。顧客モデルを「住所を複数持てる」形に変更した際、`getShippingAddress()` の意味が変わり、料金計算、帳票出力、通知メールの 3 モジュールが同時に壊れた。

```java
// before: Order → Customer → Address → Prefecture → Region と 4 段辿る
Region region = order.getCustomer().getShippingAddress().getPrefecture().getRegion();
Money fee = feeTable.lookup(region, order.totalWeight());

// after: Order が「配送先の地域」を答える。内部構造は Order/Customer に閉じる
Money fee = feeTable.lookup(order.shippingRegion(), order.totalWeight());

public final class Order {
    public Region shippingRegion() {
        return shippingAddress.region();   // Address が地域を答える
    }
}
```

変更後、顧客モデルの改修は `Order.shippingRegion()` と `Address.region()` の実装に閉じ、3 モジュールは再コンパイルすら不要になった。レビューでは「チェーンの深さ」ではなく「戻り値の構造を仮定しているか」を判定基準にすることで、`stream().filter().map()` のような流暢な API を誤って指摘しないよう合意した。

## 注意点と限界
- 「ドットを 1 つだけ使え」という簡略化は原典の意図と異なる。法則が禁じるのは他人の内部構造への依存であり、値オブジェクトや流暢なインターフェース、Stream API のチェーンは対象ではない。Practicing Ruby の考古学的な整理も、原論文が許容パターンを慎重に区別していたことを指摘している。
- 機械的に守ると委譲メソッドが大量に増え、クラスのインターフェースが肥大化する。Lieberherr 自身が「クラス単位では広いインターフェースになる」という代償を認めており、Brad Appleton は時間・空間のオーバーヘッドも指摘している。
- 委譲メソッドが単なる「転送」の連鎖になると、構造の知識が隠れただけで結合は減っていない場合がある。責務の再配置（Tell, Don't Ask）と組み合わせる必要がある。
- データ転送オブジェクト（DTO）や設定オブジェクトのような「構造そのものが契約」のケースでは、構造を辿ることが正当であり、法則の適用範囲外と考えるべきである。
- クラス形式は静的に検査できるが、実際に問題となるのは実行時のオブジェクト構造（オブジェクト形式）であり、静的検査で合格しても設計上の問題が残ることがある。

## 関連する理論
- [結合度と凝集度](coupling-and-cohesion.md) — Lieberherr は LoD を低結合原則の具体化と位置付けている。
- [Tell, Don't Ask](tell-dont-ask.md) — 「誰と話すか」(LoD) と「どう話すか」(TDA) を組み合わせて shy code を作る。
- [情報隠蔽](../01-decomposition/information-hiding.md) — 他クラスの内部構造を仮定しないことは、情報隠蔽を呼び出し側から支える。
- [エンティティ・値オブジェクト・集約](../04-domain-modeling/entity-value-object-aggregate.md) — 集約ルートを通じてのみ内部へアクセスする設計は LoD と同じ方向を向く。
- [アーキテクチャテスト（ArchUnit）](../10-governance-and-review/archunit.md) — 法則の一部を自動検査に落とし込む手段。
- [GRASP](../10-governance-and-review/grasp.md) — Low Coupling と Indirection の観点で LoD を位置付けられる。

## 参考文献・リンク
- Northeastern University, Demeter Project "Law of Demeter (General Formulation)": https://www2.ccs.neu.edu/research/demeter/demeter-method/LawOfDemeter/general-formulation.html
- Northeastern University, Demeter Project "Object Form of the Law of Demeter": https://www2.ccs.neu.edu/research/demeter/demeter-method/LawOfDemeter/object-formulation.html
- Northeastern University, Demeter Project "Assuring Good Style for Object-Oriented Programs"（1988 OOPSLA 論文と 1989 IEEE Software 論文の書誌）: https://www2.ccs.neu.edu/research/demeter/biblio/LoD.html
- Brad Appleton "Introducing Demeter and its Laws": https://www.bradapp.com/docs/demeter-intro.html
- Practicing Ruby "The Law of Demeter: Some archaeological notes": https://practicingruby.com/articles/demeter-archaeology
- Wikipedia "Law of Demeter": https://en.wikipedia.org/wiki/Law_of_Demeter
