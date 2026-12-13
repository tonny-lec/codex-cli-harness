# トランザクション分離レベルと異常（Transaction Isolation Levels and Anomalies）

> 同時実行する複数のトランザクションが互いにどこまで見えてよいかを、ダーティリード・ノンリピータブルリード・ファントム・ロストアップデート・ライトスキューという異常の可否で定義したのが分離レベルであり、既定値を鵜呑みにせず「何が防げていないか」を業務要件と照らして選ぶという設計判断。

## 概要
ANSI SQL-92 は、トランザクションの同時実行が引き起こす異常を基準に 4 つの分離レベルを定義した。しかし Hal Berenson, Phil Bernstein, Jim Gray, Jim Melton, Elizabeth O'Neil, Patrick O'Neil による "A Critique of ANSI SQL Isolation Levels"（SIGMOD 1995）は、標準の定義がダーティリード・ノンリピータブルリード・ファントムの 3 現象だけでは実際の DBMS 実装を正しく特徴づけられないと批判し、スナップショット分離（Snapshot Isolation）を新たに定義した。PostgreSQL・MySQL・Oracle は標準の名前を借りながらも実装は標準どおりではなく、ベンダーごとに何が防げて何が防げないかが異なる。Martin Kleppmann は *Designing Data-Intensive Applications*（2017 年）第 7 章で、これらの異常とスナップショット分離、ライトスキューを整理し、分離レベルを「何を信頼してよいかの契約」として理解する重要性を説いた。基本設計で既定分離レベルを決めるには、この異常の分類を正確に押さえる必要がある。

## 提唱者と出典
- ANSI SQL-92: 4 分離レベルを定義した SQL 標準。
- Berenson, Bernstein, Gray, Melton, O'Neil, O'Neil: "A Critique of ANSI SQL Isolation Levels" (ACM SIGMOD, 1995)。ANSI SQL の不備を指摘し、スナップショット分離を定義。
- Martin Kleppmann: *Designing Data-Intensive Applications*, O'Reilly (2017) 第 7 章。異常の分類とライトスキューを平易に解説。

## 中核となる考え方
- **ダーティリード（Dirty Read）**: 未コミットの変更を読んでしまう異常。ロールバックされれば存在しなかったデータを読んだことになる。
- **ノンリピータブルリード（Non-repeatable Read）**: 同一トランザクション内で同じ行を 2 回読むと、間の他トランザクションのコミットで値が変わって見える異常。
- **ファントムリード（Phantom Read）**: 同一条件で範囲検索を 2 回行うと、間の挿入・削除によって件数や内容が変わって見える異常。
- **ロストアップデート（Lost Update）**: 2 つのトランザクションが同じ行を読み、それぞれの計算結果で上書き更新すると片方の更新が失われる異常。「読んで、計算して、書き戻す」処理に典型的に現れる。
- **ライトスキュー（Write Skew）**: 異なる行を読んで判断し異なる行を更新するが、両方の組み合わせが不変条件（invariant）を破る異常。個々の更新は正しく見えロストアップデート検出では見つからない。
- **スナップショット分離**: トランザクション開始時点の一貫したスナップショットを見せる方式で、ダーティリード・ノンリピータブルリード・多くのファントムを防ぐがライトスキューは防げない。

ANSI SQL-92 の標準的な定義では、4 レベルと各異常の可否は次のとおりである（○ = 発生しうる、× = 防がれる）。

| 分離レベル | ダーティリード | ノンリピータブルリード | ファントム |
|---|---|---|---|
| READ UNCOMMITTED | ○ | ○ | ○ |
| READ COMMITTED | × | ○ | ○ |
| REPEATABLE READ | × | × | ○（標準上は可） |
| SERIALIZABLE | × | × | × |

実装は必ずしもこの表どおりではない。PostgreSQL の REPEATABLE READ はスナップショット分離で標準より強くファントムも防ぐ。MySQL InnoDB の REPEATABLE READ は既定でギャップロック・ネクストキーロックによりファントムを抑えるが、ロックと非ロック読み取りの混在では防げないことがある。ロストアップデートとライトスキューはこの 3 現象だけでは捉えられず、SERIALIZABLE でなければ防げない場合がある。

## 設計での使いどころ
### いつ使うか（トリガー）
- トランザクション境界を設計する際に、既定の分離レベルのままでよいか判断するとき。
- 「残高を確認してから更新する」など、読み取りと更新の間に業務判断を挟む処理を設計するとき。
- 本番で「あり得ないはずのデータ不整合」が発生し、原因が同時実行にありそうだと疑われるとき。
- バッチ処理と同時実行するオンライン処理があり、両者の分離レベルの組み合わせを検討するとき。

### 何が得られるか
- 「READ COMMITTED では何が起きて何が起きないか」を名前の付いた異常で説明できる語彙。
- ロストアップデートやライトスキューを、分離レベルだけに頼らず楽観ロックやユニーク制約で防ぐという選択肢。
- DBMS 間の移植で、既定分離レベルの違いに起因する挙動差を事前に洗い出す視点。
- 「残高チェックして更新」のような一見安全な処理が抱えるリスクを指摘できる具体例。

