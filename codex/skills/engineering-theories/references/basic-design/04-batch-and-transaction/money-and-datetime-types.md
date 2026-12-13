# 金額と日時の型設計（Money Pattern and Date/Time Design）

> 金額は `double` ではなく通貨付きの値オブジェクトで、日時は「時点」と「暦日」を型で区別して扱えという、業務システムの計算誤差と時差バグを設計の入り口で断つための型選択の規律。

## 概要
金額と日時は、業務システムのほぼ全画面・全バッチに登場するにもかかわらず、言語の組み込み型をそのまま使うと静かに誤りを生む代表格である。金額側の起点は Martin Fowler が『Patterns of Enterprise Application Architecture』(2002) で示した Money パターンで、「通貨が第一級のデータ型として用意されている主流言語がないのは驚くべきことだ」という問題意識から、金額を金額と通貨のペアの値オブジェクトとして扱うことを提案した。Java 陣営はこれを JSR 354 "Money and Currency API"（javax.money、仕様主査 Werner Keil ほか）として標準化を試み、Moneta が参照実装になっている。日時側の起点は JSR 310 "Date and Time API"（仕様主査 Stephen Colebourne, Roger Riggs、2014 年 Java 8 で `java.time` として導入）で、`java.util.Date`/`Calendar` の可変性・タイムゾーン仕様の曖昧さ・「時点」と「暦日」の混同といった長年の欠陥を型の分離で解決した。両者に共通するのは、「間違った演算がコンパイルを通ってしまう」状態を型で塞ぐという考え方である。

## 提唱者と出典
- Martin Fowler, David Rice, Matthew Foemmel ほか: *Patterns of Enterprise Application Architecture*, Addison-Wesley (2002)。Money パターンは martinfowler.com の PoEAA カタログにも掲載されている。
- JSR 354 "Money and Currency API"（仕様主査: Werner Keil, Otavio Santana, Anatole Tresch。javax.money、参照実装 Moneta）。
- JSR 310 "Date and Time API"（仕様主査: Stephen Colebourne, Roger Riggs, Michael Nascimento Santos。2014 年 3 月 Final、Java 8 で `java.time` として標準搭載。Colebourne の Joda-Time が母体）。
- Jon Skeet はブログや Stack Overflow 回答で、日時 API の「時点か暦日か」「UTC かローカルか」の区別の重要性を繰り返し指摘しており、`java.time` の設計にも影響を与えたとされる。

## 中核となる考え方
- **金額に `double`/`float` を使わない**: 二進浮動小数点は 0.1 のような十進小数を正確に表せず、加減算や税計算で誤差が蓄積する。`BigDecimal` や整数の最小単位（銭・セント）で表現し、丸めは明示的に行う。
- **金額は値オブジェクトにする**: 数値だけでなく通貨を必ず伴わせ、異なる通貨同士の加減算を禁止する。金額同士の比較・加算・按分をカプセル化し、呼び出し側に生の `BigDecimal` 演算をさせない。
- **丸めモードをチームの規約として固定する**: `HALF_UP`（四捨五入）と `HALF_EVEN`（銀行丸め）は結果が異なり、消費税の計算では税法・契約で切り捨て/切り上げ/四捨五入のどれかが指定されていることが多い。丸めモードと丸め位置（小数第何位か）を金額を扱う全箇所で統一する。
- **按分の端数は最後の 1 件に寄せる**: 合計金額を N 件に均等按分すると端数が出る。各件を独立に丸めると合計が一致しないため、先に N-1 件を丸め、最後の 1 件を「合計 − 先に確定した額」で決める規約を持つ。
- **「時点」と「暦日」を型で分ける**: `Instant`（UTC からのタイムスタンプ、時点）と `LocalDate`（タイムゾーンを持たない暦日）は意味が違う。ログの記録時刻は `Instant`、請求書の締め日や生年月日は `LocalDate` というように、業務概念に応じて型を選ぶ。両者を安易に相互変換すると、タイムゾーンの取り違えでずれる。
- **保存は UTC、表示は変換**: DB には `Instant`（UTC）で保存し、画面表示や帳票出力の直前にタイムゾーンへ変換する。実行環境のデフォルトタイムゾーンに依存したコード（`LocalDateTime.now()` をそのまま保存するなど）は、サーバー移設で挙動が変わる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しい業務エンティティに金額・単価・税額のフィールドを追加するとき。
- 月末日付の加算（2 月 28 日 + 1 か月）、夏時間の切り替わる日の時刻計算、締め日と処理日のずれで既存のバグ報告が出ているとき。
- 消費税や手数料の端数処理について、業務側の想定とプログラムの結果が食い違ったとき。
- 海外拠点や複数通貨への対応が要件に入り、金額を通貨と切り離して扱ってきたコードを見直すとき。

### 何が得られるか
- 金額の丸め誤差・通貨取り違えのバグを、型とレビューで機械的に検出できる状態。
- 「なぜこの丸めモードなのか」を規約として残し、担当者ごとに異なる丸め処理が混在する事態を防ぐ。
- 時差・夏時間・月末日付にまつわるバグを、`java.time` の型選択の時点で大半潰せる。
- 基本設計書に「金額型」「日時型」の使い分け表を持ち、詳細設計・実装フェーズでの型選定の迷いをなくす。

