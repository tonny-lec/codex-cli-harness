# Transaction Script と Domain Model の使い分け（Transaction Script vs Domain Model）

> 業務ロジックの組織化には「リクエストごとの手続き（Transaction Script）」と「振る舞いを持つオブジェクトの網（Domain Model）」という 2 大方式があり、ロジックの複雑さに応じて選べ、というドメインロジックパターンの選択論。

## 概要
Martin Fowler は *Patterns of Enterprise Application Architecture*（PoEAA, 2002）の「Domain Logic Patterns」の章で、業務ロジックの組織化パターンとして Transaction Script、Domain Model、Table Module の 3 つと、それらの上に被せる Service Layer を整理した。Transaction Script は「プレゼンテーションからの 1 リクエストを 1 つの手続きで処理する」方式で、単純なロジックには最速・最安である。Domain Model は「データと振る舞いを併せ持つドメインのオブジェクトモデル」で、複雑なルールに対してオブジェクト指向の道具立て（多態、継承、パターン）を総動員できる。Fowler の主眼は優劣ではなく、ロジックの複雑さと変更頻度に応じた選択と、その分岐点の見極めにある。

## 提唱者と出典
- Martin Fowler: *Patterns of Enterprise Application Architecture* (2002, Addison-Wesley) 第 2 章「Organizing Domain Logic」および第 9 章のパターンカタログ（Transaction Script, Domain Model, Table Module）。
- Randy Stafford: 同書の Service Layer パターンの執筆担当。Service Layer は「アプリケーションの境界を操作の集合として定義し、各操作への応答を調整する」層で、どちらの方式とも組み合わせられる。
- martinfowler.com のパターンカタログ（eaaCatalog）に各パターンの要約が公開されている。
- 派生する議論として Fowler bliki "AnemicDomainModel" (2003) があり、「Domain Model の形をしているのに振る舞いがない」状態をアンチパターンとして名指しした。

## 中核となる考え方
- **Transaction Script ＝ 1 リクエスト 1 手続き**: 「注文を確定する」「返金する」といったリクエストごとに、検証・計算・DB 操作を上から下へ書き下ろす。DB へは直接または薄いラッパー経由でアクセスし、共通処理はサブルーチンに切り出す。理解も追跡も容易で、追加の設計コストがほぼゼロ。
- **Domain Model ＝ 振る舞いとデータを持つオブジェクトの網**: 注文・会員・割引ポリシーなどの概念をオブジェクトにし、ルールをデータの近くに置く。条件分岐の組み合わせ爆発を多態や小さなオブジェクトの協調に置き換えられるため、複雑なロジックの重複と散在を抑えられる。
- **複雑さが分岐点**: 単純なロジックに Domain Model は過剰投資であり、複雑なロジックに Transaction Script は重複だらけになる。Fowler は「ロジックが複雑になるほど Transaction Script を良い状態に保つのは難しくなる」とし、複雑な領域では Domain Model を勧める。ただし分岐点を定量的に示すことはできないとも明言している。
- **移行は非対称**: Transaction Script から Domain Model へのリファクタリングは難しく、逆は簡単である。複雑化が予見されるなら早めに Domain Model を選ぶ価値があるが、これは YAGNI との緊張関係にある。
- **中間と補完のパターン**: Table Module はテーブルごとに 1 つのクラスでロジックをまとめる中間解（.NET の DataSet 文化で使われた）。Service Layer はトランザクション制御や複数クライアントへの公開 API を担い、Transaction Script では手続きの置き場所、Domain Model では薄い調整層として機能する。
- **システム内で混在してよい**: 選択はシステム全体で一律ではなく、複雑なサブドメインは Domain Model、周辺の CRUD や帳票は Transaction Script、という併用が実務的である。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新機能・新サービスの設計で「ロジックをどこに書くか」を決めるとき。特に DDD を聞きかじったメンバーと手続き派のメンバーで書き方が割れているとき。
- Service クラスの手続きが肥大化し、同じ計算・検証のコピーが複数のスクリプトに散らばり始めたとき（Domain Model への移行シグナル）。
- 逆に、単純な CRUD 画面にエンティティ・値オブジェクト・リポジトリ・ファクトリのフルセットが要求され、開発速度が落ちているとき（Transaction Script で十分なシグナル）。
- レビューで「このロジックはエンティティに置くべきか Service に置くべきか」の判断基準を明文化したいとき。

### 何が得られるか
- 「複雑さに応じて方式を選ぶ」という、宗教論争を工学的判断に変える枠組み。
- サブドメインごとに方式を宣言することによる、コードベース内の一貫性とレビュー基準。
- 重複の増加・条件分岐の爆発といった、方式を切り替えるべき兆候の早期検知。