### 使い方の手順
1. 使用する DBMS の既定分離レベルを確認する（PostgreSQL・Oracle は READ COMMITTED、MySQL InnoDB は REPEATABLE READ）。
2. 各業務トランザクションで、読み取りと更新の間に業務判断を挟むか、範囲検索結果に基づき更新するかを洗い出す。
3. ロストアップデートが起きうる箇所には、楽観ロック（バージョン列）または `SELECT ... FOR UPDATE` による悲観ロックを適用する。
4. ライトスキューが起きうる不変条件（残高合計、当番の重複禁止など）には、ユニーク制約や `SERIALIZABLE`、アプリ側再検証を検討する。
5. 分離レベルを上げる場合は、ロック競合・デッドロック・スループット低下のコストを計測してから採用する。
6. 分離レベルの設計判断（どこで何を採用したか、なぜか）を基本設計書に明記し、既定値のまま放置していないことを示す。

## 具体例
8 人チームが開発するポイント管理システムでは、交換処理を「残高を SELECT で確認し、足りることを確認してから UPDATE で減算する」実装にしていた。MySQL InnoDB の既定 REPEATABLE READ を使っていたが、同一ユーザーが 2 端末からほぼ同時に交換すると、両方のトランザクションが同じ残高を読み「足りている」と判断して減算し、ポイントがマイナスになる不具合が月数件出ていた。ロストアップデートの典型例だった。テックリードが対策として `ポイント残高` にバージョン列を追加し楽観ロック（`WHERE version = :expectedVersion` を条件に含め、更新件数 0 なら競合とみなし再試行）を導入した。さらに `CHECK (balance >= 0)` 制約を追加し、アプリのバグだけに頼らない防御を二重にした。導入後 3 か月、不具合はゼロになった。

## 注意点と限界
- **分離レベルを上げれば全て解決するわけではない**: SERIALIZABLE でも不変条件違反（ライトスキューのような更新の組み合わせ）が残る場合があり、DBMS ごとに実装（直列化検証かロックベースか）も異なる。
- **分離レベルを上げるコストは実測すべき**: 上げるとロック競合やデッドロック、リトライ増でスループットが下がることがある。「安全のため一律 SERIALIZABLE」は、8 人チームの小規模システムでも性能問題を招きうる。
- **既定値を知らずに使うのが最大のリスク**: PostgreSQL・Oracle は READ COMMITTED、MySQL InnoDB は REPEATABLE READ が既定で、DBMS を変えると防げる異常の範囲が変わる。ORM やライブラリの既定設定を無条件に信頼しない。
- **楽観ロックにも限界がある**: 競合が頻発する処理では再試行が無駄なやり直しを増やすことがあり、悲観ロック（`SELECT FOR UPDATE`）が適することもある。
- **過剰な設計はかえって理解を妨げる**: 全処理に楽観ロックや分離レベル引き上げを機械的に適用すると、コードが複雑になり本質的なリスク箇所が埋もれる。残高・在庫・予約枠など数量的な不変条件を持つ処理を優先する。

## 関連する理論
- [楽観ロックと悲観ロック](../../architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md) — 分離レベルだけに頼らずロストアップデートを個別に防ぐ実装手段。
- [バッチ処理の設計パターン](batch-processing-patterns.md) — チャンク単位のコミットとロック競合の関係が直接関わる領域。
- [集約設計のルール](../../architecture-design/04-domain-modeling/aggregate-design-rules.md) — 「1 トランザクションでどこまで整合性を守るか」という境界の引き方が分離レベルの選択と表裏一体。
- [ユニバーサルスケーラビリティ法則](../../architecture-design/07-quality-attributes/universal-scalability-law.md) — ロック競合増がスループットの頭打ちを招く理論的背景。
- [CAP と PACELC](../../architecture-design/06-distributed-systems/cap-and-pacelc.md) — 分散環境で強い分離性を求める代償を扱う、同じ「一貫性のコスト」の別の側面。

## 参考文献・リンク
- Hal Berenson, Phil Bernstein, Jim Gray, Jim Melton, Elizabeth O'Neil, Patrick O'Neil, "A Critique of ANSI SQL Isolation Levels" (ACM SIGMOD, 1995): https://www.microsoft.com/en-us/research/publication/a-critique-of-ansi-sql-isolation-levels/
- Martin Kleppmann, *Designing Data-Intensive Applications*, O'Reilly (2017) 第 7 章
- PostgreSQL 公式ドキュメント "13.2. Transaction Isolation": https://www.postgresql.org/docs/current/transaction-iso.html
- MySQL 8.0 Reference Manual "InnoDB Transaction Isolation Levels": https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html
- Oracle Database Concepts "Data Concurrency and Consistency": https://docs.oracle.com/en/database/oracle/oracle-database/19/cncpt/data-concurrency-and-consistency.html
