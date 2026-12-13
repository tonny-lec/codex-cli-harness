# YAGNI と投機的汎用性（YAGNI and Speculative Generality）

> 「将来必要になるだろう」という推測だけで機能や抽象を先回りして作るな。推測で作った機能は、作るコスト・遅延コスト・抱え込むコスト・直すコストの 4 つを同時に発生させる。

## 概要
YAGNI（You Aren't Gonna Need It）は Extreme Programming（XP）の実践から生まれた原則で、現時点で必要だと確定していない機能を「いずれ要るから」と作り込むことを戒める。Ron Jeffries は 1998 年の記事 "You're NOT gonna need it!" で「速く実装する最善の方法は実装量を減らすことであり、バグを減らす最善の方法もコードを減らすことだ」と述べた。Martin Fowler は 2015 年の bliki "Yagni" で、この原則を「推測的機能（presumptive feature）」のコスト構造として整理し直し、XP の「シンプルな設計」を経済的に説明した。一方、Kent Beck と Martin Fowler の *Refactoring* (1999) は、使われないフック・抽象クラス・引数を「投機的汎用性（Speculative Generality）」というコードの臭いとして名指しした。両者は同じ現象を、予防の原則と診断の臭いという表裏から捉えたものである。

## 提唱者と出典
- Ron Jeffries: "You're NOT gonna need it!" (1998), XProgramming.com。XP の実践としての YAGNI を最初期に文章化したもの。
- Kent Beck: *Extreme Programming Explained* (1999)。「シンプルな設計」の実践の一部として YAGNI が語られる。
- Martin Fowler: bliki "Yagni" (2015 年 5 月 26 日), martinfowler.com。推測的機能の 4 つのコストと、YAGNI が適用される条件を整理。
- Martin Fowler, Kent Beck: *Refactoring: Improving the Design of Existing Code* (1999; 第 2 版 2018)。第 3 章のコードの臭いに "Speculative Generality" を収録。Fowler はこの名前を Brian Foote が提案したと記している。

## 中核となる考え方
- **推測的機能の 4 つのコスト**: Fowler は、いま不要な機能を作ると (1) 作るコスト（分析・実装・テスト）、(2) 遅延コスト（いま必要な機能の投入が遅れる）、(3) 抱え込むコスト（複雑さが増し、他の機能開発が遅くなる）、(4) 修理コスト（いざ必要になったとき、想定と違っていて作り直す）が生じると整理した。推測が当たったとしても (2)(3) は発生する。
- **推測は外れやすい**: 将来の要求は変わる。機能そのものが不要になるか、必要になっても当初想定と形が違うことが多く、先回りの投資は回収されにくい。
- **YAGNI が適用される条件**: Fowler は、YAGNI は「推測的機能のために複雑さを追加する場合」にだけ適用されると強調する。複雑さを増やさない配慮や、リファクタリング・自己テストコード・継続的デリバリーといった「後から変えやすくする」実践は YAGNI 違反ではなく、むしろ YAGNI を成立させる前提である。
- **投機的汎用性という臭い**: 実装が 1 つしかないインターフェース、サブクラスのない抽象クラス、使われない引数、「いつか使う」フックなどが典型。対処は Collapse Hierarchy、Inline Class、Inline Method、Remove Parameter といった「削る」リファクタリングである。
- **後から変えられる設計への投資**: YAGNI は「設計をしない」ことではない。作らなかった機能を後で安く追加できるよう、コードを健全に保つことが前提になる。コードの健全性を怠ると、YAGNI は単なる先送りに堕ちる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 設計レビューで「将来 X に対応できるように」という理由の抽象・設定項目・拡張ポイントが提案されている。
- 実装が 1 つしかないインターフェースや、呼び出し元のない public メソッドがコードベースに増えている。
- 「いまは使わないが、共通基盤として作っておく」という提案が、リリースを遅らせている。
- レガシーシステムに「将来のために」入れられた未使用のフックや設定が、理解を妨げている。

### 何が得られるか
- リリースまでの時間の短縮と、いま価値を生む機能への集中。
- 読む・テストする・保守するコード量の削減。
- 「本当に必要になったときの情報」で設計する機会。推測ではなく実際の要求に基づく抽象が得られる。
- 提案された汎用化に対して「そのコストは 4 つのうちどれか」と問う共通語彙。

