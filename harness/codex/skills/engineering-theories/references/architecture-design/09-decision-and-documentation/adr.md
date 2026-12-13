# ADR（Architecture Decision Records）

> アーキテクチャ上の重要な判断を、1〜2 ページの短い番号付きテキストとしてリポジトリに残し、変更時は上書きせず新しい ADR で置き換える（supersede）ことで、「当時なぜそう決めたか」を追跡可能にする記録手法。

## 概要
ADR は、Michael Nygard が 2011 年のブログ記事 "Documenting Architecture Decisions" で提案した軽量な記録形式である。「誰も大きな文書を読まない」一方で、後から参加した開発者は過去の判断の理由が分からず、盲目的に踏襲するか盲目的に覆すかの二択に陥る、という問題意識から生まれた。ひとつの ADR はひとつの「アーキテクチャ上重要な判断（architecturally significant decision）」を扱い、コードと同じリポジトリに連番のテキストファイルとして置かれる。判断が変わっても古い ADR は消さず「superseded」の印を付けて残すため、組織の記憶が失われない。adr.github.io を中心にコミュニティが形成され、MADR などのテンプレートや adr-tools などの支援ツールが整備されている。

## 提唱者と出典
- Michael Nygard: "Documenting Architecture Decisions" (2011, Cognitect ブログ)。ADR の原典で、5 節構成のテンプレートを提示。
- adr.github.io: GitHub の ADR オーガニゼーション。定義（「ひとつの AD とその根拠を捕捉する記録」）、テンプレート集、ツールへのリンクを集約。
- MADR (Markdown Any Decision Records): Oliver Kopp らによる Markdown テンプレート。検討した選択肢と長所短所を明示的に列挙する構成。
- Joel Parker Henderson: architecture-decision-record リポジトリ。Nygard 型、MADR、Tyree & Akerman 型など各種テンプレートと実例の集大成。
- AWS / Azure / Google Cloud の各アーキテクチャガイドも ADR の採用を推奨している。

## 中核となる考え方
- **Nygard 型の節構成（5 節）**: (1) **Title** — 連番と判断内容の短い名詞句、(2) **Status** — proposed / accepted / deprecated / superseded、(3) **Context** — 判断を迫る技術的・政治的・社会的な力を価値中立に記述、(4) **Decision** — 「我々は〜する（We will …）」と能動態で書く判断そのもの、(5) **Consequences** — 良い影響も悪い影響も含む結果のすべて。MADR ではこれに「検討した選択肢」と「各案の長所・短所」が加わる。
- **1 判断 1 文書、1〜2 ページ**: 網羅的な設計書ではなく、判断の単位で短く書く。読まれることを最優先し、会話調でよい。
- **上書きせず置き換える**: 判断が変わったら古い ADR を編集するのではなく、新しい番号の ADR を書き、古い方に「superseded by ADR-NNN」と印を付ける。番号は再利用しない。判断の変遷そのものが資産になる。
- **コードと一緒に版管理する**: `docs/adr/` などに置き、コードレビューと同じフローで提案・議論・承認する。判断とコードの距離が近いほど参照され、乖離しにくい。
- **Consequences は正直に書く**: 選択によって失うもの、新たに背負う制約も書く。ある ADR の Consequences が次の ADR の Context になる、と Nygard は述べている。

## 設計での使いどころ
### いつ使うか（トリガー）
- 「なぜこの構成なのか」を新メンバーに口頭で説明する機会が繰り返し発生しているとき。
- 過去に議論して決めたはずの論点（フレームワーク選定、层構成、ID 採番方式）が、数ヶ月ごとに蒸し返されるとき。
- 一方通行ドアに相当する判断（DB、メッセージング、公開 API 方針）を下す直前。
- 担当者の退職・異動で、システムの設計意図が失われるリスクが見えたとき。

### 何が得られるか
- 「当時の文脈でなぜそれが妥当だったか」を将来の読者が再構成できる記録。
- 蒸し返し議論の抑止。過去の ADR を示して「文脈が変わったなら新 ADR で覆そう」と言える。
- 判断プロセスの標準化。書くために代替案と帰結を考えるので、判断の質自体が上がる。
- オンボーディング資料。ADR を番号順に読めばシステムの意思決定史が追える。

### 使い方の手順
1. `docs/adr/` ディレクトリを作り、テンプレート（Nygard 型か MADR）をひとつ決めて `0000-adr-template.md` などとして置く。
2. アーキテクチャ上重要な判断が発生したら、担当者が ADR のドラフトを書き、プルリクエストで提案する（Status: proposed）。
3. レビューで Context と代替案の妥当性を議論し、合意したらマージして Status を accepted にする。
4. 判断を変えるときは新しい ADR を書き、旧 ADR の Status を superseded にして相互リンクする。
5. 四半期に一度など、accepted のまま実態と乖離した ADR がないかを棚卸しする。

