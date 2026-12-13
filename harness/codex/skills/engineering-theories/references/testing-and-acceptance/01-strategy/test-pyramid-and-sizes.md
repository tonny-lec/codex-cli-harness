# テストピラミッドと Test Sizes（Test Pyramid / Test Sizes）

> 実行が速く壊れにくいユニットテストを土台に厚く積み、統合テストを中程度、UI 経由の E2E テストを頂点に薄くする——テストの「種類」でなく「サイズ（隔離度・依存範囲）」で層を分けよ、という自動テスト投資の配分則。

## 概要
テストピラミッドは、単体テストを多く・統合テストを程々に・UI を通す E2E テストを少なくという比率でテストを書くべきだ、という考え方である。Mike Cohn が『Succeeding with Agile』(2009) で図として示し、Martin Fowler が bliki 記事 "TestPyramid" (2012) で整理して広めた。Fowler 自身は、この発想は Cohn 以前から Jason Huggins らの間で独立に語られていたと記している。ピラミッドの下ほどテストは速く・安定し・対象が狭く、上ほど遅く・壊れやすく・対象が広いという性質を利用し、フィードバックの速さと確認範囲のトレードオフを層で管理する。

一方で「単体・統合・E2E」という種類分けは組織によって定義が揺れやすい。Google は『Software Engineering at Google』(2020) 第 11 章で、種類でなく実行環境の制約で測る **Test Sizes**（Small / Medium / Large）という直交する分類を提示した。Small は単一プロセス内で I/O を持たず数秒で終わるテスト、Medium は単一マシン内で他プロセス（DB、ローカルサーバ）を使えるテスト、Large はマシンをまたぎ制約がほぼないテストである。ピラミッドの「層」とサイズの「制約」は完全には一致しないが、同じ問題意識を共有する。

## 提唱者と出典
- Mike Cohn: *Succeeding with Agile: Software Development Using Scrum*, Addison-Wesley (2009)。テストピラミッドの図を提示。
- Martin Fowler: bliki "TestPyramid" (2012)。Jason Huggins らの独立発案にも言及。
- Ham Vocke: "The Practical Test Pyramid", martinfowler.com (2018)。Spring Boot のサンプルでピラミッドの各層を具体化。
- Titus Winters, Tom Manshreck, Hyrum Wright (編)『Software Engineering at Google』, O'Reilly (2020) 第 11 章 "Testing Overview"。Small / Medium / Large の Test Sizes を定義。
- Simon Stewart, Google Testing Blog "Test Sizes" (2010)。Test Sizes の初出。
- Kent C. Dodds "Write tests. Not too many. Mostly integration." (kentcdodds.com)。Testing Trophy を提案し、統合テストへの比重を強める異論として引用される。

## 中核となる考え方
- **層は速さと信頼のトレードオフを管理する道具**: 下の層ほど実行が速く結果が安定するので数を増やし、上の層ほど遅く不安定になりやすいので数を絞る。目的はテスト総数でなく、フィードバックループ全体の速さの最適化である。
- **Test Sizes は「何をテストするか」でなく「実行環境への依存度」で測る**: Small（単一プロセス、I/O なし）、Medium（単一マシン、DB やローカルサーバ可）、Large（複数マシン、外部依存可）の 3 段階。単体・統合・E2E という言葉より境界が機械的に検証できる。
- **比率の目安は 80/15/5 程度とされる**: Google 社内では Small 80%・Medium 15%・Large 5% 程度が目安とされるが、絶対の正解ではなくドメインのリスクと実行コストで調整する対象である。
- **逆ピラミッド（アイスクリームコーン）は害**: E2E ばかり厚く単体が薄い構成は、実行が遅く失敗原因の切り分けに時間がかかり、CI のフィードバックを致命的に遅くする。多くのレガシーシステムがこの形に陥る。
- **Testing Trophy という異論がある**: Kent C. Dodds は、モックを多用した単体テストは実装詳細に結合し「リファクタリングへの耐性」を失いやすいとして、統合テストを最も厚くする配分（静的解析・単体・統合・E2E の順の末広がり型）を提案した。モジュール結合が濃いコードベースでは有力な代案として引用される。
- **層の呼び名より「速く安定した確認をどこまで積めるか」が本質**: ピラミッドか Test Sizes かトロフィーかという形の議論より、遅く壊れやすい確認に依存しすぎていないかを継続的に点検する姿勢が核心である。

## 実務での使いどころ
### いつ使うか（トリガー）
- テスト戦略が定まっておらず、E2E テストばかりが増えて CI が 30 分・1 時間とかかるようになってきたとき。
- 新規プロジェクトやモジュールのテスト方針を最初に決めるとき。
- 「カバレッジは高いのに、リリース直前の E2E スイートが不安定でリリースが遅れる」という相談を受けたとき。
- チームメンバーによって「単体テスト」「統合テスト」の定義がバラバラで、レビューでの合意形成が難しいとき。

