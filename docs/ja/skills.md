[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 04　14 のスキルと依頼文

`$` から始まる依頼文は Codex の入力欄に送ります。**公開版 v0.2.0 は従来の 12 件、ソース版は Sol 連携と take-the-helm を含む 14 件です。** たとえば `$harness:project-init` で検査の設定を依頼できます。従来の一括導入では、各見出しにある `$project-init` のように `harness:` を外します。

<a name="skill-choice"></a>

## 何を頼むかで選ぶ

スキルは仕事別の手順書です。「明示」は `$名前` で呼び出します。「候補」は依頼内容から選ばれることもあります。利用可能なスキルは環境により異なります。 [公式のスキル仕様](https://developers.openai.com/codex/skills/)

| 入力する名前 | 呼び方 | 仕事 |
| --- | --- | --- |
| [`$sol`](#s-sol) | 条件付きの候補 | 有効化した親で技術作業を委譲する。診断や設定は依頼時のみ |
| [`$take-the-helm`](../../codex/skills/take-the-helm/SKILL.md) | 明示 | 目的と実装を照らし、承認した作り込みだけを削る |
| [`$grill-spec`](#s-grill-spec) | 候補 | 要件のあいまいさを解く |
| [`$plan-change`](#s-plan-change) | 候補 | 変更の計画を立てる |
| [`$root-cause-debug`](#s-root-cause-debug) | 候補 | 不具合の原因を切り分ける |
| [`$tdd-verify`](#s-tdd-verify) | 候補 | 失敗を検出できる試験を作る |
| [`$refactor-safe`](#s-refactor-safe) | 候補 | 動作を保って整理する |
| [`$commit-and-pr`](#s-commit-and-pr) | 候補 | コミットと PR を準備する |
| [`$project-init`](#s-project-init) | 明示 | 検証を初めて用意する |
| [`$blast-radius`](#s-blast-radius) | 明示 | 影響が及ぶ先を追う |
| [`$adversarial-review`](#s-adversarial-review) | 明示 | 反例を探して監査する |
| [`$why`](#s-why) | 明示 | 過去の判断理由を調べる |
| [`$engineering-theories`](#s-engineering-theories) | 明示 | 判断の根拠と反証を選ぶ |
| [`$harness-reflect`](#s-harness-reflect) | 明示 | ハーネス自体を点検する |

`agents/openai.yaml` の `allow_implicit_invocation: false` がある 6 件は明示指定です。残りのスキルも名前で頼めます。案件のひな型にある `verify-app` は別枠です。

**原文**　[`codex/AGENTS.md`](../../codex/AGENTS.md) · [`why/agents/openai.yaml`](../../codex/skills/why/agents/openai.yaml)

**関連**　[アプリまで動かす場合](project.md#appcheck)

<a name="s-sol"></a>

## `$sol`　技術作業を委譲する

> `$harness:sol` このプロジェクトで利用できるか診断してください。まだ有効化しないでください。

[有効化した親](sol.md#modes)では開発用スキルを判断の手順として使い、技術調査・実装・候補検査・独立レビューを Sol に委譲します。計画と実行の承認は別です。候補のない読み取りレビューは承認された入力の調査で扱い、レビュー用に実装を開始しません。[操作例](sol.md#commands) · [スキル本文](../../codex/skills/sol/SKILL.md)

<a name="s-grill-spec"></a>

## `$grill-spec`　要件のあいまいさを解く

**自動選択の候補**　受け入れ条件や設計が変わる未決事項に使います。明らかな修正や単純な事実確認は対象外です。

> `$harness:grill-spec` CSV の重複行をどう扱うか、設計が変わる点だけ質問してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 範囲 | 依頼、コード、過去の決定を先に確認。利用者、呼び出し元、対象外の作業、過去との互換性を整理する。 |
| データの持ち主 | 何を正しいデータとするか、どこに保存し、どう移行するか。並行処理、同じ依頼を繰り返したときの結果も確認する。 |
| 境界と失敗 | 不正入力、必要な機能の欠落、時間切れ、一部だけの失敗で続行するか止めるかを決める。 |
| 保護と記録 | 本人確認、操作権限、秘密、個人情報、ファイルや通信の許可を確認。必要なログや指標、合格を証明する試験を決める。 |
| 質問の順番 | 決定が変わる未解決点を影響の大きい順に質問。戻せる仮定は明示して進む。衝突する条件は譲る点とコストをそろえて比べ、安全な選択を勧める。 |

実装に入る前に観測可能な例、変えてはいけない条件、対象外を決めます。CSV なら「同一 ID の 2 行を拒否し、既存データは変更しない」が一例です。

**原文**　[`grill-spec/SKILL.md`](../../codex/skills/grill-spec/SKILL.md) · [`interview-checklist.md`](../../codex/skills/grill-spec/references/interview-checklist.md)

[この章の先頭へ](#chapter)

<a name="s-plan-change"></a>

## `$plan-change`　変更の計画を立てる

**自動選択の候補**　複数モジュール、API、スキーマ、CI、ハーネスをまたぐ変更向けです。局所的な定型修正や読むだけの調査は対象外です。

> `$harness:plan-change` API と保存形式の変更範囲、確認手段、戻し方を計画してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 先に読むもの | 入口、呼び出し元、類似実装、テスト。どこが同じ振る舞いに依存しているかを確認する。 |
| 第一段階　判断 | 決定と理由、選ばなかった案、前提、影響を受ける利用者、危険度、元に戻せるかを平易に説明する。 |
| 第二段階　境界 | 結果を観測できる合格条件ごとに、変更可能なパス、固定するファイルや条件、確認した利用側、対象外を記す。 |
| 作業の単位 | ファイルごとの修正内容と懸念、短い検査と全体検査の実コマンド、戻す単位や代わりの設定を決める。 |
| 承認と検証 | 互換性を壊す変更、依存追加、安全方針の変更は事前承認。小さな単位で確認し、最終差分に合意した検査を実行して結果と未確認点を返す。 |

計画書に検査名だけを書かず、実際に走るコマンドと期待する出力を対応させます。

**原文**　[`plan-change/SKILL.md`](../../codex/skills/plan-change/SKILL.md) · [`plan-template.md`](../../codex/skills/plan-change/references/plan-template.md)

[この章の先頭へ](#chapter)

<a name="s-root-cause-debug"></a>

## `$root-cause-debug`　不具合の原因を切り分ける

**自動選択の候補**　不具合、以前できたことの退行、予想外のフック判定に使います。ゼロからの機能設計は対象外です。

> `$harness:root-cause-debug` 保存が時々失敗します。再現手順と原因を見分ける試験を示してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 現象を固定 | 入力、コマンド、環境、終了値、秘密を除いた出力を保存。断続的な失敗では時刻や共有状態を切り分ける。 |
| 仮説を並べる | 原因の候補ごとに「正しければ何が観測されるか」を先に書く。一次資料と小さな実験で区別する。 |
| 根拠を残す | 仮説、予測、確認方法、得られた証拠、採用または棄却を並べる。真因が分かったらファイル・行と失敗の仕組みを記す。 |
| 再発を防ぐ | 元の版で同じ理由で落ちる試験を追加。例外を隠さず、待ち時間でごまかさず、検査条件を弱めずに原因を直す。 |
| 最後に確認 | 元の再現操作と案件の検査を修正後に実行。加えた試験名とコマンド、なお断定できないことを返す。 |

例として「終了値は 0 なのに保存されない」なら、終了値に加えて保存後の読み直しを検査します。

**原文**　[`root-cause-debug/SKILL.md`](../../codex/skills/root-cause-debug/SKILL.md) · [`abduction-log.md`](../../codex/skills/root-cause-debug/references/abduction-log.md)

[この章の先頭へ](#chapter)

<a name="s-tdd-verify"></a>

## `$tdd-verify`　失敗を検出できる試験を作る

**自動選択の候補**　外から見える動作を変更するとき、合格条件を試験にします。読むだけの調査や文章だけの編集は対象外です。

> `$harness:tdd-verify` 空文字を拒否し、通常の名前は保存することを試験に残してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 正常例 | 正しい入力が期待した値と副作用を生むかを確認。成功という印だけを見て終わらせない。 |
| 境界 | 空、0、1、最大サイズ、末尾のスラッシュ、日本語などの非 ASCII 入力を、関係するものから選ぶ。 |
| 失敗・保護 | 壊れた形式、必須項目の欠落、子プロセスの異常終了、期限切れ、保護パス、伏せ字、リンク、別作業ツリーなどを検討する。 |
| 失敗を確認 | 元の版で想定した理由で落ちることを確かめる。対象そのものを偽物に置き換えず、意味のある検査条件を残す。 |
| 通して残す | 最小の実装で期待結果を満たす。最後の編集後に高速検査または実際の案件検査を走らせ、版・結果・未確認点を報告する。 |

入口が未設定なら、実際に動作を確認できる別の検査を選びます。警告抑制や試験の無効化では失敗を解決できません。

**原文**　[`tdd-verify/SKILL.md`](../../codex/skills/tdd-verify/SKILL.md) · [`test-pyramid.md`](../../codex/skills/tdd-verify/references/test-pyramid.md)

**関連**　[検証スクリプトが返す値](project.md#contract)

[この章の先頭へ](#chapter)

<a name="s-refactor-safe"></a>

## `$refactor-safe`　動作を保って整理する

**自動選択の候補**　外から見える振る舞いを保つ整理が対象です。仕様変更や不具合修正は別の作業として切り分けます。

> `$harness:refactor-safe` 重複した検索処理を整理し、結果の順番と閲覧権限を保ってください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 基準を作る | 既存試験を実行。試験がない部分は現在の動作を記録する試験で保護する。 |
| 比較する | 呼び出し元、データ源、絞り込み、結合、集計、順序、権限、空結果、失敗時の違いを確認する。意味のある違いは残す。 |
| 少しずつ移す | 一つの利用側を共通処理へ移し、結果を旧処理と比較する。戻せる状態を保ち、変更ごとに確認する。 |
| 試験を守る | 古い実装だけに依存した試験に隠れた要件を、外から確認できる条件に変える。古い試験の廃止は承認範囲を確かめる。 |
| 移行を終える | 利用側が残っていないことと検査の合格を確認して旧経路を整理。API、スキーマ、設定、実動作と性能への影響を確かめる。 |

行数や薄いラッパーだけでは重複を減らせたとは判断できません。再開時には現在の差分と移行の記録を先に読みます。

**原文**　[`refactor-safe/SKILL.md`](../../codex/skills/refactor-safe/SKILL.md) · [`strangle-refactor.md`](../../codex/skills/refactor-safe/references/strangle-refactor.md)

[この章の先頭へ](#chapter)

<a name="s-commit-and-pr"></a>

## `$commit-and-pr`　コミットと PR を準備する

**自動選択の候補**　実装と検査を終えた後の整理に使います。下書き、コミット、push、PR 作成、マージを個別の操作として扱います。

> `$harness:commit-and-pr` 最終差分を確認し、PR の下書きまで用意してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 作業場所 | 保護対象以外のブランチを確認。ステージ済み、未ステージ、新規の差分から無関係な変更、秘密、デバッグ出力、検査の迂回を探す。 |
| 検証と選択 | 最後の編集後に高速検査。必要なパスのみステージし、コミットのたびにステージ済み差分を確認する。 |
| コミット | それぞれ独立して検査可能な単位に分け、何をする変更かを動詞で示す。フックを飛ばさない。 |
| PR の下書き | 変更と理由を 1〜3 点、パスごとの変更、実行コマンドと件数、未確認、危険度、移行上の注意、取り消し手順を記す。 |
| 外部への反映 | Issue、push、PR などは対象と操作の明示承認が必要。直接・強制更新を避け、マージは明示委任時だけ。確認した版と検査結果を最後に照合する。 |

下書きを作る依頼だけなら、リモートに PR は作成しません。このリポジトリにはさらに GitHub 用の書式があります。

**原文**　[`commit-and-pr/SKILL.md`](../../codex/skills/commit-and-pr/SKILL.md) · [`pr-template.md`](../../codex/skills/commit-and-pr/references/pr-template.md)

**関連**　[Issue と PR の書式](cli.md#github)

[この章の先頭へ](#chapter)

<a name="s-project-init"></a>

## `$project-init`　検証を初めて用意する

**明示して使う**　新しい案件に検査の入口を作るときに使います。既存の仕組みは、点検や移行を頼まれていない限りそのままにします。

> `$harness:project-init` 外側から開発先を検査できるようにしてください。既存の入口は保持してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 検査を探す | 開発先で [`suggest`](cli.md#suggest) の候補を CI やスクリプトの中身と照合する。提案だけを求められたら、書き込みやプロジェクトの実行には進まない。 |
| 配置を選ぶ | リポジトリ内、外側の標準、外側の legacy から選ぶ。スキルの `scripts/scaffold.sh` で不足分だけを作る。既存の指定との衝突を解消してから進む。 |
| 外側の扱い | 入れ子では外側から Codex を起動。指示と設定は外側に置く。legacy は新規試験と README も外側へ分ける。 |
| 実処理を入れる | 2 種類の仮処理を本物のコマンドにする。入れ子では先に開発先へ移る。失敗はそのまま返し、未設定を合格扱いしない。 |
| 両方を検証 | 起動場所から高速と全体の両方で、隔離した失敗例と正常例を実行。想定した失敗理由と成功を確認し、対象、コマンド、結果を報告する。 |

ひな型の生成や、空の試験が正常終了したことだけでは準備完了と言えません。

**原文**　[`project-init/SKILL.md`](../../codex/skills/project-init/SKILL.md) · [`project-init/agents/openai.yaml`](../../codex/skills/project-init/agents/openai.yaml) · [`scaffold.sh`](../../codex/skills/project-init/scripts/scaffold.sh)

**関連**　[起動する場所と、調べる場所](project.md#layout) · [初期化すると何ができるか](project.md#scaffold) · [検証スクリプトが返す値](project.md#contract)

[この章の先頭へ](#chapter)

<a name="s-blast-radius"></a>

## `$blast-radius`　影響が及ぶ先を追う

**明示して使う**　共通処理、スキーマ、CLI 引数、フック、モジュール間の変更などに使います。外部の利用側がない局所的処理は対象から外します。

> `$harness:blast-radius` この JSON 項目名の変更で壊れる読み手がいないか、実行して確かめてください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 差分の読み方 | 関数の引数、戻り値の形、失敗の返し方、ファイル書き込みなどの副作用から変更点を取り出す。 |
| 検索の続き | 名前検索で見えにくい JSON や TOML のキー、辞書、引数、環境変数、データベース列、保存と復元の処理を追う。 |
| 同種の利用側 | 対になる入力側と出力側、同じデータを読むほかの機能をたどる。書き込みが成功しても古い読み手で失敗する可能性がある。 |
| 決め手 | 影響がある境界ごとに守る条件と壊れる具体例を選ぶ。例は「旧形式の行も同じ結果へ集計される」。 |
| 実際に確かめる | 本物の処理を通る試験や再現コマンドを実行。暗黙の変化、確認した危険、問題がなかった範囲をファイル・行とともに示す。 |

実行で証明できなければ `UNPROVEN` と記し、何が欠けているかを示します。

**原文**　[`blast-radius/SKILL.md`](../../codex/skills/blast-radius/SKILL.md) · [`blast-radius/agents/openai.yaml`](../../codex/skills/blast-radius/agents/openai.yaml)

[この章の先頭へ](#chapter)

<a name="s-adversarial-review"></a>

## `$adversarial-review`　反例を探して監査する

**明示して使う**　複雑な変更や安全性が重要な変更を統合する前に使います。誤字や単純な書式だけの変更は対象外です。

> `$harness:adversarial-review` この差分を監査し、再現した失敗と未確認の危険を分けてください。修正は不要です。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 対象を洗う | `git status --porcelain=v1 -uall`、ステージ済み・未ステージ・基準からの差分を確認。新規、削除、改名、生成物、依存追加、対象外変更も点検する。 |
| 失敗を隠す箇所 | 診断の抑制、スキップや空の試験、例外の握りつぶし、理由のない待機、制限の引き延ばしを調べる。 |
| 境界 | 信用できないパス、リンク、権限、秘密、外部入出力の制限、入れ子の分離を点検。元の要求から失敗例を作り、許可された環境で全体検査と再現を行う。 |
| 独立性 | 別担当による監査や再現が役立つかは親が決める。厳密な分離が必要なら親の権限と外部ツールを先に確認する。 |
| 報告 | 重大度順に場所、影響、最小の対処を記す。実行済みの失敗はコマンド・終了値・伏せ字済み結果、未再現の危険は根拠と不足試験、不明点は不足資料を示す。 |

実行していない検査は別記します。レビューだけなら編集せず、修正も任された場合に限って変更後に再検査します。

**原文**　[`adversarial-review/SKILL.md`](../../codex/skills/adversarial-review/SKILL.md) · [`adversarial-review/agents/openai.yaml`](../../codex/skills/adversarial-review/agents/openai.yaml) · [`audit-rubric.md`](../../codex/skills/adversarial-review/references/audit-rubric.md)

**関連**　[4 つの担当役と返すもの](instructions.md#roles)

[この章の先頭へ](#chapter)

<a name="s-why"></a>

## `$why`　過去の判断理由を調べる

**明示して使う**　過去の設計判断、しきい値、旧仕様が残る理由を知りたいときに使います。現在の処理の追跡や編集は対象外です。

> `$harness:why` この時間制限を選んだ理由が、当時の記録に残っているか調べてください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 変更を探す | `git log -S <記号>` はその文字列の出現数を変えたコミットを探す。候補の差分と本文を読む。 |
| 行の履歴 | `git log -L <開始>,<終了>:<ファイル>` は特定範囲の変更を追う。`git blame` で行に対応するコミットも確認する。 |
| 当時の資料 | コミットメッセージ、PR の記録、設計判断を記す ADR、設計書に採用理由や制約が明記されているか確認する。 |
| 根拠の示し方 | 該当するコミット番号や理由を書いた記録を示す。記録から言えることと、推測や不明点を分ける。 |

現在の時間制限は実装から確認できます。なぜその値を選んだのかは、当時の記録を探し、根拠を特定できない場合は不明と伝えます。

**原文**　[`why/SKILL.md`](../../codex/skills/why/SKILL.md) · [`why/agents/openai.yaml`](../../codex/skills/why/agents/openai.yaml)

[この章の先頭へ](#chapter)

<a name="s-engineering-theories"></a>

## `$engineering-theories`　判断の根拠と反証を選ぶ

**明示して使う**　要求、設計、実装、検証、運用、廃止まで、判断の裏付けと反証を調べるときに明示します。

> `$harness:engineering-theories` 今の分割案を支持する根拠と、逆の判断になる条件を調べてください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 判断を固定 | 何を決めるのか、制約は何かをはっきりさせる。`references/INDEX.md` の「いつ使うか」を関連語で探す。 |
| 両側から読む | 結論を左右する資料と、逆の結論を支持しうる資料を選び、それぞれの本文で適用条件と限界を確かめる。 |
| 結論の示し方 | 推奨案、根拠、結論が変わる条件、理論名と参照先を示す。該当なしなら一般知識と区別する。 |
| 網羅調査 | 明示された場合のみ、指定範囲の候補を重複なく列挙。必要に応じて `extract_sections.py` で比較し、重要な箇所は原文に戻る。 |
| 索引の扱い | 相談中は編集しない。索引冒頭には広い読み方を案内する文もあるが、現行の `SKILL.md` では網羅調査の明示を条件にしている。 |

後半の「理論を探す」から利用場面と原文を引けます。明示指定の設定には表示名、短い説明、推奨する入力文もあります。

**原文**　[`engineering-theories/SKILL.md`](../../codex/skills/engineering-theories/SKILL.md) · [`engineering-theories/agents/openai.yaml`](../../codex/skills/engineering-theories/agents/openai.yaml) · [`INDEX.md`](../../codex/skills/engineering-theories/references/INDEX.md)

**関連**　[判断したいことから理論を探す](theories.md#library)

[この章の先頭へ](#chapter)

<a name="s-harness-reflect"></a>

## `$harness-reflect`　ハーネス自体を点検する

**明示して使う**　フックの反復失敗や指示の重複など、ハーネスを点検するための手順です。通常の製品開発では使いません。

> `$harness:harness-reflect` 直近 30 日の Stop を分析し、改善候補と根拠を提示してください。

| 確認すること | 具体的な進め方 |
| --- | --- |
| 記録 | `scripts/summarize.sh 30` で直近 30 日を集計。遮断、警告、承認要求を区別。Stop の判断と検査結果を分け、証拠のないものを成功や失敗に数えない。 |
| 指示の分量 | 重複を確認し、判断が必要な指示を短くする。共通指示は 4,096 バイト、案件の指示はこの手順で 50 行を目安に点検する。 |
| 一度に一つ | 既知の失敗例と通る例で提案を比較し、安全の境界を維持する。規則やフックへの置換は実際に失敗を検出できてから。 |
| 適用前 | 差分と根拠を提示し、変更を適用する明示承認を得る。 |
| 適用後 | ソースの作業場所で `cargo test --workspace` と `bash tests/rules_eval.sh` を実行。プラグインは `/hooks` と実際の動作を確認。一括導入は `codex-harness validate --strict` と `codex-harness doctor` も実行する。 |

`summarize.sh` の既定は 30 日。プラグインでは同梱の実行ファイルで [専用の記録](telemetry.md#plugin-data) を読みます。一括導入では `CODEX_HARNESS_BIN` または既定の実行ファイル、次に PATH を探します。

**原文**　[`harness-reflect/SKILL.md`](../../codex/skills/harness-reflect/SKILL.md) · [`harness-reflect/agents/openai.yaml`](../../codex/skills/harness-reflect/agents/openai.yaml) · [`summarize.sh`](../../codex/skills/harness-reflect/scripts/summarize.sh)

Sol が有効な場所では `scripts/summarize.sh 30 --sol` で導入先全体のフックと対象ルートの案件を分けて集計できます。連携時はプラグイン同梱の実行ファイルか、一括導入の `CODEX_HARNESS_BIN`（既定 `~/.local/bin/codex-harness`）を使います。PATH の探索は単独の集計だけです。既定は読み取り専用の提案です。期間・母数・未取得項目を明示し、変更は承認後に限ります。

**関連**　[集計結果の各項目](telemetry.md#summary) · [Sol の分析](telemetry.md#sol-reflection)

[この章の先頭へ](#chapter)

---

[← 常設指示と 4 つの担当役](instructions.md) · [目次](README.md) · [7 つのフックとコマンド規則 →](hooks.md)
