# Expand-Contract（Parallel Change）

> 互換性を壊す変更を「拡張（新旧併存）→ 移行（利用者を順次切替）→ 収縮（旧を削除）」の 3 段階に分ければ、DB スキーマや API を止めずに安全に変更できる、という無停止変更の手順パターン。

## 概要
Expand-Contract（別名 Parallel Change）は、インターフェースや永続データ構造への後方互換性のない変更を、一度の破壊的な切り替えではなく 3 つの段階に分解して安全に行うパターンである。名称と定式化は Danilo Sato が 2014 年に martinfowler.com の bliki 記事 "ParallelChange" として公開したものが広く参照されるが、発想自体は Scott Ambler と Pramod Sadalage の *Refactoring Databases*（2006）や Sadalage & Fowler の "Evolutionary Database Design" における「遷移期間（transition period）」の考え方に連なる。継続的デリバリーや無停止デプロイの普及に伴い、DB スキーマ変更・REST API の進化・ライブラリの公開インターフェース変更の標準手順として定着した。

## 提唱者と出典
- Danilo Sato: "ParallelChange", martinfowler.com bliki (2014 年 5 月)。expand / migrate / contract の 3 フェーズとして定式化。
- Pramod Sadalage, Martin Fowler: "Evolutionary Database Design", martinfowler.com（初出 2003 年、2016 年全面改稿）。破壊的スキーマ変更を「遷移期間」を設けて行う実践を解説。
- Scott W. Ambler, Pramod J. Sadalage: *Refactoring Databases: Evolutionary Database Design* (2006), Addison-Wesley。小さな DB リファクタリングのカタログと新旧スキーマ併存期間の管理。
- Tim Wellhausen: "Expand and Contract – A Pattern to Apply Breaking Changes to Persistent Data with Zero Downtime"。永続データへの破壊的変更を無停止で行う手順をパターン形式で記述。

## 中核となる考え方
- **Expand（拡張）**: 既存の形を一切壊さず、新しい形を並行して追加する。カラムの改名なら新カラムを追加して両方に書き込み、メソッドの引数変更なら新シグネチャを追加する。新カラムは NULL 許可か既定値付きにして、旧コードの書き込みを壊さない。
- **Migrate（移行）**: 呼び出し側・読み取り側をひとつずつ新しい形に切り替える。既存データのバックフィル（旧構造から新構造へのコピー）もこの段階で行う。旧形式は最後の利用者が移り終わるまで動き続ける。
- **Contract（収縮）**: 全利用者の移行を確認してから、旧カラム・旧メソッド・二重書き込みコードを削除する。この段階を怠ると重複構造が残り続け、かえって複雑さが増す。
- **各段階が独立してデプロイ・ロールバック可能**: どの時点でもシステムは新旧どちらのバージョンとも互換なスキーマ／インターフェースを持つため、デプロイ失敗時に安全に戻せる。ブルーグリーンデプロイやカナリアリリースの前提条件になる。
- **適用対象は「長寿命の共有された状態」全般**: DB スキーマに限らず、公開 API、メッセージフォーマット、ライブラリのインターフェース、マイクロサービス間の契約など、送り手と受け手を同時に変えられないものすべてに使える。

## 設計での使いどころ
### いつ使うか（トリガー）
- 稼働中のサービスでテーブルのカラム名・型・構造を変えたいが、メンテナンスウィンドウを取れない。
- 複数チーム・複数サービスが参照する API やライブラリのシグネチャを変えたい。
- デプロイのたびに「DB マイグレーションとアプリの同時リリース」の順序調整で神経をすり減らしている。
- ブルーグリーンデプロイやローリングアップデートを導入したいが、スキーマ変更が障壁になっている。

### 何が得られるか
- ダウンタイムなしで破壊的変更を完了できる手順の共通理解。
- 新旧バージョンのアプリが同じ DB・同じ API に同時にアクセスできる互換性の窓。
- 「一発切替」の一斉リリース調整が不要になり、チームごとに独立したペースで移行できる。
- 各段階でロールバック可能なため、変更のリスクが小さな単位に分割される。

