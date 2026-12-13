# 例外設計とエラー処理の方針（Exception Design and Error Handling）

> 例外は「例外的状況」にだけ使い、回復可能なエラーは呼び出し元に判断材料として返し、プログラミングエラーは unchecked にして早く落とせ——境界を越えるたびにエラーを抽象レベルに合わせて変換し、握りつぶさず、失敗時の状態を原子的に保て、という設計規律。

## 概要
例外設計は、失敗をどう表現し、どこで捕まえ、どう伝えるかを決める設計領域である。Joshua Bloch は『Effective Java 第 3 版』(2018) の第 10 章（項目 69〜77）で、checked/unchecked 例外の使い分け、例外の抽象化（exception translation）、失敗時のアトミック性（failure atomicity）など実務で誤りやすい論点を体系化した。一方で checked exception には Bruce Eckel や Anders Hejlsberg（2003 年頃）らによる批判があり、C#・Kotlin は採用していない。近年は Java でも、例外を使わず戻り値でエラーを表現する Result 型・Either 型的なアプローチが Vavr（旧 javaslang）などで併用される。本稿では Java の業務システムを前提に、checked/unchecked の使い分け、境界での変換、Result 型との比較を扱う。

## 提唱者と出典
- Joshua Bloch: 『Effective Java 第 3 版』(Addison-Wesley, 2018) 第 10 章「例外」。
- Bruce Eckel: "Does Java need Checked Exceptions?"（2003 年頃）で checked exception の弊害（再スロー地獄）を指摘し、C# の設計判断にも影響したとされる。
- Oracle Java Tutorials "Unchecked Exceptions — The Controversy" は "回復可能なら checked、回復できないなら unchecked" を示している。
- Michael T. Nygard『Release It!』(2007) の Fail Fast は、早期検出で資源浪費前に失敗させる設計思想を提供する。
- Result/Either 型は関数型言語（Haskell の `Either`、Rust の `Result`）に由来し、Java では Vavr などで持ち込まれる。

## 中核となる考え方
- **例外的状況にのみ例外を使う**: 例外は「メソッドの契約が守れない、通常の制御フローでは扱わない状況」のために使う。検索結果が存在しない、ユーザー入力のバリデーション失敗のように「起きて当然」の失敗を例外で表現すると、スタックトレース生成のコストと制御フローの読みにくさを招く。
- **回復可能性で checked/unchecked を分ける**: 呼び出し元が合理的に回復できる状況（在庫切れ、外部 API の一時的なタイムアウトなど）は checked exception か、それに準ずる明示的な戻り値（Result 型）にする。プログラミングエラー（null 参照、契約違反の引数）は unchecked（`RuntimeException` 系）にし、回復させようとせず早期に失敗させる。
- **抽象レベルに合わせて変換する（exception translation）**: `SQLException` や `IOException` のような下位層の例外をそのままドメイン層・API 層に漏らさず、その層の語彙に合った例外（`OrderNotFoundException` など）に変換する。Spring の `DataAccessException` 階層は JDBC/JPA の例外を統一的な unchecked 例外に変換する実装例である。
- **握りつぶし禁止**: `catch (Exception e) {}` のような空の catch は、失敗を握りつぶして誤った状態のまま処理を続行させる。最低限ログに残し、意図的に無視するなら理由をコメントで明示する。
- **失敗時のアトミック性（failure atomicity）**: メソッドが失敗したとき、オブジェクトやデータは失敗前の一貫した状態に留まるべきである。複数テーブル更新の途中で例外が発生し一部だけコミットされる状態は避ける。トランザクション境界の設計と表裏一体である。
- **リトライ可否をエラーの分類に含める**: 一時的な障害（ネットワーク断、タイムアウト）と恒久的な障害（不正なリクエスト、権限不足）を区別し、リトライしてよいエラーとリトライしても無駄なエラーを型やコードで判別できるようにする。これがなければ呼び出し元は「全部リトライ」か「一切しない」の極端な選択しかできない。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しい外部連携（API、DB）を追加し、失敗時の扱いを決める必要があるとき。
- `catch (Exception e)` や空の catch ブロックがレビューで見つかったとき。
- 「リトライしていいのか」を呼び出し元が判断できないとき。
- checked exception の再スローが何層にも連なり、`throws Exception` で握り潰されているコードを整理するとき。

### 何が得られるか
- 失敗の種類（回復可能／不可能、一時的／恒久的）が型として表現され、呼び出し元が機械的に正しい対応を選べる。
- 例外の抽象化により下位層の実装詳細（JDBC か JPA か）がドメイン層やコントローラーに漏れず、変更の影響範囲が閉じる。
- 失敗時にもデータが壊れないという保証（failure atomicity）により、障害からの復旧が単純になる。

