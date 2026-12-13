# 形式仕様（Formal Specification: Alloy / TLA+ / Z）

> 数学的に定義された記法でシステムの状態と振る舞いを記述し、モデル検査でテストでは到達できない反例を機械的に探す。

## 概要
形式仕様は、自然言語の代わりに集合論・述語論理・時相論理といった数学的基盤を持つ記法で要求や設計を記述する手法である。Z 記法（Oxford、1980 年代）はスキーマによる状態と操作の記述、TLA+（Leslie Lamport）は時相論理による並行・分散システムの振る舞い記述、Alloy（Daniel Jackson）は関係論理による構造モデルの軽量な記述と自動解析を特徴とする。TLA+ の TLC や Alloy Analyzer はモデル検査器を備え、「この不変条件が破られる実行列は存在するか」を有限範囲で網羅的に探索する。安全性、並行性、データ整合性が致命的で、テストでは稀な実行順序を再現できない場面で価値を発揮する。

## 提唱者と出典
- J. M. Spivey, *The Z Notation: A Reference Manual*, Prentice Hall, 1989（第 2 版 1992）。ISO/IEC 13568:2002 として標準化
- Leslie Lamport, *Specifying Systems: The TLA+ Language and Tools for Hardware and Software Engineers*, Addison-Wesley, 2002
- Daniel Jackson, *Software Abstractions: Logic, Language, and Analysis*, MIT Press, 2006（改訂版 2012）

## 中核となる考え方
- **状態と遷移の明示**: システムを状態変数の集合と、状態を変える操作（アクション）として定義する。TLA+ では Init と Next の述語、Z では状態スキーマと操作スキーマで表す。
- **不変条件と時相性質**: 「常に成り立つべき性質」（安全性: 悪いことが起きない）と「いずれ成り立つ性質」（活性: 良いことがいつか起きる）を分けて書く。
- **抽象化**: 実装の詳細を捨て、問題の本質だけをモデル化する。Jackson はこれを「軽量形式手法」と呼び、証明ではなく自動解析に重点を置いた。
- **モデル検査**: 有限のスコープ（例: プロセス 3 個、要素 5 個）で全状態を探索し、性質を破る反例を具体的な実行列として返す。反例は要求の抜けそのものである。
- **小スコープ仮説**: Alloy の設計原理。多くの欠陥は小さな実例でも再現するため、小スコープの網羅探索で十分な信頼が得られる。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 分散システムの整合性（レプリケーション、リーダー選出、冪等性）や並行処理のデッドロック・競合が疑われるとき
- アクセス制御や権限モデルのように、組合せが多く「抜け道」が致命的な仕様
- 安全関連システムで規制上、仕様の一貫性を示す根拠が必要なとき
- 自然言語仕様のレビューで「この場合どうなる」が延々と続き収束しないとき

### 何が得られるか
- 仕様の矛盾や抜けを反例（具体的なシナリオ）として提示できる
- 実装前に設計の誤りを発見できる（Amazon Web Services は TLA+ で本番前に深刻な欠陥を発見した事例を公開している）
- 曖昧さのない仕様文書。用語や状態の定義が一意になる

### 使い方の手順
1. 検証したい性質を先に決める（例: 「同じ注文に対して二重に課金されない」）。性質が決まらないなら形式化はまだ早い。
2. 性質に関係する状態変数と操作だけを抽出し、それ以外を捨てる抽象化を行う。
3. 記法を選ぶ。構造・関係のモデルなら Alloy、並行・分散の振る舞いなら TLA+、状態と操作の厳密な文書化なら Z。
4. Init / 操作 / 不変条件を書き、まず小さいスコープでモデル検査を回す。
5. 反例が出たら、仕様の誤りか要求の抜けかを関係者と判断し、要求文書に反映する。
6. 検証済みモデルを設計・テスト設計のトレース元にし、モデルと実装の対応を文書化する。

## 具体例
在庫引当の「引当済み数は在庫を超えない」という不変条件を TLA+ で書いた例。
```tla
---- MODULE Inventory ----
EXTENDS Naturals
CONSTANT Stock            \* 初期在庫数
VARIABLES reserved, orders

Init == reserved = 0 /\ orders = {}

Reserve(o) ==
  /\ o \notin orders
  /\ reserved < Stock
  /\ reserved' = reserved + 1
  /\ orders' = orders \cup {o}

Release(o) ==
  /\ o \in orders
  /\ reserved' = reserved - 1
  /\ orders' = orders \ {o}

Next == \E o \in 1..10 : Reserve(o) \/ Release(o)

Inv == reserved <= Stock /\ reserved = Cardinality(orders)
====
```
ここで Reserve のガード `reserved < Stock` を落とすと、TLC は `reserved > Stock` に至る実行列を反例として返す。実装でこの条件が「チェックしてから更新」の 2 ステップになっていれば、並行実行で同じ反例が起きることが分かる。

## 注意点と限界
- 学習コストが高く、モデル化できる人材が限られる。全仕様を形式化するのではなく、致命的な性質に絞る。
- モデルは実装ではない。モデルが正しくても、実装がモデルに従っている保証は別途必要（テスト、レビュー、コード生成）。
- モデル検査は有限スコープの探索であり、スコープ外の反例を見逃す可能性がある。無限の保証には定理証明（TLAPS 等）が要る。
- 抽象化を誤ると「検証したい性質を最初から満たすモデル」になる。性質の定義とモデルの妥当性は関係者のレビューを要する。

## 関連する理論
- [契約による設計](design-by-contract.md) — 事前・事後条件を操作単位で書く軽量版
- [EARS 記法](ears-notation.md) — 自然言語で条件構造を整えた上で形式化に進む
- [状態遷移とデータフロー](../04-analysis/state-transition-and-dataflow.md) — 形式モデルの状態を導く
- [品質属性シナリオ](../04-analysis/quality-attribute-scenarios.md)
- [検証と妥当性確認](../06-validation/verification-and-validation.md)
- [問題フレーム](../01-problem-framing/problem-frames.md) — Jackson の問題フレームとの思想的連続性

## 参考文献・リンク
- Leslie Lamport, "My TLA+ Home Page": https://lamport.azurewebsites.net/tla/tla.html
- Leslie Lamport, "Learning TLA+": https://lamport.azurewebsites.net/tla/learning.html
- Alloy Tools, *Software Abstractions* 書籍ページ: https://alloytools.org/book.html
- Formal Software Design with Alloy 6, "An overview of Alloy": https://haslab.github.io/formal-software-design/overview/index.html
- J. M. Spivey, *The Z Notation: A Reference Manual*, 2nd ed. (PDF): https://www.rose-hulman.edu/class/cs/cs415/zrm.pdf
- Leslie Lamport, *Specifying Systems* (Amazon): https://www.amazon.com/Specifying-Systems-Language-Hardware-Engineers/dp/032114306X
