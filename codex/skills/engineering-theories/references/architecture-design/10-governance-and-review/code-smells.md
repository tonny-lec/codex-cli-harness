# コードの臭い（Code Smells）

> コードの表面に現れる「深いところに問題があるかもしれない」という兆候に名前を付けたカタログであり、どのリファクタリングをいつ適用するかを判断するための語彙。

## 概要
コードの臭い（code smell）は、Kent Beck が Martin Fowler の *Refactoring: Improving the Design of Existing Code* (1999) の執筆を手伝う中で生み出した概念で、同書第 3 章 "Bad Smells in Code"（Beck と Fowler の共著章）で 20 余りの臭いがカタログ化された。「いつリファクタリングすべきか」という問いに、厳密なメトリクスではなく、経験者が嗅ぎ分けている兆候を名前付きで示すことで答えたものである。Fowler は臭いを「表面的な兆候であり、通常はシステムのより深い問題に対応する（surface indication that usually corresponds to a deeper problem）」と定義する。2018 年の第 2 版で一部が改名・追加され、各臭いには対応するリファクタリング手法が紐付けられている。

## 提唱者と出典
- Martin Fowler (with Kent Beck ほか): *Refactoring: Improving the Design of Existing Code* (1999), Addison-Wesley。第 3 章 "Bad Smells in Code" が原典。「臭ったら、変えよ（If it stinks, change it.）」は Beck の祖母の言葉に由来する章冒頭の格言。
- Martin Fowler: *Refactoring*, 2nd Edition (2018), Addison-Wesley。Java から JavaScript に例を改め、Mysterious Name や Global Data、Mutable Data などを追加・再編して 24 の臭いを掲載。
- Martin Fowler: bliki "CodeSmell" (2006)。臭いの定義と「臭い＝即問題ではない」という位置づけの解説。
- refactoring.guru などのオンラインカタログが、臭いを 5 グループに分類して整理している。

## 中核となる考え方
- **臭いは問題そのものではなく調査のきっかけ**: 臭いは素早く見つけられる表面的な兆候で、掘ってみたら問題がないこともある。「見つけやすさ」と「深い問題との相関」を兼ね備えたものが良い臭いの名前であり、修正するかどうかは文脈で判断する。
- **肥大化（Bloaters）**: 大きくなりすぎて扱いにくいもの。**Long Method / Long Function（長い関数）**、**Large Class（巨大なクラス）**、**Long Parameter List（長い引数リスト）**、**Primitive Obsession（基本型への執着）**、**Data Clumps（データの群れ＝いつも一緒に現れる引数の組）**。
- **オブジェクト指向の乱用（OO Abusers）**: **Switch Statements / Repeated Switches（重複した型判定の分岐）**、**Refused Bequest（相続拒否＝継承した機能を使わない）**、**Temporary Field（一時的にしか使われないフィールド）**、**Alternative Classes with Different Interfaces（同じことをするのに違うインターフェースのクラス）**。
- **変更の妨げ（Change Preventers）**: **Divergent Change（変更の発散＝1 クラスが複数の理由で変更される）**、**Shotgun Surgery（散弾銃手術＝1 つの変更が多数のクラスの修正を要する）**、**Parallel Inheritance Hierarchies（並行する継承階層）**。SRP・CCP 違反が表面化した臭い。
- **不要物（Dispensables）**: **Duplicated Code（重複コード）**、**Dead Code（死んだコード）**、**Lazy Class / Lazy Element（怠け者クラス＝働きに見合わない構造）**、**Speculative Generality（投機的汎用性＝使われない拡張ポイント）**、**Data Class（振る舞いのないデータクラス）**、**Comments（コードの分かりにくさを補うための注釈）**。
- **過剰な結合（Couplers）**: **Feature Envy（他クラスのデータばかり触るメソッド）**、**Inappropriate Intimacy / Insider Trading（クラス同士の過度な内情共有）**、**Message Chains（メッセージの連鎖＝a.getB().getC().getD()）**、**Middle Man（委譲しかしない仲介者）**。第 2 版ではさらに **Mysterious Name（謎めいた名前）**、**Global Data（グローバルデータ）**、**Mutable Data（可変データ）** が加わった。

## 設計での使いどころ
### いつ使うか（トリガー）
- コードレビューで「読みにくい」「設計が良くない」という指摘が感覚的な言葉で止まり、根拠と改善先を示せていないとき。
- リファクタリングの時間を確保したいが、「どこを・なぜ直すか」を優先度付きで説明できないとき。
- 変更のたびに同じあたりのコードで手間取っている（Shotgun Surgery / Divergent Change の兆候）とき。
- 新しいメンバーに設計の勘所を教えたいとき。「今週の臭い」を決めてレビューで探す教育法を Fowler が紹介している。