### 使い方の手順
1. 変更対象（カラム、エンドポイント、メソッド）の利用者をすべて洗い出し、移行完了の判定方法（アクセスログ、Deprecation 警告、静的解析）を決める。
2. Expand: 新構造を追加するマイグレーション／新シグネチャをデプロイする。書き込みは新旧両方へ（二重書き込み、またはトリガー・同期処理）。
3. 既存データをバックフィルし、新旧の内容が一致することを検証する。
4. Migrate: 読み取り側・呼び出し側を順次新構造へ切り替える。旧形式には `@Deprecated` や API の Sunset ヘッダで期限を明示する。
5. 利用者ゼロを計測で確認してから Contract: 旧構造・二重書き込みコードを削除するマイグレーションをデプロイする。
6. 一連の変更をバージョン管理されたマイグレーションスクリプト（Flyway / Liquibase など）として残す。

## 具体例
8 人チームが運用する Java + Spring Boot の受注システムで、`orders.customer_name` に姓名が 1 カラムで入っており、帳票要件のため姓・名の分離が必要になった。レビュー基準がなかった頃は「カラムを改名して全コードを一晩で直す」案が出ていたが、テックリード役を引き受けたメンバーが Expand-Contract を提案した。まず Flyway で `last_name` / `first_name` カラムを NULL 許可で追加し、`OrderService` の保存処理を両方に書き込むよう変更（Expand）。バッチで既存 300 万行をバックフィルし、夜間ジョブで新旧の不一致ゼロを確認。次の 2 週間で帳票・画面・外部連携 API の読み取りを順次新カラムへ切り替え、旧カラムを読むコードは ArchUnit のルールで検出して潰した（Migrate）。最後にアクセスがないことをログで確認し、`customer_name` カラムと二重書き込みコードを削除するマイグレーションを適用した（Contract）。3 回のデプロイはすべて営業時間中に無停止で行われ、各段階で切り戻し可能だった。

## 注意点と限界
- **Contract を忘れると負債になる**: 移行が「一応動いた」時点で放置され、旧カラムと二重書き込みが残り続ける事例は多い。収縮までをひとつのタスクとして計画し、期限とオーナーを決めておく必要がある。
- **二重書き込み期間の整合性**: 新旧両方への書き込みはアトミックとは限らず、片方だけ失敗すると不一致が生じる。検証ジョブや DB トリガー・ビューの利用など、一致を保証・検出する仕組みが要る。
- **段数が増え、リードタイムは延びる**: 1 回の変更が 3 回以上のデプロイに分かれるため、単純な改名でも数日〜数週間かかる。利用者が自分たちだけの内部コードなら、IDE の一括リファクタリングで一度に変えるほうが安い。乱用すべきではない。
- **移行完了の判定が難しい**: 公開 API では誰が旧形式を使っているか把握しきれないことがある。Hyrum の法則が示す通り、観測可能な挙動には必ず依存者がいる前提で、計測と告知期間を設ける。
- **バックフィルの負荷**: 大テーブルの一括更新はロックやレプリケーション遅延を招く。バッチ分割やオンラインスキーマ変更ツール（gh-ost など）との併用を検討する。

## 関連する理論
- [セマンティックバージョニング](semantic-versioning.md) — 互換性を壊す変更の告知方法。Expand-Contract はメジャーバージョンアップを避ける手段でもある。
- [フィーチャートグル](feature-toggles.md) — Migrate 段階の切り替えをトグルで制御すると、コード変更なしに戻せる。
- [ストラングラーフィグ](strangler-fig.md) — システム全体レベルでの「新旧併存 → 段階移行 → 旧撤去」。Expand-Contract の大規模版といえる。
- [Tolerant Reader と Postel の法則](../06-distributed-systems/tolerant-reader-postel.md) — 受け手が寛容に読むことで、Expand 段階の互換性の窓を広げられる。
- [YAGNI と投機的汎用性](yagni-and-speculative-generality.md) — 将来の変更に備えて予め抽象を積むのではなく、変更が来たときに安全な手順で変える、という姿勢を支える。

## 参考文献・リンク
- Danilo Sato / martinfowler.com "ParallelChange": https://martinfowler.com/bliki/ParallelChange.html
- Pramod Sadalage, Martin Fowler "Evolutionary Database Design": https://martinfowler.com/articles/evodb.html
- Tim Wellhausen "Expand and Contract – A Pattern to Apply Breaking Changes to Persistent Data with Zero Downtime": https://www.tim-wellhausen.de/papers/ExpandAndContract/ExpandAndContract.html
- Samman Technical Coaching "Parallel Change"（学習教材としての解説）: https://sammancoaching.org/learning_hours/refactoring/parallel_change.html