### 使い方の手順
1. 想定される失敗を「プログラミングエラー」「回復可能なビジネスエラー」「回復不能な外部要因」に分類する。
2. プログラミングエラーは `IllegalArgumentException` などの unchecked にし、契約違反として早期に落とす（Fail Fast）。
3. 回復可能なビジネスエラーは、処理を強制したいなら checked exception に、分岐を軽くしたいなら自作の `Result<T, E>` に設計する。
4. 外部境界（DB、外部 API、メッセージング）の低レベル例外は、そのアダプタ層で自層の例外に変換してから上位に渡す。
5. 一時的障害と恒久的障害を区別できるエラー型・コードを用意し、リトライ層がそれを見て判断できるようにする。
6. 例外のログ出力は境界を越える箇所（例外ハンドラなど）で 1 回にまとめ、途中の層で重複させない。

## 具体例
8 人チームが担当する受注システムで、外部の決済代行 API 呼び出しの周辺に `catch (Exception e) { log.error(...); }` が 7 箇所に散らばり、決済タイムアウトも残高不足エラーもカード情報不正もすべて「決済に失敗しました」という同じメッセージで握りつぶされていた。ある月、決済代行側の一時的な遅延（3 分間）によるタイムアウトを恒久的なエラーとして扱い自動キャンセルする実装だったため、正常な注文が 47 件誤ってキャンセルされる障害が起きた。振り返りでテックリード役が Bloch の分類を持ち込み、決済例外を `PaymentDeclinedException`（恒久的、checked）、`PaymentGatewayTimeoutException`（一時的、unchecked だが `isRetryable()` を持つ）、`PaymentConfigurationException`（プログラミングエラー、unchecked）の 3 系統に再設計した。決済アダプタ層で下位の `SocketTimeoutException` などをこれらに変換し、呼び出し元は `isRetryable()` を見てリトライバジェット内で再試行するか即座にキャンセルするかを機械的に分岐できるようにした。再設計から 3 か月間、同種の誤キャンセルは発生していない。

## 注意点と限界
- **checked exception の多用は再スロー地獄を生む**: すべてを checked にすると、各層が `throws` を書き足すか無意味な `catch-and-wrap` を繰り返し、Eckel らが批判した「コンパイラを黙らせるだけのコード」が量産される。呼び出し元の判断を本当に要求したいものに限る。
- **Result 型の自作は既存資産との相性を考える**: `Result<T, E>` を自作して例外を排除する設計は、Spring や JPA など例外ベースのライブラリと二重管理になりやすい。境界での変換規約を決めないと呼び出し側が両方を気にする羽目になる。
- **例外変換をやりすぎると手がかりを失う**: 変換のたびに原因例外（cause）を渡し忘れると根本原因の追跡ができなくなる。`new OrderNotFoundException(msg, e)` のように必ず原因を連鎖させる。
- **「握りつぶし禁止」を極端に適用すると煩雑さが勝つことがある**: 本当に無視してよい失敗（ベストエフォートのキャッシュ更新など）まで律儀に再スローすると処理が不必要に複雑になる。無視する場合も理由をコメントで明示すればよい場面もある。
- **8 人チームの単純な CRUD システムでは作り込みすぎない**: 3 分類を、外部連携がほとんどない画面 CRUD にまでフル装備で導入すると例外クラス数だけが増える。外部連携やリトライが絡む箇所から優先すればよい。
- **失敗時のアトミック性は自動では得られない**: `@Transactional` だけでは、外部 API 呼び出しとローカル DB 更新など複数リソースにまたがる操作の原子性は保証されない。Saga や Outbox など分散向けの設計と組み合わせる必要がある。

## 関連する理論
- [設計による契約](../../requirements-engineering/05-specification/design-by-contract.md) — 事前条件・事後条件の違反をどの例外（unchecked）で表現するかの理論的裏付け。
- [驚き最小の原則](principle-of-least-astonishment.md) — 例外の握りつぶしや不適切な変換が呼び出し元を驚かせる典型例になる。
- [安定性パターン](../06-distributed-systems/stability-patterns.md) — Fail Fast やタイムアウトなど、例外設計と表裏一体の運用パターン。
- [Parse, Don't Validate](../04-domain-modeling/parse-dont-validate.md) — バリデーション失敗を例外ではなく型で防ぐ選択肢。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](../02-layers-and-dependencies/hexagonal-and-clean-architecture.md) — 例外変換が起きる「境界」を定義する考え方。

## 参考文献・リンク
- Joshua Bloch『Effective Java 第 3 版』(Addison-Wesley, 2018) 第 10 章
- Oracle Java Tutorials "Unchecked Exceptions — The Controversy": https://docs.oracle.com/javase/tutorial/essential/exceptions/runtime.html
- Michael T. Nygard『Release It! Second Edition』(Pragmatic Bookshelf, 2018)（Fail Fast パターン）
