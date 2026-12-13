# 構造化並行性（Structured Concurrency）

> 並行に起動したタスクの寿命は、必ず呼び出し元のスコープの中に閉じ込め、そのスコープを抜けるときにはすべての子タスクが完了・キャンセル・エラーのいずれかで決着している状態にせよ——制御構造にブロックの入れ子を要求した構造化プログラミングの、並行処理版というべき規律。

## 概要
スレッドや `CompletableFuture` を "fire-and-forget" で起動するコードは、呼び出し元の関数を抜けたあともバックグラウンドで動き続け、例外は握りつぶされ、キャンセルは伝わらない。これは 1968 年に goto 文が構造化プログラミングによって置き換えられたのと同じ構図であり、Martin Sústrik と Nathaniel J. Smith はこれを「並行処理版の goto 文」と呼んで批判した。構造化並行性は、並行タスクの生成と終了を、通常の関数呼び出しのようにネストしたブロックの中に閉じ込めることで、エラー伝播とキャンセル、リソース解放を単一スレッドのコードと同じ感覚で扱えるようにする考え方である。Java では JDK 21 の Virtual Threads（JEP 444）と、JDK 25 でも引き続きプレビューの `StructuredTaskScope`（JEP 453 → JEP 505）がこの考え方を言語標準ライブラリに持ち込んでいる。

## 提唱者と出典
- Martin Sústrik "Structured Concurrency" (250bpm ブログ, 2016 年 2 月)。ツリー状の寿命階層を持つグリーンスレッドと、チャネルによる段階的キャンセルを提案した。
- Nathaniel J. Smith "Notes on structured concurrency, or: Go statement considered harmful" (2018 年 4 月)。並行処理の「goroutine を投げっぱなしにする」スタイルを goto 文になぞらえ、"nursery"（親のスコープに子タスクの完了を待たせる仕組み）を提唱した。
- OpenJDK JEP 444 "Virtual Threads"（Java 21 で正式導入）。
- OpenJDK JEP 453 "Structured Concurrency (Preview)"（Java 21、`StructuredTaskScope` API の初回プレビュー）、以降 JEP 480、499 を経て JEP 505 "Structured Concurrency (Fifth Preview)"（Java 25）まで改訂を重ねている。

## 中核となる考え方
- **タスクの寿命はスコープに従属する**: 並行に起動した子タスクは、それを起動したブロック（スコープ）を抜けるまでに、成功・失敗・キャンセルのいずれかで必ず決着している。スコープを抜けたあとに子タスクだけが生き残ることを許さない。
- **エラー伝播が単一スレッドの呼び出しと同じ形になる**: 子タスクの例外は、通常の例外のように親のスコープへ伝わる。`CompletableFuture` を渡し歩いて `.get()` を呼び忘れると例外が消えてしまう、という事故が構造的に起きなくなる。
- **キャンセルが木構造に沿って伝わる**: 親がキャンセルされれば、生きている子タスクすべてにキャンセルが伝わる。一部のタスクだけが取り残されて動き続けることがない。
- **可観測性が向上する**: タスクの親子関係が明示的なので、スレッドダンプやプロファイラで「このタスクはどこから起動されたか」を追いやすい。fire-and-forget なスレッドはこの追跡ができない。
- **Virtual Threads が同期スタイルのまま高並行度を可能にする**: 従来「スレッドが高コストだから」という理由で非同期・コールバックスタイルに逃げていた設計判断が、軽量な Virtual Threads によって不要になる。構造化並行性は、素直な同期スタイルのコードのまま並行実行を安全に扱うための API を提供する。

## 設計での使いどころ
### いつ使うか（トリガー）
- 複数の外部 API やサブクエリを並行に呼び出し、すべての結果が揃うまで待つ、あるいは最初の成功だけを使いたい処理を書くとき。
- `ExecutorService` を都度生成して `shutdown()` を呼び忘れる、あるいは例外時にプールが閉じられないコードをレビューで見つけたとき。
- `CompletableFuture` のチェーンで、途中の例外がどこにも記録されずアプリケーションが不整合な状態のまま進んでしまう障害を調査しているとき。
- リクエストごとにスレッドを起動する処理で、リクエストがキャンセルされても子スレッドが動き続けている無駄を減らしたいとき。

### 何が得られるか
- 「このタスクを起動した責任者は誰で、いつまでに決着するか」を型で強制できる。
- 部分失敗時の扱い（最初の失敗で残りを打ち切る `ShutdownOnFailure`、最初の成功を使う `ShutdownOnSuccess` など）を宣言的に選べる。
- Virtual Threads と組み合わせることで、スレッドプールのサイズ調整という運用の悩みを大きく減らせる。

### 使い方の手順
1. 並行実行したい処理の単位（呼び出し先ごとのサブタスク）を洗い出す。
2. その処理全体を囲む同期的なスコープを 1 つ用意する（`StructuredTaskScope` の `try-with-resources` ブロック、あるいは自前のスコープ相当の抽象）。
3. スコープの中でサブタスクを fork し、スコープを抜ける前に必ず join（すべての完了を待つ）する。
4. 部分失敗時の方針（1 つ失敗したら全体を打ち切るか、成功したものだけ使うか）をスコープの種類やポリシーで選ぶ。
5. 親のキャンセル（呼び出し元のタイムアウトや中断）が子タスクにも伝わることを確認する。
6. 既存の `ExecutorService` を直接 `newFixedThreadPool` などで使い回しているコードは、寿命がスコープに閉じているかを点検し、閉じていなければ構造化された形に置き換える。

## 具体例
8 人チームの Java 業務システムで、注文詳細画面の表示時に「在庫状況」「配送見積」「レコメンド商品」の 3 つの社内 API を並行に呼び出す実装があった。実装は `CompletableFuture.supplyAsync` を 3 つ起動し、`CompletableFuture.allOf` で待つものだったが、レコメンド API が例外を返しても呼び出し元がその `CompletableFuture` の結果を握り潰しており、画面には「レコメンドなし」と表示されるだけで、月に数件、原因不明のまま処理が続く不具合がログにも残らず埋もれていた。障害調査に丸 2 日を要したあと、テックリードが JDK 21 への移行を機に `StructuredTaskScope.ShutdownOnFailure` を使った書き換えを主導した。3 つの呼び出しを 1 つのスコープの中で fork し、`scope.join()` の後に `scope.throwIfFailed()` を呼ぶ形にしたことで、いずれかの API が失敗すれば例外が呼び出し元にそのまま伝わるようになり、握り潰しが構造的に起きなくなった。書き換えは 3 人で 1 週間、対象は 6 画面に及んだが、以後同種の「原因不明の握り潰し」障害は再発していない。

## 注意点と限界
- **プレビュー機能である**: `StructuredTaskScope` は JEP 453 から JEP 505（Java 25 時点）まで改訂を重ねているプレビュー API であり、`--enable-preview` が必要で、バージョン間で API が変わる。業務システムで正式採用する前に、対象 JDK バージョンでの安定度を確認する必要がある。
- **考え方の適用に API の正式化は必須ではない**: `StructuredTaskScope` がなくても、`ExecutorService` を必ず `try-with-resources`（Java 19 以降 `AutoCloseable`）で閉じる、`invokeAll` で待ち合わせる、といった規律だけで構造化並行性の考え方の大半は実践できる。API の有無と考え方の適用は分けて考える。
- **すべての並行処理を構造化する必要はない**: バックグラウンドでの定期実行タスク（スケジューラのジョブ）のように、意図的に呼び出し元より長く生きるべき処理まで無理にスコープへ押し込めると、本来必要な非同期性を壊す。
- **8 人チームでの過剰適用**: 並行呼び出しが 1〜2 か所しかない小規模なサービスで、独自の構造化並行性フレームワークを内製するのは過剰投資になりやすい。既存の `CompletableFuture.allOf` を丁寧に例外処理するだけで十分な場面も多い。
- **Virtual Threads が万能薬ではない**: 軽量スレッドは I/O 待ちの多い処理には有効だが、CPU バウンドな処理の並列度は増えない。また `synchronized` ブロック内でのブロッキング操作は Virtual Threads の利点を損なう場合があり、置き換え時の検証が要る。

## 関連する理論
- [スレッド安全性の 3 戦略](thread-safety-strategies.md) — 個々の共有状態の安全性という基礎の上に、タスクの寿命管理という一段上の規律を重ねるのが構造化並行性である。
- [リトライ・バックオフ・ジッター](../../architecture-design/06-distributed-systems/retry-backoff-jitter.md) — 並行呼び出しの失敗時にどう再試行するかという、構造化並行性と組み合わせて使う判断。
- [安定性パターン](../../architecture-design/06-distributed-systems/stability-patterns.md) — Timeout や Bulkhead など、並行呼び出し先の障害を局所化するための隣接パターン集。
- [例外設計](../../architecture-design/03-interface-design/exception-design.md) — 子タスクの例外をどう親に伝え、どう分類するかという設計判断。
- [リトルの法則と待ち行列理論](../../architecture-design/07-quality-attributes/littles-law-and-queueing.md) — 並行度を上げたときにスループットと待ち時間がどう変化するかの理論的裏付け。

## 参考文献・リンク
- Martin Sústrik "Structured Concurrency" (250bpm, 2016): https://www.250bpm.com/p/structured-concurrency
- Nathaniel J. Smith "Notes on structured concurrency, or: Go statement considered harmful" (2018): https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/
- OpenJDK JEP 444 "Virtual Threads": https://openjdk.org/jeps/444
- OpenJDK JEP 453 "Structured Concurrency (Preview)": https://openjdk.org/jeps/453
- OpenJDK JEP 505 "Structured Concurrency (Fifth Preview)": https://openjdk.org/jeps/505