### 何が得られるか
- レビューコメントの共通語彙。「Feature Envy なので計算を Order 側へ」のように、兆候の名前と対応するリファクタリングをセットで指摘できる。
- 「臭い → 対応するリファクタリング」の対応表。臭いごとに Extract Function、Move Method、Replace Conditional with Polymorphism などの定番の直し方が決まっている。
- 静的解析（SonarQube、PMD など）のルールと人間のレビューの役割分担。機械が検出しやすい臭い（重複、長さ）と人間にしか嗅げない臭い（名前、責務）を区別できる。

### 使い方の手順
1. チームでカタログ（第 3 章または refactoring.guru）を輪読し、自分たちのコードベースに多い臭いを 3〜5 個選ぶ。
2. 選んだ臭いをレビュー観点として明文化し、指摘には臭いの名前と推奨リファクタリングを添える。
3. 検出を自動化できる臭い（重複コード、長い関数、大きいクラス）は静的解析のしきい値として設定する。
4. 変更履歴と突き合わせ、頻繁に触るファイルの臭いから優先的に返済する（触らないコードの臭いは急がない）。
5. 「臭うが直さない」判断も記録する。臭い＝即修正ではなく、調査と判断の記録がチームの基準を育てる。

## 具体例
Java + Spring の会員管理システムを 8 人で開発するチームで、レビューが「なんとなく気になる」で終わる状態だった。テックリード役を引き受けた開発者はコードの臭いカタログをレビュー基準に導入した。最初のスキャンで見つかったのは、会員種別ごとの `switch` が料金計算・メール文面・画面表示の 3 箇所に重複する Repeated Switches と、`MemberService` に画面都合の整形処理まで集まる Divergent Change だった。前者には Replace Conditional with Polymorphism を適用して `MemberType` インターフェースに振る舞いを移し、後者は表示整形を Presenter に分離した。また `updateMember(String, String, String, String, boolean)` という Long Parameter List は、いつも一緒に動く 3 引数を Data Clumps とみなして `Address` 値オブジェクトに束ねた。以後のレビューでは「これは何という臭いか」「対応するリファクタリングは何か」を書く習慣ができ、指摘の属人性が下がった。

## 注意点と限界
- **臭い＝バグではない**: 臭いは調査のきっかけであり、長いメソッドにも正当なものはある。臭いの名前を機械的に振りかざす「smell 警察」化は、文脈の議論を止めてしまう。
- **しきい値は主観的**: 「長い」「大きい」に普遍的な数値はない。静的解析のしきい値をそのまま品質基準にすると、数値回避のための無意味な分割を誘発する。
- **Comments の誤解**: 「コメントは臭い」は「コメント禁止」ではない。Fowler の指摘は「コメントで補わないと読めないコードの構造」が問題だという意味で、意図や理由を説明するコメントはむしろ推奨される。
- **検出研究との乖離**: 臭いの自動検出は研究が多いが、検出された臭いと実際の欠陥・保守コストの相関は臭いの種類によって差があるという実証研究がある。修正の優先度は変更頻度（ホットスポット）と掛け合わせて決めるべきである。
- **直す手段とセットで使う**: 臭いだけ指摘してリファクタリング手法を示さないレビューは受け手を困らせる。カタログは「臭い → 手法」の対応表として使ってこそ機能する。

## 関連する理論
- [割れ窓理論](broken-windows.md) — 臭いを放置するとコードベース全体の規律が崩れるという、修正を促す側の理論。
- [ボーイスカウトルール](boy-scout-rule.md) — 見つけた臭いを少しずつ返済する日常の習慣。
- [ホットスポット分析](../08-change-and-evolution/hotspot-analysis.md) — どの臭いから直すかを変更頻度で優先度付けする手法。
- [YAGNI と投機的汎用性](../08-change-and-evolution/yagni-and-speculative-generality.md) — Speculative Generality の臭いの単独詳説。
- [結合度と凝集度](../03-interface-design/coupling-and-cohesion.md) — Couplers / Change Preventers 系の臭いの背後にある理論。
- [貧血ドメインモデル](../04-domain-modeling/anemic-domain-model.md) — Data Class の臭いがアーキテクチャ規模で現れたもの。

## 参考文献・リンク
- Martin Fowler bliki "CodeSmell": https://martinfowler.com/bliki/CodeSmell.html
- Fowler & Beck "Bad Smells in Code"（*Refactoring* 第 3 章、laputan.org 掲載 PDF）: https://www.laputan.org/pub/patterns/fowler/smells.pdf
- refactoring.guru "Code Smells"（5 分類のカタログ）: https://refactoring.guru/refactoring/smells
- O'Reilly "Refactoring, 2nd Edition — Chapter 3. Bad Smells in Code": https://www.oreilly.com/library/view/refactoring-improving-the/9780134757681/ch03.xhtml
