# EARS 記法（Easy Approach to Requirements Syntax）

> 自然言語の要求文を 5 つの定型パターン（While / When / If-then / Where + shall）に制約し、曖昧さと抜けを減らす。

## 概要
EARS は、Rolls-Royce の Alistair Mavin らがジェットエンジン制御システムの耐空性規制を分析する中で考案し、2009 年の IEEE 国際要求工学会議（RE'09）で発表した要求記述法である。形式言語を導入せず、自然言語の語順と少数のキーワード（While, When, If ... then, Where, shall）だけを固定することで、「いつ・どの状態で・何が起きたら・システムは何をすべきか」を一文に明示させる。導入コストが極めて低い一方で、曖昧・冗長・条件抜けといった典型的な要求文の問題を大きく減らせるため、Airbus、Bosch、Intel、NASA、Siemens など多数の組織で採用されている。

## 提唱者と出典
- Alistair Mavin, Philip Wilkinson, Adrian Harwood, Mark Novak, "Easy Approach to Requirements Syntax (EARS)", *Proceedings of the 17th IEEE International Requirements Engineering Conference (RE'09)*, 2009
- 公式ガイド: alistairmavin.com/ears

## 中核となる考え方
- **汎用テンプレート**: `While <前提条件>, when <トリガー>, the <システム名> shall <システム応答>`。前提条件とトリガーは省略可能で、その組合せがパターンを決める。
- **Ubiquitous（常時）**: `The <system> shall <response>` — 条件なしに常に成り立つ要求。
- **State-driven（状態駆動）**: `While <state>, the <system> shall <response>` — 特定の状態にある間だけ有効。
- **Event-driven（事象駆動）**: `When <trigger>, the <system> shall <response>` — 事象の検知に対する応答。
- **Unwanted behaviour（望ましくない事象）**: `If <trigger>, then the <system> shall <response>` — 故障・異常入力など望ましくない状況への対処。「If」を望ましくない事象専用に使うのが特徴。
- **Optional feature（オプション機能）**: `Where <feature>, the <system> shall <response>` — 構成やバリアントに依存する要求。
- **Complex（複合）**: 上記キーワードを組み合わせる（`While ..., when ..., the <system> shall ...`）。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 自然言語の要求文をレビューすると「いつ」「どの状態で」が抜けている、と指摘が繰り返されるとき
- 安全関連システムや組込み制御など、条件の網羅が重要な領域
- 要求文を多数の供給者・チームで共有し、解釈のばらつきを抑えたいとき

### 何が得られるか
- 要求文ごとに条件（状態・事象）と応答が明確になり、検証可能性が上がる
- 「Unwanted behaviour が一つもない」といったパターン別の集計で、異常系の抜けを機械的に発見できる
- 形式手法の前段階として、条件分岐の構造がすでに整理されている

### 使い方の手順
1. 対象システムの名前を固定し、文の主語を必ず「the <system>」にする（利用者や環境を主語にしない）。
2. 既存の要求文を一つずつ読み、5 パターンのどれに当たるかを分類する。分類できない文は複数要求の混在か条件抜けの疑いがある。
3. 各文を該当パターンのテンプレートに書き直す。一文一要求（singular）を守る。
4. State-driven / Event-driven の要求ごとに「その状態・事象で望ましくないことは何か」を問い、Unwanted behaviour 要求を追加する。
5. 用語（状態名、事象名）を用語集と突き合わせて統一する。
6. パターン別に件数を集計し、偏り（Ubiquitous ばかり等）を要求レビューの論点にする。

## 具体例
オンライン決済サービスの要求を EARS で書き直した例。
```
[Ubiquitous]
The payment service shall log every payment request with a unique request ID.

[Event-driven]
When a payment request is received, the payment service shall validate the card
token within 200 ms.

[State-driven]
While the payment gateway is in maintenance mode, the payment service shall
queue incoming payment requests instead of forwarding them.

[Unwanted behaviour]
If the payment gateway does not respond within 5 seconds, then the payment
service shall cancel the request and return error code GATEWAY_TIMEOUT.

[Optional feature]
Where the merchant has enabled 3-D Secure, the payment service shall redirect
the customer to the issuer authentication page before capturing the payment.

[Complex]
While the merchant account is suspended, when a payment request is received,
the payment service shall reject the request with error code ACCOUNT_SUSPENDED.
```

## 注意点と限界
- EARS は「文の形」を整えるだけで、内容の正しさや網羅性は保証しない。条件の洗い出し自体は状態遷移分析やユースケースの拡張と組み合わせる。
- 複雑な時相制約（順序、期限の連鎖）は一文に収まりにくく、無理に書くと Complex パターンが肥大化する。その場合は [形式仕様](formal-specification.md) を検討する。
- 英語の shall 文を前提としているため、日本語で運用する場合は「〜のとき、システムは〜しなければならない」など語順と語彙を組織内で統一する必要がある。
- ユーザー体験や目的（why）は表現できない。ストーリーやゴールモデルと役割分担する。

## 関連する理論
- [ISO 29148 の要求品質特性](iso-29148-requirements-quality.md) — EARS は unambiguous / singular / verifiable を満たす手段
- [状態遷移とデータフロー](../04-analysis/state-transition-and-dataflow.md) — State-driven 要求の状態を導出
- [ユースケース](use-cases.md) — 拡張シナリオを Unwanted behaviour 要求に変換
- [形式仕様](formal-specification.md)
- [ユビキタス言語](../04-analysis/ubiquitous-language.md)

## 参考文献・リンク
- Alistair Mavin, "EARS: Easy Approach to Requirements Syntax | Official Guide": https://alistairmavin.com/ears/
- Mavin et al., "Easy Approach to Requirements Syntax (EARS)" (Semantic Scholar): https://www.semanticscholar.org/paper/Easy-Approach-to-Requirements-Syntax-(EARS)-Mavin-Wilkinson/5466f9106088146dd583fc98bc69b2a5a5935641
- Mavin & Wilkinson, EARS 論文 PDF（講義用ミラー）: https://ccy05327.github.io/SDD/08-PDF/Easy%20Approach%20to%20Requirements%20Syntax%20(EARS).pdf
- Wikipedia, "Easy Approach to Requirements Syntax": https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax
