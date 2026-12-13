# 二時制データモデル（Bitemporal Data Model）

> データの「事実がいつ有効だったか（valid time）」と「その事実をシステムがいつ記録したか（transaction time）」という 2 つの独立した時間軸を持たせ、遡及訂正が起きても過去のどの時点でも「あの時、何が正しいと信じられていたか」を再現できるようにする、というデータモデリング手法。

## 概要
時間の経過とともに変化するデータをどう記録するかという問題は古くから研究されており、Richard Snodgrass は『Developing Time-Oriented Database Applications in SQL』（1999 年）で時制データベースの体系を整理した代表的な研究者である。時制データベースの分野では、時間の軸を「valid time（実世界でその事実が有効だった期間）」と「transaction time（その事実がデータベースに記録されていた期間）」の 2 つに分けて考える。片方の軸しか持たないモデルを単時制と呼び、両方を独立に持つモデルを二時制（bitemporal）と呼ぶ。Martin Fowler も自身のサイトで、Audit Log・Effectivity・Temporal Property・Bitemporal といった時間にまつわるパターン群を整理した記事を公開しており、後年には「Bitemporal History」という記事で給与の遡及訂正を例に、実際の時系列（actual history）と記録が変わってきた履歴（record history）を分けて考える必要性を論じている。標準化の面では SQL:2011 で時制拡張が規定され、一部の RDBMS（Db2, SQL Server, Oracle など）がシステム時間テーブルの機能を実装している。業務システムでは、給与・契約・税率のように「後から遡って訂正されるが、訂正前にどう処理していたかも監査で問われる」データを扱う場面で必要になる。

## 提唱者と出典
- Richard Snodgrass: 『Developing Time-Oriented Database Applications in SQL』, Morgan Kaufmann（1999 年）。時制データベースの理論と SQL 実装を体系化した代表的な文献。
- Martin Fowler: "Temporal Patterns"（martinfowler.com/eaaDev, 2005 年）。Audit Log・Effectivity・Temporal Property・Bitemporal など時間パターン群を整理。
- Martin Fowler: "Bitemporal History"（martinfowler.com/articles, 2021 年）。給与の遡及訂正を題材に actual history と record history の区別を論じた記事。
- SQL:2011 規格: temporal 機能拡張として `SYSTEM_TIME` および `APPLICATION_TIME` の期間指定が標準化された。

## 中核となる考え方
- **valid time（実世界での有効期間）**: ある事実（この社員の給与は月額 40 万円である、この契約は 4 月 1 日から有効である）が現実の世界でいつからいつまで真であったかを表す時間軸。ビジネス上の意味を持つ期間である。
- **transaction time（記録されていた期間）**: ある行がデータベース上でいつからいつまで「現在の値」として記録されていたかを表す時間軸。訂正や削除によって過去のレコードが「もう現在値ではない」ことを示す、システム側の記録の履歴である。
- **2 軸が独立して直交する**: 「4 月分の給与を 5 月に間違えて 38 万円と記録し、6 月に 40 万円へ訂正した」場合、valid time は「4 月 1 日から」で変わらないが、transaction time は 5 月と 6 月の記録とで別の行になる。この直交性により「あの時点で正しいと思われていたか」と「実際いつから正しかったか」を同時に問える。
- **遡及訂正は新しい行の追加として扱う**: 過去の行を UPDATE で書き換えず、常に新しい transaction time 区間の行を追加し、古い行の transaction time の終端を閉じる。既存の行を壊さないため監査証跡が自然に残る。
- **単一時制で十分な場合との切り分け**: valid time だけの「時制テーブル」は将来日付の予約はできるが、過去の記録がいつ書き換わったかは追えない。transaction time だけの「監査ログ」は誰が何を変えたかは追えるが、有効期間の管理には向かない。二時制は両方が同時に必要な場合にのみ導入する。
- **クエリは「as of」の 2 点指定になる**: 「valid time のこの時点で」「transaction time のこの時点で記録されていた内容」という 2 点を指定する必要があり、単純な `WHERE` 句では表現しきれず専用のクエリパターンを要する。

## 設計での使いどころ
### いつ使うか（トリガー）
- 給与・税額・保険料率のように後から遡って訂正されることがあり、かつ「訂正前にはどう計算されていたか」を監査や紛争対応で示す必要があるデータを扱うとき。
- 契約・料金プランのように、将来の日付から有効になる変更を事前登録したい（Effectivity）が、登録後に変更が入ることもあるとき。
- 規制業界（金融、保険、医療）で、過去のある時点での判断根拠を正確に再現する監査要件があるとき。
- 単純な監査ログだけでは「その時点で正しいとされていた値」を再構成できず、問い合わせに答えられない事態が起きたとき。