### 使い方の手順
1. 対象機能の業務ロジックの複雑さを見積もる（ルールの数、条件の組み合わせ、状態遷移、変更頻度、今後の拡張予定）。
2. 単純なら Transaction Script を選び、Service Layer の 1 メソッド＝ 1 ユースケースとして素直に書く。共通部分だけ関数に切り出す。
3. 複雑なら Domain Model を選び、ルールをエンティティ・値オブジェクトに寄せ、Service Layer はトランザクション境界と調整のみの薄い層にする。
4. どちらを選んだか、そしてどんな兆候が出たら見直すか（例: 同一計算の 3 か所目の複製、分岐のネスト 3 段超）を ADR に記録する。
5. 定期的に兆候を点検し、境界を越えたサブドメインは方式を切り替える。移行は非対称（Script → Model が困難）であることを織り込み、複雑化の予兆があれば早めに動く。

## 具体例
Java + Spring の請求管理システムを開発する 8 人チームでは、全機能を `@Service` の手続きで書く慣習だったが、料金計算だけは契約種別 × 割引キャンペーン × 日割り条件が絡み、`calculateCharge()` が分岐のネスト 5 段・450 行に達し、ほぼ同じ計算のコピーが請求書再発行と見積もりにも存在していた。テックリード不在のままレビューは「動くからよし」で通っていたが、消費税率変更対応で 3 か所の修正漏れ事故が起きたのを機に、チームは PoEAA の枠組みで現状を診断した。結論は併用で、(1) 料金計算サブドメインは Domain Model に移行し、`Contract` エンティティと `DiscountPolicy`・`ProrationRule` 値オブジェクトへルールを移して `charge()` を生やし、JUnit でルール単位のテストを書く。(2) 入金消込や帳票出力などの単純処理は従来どおり Transaction Script のままとする。(3) `BillingService` は Service Layer として `@Transactional` と取得・保存の調整だけを担う。ADR には「同一ルールの複製が 3 か所目に達したサブドメインは Domain Model 化を検討する」という切替基準を明記し、以後のレビューで方式の議論を蒸し返さずに済むようになった。

## 注意点と限界
- **Domain Model の学習・構築コスト**: オブジェクトの網の設計、O/R マッピング、モデリング能力への依存など、初期投資は小さくない。チームにその素養がないまま形だけ真似ると、貧血ドメインモデル（Service に全ロジック、エンティティは getter/setter のみ）に陥り、両方式の欠点だけを併せ持つ。
- **Transaction Script の複製劣化**: 単純だからと放置すると、スクリプト間の重複が静かに増え、修正漏れバグの温床になる。「まだ単純か」を定期的に問い直す運用が要る。
- **分岐点は定量化できない**: Fowler 自身、複雑さの閾値を数値で示せないと認めている。チームの経験と、複製回数・分岐深度のような代理指標で運用上の線を引くしかない。
- **フレームワークとの相性**: Domain Model は O/R マッパー（JPA/Hibernate）との協調が前提になりやすく、遅延読み込み・detached エンティティなどの罠を抱える。Table Module のようにデータアクセス基盤が方式選択を左右することもある。
- **二者択一ではない**: システム全体を単一方式で統一しようとすると、単純な周辺機能に過剰な儀式を課すか、中核の複雑さを手続きで殴るかのどちらかになる。サブドメイン単位で選び、境界と理由を記録することが本質である。

## 関連する理論
- [貧血ドメインモデル](../04-domain-modeling/anemic-domain-model.md) — Domain Model を選んだつもりで Transaction Script の欠点を再現する失敗形。
- [エンティティ・値オブジェクト・集約](../04-domain-modeling/entity-value-object-aggregate.md) — Domain Model 側を実装するときの構成要素。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](hexagonal-and-clean-architecture.md) — どちらの方式を選んでも適用できる、技術詳細との分離構造。
- [厳格な層と緩やかな層](strict-and-relaxed-layering.md) — Service Layer を含む層構成の設計論。
- [YAGNI と投機的汎用性](../08-change-and-evolution/yagni-and-speculative-generality.md) — 「早めに Domain Model へ投資する」判断との緊張関係。
- [Tell, Don't Ask](../03-interface-design/tell-dont-ask.md) — ルールをデータの近くに置くという Domain Model の指針。

## 参考文献・リンク
- Martin Fowler, PoEAA カタログ "Transaction Script": https://martinfowler.com/eaaCatalog/transactionScript.html
- Martin Fowler, PoEAA カタログ "Domain Model": https://martinfowler.com/eaaCatalog/domainModel.html
- Randy Stafford / Martin Fowler, PoEAA カタログ "Service Layer": https://martinfowler.com/eaaCatalog/serviceLayer.html
- InformIT（PoEAA 抜粋）"Framework Design Guidelines: Domain Logic Patterns": https://www.informit.com/articles/article.aspx?p=1398617
- Chanh Le "Domain Logic Patterns: Transaction Script, Domain Model, Table Module & Service Layer": https://chanhle.dev/en/blog/enterprise-domain-logic-patterns
