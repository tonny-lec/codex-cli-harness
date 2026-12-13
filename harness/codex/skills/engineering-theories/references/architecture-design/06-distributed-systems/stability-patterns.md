# 安定性パターン（Stability Patterns）

> 障害は必ず起きるという前提に立ち、Timeout・Circuit Breaker・Bulkhead などのパターンで「ひび（crack）」の伝播を止め、局所的な失敗がシステム全体の停止に拡大しないようにせよ、という本番運用のための設計パターン集。

## 概要
安定性パターンは、Michael T. Nygard が *Release It!: Design and Deploy Production-Ready Software*（2007 年、第 2 版 2018 年）で体系化した、本番環境で生き残るソフトウェアのためのパターン群である。Nygard は航空会社の予約システム停止などの実障害の分析から、障害は個々のバグではなく「統合点（integration points）」を通じて連鎖する波及（cascading failure）によって大事故になると指摘し、波及を断ち切るパターンと、それを引き起こすアンチパターンを対で示した。Circuit Breaker はこの本から広まり、Resilience4j や Hystrix などのライブラリ、サービスメッシュの標準機能として実装されている。

## 提唱者と出典
- Michael T. Nygard: *Release It!: Design and Deploy Production-Ready Software*, Pragmatic Bookshelf (2007)。
- Michael T. Nygard: *Release It! Second Edition* (2018)。クラウド・マイクロサービス時代に合わせて改訂され、Shed Load や Create Back Pressure などが加わった。
- Martin Fowler: bliki "CircuitBreaker" (2014)。Circuit Breaker の 3 状態モデルを解説し、Nygard の功績として紹介した。
- 実装ライブラリ: Resilience4j（Java）、Netflix Hystrix（メンテナンス終了、Resilience4j を後継として推奨）、Polly（.NET）など。

## 中核となる考え方
第 2 版に挙げられている主な安定性パターンは以下のとおり。
- **Timeout（タイムアウト）**: どんな呼び出しも無限には待たない。応答しない相手を待ち続けるスレッドやコネクションは有限資源を食い潰す。すべての統合点に接続・読み取りタイムアウトを設定するのが他のパターンの前提になる。
- **Circuit Breaker（サーキットブレーカー）**: 呼び出しの失敗を監視し、閾値を超えたら回路を「Open」にして以後の呼び出しを即座に失敗させ、相手の回復時間を確保する。一定時間後に「Half-Open」で試験呼び出しを行い、成功すれば「Closed」に戻す。障害中の相手への無駄な呼び出しとタイムアウト待ちをなくす。
- **Bulkhead（隔壁）**: 船の水密隔壁のように資源を区画化し、一区画の浸水が全体に及ばないようにする。スレッドプール・コネクションプール・インスタンスを呼び出し先や機能ごとに分離し、ひとつの依存先の障害が他の処理の資源を奪わないようにする。
- **Steady State（定常状態）**: 人手の介入なしに無期限に走り続けられる状態を保つ。ログ・一時ファイル・キャッシュ・履歴データなど、増え続けるものには必ず削減の仕組み（ローテーション、パージ、上限）を組み込む。
- **Fail Fast（速い失敗）**: 失敗が確実なら、資源を消費する前に即座に失敗を返す。前提条件の検証を処理の先頭で行い、遅い失敗（タイムアウトまで待ってから失敗）で呼び出し元の資源を浪費させない。
- **Handshaking（ハンドシェイク）**: サーバが自身の負荷状態を伝え、過負荷なら新規要求を断れるようにする。ヘルスチェックや受付拒否によって、処理できない要求を受け取ってから死ぬのではなく、受け取る前に断る。
- **Let It Crash（クラッシュさせよ）**: 中途半端に壊れた状態で動き続けるより、不健全なプロセスは速やかに終了させ、クリーンな状態で再起動する（Erlang/OTP の思想）。
- **その他（第 2 版）**: Test Harnesses（相手の異常動作を模擬する試験）、Decoupling Middleware（メッセージングによる分離）、Shed Load（負荷の切り捨て）、Create Back Pressure（背圧の伝搬）、Governor（自動処理の速度制限）。

## 設計での使いどころ
### いつ使うか（トリガー）
- 外部サービス・DB・他チームのサービスなど、新しい統合点を追加するとき。
- 依存先の遅延や障害が自サービスのスレッド枯渇・全面停止に波及した障害の再発防止策を考えるとき。
- 「リトライを増やす」「プールを大きくする」といった対症療法が繰り返され、障害がむしろ悪化しているとき。
- 可用性目標（SLO）を定め、それを満たす仕組みをコードに落とす必要があるとき。

### 何が得られるか
- 障害の波及経路を断ち切る、名前の付いた具体的な対策のカタログ。レビューで「ここに Bulkhead は要るか」と会話できる。
- 「障害をゼロにする」のではなく「障害を局所化して生き残る」という現実的な設計目標への転換。
- Resilience4j などの既製ライブラリに直結する語彙。パターン名がそのままアノテーション名になっている。

