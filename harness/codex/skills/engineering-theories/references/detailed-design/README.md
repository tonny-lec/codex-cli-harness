# 詳細設計の理論マップ: いつ、どの理論を使うか

SDLC の詳細設計（内部設計）工程、つまりクラス・型・関数・並行処理・境界といった「コードの形を決める」段階に関わる理論を、5 つの場面に分けて整理したものです。アーキテクチャ集が構造を、基本設計集が画面・テーブル・API を扱うのに対し、ここは Java で書くときの単位で判断を扱います。

各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

関連する理論集: [要求工学](../requirements-engineering/README.md)、[アーキテクチャ・設計](../architecture-design/README.md)、[基本設計](../basic-design/README.md)。SOLID、GRASP、結合度と凝集度、コードの臭い、深いモジュール、Parse don't validate などはアーキテクチャ集のドキュメントへリンクしています。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

## 目次

1. [クラスと責務を決める](#場面-1-クラスと責務を決める)
2. [型と状態で業務を表す](#場面-2-型と状態で業務を表す)
3. [関数と複雑さを抑える](#場面-3-関数と複雑さを抑える)
4. [並行処理を設計する](#場面-4-並行処理を設計する)
5. [境界と変換を決める](#場面-5-境界と変換を決める)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

## 場面 1: クラスと責務を決める

**トリガー:** 「パターンを当てはめたクラスが増えて読めない」「継承階層が 4 段になった」「コンストラクタの引数が 8 個」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [GoF デザインパターンの使いどころと乱用（Gamma ほか, Kerievsky）](01-class-and-object/gof-patterns-usage.md) | 「ここは Factory で」とパターン名から設計が始まるとき | 問題から入ってパターンに向かう順序と、頻出 6 パターンの適用条件 |
| ★ [継承より合成（GoF, Bloch）](01-class-and-object/composition-over-inheritance.md) | 共通処理のために基底クラスを作ろうとしているとき | 委譲とインターフェースで置き換える基準と、継承が許される条件 |
| ★ [不変オブジェクトと防御的コピー（Bloch, Goetz）](01-class-and-object/immutable-objects.md) | setter だらけのクラスの状態がどこで変わったか追えないとき | 不変にする手順と、record の使いどころ |
| [オブジェクト生成のパターン（Bloch）](01-class-and-object/object-creation-patterns.md) | コンストラクタのオーバーロードが増え続けるとき | static factory と Builder の選択 |
| [Object Calisthenics（Bay）](01-class-and-object/object-calisthenics.md) | 若手にカプセル化の感覚を身に付けさせたいとき | 練習用の 9 つの制約と、本番に持ち込まない線引き |
| [GRASP（Larman）](../architecture-design/10-governance-and-review/grasp.md) | 「この責務はどのクラスが持つべきか」を判断するとき | 情報エキスパート・生成者・コントローラなど 9 パターン |
| [結合度と凝集度（Constantine）](../architecture-design/03-interface-design/coupling-and-cohesion.md) | レビューで「密結合」と言いたいとき | どの段階の結合かを名指しできる語彙 |

## 場面 2: 型と状態で業務を表す

**トリガー:** 「null チェックが各所に散っている」「ステータス列と null 許容フィールドの組合せで不正な状態が作れる」「区分値の分岐が 10 箇所にコピーされている」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [Null の扱い（Hoare, Woolf, Goetz）](02-types-and-state/null-handling.md) | NullPointerException が本番で繰り返されるとき | null の意味の区別、Optional の使用範囲、Null Object |
| ★ [代数的データ型とデータ指向プログラミング（Goetz, Wlaschin）](02-types-and-state/algebraic-data-types.md) | 「取りうる状態」より多くの組合せを型が許しているとき | sealed と record で不正な状態を表現不能にし、switch で網羅性を検査 |
| [状態機械の実装（GoF, Harel）](02-types-and-state/state-machine-implementation.md) | ステータス更新の if 文が散らばり、不正遷移が起きるとき | 遷移表を先に書き、enum・State・sealed のどれで実装するかの基準 |
| [Specification パターン（Evans & Fowler）](02-types-and-state/specification-pattern.md) | 業務ルールの判定が service 層の private メソッドに埋もれているとき | 合成可能なルールオブジェクト |
| ★ [列挙型とマスタテーブルの使い分け（Bloch）](02-types-and-state/enum-vs-master-table.md) | 「区分」を enum にするか DB にするかで毎回迷うとき | コードで分岐するか業務側が増やすか、の判断基準 |
| [Parse, don't validate（King）](../architecture-design/04-domain-modeling/parse-dont-validate.md) | 同じ入力検証が複数の層で繰り返されているとき | 検証済みであることを型で表す値オブジェクト |

## 場面 3: 関数と複雑さを抑える

**トリガー:** 「1 メソッドが 200 行」「ネストが 5 段」「名前を見ても何をするか分からない」「ORM を使っているのに SQL を知らないと直せない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [Functional Core, Imperative Shell（Bernhardt）](04-functions-and-complexity/functional-core-imperative-shell.md) | 判断ロジックのテストに DB とモックが大量に要るとき | 純粋な判断と副作用のある実行を分ける構造 |
| [漏れのある抽象化の法則（Spolsky）](04-functions-and-complexity/leaky-abstractions.md) | 「ORM を使えば SQL は不要」という前提で障害が起きたとき | 抽象は漏れる、という前提での学習と設計の判断 |
| ★ [ルーチン設計の指針（McConnell）](04-functions-and-complexity/routine-design.md) | メソッドの長さ・引数・分岐をレビューで指摘したいとき | 凝集・引数の順序と数・ガード節の基準 |
| [循環的複雑度と認知的複雑度（McCabe, Campbell）](04-functions-and-complexity/complexity-metrics.md) | 「複雑すぎる」を数値で示したいとき | 経路数と読みにくさの 2 指標と、ゲートにする閾値 |
| ★ [命名の原則（Beck, Martin, Ousterhout）](04-functions-and-complexity/naming.md) | get/find/fetch の使い分けが人によって違うとき | 意図を表す名前と、チームで揃える語彙 |
| [コードの臭い（Beck, Fowler）](../architecture-design/10-governance-and-review/code-smells.md) | 指摘を主観でなく名前で伝えるとき | 臭いと対応するリファクタリングの対応表 |

## 場面 4: 並行処理を設計する

**トリガー:** 「本番でだけ起きる件数ずれ」「Spring の Bean にフィールドで状態を持っていた」「非同期処理の例外がどこにも出ない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [スレッド安全性の 3 戦略（Goetz）](03-concurrency/thread-safety-strategies.md) | 共有可変状態に synchronized を足そうとしているとき | 共有しない・可変にしない・同期する、の検討順序 |
| [構造化並行性（Sústrik, Smith, Java 21）](03-concurrency/structured-concurrency.md) | スレッドの漏れや例外の消失が起きたとき | 並行タスクの寿命をスコープに閉じる構造と、Virtual Threads の使いどころ |
| [不変オブジェクトと防御的コピー（Bloch, Goetz）](01-class-and-object/immutable-objects.md) | 共有されるオブジェクトが可変のとき | 不変にすることで同期を不要にする手段 |
| [楽観ロックと悲観ロック](../architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md) | DB 側の同時更新の競合が発生したとき | 競合頻度で選ぶロック方式 |
| [トランザクション分離レベルと異常（Berenson ほか）](../basic-design/04-batch-and-transaction/transaction-isolation-levels.md) | 「READ COMMITTED で何が起きるか」をチームが言えないとき | ロストアップデート・ライトスキューの名前と対策 |

## 場面 5: 境界と変換を決める

**トリガー:** 「エンティティをそのまま JSON で返している」「@Transactional の付け方が人によって違う」「時刻に依存するテストが月末に落ちる」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [テスト容易性の設計（Feathers, Meszaros, Hevery）](05-boundaries/testability-design.md) | テストを書くために本番コードを歪めているとき | 時計と乱数の注入、Humble Object、static と new の隔離 |
| ★ [DTO と境界での変換（Fowler）](05-boundaries/dto-and-boundary-mapping.md) | エンティティのフィールド追加で API の応答が変わったとき | 境界ごとの DTO と変換の置き場、Local DTO の過剰の線引き |
| ★ [トランザクション境界の設計（Fowler, Spring）](05-boundaries/transaction-boundary-design.md) | @Transactional の粒度と伝播で障害が起きたとき | ユースケース単位・集約単位の境界と、例外とロールバックの規則 |
| [ヘキサゴナル / クリーンアーキテクチャ](../architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md) | ドメインロジックが厚く、外部との接点が複数あるとき | ポートとアダプタで外部を差し替え可能に |
| [例外設計とエラー処理の方針（Bloch）](../architecture-design/03-interface-design/exception-design.md) | catch して握りつぶす指摘が繰り返されるとき | 回復可能性とリトライ可否で分類した例外の方針 |

## 場面をまたぐ使い方の目安

- **場面 2 と 3 は同じコードを見ている**: 型で不正な状態を消せば分岐が減り、分岐が減れば複雑度が下がる。認知的複雑度が高いメソッドは、まず型（sealed・enum・値オブジェクト）で解けないかを見る。
- **不変性は場面 1・4 の両方に効く**: 不変オブジェクトは責務の明確化にも、スレッド安全にも同時に効く。迷ったら不変にする。
- **Functional Core とテスト容易性は同じ判断**: 判断を純粋関数に寄せれば、時計や DB の注入が要る範囲は薄いシェルだけになる。
- **最初の 3 ヶ月** なら、継承より合成、不変オブジェクト、Null の扱い、ルーチン設計、命名の 5 つでコードレビューの指摘が揃う。

## フォルダ構成

| フォルダ | 主題 |
|---|---|
| `01-class-and-object/` | クラス・責務・生成 |
| `02-types-and-state/` | 型・状態・業務ルール |
| `03-concurrency/` | 並行処理 |
| `04-functions-and-complexity/` | 関数・複雑さ・命名 |
| `05-boundaries/` | 境界・変換・トランザクション・テスト容易性 |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／設計での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Joshua Bloch『Effective Java 第 3 版』: 場面 1・2 の不変性・生成・enum・Optional。
- Brian Goetz ほか『Java 並行処理プログラミング』: 場面 4。
- Steve McConnell『Code Complete 第 2 版』: 場面 3 のルーチン設計。
- John Ousterhout『A Philosophy of Software Design』: 場面 3 の命名と複雑さ。
- Scott Wlaschin『Domain Modeling Made Functional』: 場面 2 の型による設計（F# だが Java 17+ に移せる）。
- Michael Feathers『レガシーコード改善ガイド』: 場面 5 のテスト容易性。
