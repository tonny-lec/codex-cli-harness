# Richardson 成熟度モデルとリソース指向設計（Richardson Maturity Model）

> Web API の「REST らしさ」を Level 0（単一エンドポイントへの POST）から Level 3（ハイパーメディア）までの 4 段階で測る物差しであり、業務システムの多くは Level 2（リソースと HTTP 動詞・ステータスの適切な使用）で実用上十分だ、という判断基準を与える段階モデル。

## 概要
Richardson 成熟度モデル（RMM）は、Leonard Richardson が 2008 年の QCon サンフランシスコの講演で示した、HTTP API の設計を 4 段階で評価する枠組みである。Martin Fowler が自身のブログ記事 "Richardson Maturity Model"（2010 年）でこれを整理・紹介したことで広く知られるようになった。背景には Roy Fielding の博士論文 *Architectural Styles and the Design of Network-based Software Architectures*（カリフォルニア大学アーバイン校, 2000 年）がある。Fielding はこの論文で REST（Representational State Transfer）を定義し、リソース・統一インターフェース・ハイパーメディアによる状態遷移（HATEOAS）を中核要件とした。RMM は、多くの実装が「REST を名乗りながら実際には RPC に近い」現実を踏まえ、理想形に至るまでの通過点を段階として可視化したものである。テックリードにとっての価値は、理論的純粋さの追求ではなく「うちの API は Level 2 で止める」という判断を根拠を持って言葉にできる点にある。

## 提唱者と出典
- Leonard Richardson: QCon San Francisco 2008 の講演で発表したモデル（原講演資料は散逸しているが、内容は Fowler の記事を通じて広く参照される）。
- Martin Fowler: "Richardson Maturity Model" (martinfowler.com, 2010 年 3 月 18 日)。Level 0〜3 の解説記事。
- Roy T. Fielding: *Architectural Styles and the Design of Network-based Software Architectures*（博士論文, University of California, Irvine, 2000 年）。REST の定義そのものであり、Level 3 が指す到達点。

## 中核となる考え方
- **Level 0 — The Swamp of POX**: HTTP を単なる遠隔呼び出しのトンネルとして使う段階。1 つの URI（例: `/api`）に対して全ての操作を POST で送り、操作の種類は本文の中身（RPC のメソッド名やアクション種別）で区別する。SOAP や単純な RPC ラッパーの多くがここに留まる。
- **Level 1 — Resources**: 操作対象ごとに別々の URI を用意する段階。`/orders/123` のようにリソースを個別にアドレス指定できるが、動詞は依然として POST 中心で、状態変更の意味は URI や本文に埋め込まれたままのことが多い。
- **Level 2 — HTTP Verbs**: GET・POST・PUT・DELETE などの HTTP 動詞を意味どおりに使い分け、成功・失敗・エラー種別を HTTP ステータスコードで表現する段階。GET は安全でべき等、PUT はべき等な置き換え、DELETE はべき等な削除、という意味論に沿う。多くの実務 API が目標にする現実的な着地点。
- **Level 3 — Hypermedia Controls (HATEOAS)**: 応答に「次に取りうる操作」へのリンクを埋め込み、クライアントが URI 構造を事前に知らなくても状態遷移をたどれるようにする段階。Fielding の定義する REST の完成形だが、クライアント側の実装コストが高く、業務システムでの採用例は限られる。
- **動詞 URL は Level 0〜1 の症状である**: `/getOrder`、`/updateUserStatus` のような動詞を含む URL は、操作をリソースではなく RPC 的な手続きとして捉えている合図であり、名前を挙げて指摘できる具体的な語彙になる。
- **リソースの粒度は集約と一致させる**: リソース指向設計の核心は URI の見た目ではなく「何をリソースとして切り出すか」にある。この粒度はドメインの集約（Aggregate）の境界と一致させるのが自然で、集約をまたぐ操作を 1 つの PUT に詰め込むと整合性の単位が崩れる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しい API 群の設計に着手し、URI 体系と HTTP 動詞の使い方の方針をチームで揃える必要があるとき。
- 既存 API のレビューで、`/execute`、`/process` のような動詞混じりの URL や、GET でも状態を変える実装を見つけたとき。
- 「REST API にすべきか」「どこまで REST 的にすべきか」という議論が抽象的になり、話がかみ合わないとき。
- ハイパーメディア（HATEOAS）の導入を提案されたが、コストに見合うか判断が必要なとき。

### 何が得られるか
- 「今の API は Level いくつか、どこを目指すか」というチーム内で共有できる尺度。
- 動詞 URL や意味を無視したステータスコードの使用を、感覚ではなく名前を挙げて指摘できる語彙。
- Level 2 で十分という判断を、思いつきではなく意図的な選択として説明できる根拠。
- リソースの切り方をレビューする際に、集約設計やユビキタス言語と結びつけて議論する足がかり。

