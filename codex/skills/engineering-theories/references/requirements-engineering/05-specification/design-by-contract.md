# 契約による設計（Design by Contract）

> 呼び出し側と提供側の責務を「事前条件・事後条件・不変条件」として明文化し、インタフェース仕様を検証可能な契約にする。

## 概要
Design by Contract（DbC）は、Bertrand Meyer がプログラミング言語 Eiffel の設計思想として提唱した手法で、ソフトウェア部品同士の関係を商取引の契約になぞらえる。呼び出し側（client）は事前条件（precondition）を満たす義務を負い、その見返りに提供側（supplier）は事後条件（postcondition）を保証する。クラス全体で常に保たれるべき性質は不変条件（invariant）として書く。理論的背景は Hoare 論理の三つ組 {P} Q {R}（前提 P で Q を実行し終了すれば R が成り立つ）であり、DbC はこれをクラスとメソッドの単位で実用化したものといえる。要求工学の文脈では、API・モジュール境界・サービス間インタフェースの仕様を「誰が何を保証するか」の形で曖昧さなく記述する道具になる。

## 提唱者と出典
- Bertrand Meyer, "Applying 'Design by Contract'", *IEEE Computer*, Vol. 25, No. 10, 1992
- Bertrand Meyer, *Object-Oriented Software Construction*, Prentice Hall, 1988（第 2 版 1997）
- C. A. R. Hoare, "An Axiomatic Basis for Computer Programming", *Communications of the ACM*, 1969（理論的基盤）

## 中核となる考え方
- **事前条件（require）**: 操作を呼ぶ前に成立していなければならない条件。満たすのは呼び出し側の責務であり、提供側は満たされない場合の動作を保証しなくてよい。
- **事後条件（ensure）**: 事前条件が満たされた呼び出しの終了時に提供側が保証する条件。`old` 式で呼び出し前の値を参照できる。
- **不変条件（invariant）**: オブジェクトの生成後、公開操作の前後で常に成り立つ性質。
- **義務と利益の対称性**: 契約は両者に義務と利益を配分する。事前条件が強いほど提供側は楽になり、呼び出し側の負担が増える。この配分を明示することが仕様の役割である。
- **継承との整合**: サブクラスは事前条件を弱めることはできても強めてはならず、事後条件は強められても弱めてはならない（Liskov 置換原則と同じ方向）。
- **契約違反 = バグの所在**: 事前条件違反は呼び出し側のバグ、事後条件・不変条件違反は提供側のバグと、責任の所在が機械的に決まる。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 公開 API、ライブラリ、マイクロサービス間のインタフェース仕様を書くとき
- 「不正な入力に対してどうすべきか」の責任分界が曖昧で、防御的コードが二重三重に書かれているとき
- 要求の「正確・検証可能」性を実行時アサーションで担保したいとき

### 何が得られるか
- 入力の妥当性責任がどちらにあるかを明記したインタフェース仕様
- 仕様と同期する実行時チェック（テスト・監視の一部として機能する）
- 不変条件によるドメインルール（例: 残高は負にならない）の明示

### 使い方の手順
1. 対象の操作（関数、エンドポイント）ごとに、呼び出し側が守るべき入力条件を列挙し事前条件とする。ここで「誰が検証するか」を決める。
2. 操作終了時に保証する出力・状態変化を事後条件として、呼び出し前の値との関係（old）を含めて書く。
3. 対象オブジェクト（集約、リソース）について常に成り立つべき性質を不変条件として書く。
4. 事前条件違反時の扱い（例外、HTTP 4xx など）と事後条件違反の扱い（内部エラー、5xx）を区別して定義する。
5. 契約を API ドキュメント（OpenAPI の description、型注釈、アサーション）に落とし込む。
6. テストでは事前条件を満たす入力で事後条件を検証し、事前条件を破る入力での挙動も確認する。

## 具体例
Eiffel 風の記法で口座からの引き出し操作を仕様化した例。
```eiffel
class ACCOUNT
feature
  balance: INTEGER

  withdraw (amount: INTEGER)
    require
      positive_amount: amount > 0
      sufficient_funds: amount <= balance
    do
      balance := balance - amount
    ensure
      balance_decreased: balance = old balance - amount
    end

invariant
  balance_non_negative: balance >= 0
end
```
REST API 仕様に翻訳すると次のようになる。
```
POST /accounts/{id}/withdrawals
事前条件（client の責務）: amount は正の整数。amount <= 現在残高。
  違反時: 400 Bad Request（amount <= 0）, 409 Conflict（残高不足）
事後条件（supplier の保証）: 残高は old 残高 - amount に等しい。取引記録が 1 件追加される。
不変条件: どの操作の後も残高 >= 0
```

## 注意点と限界
- 契約は関数的な性質（入力・出力・状態）の記述に強いが、性能や可用性などの非機能要求、時間的順序制約は表現しにくい。
- 事前条件を厳しくしすぎると、呼び出し側に検証負担が集中し、結局二重チェックが生まれる。境界（外部入力か内部呼び出しか）で契約の強さを使い分ける。
- 実行時アサーションは本番で無効化されることが多く、検証は主にテスト・ステージングで行われる。契約の有無と実行の有無を混同しない。
- 契約を言語レベルで支援するのは Eiffel が中心で、他言語ではアサーション・型・ドキュメント規約で近似する必要がある。

## 関連する理論
- [形式仕様](formal-specification.md) — 契約を形式的に検証する延長線
- [ISO 29148 の要求品質特性](iso-29148-requirements-quality.md) — verifiable / unambiguous を満たす手段
- [境界づけられたコンテキスト](../04-analysis/bounded-context.md) — コンテキスト境界に契約を置く
- [検証と妥当性確認](../06-validation/verification-and-validation.md)
- [ユビキタス言語](../04-analysis/ubiquitous-language.md)

## 参考文献・リンク
- Bertrand Meyer, "Applying 'Design by Contract'" (PDF, ETH Zurich): https://se.inf.ethz.ch/~meyer/publications/computer/contract.pdf
- Eiffel Software, "Design by Contract": https://www.eiffel.com/values/design-by-contract/
- Bertrand Meyer, "Applying 'Design by Contract'" (PDF ミラー, Michigan Tech): https://pages.mtu.edu/~aebnenas/teaching/spring2010/cs3141/readings/meyerPDF.pdf
- UNC, "Design by Contract" (講義ノート): https://www.cs.unc.edu/~stotts/COMP145/CRC/DesByContract.html