### 使い方の手順
1. 業務エンティティの金額項目を洗い出し、通貨（単一通貨システムでも明示）、小数位、丸めモードを一覧化する。
2. 金額の値オブジェクト（例: `Money` クラス。`BigDecimal` amount + `Currency` code）を共通ライブラリとして 1 つ定義し、四則演算・按分・比較をそこに閉じ込める。
3. 日時項目ごとに「時点」（`Instant`/`ZonedDateTime`）か「暦日」（`LocalDate`）かを分類し、DB カラムの型（`TIMESTAMP WITH TIME ZONE` か `DATE` か）と対応づける。
4. UTC 保存・表示時変換の方針をアプリケーション全体の規約にし、`LocalDateTime.now()` の直接使用を禁止するルールを静的解析（ArchUnit など）で強制することを検討する。
5. 締め日・営業日・祝日といった「業務カレンダー」の概念を、単なる日付計算と分離して設計する（休日マスタ、締め処理の基準日）。
6. 単体テストに、月末・年末・うるう年・夏時間切り替え・タイムゾーン境界の日時を境界値として必ず含める。

## 具体例
8 人チームが担当する経費精算システムで、月次の交通費精算バッチが「合計金額が申請明細の合計と 1 円ずれる」という問い合わせを月に 2〜3 件受けていた。調査すると、各明細の消費税額を `double` で計算して四捨五入しており、明細が多い申請ほど誤差が蓄積していた。テックリード役が Money パターンを導入し、金額は `BigDecimal` + `Currency` を持つ `Money` 値オブジェクトに統一、丸めは `HALF_UP` で小数点以下を持たない整数円に固定する規約を決めた。合わせて承認日時（`Instant`）と精算対象月（`YearMonth`）を型で分離したところ、海外出張者のタイムゾーンで承認日が前日にずれる別の不具合も同時に解消した。移行には 3 週間かけ、既存の `double` 演算箇所 47 件を `Money` 経由に置き換え、月末・年末をまたぐ 12 パターンを回帰テストに加えた。以後、金額のずれに関する問い合わせは半年間ゼロになった。

## 注意点と限界
- **値オブジェクト化はやり過ぎるとノイズになる**: すべての数値を `Money` にラップすると、件数や割合の計算にまで通貨概念が持ち込まれ、コードが冗長になる。金額として意味を持つ項目にだけ適用する線引きが要る。
- **丸めモードの規約は法令・契約が優先する**: 消費税法や契約書で丸め方が指定されていれば、チームの規約より個別の業務ルールが優先される。全社統一の丸めモードを機械的に当てはめると、特定の帳票だけ計算が合わない事態になる。
- **`java.time` を入れても業務カレンダーの複雑さは残る**: 祝日・会社休日・締め日のずれは型ではなくマスタデータの問題であり、型設計だけでは解決しない。
- **既存システムの移行コストは軽くない**: レガシーコードを型ごと置き換えるのは影響範囲の洗い出しとテストに相応の工数がかかる。新規開発では最初から正しい型を選ぶ方が安価で、稼働中のシステム全体の置き換えは費用対効果を見て判断する。
- **JSR 354 は普及が限定的**: `javax.money` は標準化されたが、Spring エコシステムでの採用例は `java.time` ほど広くない。独自の `Money` クラスで代替するチームも多く、外部ライブラリとの相互運用性を先に確認する。

## 関連する理論
- [エンティティ・値オブジェクト・集約](../../architecture-design/04-domain-modeling/entity-value-object-aggregate.md) — 金額を値オブジェクトとして設計する際の基礎となる分類。
- [Parse, don't validate](../../architecture-design/04-domain-modeling/parse-dont-validate.md) — 金額・日時を生の数値や文字列でなく、不正な状態を表現できない型に変換して受け取る考え方。
- [不変条件は常に真であれ](../../architecture-design/04-domain-modeling/invariants-always-valid.md) — 通貨の一致や金額の非負制約など、値オブジェクトが守るべき不変条件の一般原則。
- [二時制データモデル](../../architecture-design/05-data-and-state/bitemporal-data-model.md) — 「時点」の扱いをさらに一歩進め、有効時点と記録時点を分けて履歴を持つ設計。
- [バッチ処理の設計パターン](batch-processing-patterns.md) — 締め日・処理日・時点の区別が締め処理やリトライの整合性設計に直結する。

## 参考文献・リンク
- Martin Fowler, David Rice, Matthew Foemmel, William Hendrickson, Ed Hieatt, Robert Mee, Randy Stafford: *Patterns of Enterprise Application Architecture*, Addison-Wesley (2002)。
- Martin Fowler "Money"（PoEAA カタログ）: https://martinfowler.com/eaaCatalog/money.html
- JSR 354 "Money and Currency API": https://jcp.org/en/jsr/detail?id=354
- JSR 310 "Date and Time API": https://jcp.org/en/jsr/detail?id=310