### 使い方の手順
1. 対象の API 群を Level 0〜3 で棚卸しし、現状のレベルを把握する（動詞 URL の有無、ステータスコードの使われ方、リンクの有無）。
2. 業務システムとして目指すレベルをチームで合意する。多くの社内・B2B 業務 API は Level 2 で十分である。
3. リソースの名詞を洗い出し、ドメインの集約と対応させる。1 つのリソースが複数の集約にまたがらないか確認する。
4. HTTP 動詞をリソースに対する操作として割り当てる（GET は取得、POST は作成、PUT は全体置換、PATCH は部分更新、DELETE は削除）。
5. 成功・失敗・入力エラー・認可エラーをステータスコードで区別する規約を決める（詳細は Problem Details とページネーションの理論を参照）。
6. Level 3（HATEOAS）が必要かは、クライアントの多様性やリンク発見の必要性から個別に判断する。

## 具体例
8 人チームが担当する社内の経費精算システムでは、既存 API に `/expense/submitExpense`、`/expense/getExpenseList`、`/expense/approveExpense` という 3 本の POST エンドポイントが並んでいた。すべて 200 を返し、業務エラーは本文の `resultCode` で表現されていたため、フロントエンドは毎回本文を解析しないとエラー処理を書けなかった。差し戻し機能を追加するタイミングで、テックリード役のメンバーが RMM を使って「現状は Level 0〜1 の混在」と棚卸しし、Level 2 への移行を提案した。リソースを `経費申請（ExpenseReport）` に統一し、`POST /expense-reports`（作成）、`GET /expense-reports/{id}`（取得）、`PUT /expense-reports/{id}/status`（承認・差し戻し）に整理。バリデーションエラーは 400、権限エラーは 403、存在しない申請は 404 で返すよう変更した。移行は 3 週間で完了し、フロントエンドのエラーハンドリングのコード行数は約 4 割減った。ハイパーメディア（Level 3）も議論に上ったが、クライアントが社内 2 つのフロントエンドに限られ、Level 2 で止める判断をチームで明文化した。

## 注意点と限界
- **Level 3 は目的ではなく選択肢である**: HATEOAS はクライアント側にリンクをたどる実装を要求し、開発・学習コストが跳ね上がる。クライアントが少数で URI 体系が安定している業務システムでは、投資が回収できないことが多い。「REST の完成形を目指すべき」という思い込みで強制しない。
- **リソース化のやり過ぎに注意**: すべての操作を無理に CRUD に押し込めようとすると、「注文の確定」のような業務上意味のある操作が `PUT /orders/{id}/status` のような不自然な表現になり、かえって意図が読み取りにくくなる。業務アクションが本質的に動詞的な場合は、サブリソース（`POST /orders/{id}/confirmation` など）で表現する妥協点を検討する。
- **べき等性を破ると Level 2 の恩恵が消える**: PUT や DELETE を実装しながら実際にはべき等でない（呼ぶたびに副作用が変わる）実装をすると、リトライやキャッシュに関する HTTP の前提が崩れる。
- **モデル自体は測定ツールであり設計手法ではない**: RMM は現状を診断する物差しであって、「どうリソースを切るか」を教えてはくれない。設計そのものは別の理論（集約設計、ユビキタス言語）で補う必要がある。
- **段階の外側にある選択も忘れない**: GraphQL や非同期 API のように、そもそも RMM の尺度に乗らない選択肢もある。RMM は「HTTP でリソース指向 API を作る」と決めた後の物差しである。

## 関連する理論
- [オブジェクト指向 UI](../01-screen-design/object-oriented-ui.md) — 「対象（オブジェクト）を主役にする」という発想が、画面設計と API のリソース設計の両方に共通する。
- [API 応答の設計: Problem Details とページネーション](problem-details-and-pagination.md) — Level 2 で HTTP ステータスを使い分けた先に必要になる、エラー表現と一覧応答の標準形式。
- [契約ファースト](contract-first-openapi.md) — リソースと動詞の設計を、実装前に OpenAPI として固定し合意する進め方。
- [API 互換性のルール](../../architecture-design/03-interface-design/api-compatibility-rules.md) — リソース設計を安定させた後、変更をどう非破壊的に進めるかの規律。
- [集約設計のルール](../../architecture-design/04-domain-modeling/aggregate-design-rules.md) — リソースの粒度をどこで区切るべきかの、ドメイン側からの根拠。

## 参考文献・リンク
- Martin Fowler "Richardson Maturity Model" (2010): https://martinfowler.com/articles/richardsonMaturityModel.html
- Roy T. Fielding, *Architectural Styles and the Design of Network-based Software Architectures*（博士論文, 2000）: https://www.ics.uci.edu/~fielding/pubs/dissertation/top.htm
- Leonard Richardson の QCon San Francisco 2008 講演（原資料は Fowler の記事を通じて参照されることが多い）