### 使い方の手順
1. 提案された機能や抽象について、「いまのイテレーション（または確定した要求）で使われるか」を問う。
2. 使われないなら、それを入れることで増える複雑さを具体的に列挙する（クラス数、設定項目、条件分岐、テスト）。
3. 複雑さが増えないなら YAGNI の対象外なので許容する。増えるなら削る。
4. 削った代わりに、後で追加しやすくする手当て（テストの整備、関心の分離、小さなモジュール境界）を確認する。
5. 既存コードでは、未使用の抽象・引数・フックを定期的に探し、Inline や Collapse Hierarchy で削る。
6. 「必要になったとき」が来たら、その時点の実際の要求で設計し直す。

## 具体例
8 人のチームが保守する Java の受注管理システムで、注文の割引計算を追加する案件が来た。設計案では `DiscountStrategy` インターフェースと `DiscountStrategyFactory`、割引種別を表す設定テーブル、さらに「将来のポイント制度やクーポンにも対応できる」抽象基底クラスが含まれていた。しかし確定している要求は「法人顧客に一律 5% 引き」だけである。テックリードは Fowler の 4 コストを示し、ファクトリと設定テーブルは抱え込むコストと修理コストを生むと指摘した。結果、`Order` に `applyCorporateDiscount()` を 1 メソッド追加し、ユニットテストを付けるだけで 2 日で出荷した。半年後にクーポンの要求が本当に来たとき、そのときの仕様（併用不可、上限額あり）は当初の抽象案とは噛み合わないものだったため、実際の要求に合わせて初めて `Discount` を抽出した。あわせて、レガシー部分にあった実装 1 つだけの `PaymentGatewayAdapter` インターフェースは、呼び出し元を調べたうえで Inline Class で削除した。

## 注意点と限界
- **YAGNI は設計放棄の免罪符ではない**: Fowler が強調するように、YAGNI は後から変更しやすいコードを保つ努力とセットである。リファクタリングやテストを怠ったままの YAGNI は、単に負債を先送りするだけになる。
- **変更コストが非対称なものには当てはまりにくい**: DB スキーマ、公開 API、通信プロトコルなど、後から変えるコストが極端に高い箇所では、限定的な先回りが正当化されることがある。その場合も「複雑さを増やさない範囲で」が条件になる。
- **フレームワークやライブラリの開発では例外がある**: refactoring.guru も指摘するように、利用者に拡張ポイントを提供すること自体が目的なら、未使用の拡張点は臭いではない。
- **「いま必要」の判断は要求の確度に依存する**: 確定した要求を狭く読みすぎると、既知の要求を分割して実装する羽目になる。YAGNI は「推測」に対する原則であり、既に合意されたロードマップまで否定するものではない。
- **チーム全体での共通理解が要る**: 一部のメンバーだけが YAGNI を適用すると、抽象を入れる人と削る人の綱引きになる。設計レビューの基準として明文化しておく必要がある。

## 関連する理論
- [保護された変動性](protected-variations.md) — 変動点を予測して閉じる原則。YAGNI との緊張関係を Larman 自身が論じている。
- [開放閉鎖の原則（OCP）](open-closed-principle.md) — 拡張点を先回りして設ける原則。どこに設けるかの判断に YAGNI が効く。
- [技術的負債の比喩と四象限](technical-debt-quadrant.md) — YAGNI を無視した汎用化も、YAGNI を口実にした手抜きも、どちらも負債になりうる。
- [Gall の法則](galls-law.md) — 動く単純なシステムから始めよ、という同じ方向の経験則。
- [深いモジュール](../01-decomposition/deep-modules.md) — 小さなインターフェースで大きな機能を隠す。浅い抽象を増やす投機的汎用性の対極。
- [最終責任時点](../../requirements-engineering/07-prioritization/real-options-last-responsible-moment.md) — 決定を遅らせる価値の理論的裏付け。

## 参考文献・リンク
- Martin Fowler "Yagni" (bliki, 2015): https://martinfowler.com/bliki/Yagni.html
- Ron Jeffries "You're NOT gonna need it!" (1998): https://ronjeffries.com/xprog/articles/practices/pracnotneed/
- Refactoring.Guru "Speculative Generality": https://refactoring.guru/smells/speculative-generality
- Wikipedia "You aren't gonna need it": https://en.wikipedia.org/wiki/You_aren%27t_gonna_need_it
- DevIQ "Speculative Generality Code Smell": https://deviq.com/code-smells/speculative-generality/