### 短い記入例
```markdown
# ADR-0007: 通知送信は DB キュー + @Async で実装する（Kafka は導入しない）

## Status
Accepted (2026-04-10)

## Context
注文確定時のメール/LINE 通知が必要。通知量は現状 1 日約 3,000 件。
Kafka 導入案が出たが、チームに運用経験者がおらず、インフラ担当は 1 名。
通知の遅延は 5 分まで許容されるが、注文処理自体を止めてはならない。

## Decision
通知ジョブを notification_queue テーブルに書き、Spring の @Scheduled +
@Async ワーカーで送信する。Kafka は導入しない。

## Consequences
- (+) 追加ミドルウェアなしで注文処理と通知障害を分離できる。
- (+) 送信失敗はテーブル上で可視化され、再送も UPDATE で済む。
- (-) 通知量が 10 倍を超えるとポーリングが DB 負荷になる。日次件数を
  メトリクス監視し、3 万件/日を超えたら本 ADR を見直す（新 ADR で置換）。
```

## 具体例
8 人の Java チームは、半年前に「なぜ REST でなく一部だけ gRPC なのか」を決めた経緯を誰も説明できず、新メンバーが gRPC 部分を REST に書き換えるプルリクエストを出してしまう、という事故を経験した。テックリード役はこれを機に `docs/adr/` を導入し、まず現状の主要判断 5 件（Java 17 + Spring Boot、モジュラーモノリス構成、JPA と楽観ロック、gRPC の適用範囲、通知の DB キュー方式）を遡って ADR 化した。以後、アーキテクチャに触れるプルリクエストのテンプレートに「関連 ADR へのリンク、なければ新規 ADR」という欄を設け、ArchUnit で守っている依存ルールの根拠 ADR をテストコードのコメントから参照するようにした。3 ヶ月後の新規参画者は、ADR を 0001 から読むだけで「この構成に至った理由」を半日で把握できた。

## 注意点と限界
- **形骸化の兆候に注意**: 最後の ADR が数ヶ月前のまま大きな判断が口頭で行われている、Status が proposed のまま実装済み、Consequences が「特になし」ばかり、テンプレートを埋めるだけで代替案が常に 1 案 — これらは ADR が儀式化したサインである。「最近の重要判断はどの ADR か」を振り返りで問い続ける必要がある。
- **何でも ADR にしない**: 変数名やライブラリのマイナーバージョンなど可逆で影響の小さい判断まで記録すると、ノイズで重要な ADR が埋もれる。「アーキテクチャ上重要か（変更が難しいか、広く影響するか）」で絞る。
- **決定後の清書だけでは価値が半減する**: 決まったことの通知文書として書くと、代替案の検討が働かない。proposed 段階でレビューに載せ、議論の道具として使うのがよい。
- **本当の理由が書かれない**: 政治的事情や期限の圧力が判断の主因なのに、技術的な理屈だけが書かれると、将来の読者は文脈を誤解する。Context は価値中立に、しかし正直に書く。
- **ADR は設計書の代替ではない**: 判断の記録であって、システム全体の構造説明（それは arc42 や C4 の役割）や詳細仕様の置き場ではない。

## 関連する理論
- [アーキテクチャの定義とトレードオフの第一・第二法則](architecture-tradeoff-laws.md) — 「なぜは、どうやってより重要」という第二法則の直接の実践。
- [一方通行ドアと二方通行ドア](one-way-two-way-doors.md) — どの判断に ADR を書くかの選別基準になる。
- [デザインドキュメント（Google 式）](design-docs.md) — 実装前の設計全体を扱う補完的な文書。ADR は判断単位で短い。
- [arc42](arc42.md) — 第 9 章「アーキテクチャ決定」に ADR をそのまま組み込める文書テンプレート。
- [RFC プロセス](rfc-process.md) — ADR に至る合意形成を非同期コメントで行うプロセス。
- [スパイク](spike.md) — ADR の Context と根拠に実測データを供給する。

## 参考文献・リンク
- Michael Nygard "Documenting Architecture Decisions" (Cognitect Blog, 2011): https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- ADR GitHub Organization "Architectural Decision Records": https://adr.github.io/
- Joel Parker Henderson "architecture-decision-record"（テンプレートと実例集）: https://github.com/joelparkerhenderson/architecture-decision-record
- AWS Prescriptive Guidance "ADR process": https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html