### 何が得られるか
- テストをどの層に何割配分するかという、具体的な数字を伴った議論の出発点。
- 「単体か統合か」という水掛け論を、Small / Medium / Large という実行環境の制約という機械的な基準に置き換える語彙。
- CI のフィードバック速度を落とさずに確認範囲を広げるための、層ごとの設計指針。
- E2E に偏った既存スイートを段階的に是正するときの目標形（ゴールの比率）。

### 使い方の手順
1. 既存テストを Small / Medium / Large（あるいは単体・統合・E2E）に仕分け、現状の比率を可視化する。
2. CI の実行時間の内訳を層ごとに計測し、ボトルネックになっている層を特定する。
3. Large/E2E でしか検証できていない業務ロジックを、Small な単体テストで検証できるように設計（インターフェース分離、依存注入）を見直す。
4. 新しいテストを書くときは「これは Small で書けないか」を先に検討する規約をチームで合意する。
5. Medium（DB や外部プロセスを使う統合テスト）は、Testcontainers などで隔離しつつ本番相当の確認をする層として明示的に位置づける。
6. 四半期ごとなど定期的に比率を再計測し、アイスクリームコーン化していないかを点検する。

## 具体例
8 人チームが担当する受発注システムでは、CI のテストスイートが Selenium ベースの E2E テスト 340 本に偏り、フルパイプラインが 55 分かかり、週に 2〜3 回はブラウザのタイミング起因で無関係な失敗が出ていた。テックリード役が計測すると、単体テストは 120 本しかなく、金額計算や在庫引当が E2E 経由でしか検証されていなかった。そこでチームは JUnit 5 の `@Tag` で既存テストを Small / Medium / Large に仕分けた結果、Small 25%・Medium 20%・Large 55% という逆転した比率が判明した。3 週間かけて金額計算と在庫引当をサービス層に切り出し Small テストを 200 本追加、Testcontainers で PostgreSQL を使う Medium テストを 60 本に整理し、Large な E2E は主要な購入導線 15 本だけに絞った。結果、CI は 12 分に短縮され、E2E のフレーキーな失敗は週 0〜1 回に減った。

## 注意点と限界
- **比率を目標値として固定すると本末転倒になる**: 「Small 80% を必達」を機械的なノルマにすると、E2E で確認すべきクロスカッティングな懸念（画面遷移、認可）まで無理に単体化し、逆にリスクを見落とす。比率は健康診断の指標であって合否基準ではない。
- **層の切り分けだけでは、テストの「検出力」は測れない**: 比率が理想的でも、各層のテストの assert が弱ければ欠陥は素通りする。カバレッジやミューテーションテストと合わせて質を見る必要がある。
- **Testing Trophy との対立を教条的に持ち込まない**: フロントエンドやマイクロサービス間結合が濃いコードベースでは統合テスト重視が合理的なこともあり、ピラミッドか トロフィーかはコードベースの性質で選ぶべきものである。
- **小さなチームでは層の数を絞ってよい**: 8 人チームで扱うサービスが 1 つの Spring Boot アプリで完結するなら、Medium と Large を無理に分けず「単体」と「アプリ全体を起動する結合テスト」の 2 層で十分なことが多い。層を増やすこと自体が目的化すると管理コストだけが増える。
- **移行には投資が要る**: 逆ピラミッドの是正には、業務ロジックをテスト可能な形に切り出すリファクタリングが前提になる。テストを増やす前に設計の見直しが必要になる場合が多く、短期的には工数が増える。

## 関連する理論
- [リスクベーステスト](risk-based-testing.md) — どの層に何本のテストを割り当てるかを、当てずっぽうでなくリスクの大きさで決める補完的な考え方。
- [良いユニットテストの 4 本柱](../03-unit-tests/four-pillars-of-good-tests.md) — ピラミッドの土台となる単体テストが備えるべき質の基準。
- [統合テストの実行環境](../04-integration-and-nonfunctional/integration-test-environments.md) — Medium サイズの統合テストを本番相当かつ再現可能に実行するための具体的手段。
- [コンシューマー駆動契約](../../architecture-design/03-interface-design/consumer-driven-contracts.md) — サービス間結合を E2E に頼らず検証する、統合層の代替手段。
- [ATDD/BDD](../../requirements-engineering/09-acceptance/atdd-bdd.md) — 受け入れ基準を自動テスト化する観点で、ピラミッドの上位層（受け入れテスト）の設計と接続する。

## 参考文献・リンク
- Martin Fowler "TestPyramid" (2012): https://martinfowler.com/bliki/TestPyramid.html
- Ham Vocke "The Practical Test Pyramid" (2018): https://martinfowler.com/articles/practical-test-pyramid.html
- Simon Stewart, Google Testing Blog "Test Sizes" (2010): https://testing.googleblog.com/2010/12/test-sizes.html
- Kent C. Dodds "Write tests. Not too many. Mostly integration.": https://kentcdodds.com/blog/write-tests
- Mike Cohn『Succeeding with Agile』(Addison-Wesley, 2009)
- Titus Winters ほか (編)『Software Engineering at Google』(O'Reilly, 2020) 第 11 章