### 何が得られるか
- 「今から見て、あの日の給与は結局いくらだったか」と「あの日の時点で給与はいくらだと思われていたか」を、どちらも正確に再現できる。
- 遡及訂正が何度起きても、過去のどの記録も上書きされず監査証跡として残る。
- 将来日付の変更を事前に登録し、有効日が来たら自動的に反映される仕組みの基盤になる。
- 規制対応や紛争時に「その時点でシステムが提示していた情報」を第三者に証明できる。

### 使い方の手順
1. 対象データについて valid time が必要か、transaction time が必要か、両方必要かを見極める。
2. テーブル設計に `valid_from`/`valid_to`（valid time）と `recorded_from`/`recorded_to`（transaction time）の 4 列を追加する。
3. 更新操作をすべて「新しい行の追加 + 既存行の `recorded_to` を現在時刻で閉じる」形に統一し、物理的な UPDATE・DELETE を禁止する運用ルールにする。
4. 「現在有効な最新の記録」を取り出す標準ビューを用意し、通常業務のクエリはビュー経由にする。
5. 「as of」クエリが必要な画面・バッチには、2 つの時点を引数に取る専用のクエリを用意する。
6. SQL:2011 対応の RDBMS では標準の temporal 機能を検討し、非対応の場合は上記の列構成をアプリケーション層で運用する。

## 具体例
8 人チームが運用する Java + Spring Boot の給与計算システムでは、`salary` テーブルに `employee_id`, `amount`, `updated_at` しかなく、UPDATE のたびに過去の値を上書きしていた。ある月、労務担当者が 3 月分の給与を後から遡って改定し（4 月に UPDATE 文で `amount` を書き換え）、7 月になって税務調査で「3 月時点で従業員に提示していた給与額」を証明する必要が生じたが、上書きされたデータからは 4 月時点の値しか分からず再現できない事態に陥った。この一件をきっかけに、テックリードは `salary_history` テーブルを二時制で設計し直し、`valid_from`/`valid_to` と `recorded_from`/`recorded_to` の 4 列を持たせた。3 月分の給与 38 万円を 4 月 10 日に記録し、6 月 5 日に 40 万円へ訂正した場合、`recorded_to=6/5` で閉じた旧行と `recorded_from=6/5` の新行の 2 行が残る形にした。これにより「6 月 5 日より前の時点で 3 月分の給与はいくらとされていたか」という問いに、過去のクエリを再現するだけで正確に答えられるようになった。移行作業には 3 週間かかったが、以後の遡及訂正はすべて追跡可能になった。

## 注意点と限界
- **やりすぎると全テーブルが複雑化する**: マスタデータのほとんどに二時制を適用すると単純な参照クエリまで 2 軸を意識する必要が生じ、開発速度が落ちる。監査要件が実際にあるデータだけに絞るべきである。
- **8 人チームでは過剰になる条件**: 遡及訂正がまれで、起きても「最新の値だけ分かればよい」業務には単純な監査ログで十分であり、二時制の複雑性を持ち込む必要はない。
- **クエリとコードの複雑化**: 「現在有効な行」を取るビューを徹底しないと、開発者が誤って過去の行を参照するバグが起きやすい。ORM マッピングも単一行モデルより複雑になる。
- **ストレージと性能への影響**: 訂正のたびに行が増え続けるため、インデックスとパーティショニングを考慮しないと肥大化に伴い性能が劣化する。
- **単一時制で済む条件を見誤らない**: 「将来の有効日を予約したいだけ」なら valid time のみ、「変更履歴を追いたいだけ」なら transaction time のみで足りることが多く、両方が独立して必要なときに限定して採用する。

## 関連する理論
- [単一の真実源](single-source-of-truth.md) — 二時制モデルは、valid time と transaction time という 2 系統の「真実」を単一の場所で管理するための構造化手段である。
- [イベントソーシングと CQRS](event-sourcing-and-cqrs.md) — transaction time のみを追う代替手段として、イベントの追記だけで履歴を再構成するアプローチとの比較対象になる。
- [正規化と非正規化](normalization-and-denormalization.md) — 「現在有効な行」ビューの設計は、読み取り用に非正規化する判断とも関わる。
- [楽観的ロックと悲観的ロック](optimistic-and-pessimistic-locking.md) — 遡及訂正の書き込みが並行発生する場合、どちらのロック戦略で整合性を守るかは更新設計と密接に関わる。

## 参考文献・リンク
- Martin Fowler "Temporal Patterns"（2005 年）: https://martinfowler.com/eaaDev/timeNarrative.html
- Martin Fowler "Bitemporal History"（2021 年）: https://martinfowler.com/articles/bitemporal-history.html
- Wikipedia "Bitemporal modeling": https://en.wikipedia.org/wiki/Bitemporal_modeling
- Richard Snodgrass『Developing Time-Oriented Database Applications in SQL』, Morgan Kaufmann (1999)。