### 使い方の手順
1. システムの統合点（外部 API、DB、メッセージブローカー、内部サービス間呼び出し）を列挙する。
2. すべての統合点にタイムアウトを設定する。デフォルト値のまま（無限待ち）を許さない。
3. 障害時に呼び出しが集中する統合点に Circuit Breaker を入れ、Open 時のフォールバック動作（キャッシュ応答、縮退表示、エラー返却）を業務側と合意する。
4. 重要度の異なる処理が同じスレッドプール・コネクションプールを共有していないかを確認し、必要なら Bulkhead で分離する。
5. ログ・一時データの増加、リトライの重なり、起動時の一斉アクセスなど、定常状態を壊す要因を点検する（Steady State / Fail Fast / Handshaking）。
6. 依存先が遅い・壊れた状態を模擬する試験（Test Harness）を用意し、パターンが実際に働くことを検証する。

## 具体例
Java + Spring Boot の販売管理システムを運用する 8 人チームでは、配送料計算のために外部の配送業者 API を同期呼び出ししていた。ある夜、配送業者側の遅延で応答が 60 秒かかるようになり、Tomcat のワーカースレッドが配送料計算待ちで埋まって、無関係な商品検索まで全滅した。レビュー基準が未整備で、タイムアウトもプール分離も個人任せだったことが根因だった。再発防止として、チームは Resilience4j を導入し、配送 API クライアントに `@TimeLimiter(name = "shipping")`（2 秒）、`@CircuitBreaker(name = "shipping", fallbackMethod = "defaultFee")` を付け、フォールバックでは「配送料は確定後に通知」という縮退仕様を営業部門と合意した。さらに `@Bulkhead` で配送 API 用のスレッドプールを分離し、障害を模擬する WireMock の遅延スタブを使った結合テストを CI に追加した。次に配送業者側で障害が起きたときは、配送料欄が縮退表示になっただけで受注業務は継続できた。

## 注意点と限界
- **設定値の根拠が要る**: タイムアウト値や Circuit Breaker の閾値は業務要件と実測に基づいて決める必要がある。根拠のない値は、短すぎて正常時に誤発動するか、長すぎて保護にならないかのどちらかになる。
- **フォールバックは技術だけでは決まらない**: Open 時に何を返すか（キャッシュ、既定値、エラー）は業務判断であり、ライブラリを入れただけでは安全にならない。縮退仕様を関係者と合意していない Circuit Breaker は、障害の形を変えるだけのことがある。
- **リトライとの組み合わせに注意**: 安易なリトライは障害中の相手への負荷を増幅する（リトライストーム）。リトライは冪等な操作に限定し、指数バックオフと Circuit Breaker を併用する。
- **複雑さと可観測性のコスト**: パターンを重ねるほど状態（Open/Closed、プール使用率）が増え、挙動の理解とデバッグが難しくなる。メトリクスの可視化とアラートを伴わない導入は、静かに誤動作する部品を増やすだけになる。
- **万能ではない**: 安定性パターンは波及を止める仕組みであって、依存先の障害そのものやデータ不整合を解決しない。非同期化（メッセージング）やデータ複製など、結合自体を減らす設計と組み合わせて考える。

## 関連する理論
- [分散コンピューティングの 8 つの誤信](fallacies-of-distributed-computing.md) — 安定性パターンが対処する「壊れる前提」の列挙。
- [同期呼び出しと非同期メッセージング](sync-vs-async-messaging.md) — 統合点の結合を根本から緩める選択肢。
- [冪等性](../05-data-and-state/idempotency.md) — リトライを安全に行うための前提。
- [冗長性と単一障害点](../07-quality-attributes/redundancy-and-spof.md) — 資源の区画化・多重化による可用性設計。
- [リトルの法則と待ち行列理論](../07-quality-attributes/littles-law-and-queueing.md) — スレッドプールやキューのサイズ設計の理論的裏付け。
- [非難なきポストモーテム](../10-governance-and-review/blameless-postmortem.md) — 障害からパターン適用の判断につなげる学習の仕組み。

## 参考文献・リンク
- Pragmatic Bookshelf "Release It! Second Edition" (Michael Nygard, 2018): https://pragprog.com/titles/mnee2/release-it-second-edition/
- Martin Fowler "CircuitBreaker" (2014): https://martinfowler.com/bliki/CircuitBreaker.html
- Wikipedia "Bulkhead pattern": https://en.wikipedia.org/wiki/Bulkhead_pattern
- John Ragan "Release It! Stability Patterns and Best Practices"（パターンの要約）: https://johnragan.wordpress.com/2009/12/08/release-it-stability-patterns-and-best-practices/
- Resilience4j 公式ドキュメント: https://resilience4j.readme.io/
