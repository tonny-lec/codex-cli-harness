# ユースケース（Use Cases）

> アクターがシステムを使って目標を達成するまでの相互作用を「主成功シナリオ + 拡張シナリオ」の型で書き、例外系の抜けを構造的に防ぐ要求記述法。

## 概要
ユースケースは、外部のアクター（利用者や隣接システム）がシステムと対話して特定の目標を達成する一連の流れを、テキストで記述する要求表現である。Ivar Jacobson が 1992 年に Objectory プロセスの中核として導入し、Alistair Cockburn が 2000 年に「主成功シナリオ（Main Success Scenario）」と「拡張（Extensions）」というテンプレートを整備して実務に広めた。「正常系だけを書いて終わり」になりがちな機能記述に対し、各ステップで起こりうる失敗・分岐を拡張節として列挙させることで、例外処理の要求漏れを防ぐ。UML のユースケース図はあくまで目次であり、価値の中心はテキスト本文にある。

## 提唱者と出典
- Ivar Jacobson ほか, *Object-Oriented Software Engineering: A Use Case Driven Approach*, Addison-Wesley, 1992
- Alistair Cockburn, *Writing Effective Use Cases*, Addison-Wesley, 2000（Jolt Award 受賞）
- Ivar Jacobson & Alistair Cockburn, "Use-Case Foundation"（両者による共同整理文書）

## 中核となる考え方
- **目標指向**: ユースケースは「アクターの目標」を単位にする。目標の粒度（要約レベル / ユーザ目標レベル / サブ機能レベル）を意識して書き分ける。
- **主成功シナリオ**: 目標が達成される最も典型的な流れを 3〜9 ステップで書く。各ステップは「誰が何をするか」を能動態で一文にする。
- **拡張シナリオ**: 主成功シナリオの各ステップ番号に対し「条件 → 対処」の形で分岐・失敗を列挙する（例: `3a. パスワード不一致: ...`）。ここが例外系の網羅性を担保する仕掛けである。
- **事前条件・保証**: 開始時に成立している前提（Preconditions）と、成功時・失敗時にシステムが保証する状態（Success / Minimal Guarantees）を明記する。
- **段階的精緻化**: Cockburn は「名前と目標 → 概要 → 主成功シナリオ → 拡張条件 → 拡張の対処」という精度レベルを示し、必要な深さまでだけ書くことを勧める。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 利用者とシステムの対話が複数ステップにまたがる機能要求を定義するとき
- 「エラー時にどうなるか」を関係者と洗い出したいとき
- 受入テストのシナリオの元ネタが必要なとき

### 何が得られるか
- 正常系と例外系が同じ粒度で列挙された機能要求
- ステークホルダーがレビューできる自然言語の記述（図より読みやすい）
- テストケース、画面遷移、API 設計への直接のトレース元

### 使い方の手順
1. アクターとその目標を列挙し、ユースケース名を「動詞 + 目的語」で付ける（例: 注文を確定する）。
2. スコープ、主アクター、事前条件、成功時保証、最小保証を書く。
3. 主成功シナリオを 3〜9 ステップで書く。条件分岐は本文に入れず番号付けだけ済ませる。
4. 各ステップについて「ここで失敗しうることは何か」をブレインストーミングし、システムが検知・対処すべきものだけを拡張として採用する。
5. 拡張ごとに対処の流れを書き、主成功シナリオへ戻るか失敗終了かを明示する。
6. レビューで「拡張の抜け」「ステップの粒度不揃い」を確認し、受入テストへ展開する。

## 具体例
```
ユースケース: 注文を確定する
主アクター: 会員
事前条件: 会員がログイン済みで、カートに 1 点以上の商品がある
成功時保証: 注文が保存され、在庫が引き当てられ、確認メールが送信される
最小保証: 二重課金は発生しない

主成功シナリオ
1. 会員がカート画面で「注文へ進む」を選ぶ
2. システムが配送先と支払方法の既定値を表示する
3. 会員が内容を確認して「確定」を押す
4. システムが在庫を引き当て、決済を要求する
5. 決済サービスが承認を返す
6. システムが注文を保存し、確認画面とメールを出す

拡張
2a. 配送先が未登録: システムが登録画面へ誘導し、登録後 2 に戻る
4a. 在庫不足: システムが不足商品を表示し、1 に戻る
5a. 決済が拒否された: システムが在庫引当を解除し、理由を表示して 3 に戻る
5b. 決済サービスがタイムアウト: システムが冪等キーで再照会し、結果に応じて 5a または 6 へ
```

## 注意点と限界
- 図に時間をかけすぎない。UML ユースケース図は目次であり、本文なしでは要求として機能しない。
- UI の詳細（ボタン名、画面レイアウト）を書き込むと変更に弱くなる。意図レベルで書く。
- 非機能要求（性能、セキュリティ）はユースケース本文に収まりにくく、別途 [品質属性シナリオ](../04-analysis/quality-attribute-scenarios.md) 等で補う必要がある。
- 粒度の混在（要約レベルとサブ機能レベルが同居）はレビューを混乱させる。目標レベルを明示する。

## 関連する理論
- [ユーザーストーリーと INVEST](user-stories-invest.md) — より軽量な対話の起点。ユースケースは詳細化の受け皿になる
- [実例による仕様](specification-by-example.md) — 拡張シナリオを具体例（Given-When-Then）に落とす
- [状態遷移とデータフロー](../04-analysis/state-transition-and-dataflow.md) — 状態の網羅性を別角度から確認
- [ユーザーストーリーマッピング](../03-elicitation/user-story-mapping.md)
- [ATDD / BDD](../09-acceptance/atdd-bdd.md)

## 参考文献・リンク
- Alistair Cockburn, *Writing Effective Use Cases* (Google Books): https://books.google.com/books/about/Writing_Effective_Use_Cases.html?id=VKJQAAAAMAAJ
- Ivar Jacobson & Alistair Cockburn, "Use-Case Foundation" (PDF): https://alistaircockburn.com/Use%20Case%20Foundation.pdf
- Ivar Jacobson, *Object-Oriented Software Engineering: A Use Case Driven Approach* (Google Books): https://books.google.com/books/about/Object_oriented_Software_Engineering.html?id=A6lQAAAAMAAJ
- Scenario Plus, "Classic Book Review: Writing Effective Use Cases": https://www.scenarioplus.org.uk/reviews/cockburn.htm
