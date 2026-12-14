[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 05　7 つのフックとコマンド規則

[公式のフック仕様](https://developers.openai.com/codex/hooks/) · [`hooks.json`](../../codex/hooks.json) · [`harness-policy.toml`](../../codex/harness-policy.toml) · [信頼と注意点](../../SECURITY.md)

- [いつ、どの処理が呼ばれるか](#seven)
- [終了値と JSON の読み方](#io)
- [入力の名前が違うとき](#payload)
- [コマンド・パス・編集内容の取り出し](#arguments)
- [会話の開始と終了](#startend)
- [最初の依頼と、続きの質問](#prompt)
- [入力から検出する 5 種類の文字列](#secrets)
- [実行前の点検順序](#before)
- [保護パスの 10 行](#protect)
- [Git の 3 つの遮断条件](#gitguard)
- [どのフォルダーのブランチを調べるか](#workdir)
- [CLI が読む 7 件のコマンド規則](#rules)
- [承認を求める通知の意味](#notify)
- [ツール実行後の整形](#after)
- [警告を隠す記述の点検](#suppression)
- [何を「追加行」として扱うか](#added)
- [設定ファイルが壊れていたら](#policyfail)

<a name="seven"></a>

## いつ、どの処理が呼ばれるか

フックは特定の出来事を合図に起動する処理です。各行の英語名の下にある引数を、プラグインでは `"${PLUGIN_ROOT}/bin/harness" hook`、一括導入の既定では `"$HOME/.local/bin/codex-harness" hook` に渡します。独自の `BIN_DIR` を使うときは[導入先の定義](install.md#install)を確認してください。[配布処理](../../scripts/package.py)は呼び出し先を置き換え、イベント・条件・上限時間を引き継ぎます。

プラグインでは [起動用スクリプト](../../packaging/harness) が OS と CPU に合わせて同梱の本体を選びます。後半で扱う `.rules` ファイルを個人設定へ追加する処理はありません。

| 出来事と引数 | 上限 | 呼び出す理由 |
| --- | --- | --- |
| `SessionStart`<br>session-start [L3](../../codex/hooks.json#L3) | 5 秒 | 起動時に Git と検査入口を確認して状態を用意する。 |
| `UserPromptSubmit`<br>user-prompt-submit [L14](../../codex/hooks.json#L14) | 3 秒 | 依頼文の秘密らしい文字列を調べ、続きの質問なら応答上の注意を添える。 |
| `PreToolUse`<br>pre-tool-use [L25](../../codex/hooks.json#L25) | 5 秒 | 対象パス、コマンドと Git 操作を実行前に調べる。 |
| `PermissionRequest`<br>permission-request [L37](../../codex/hooks.json#L37) | 3 秒 | 承認が必要なことを OS に通知する。承認は代行しない。 |
| `PostToolUse`<br>post-tool-use [L48](../../codex/hooks.json#L48) | 5 秒 | 編集箇所の整形を試み、追加行に警告抑制がないか調べる。 |
| `Stop`<br>stop [L60](../../codex/hooks.json#L60) | 130 秒 | 応答を終える前に差分を点検。条件が合えば高速検査を実行する。 |
| `SessionEnd`<br>session-end [L71](../../codex/hooks.json#L71) | 3 秒 | セッションの一時状態を片づけ、終了を記録する。 |

`PreToolUse` と `PostToolUse` の `matcher = .*` は対象のツール名すべてに一致します。実際に呼ばれる範囲は Codex の対応状況によります。1 回の依頼でツール処理は 0 回から複数回、承認は必要時だけです。 [公式のフック仕様](https://developers.openai.com/codex/hooks/)

**原文**　[`hooks.json`](../../codex/hooks.json) · [`cli.rs L52`](../../crates/codex-harness/src/cli.rs#L52) · [`mod.rs L79`](../../crates/codex-harness/src/hooks/mod.rs#L79)

**関連**　[この条件なら、検査は動く？](stop.md#try-stop) · [承認を求める通知の意味](#notify)

[この章の先頭へ](#chapter)

<a name="io"></a>

## 終了値と JSON の読み方

ハーネスは標準入力から JSON を読みます。標準出力には機械が読む応答を、標準エラーには警告や理由を送ります。

| 項目 | どう読むか |
| --- | --- |
| 終了 0・応答なし [L37](../../crates/codex-harness/src/hooks/mod.rs#L37) | このフックは止めない。ツールの権限、別の規則、検査の成功はそれぞれ別に判定される。 |
| 終了 0・警告 [L45](../../crates/codex-harness/src/hooks/mod.rs#L45) | `allow_with_stderr` が理由を書いて処理を返す。テレメトリー上の `warn` もこの形を使う。 |
| 終了 2 [L53](../../crates/codex-harness/src/hooks/mod.rs#L53) | 依頼の送信前またはツール実行前に遮断。検出した理由を標準エラーに出す。 |
| 終了 0・JSON [L61](../../crates/codex-harness/src/hooks/mod.rs#L61) | `additionalContext` はモデルへの追加情報。`systemMessage` は利用者に知らせる警告。応答の中に `decision` と `reason` を入れることもある。 |
| `block` の違い | 実行前なら操作の停止、実行後なら結果に対する指摘、Stop なら作業継続の要求。実行済みの書き込みを自動で戻さない。 [公式の出力仕様](https://developers.openai.com/codex/hooks/) |
| 読めない入力 [L71](../../crates/codex-harness/src/hooks/mod.rs#L71) | 標準入力の読み取り失敗や壊れた JSON は、送信前と実行前だけ終了 2。その他は警告して 0。通常の記録処理に入る前に戻る。 |
| 空の入力 [L138](../../crates/codex-harness/src/hooks/mod.rs#L138) | 空白だけなら空オブジェクトとして扱う。有効な JSON でも必要な値が欠けていれば、代替値を使う項目がある。 |

**二種類の終了値**　たとえば検査スクリプトが 78 を返しても、Stop 自身は未設定を知らせる JSON とともに 0 を返します。

**原文**　[`mod.rs L96`](../../crates/codex-harness/src/hooks/mod.rs#L96)

[この章の先頭へ](#chapter)

<a name="payload"></a>

## 入力の名前が違うとき

同じ内容でも呼び出し元によって項目名が違います。上から候補を調べ、文字列は原則として前後の空白を取って最初の空でない値を使います。

| 項目 | どう読むか |
| --- | --- |
| セッション [L144](../../crates/codex-harness/src/hooks/mod.rs#L144) | `session_id`、`sessionId`、`thread_id`、`threadId`、`conversation_id`、`id`。見つからなければ `unknown-session`。 |
| 会話の作業場所 [L157](../../crates/codex-harness/src/hooks/mod.rs#L157) | 最上位の `cwd`、`working_directory`、`workdir`、`workspace`、`root`、`repo_root`。次は現在地、それも不明なら `.`。 |
| コマンドの実行場所 [L422](../../crates/codex-harness/src/hooks/mod.rs#L422) | シェル系のツール、またはツール名がない場合は、引数の中の `workdir` を調べる。[指定方法と判定例](#workdir) |
| ツール名 [L178](../../crates/codex-harness/src/hooks/mod.rs#L178) | `tool_name`、`toolName`、`recipient_name`、`name`。さらに `tool` の文字列、または内部の `name` か `tool_name`。 |
| ツール引数 [L198](../../crates/codex-harness/src/hooks/mod.rs#L198) | `tool_input`、`input`、`arguments`、`args`、`params`、`parameters`。null は飛ばす。文字列が `{` で始まれば JSON として解釈を試みる。 |
| 依頼文 [L319](../../crates/codex-harness/src/hooks/mod.rs#L319) | `prompt`、`user_prompt`、`message`、`text`、`content`、`input`。構造化された `message.content` は文字列、または配列内の `text` を改行で結合。 |
| 会話記録 [L398](../../crates/codex-harness/src/hooks/mod.rs#L398) | `transcript_path` と `transcriptPath` のいずれか。前の回答の有無を補助的に確かめる。 |
| 再入の印 [L402](../../crates/codex-harness/src/hooks/mod.rs#L402) | `stop_hook_active` と `stopHookActive`。真偽値、文字列の true・1・yes、0 以外の整数に対応。未指定は偽。 |

**原文**　[`mod.rs L129`](../../crates/codex-harness/src/hooks/mod.rs#L129) · [`mod.rs L448`](../../crates/codex-harness/src/hooks/mod.rs#L448)

[この章の先頭へ](#chapter)

<a name="arguments"></a>

## コマンド・パス・編集内容の取り出し

ここで認識できた情報が実行前後の点検材料になります。すべてのツールが同じ形式で操作対象を知らせるとは限りません。

| 項目 | どう読むか |
| --- | --- |
| コマンド [L227](../../crates/codex-harness/src/hooks/mod.rs#L227) | `command`、`cmd`、`shell_command`、`script` を調べる。引数内では `bash` も候補。`argv`、`args`、`command` の配列なら文字列要素を空白で連結。 |
| 文字列の扱い [L438](../../crates/codex-harness/src/hooks/mod.rs#L438) | 引数が文字列のみなら、シェル系またはツール名不明のときコマンドとみなす。`sh`、`terminal`、名前に shell・bash・command を含むもの等が該当。 |
| 単一のパス [L282](../../crates/codex-harness/src/hooks/mod.rs#L282) | `file_path`、`path`、`target_file`、`target_path`、`filename`、`file`、`AbsolutePath`、`TargetFile`、`destination`、`source` を調べる。 |
| 複数のパス [L461](../../crates/codex-harness/src/hooks/mod.rs#L461) | `paths`、`files`、`target_files` の配列を調べる。集めた候補は出現順で重複を除く。 |
| パッチの受け取り方 [L296](../../crates/codex-harness/src/hooks/mod.rs#L296) | 引数内の `patch`、`diff`、`input` と最上位の `patch`、`diff` を調べる。`apply_patch` では `tool_input` が文字列の場合と `tool_input.command` に本文が入る場合も読む。 |
| パッチの対象 [L487](../../crates/codex-harness/src/hooks/mod.rs#L487) | `Add File` は追加先、`Update File` は更新対象、`Delete File` は削除対象、`Move to` は移動先。差分の `--- a/` と `+++ b/` に続く名前も調べる。 |
| 編集内容 [L351](../../crates/codex-harness/src/hooks/mod.rs#L351) | 引数の `patch`、`diff`、`new_string`、`new_str`、`replacement`、`content`、`text`、`ReplacementContent`、`CodeContent` を集める。 |
| 複数の編集 [L371](../../crates/codex-harness/src/hooks/mod.rs#L371) | `ReplacementChunks` 内の `ReplacementContent` と、最上位にある `patch`、`diff`、`content`、`new_string` も改行でつなぐ。 |

たとえばファイルの名前を変えるときは、元の名前と移動先の両方を点検します。どちらかが[保護対象](#protect)なら、実行前に `PROTECTED_PATH` で止まります。[入力形式ごとの試験](tests.md#guard-cases)

**原文**　[`mod.rs L280`](../../crates/codex-harness/src/hooks/mod.rs#L280) · [`mod.rs L487`](../../crates/codex-harness/src/hooks/mod.rs#L487)

[この章の先頭へ](#chapter)

<a name="startend"></a>

## 会話の開始と終了

`SessionStart` は検査入口の有無を確認します。ソース版では、[Sol を明示的に有効化した場所](sol.md#modes)の親に限り、委譲方針を追加します。フックから Sol を起動したり、子の保護を解除したりしません。ファイルの存在、内容の設定、実際の合格はそれぞれ別です。

| 項目 | どう読むか |
| --- | --- |
| 開始時 [L94](../../crates/codex-harness/src/hooks/session.rs#L94) | Git の位置、名前、ブランチ、別の作業ツリーかを調べる。検証先も解決し、セッション用の状態を新しく作る。保存に失敗すると警告。 |
| `VERIFY_CONTRACT_FOUND` [L115](../../crates/codex-harness/src/hooks/session.rs#L115) | 検査ファイルが存在する。中身がひな型であっても、ここでは存在すると数える。 |
| `NO_VERIFY_CONTRACT` [L116](../../crates/codex-harness/src/hooks/session.rs#L116) | 対象はあるが入口が見つからない。実際の試験コマンドがどこにあるかは別に調べる。 |
| `NOT_A_GIT_REPO` [L114](../../crates/codex-harness/src/hooks/session.rs#L114) | 検証対象として認識できる Git がない。単独の資料作成などでも起きる。 |
| 対象のエラー [L107](../../crates/codex-harness/src/hooks/session.rs#L107) | `INVALID_VERIFY_TARGET` または `GIT_STATUS_FAILED` なら警告。開始の決定は `allow`。この時点では検査を実行しない。 |
| 終了時 [L155](../../crates/codex-harness/src/hooks/session.rs#L155) | `SessionEnd` で該当するセッション状態の削除を試み、終了を記録する。過去のイベント記録は残る。 |

`Stop` は応答の区切り、`SessionEnd` はセッションの終了。質問を続ける間は、同じセッションで複数の Stop が起こりえます。

**原文**　[`session.rs`](../../crates/codex-harness/src/hooks/session.rs) · [`mod.rs L538`](../../crates/codex-harness/src/hooks/mod.rs#L538)

**関連**　[会話の間だけ使う状態](telemetry.md#state)

[この章の先頭へ](#chapter)

<a name="prompt"></a>

## 最初の依頼と、続きの質問

`UserPromptSubmit` では、まず検査規則を読み、次に入力文を調べます。続きの会話に補足するのは、この二つを通った後です。

| 項目 | どう読むか |
| --- | --- |
| 規則が読めない [L19](../../crates/codex-harness/src/hooks/prompt.rs#L19) | `POLICY_LOAD_FAILED` で遮断し、診断を案内。送信を続けない。 |
| 秘密らしい文字列 [L42](../../crates/codex-harness/src/hooks/prompt.rs#L42) | `SECRET_DETECTED` で遮断。元の値は送らず、資格情報を除いて書き直す。遮断された文は回数に加えない。 |
| 会話の回数 [L101](../../crates/codex-harness/src/hooks/prompt.rs#L101) | `followup_stance.enabled = true`。既知のセッションなら以前の `prompt_turns` が 1 以上かを見て、値を上限付きで 1 増やし保存する。 |
| 過去の回答 [L116](../../crates/codex-harness/src/hooks/prompt.rs#L116) | 回数だけで続きと分からなければ、会話記録から `response_item` の中の `message` を探す。役が `assistant`、段階が `final_answer` なら続きと判定。 |
| 補足あり [L71](../../crates/codex-harness/src/hooks/prompt.rs#L71) | `FOLLOWUP_STANCE_INJECTED`、決定は `inject`。質問で勝手に編集せず、根拠を確かめ、誤りなら修正し、新条件は関係する範囲に反映するよう伝える。 |
| 補足なし [L61](../../crates/codex-harness/src/hooks/prompt.rs#L61) | 初回で過去の回答もない場合などは `allow`。設定を無効にすれば回数を記録する処理にも入らない。 |

**会話例**　「なぜ 120 秒ですか」は理由を調べる質問。「180 秒に変更して」は変更の依頼です。補足処理は会話の段階に反応し、文の意味はモデルが判断します。

**原文**　[`prompt.rs L13`](../../crates/codex-harness/src/hooks/prompt.rs#L13)

[この章の先頭へ](#chapter)

<a name="secrets"></a>

## 入力から検出する 5 種類の文字列

`secrets.regexes` に書かれた文字の並びを調べ、最初の一致で止めます。実物の鍵を使わず、形だけを掲載します。

| 項目 | どう読むか |
| --- | --- |
| `sk-` [L51](../../codex/harness-policy.toml#L51) | 直後が英大文字・小文字・数字のいずれかで 20 文字以上続くもの。 |
| `ghp_` [L52](../../codex/harness-policy.toml#L52) | 直後に英大文字・小文字・数字が 30 文字以上続くもの。 |
| `github_pat_` [L53](../../codex/harness-policy.toml#L53) | 直後に英大文字・小文字・数字・下線が 20 文字以上続くもの。 |
| `AKIA` [L54](../../codex/harness-policy.toml#L54) | 直後に英大文字・数字が 16 文字続く部分を探す。 |
| 鍵の開始行 [L55](../../codex/harness-policy.toml#L55) | 5 本のハイフン、BEGIN、RSA・EC・OPENSSH・PRIVATE のいずれか 1 語、KEY、5 本のハイフンという指定。すべての鍵形式を網羅しない。 |
| エラーの見え方 [L62](../../crates/codex-harness/src/redact.rs#L62) | 一致した規則と、長い値なら先頭 4 文字だけの見本を通知し、残りを `[REDACTED]` にする。検出した秘密そのものは理由コードに入れない。 |

**入力前に除くもの**　認証情報、個人情報、実際のトークンは貼り付けません。入力を止める 5 種類と、出力中の値を伏せる追加規則は対象が異なります。

**原文**　[`harness-policy.toml L48`](../../codex/harness-policy.toml#L48) · [`redact.rs L49`](../../crates/codex-harness/src/redact.rs#L49)

**関連**　[何が伏せられ、何が残るか](telemetry.md#redact)

[この章の先頭へ](#chapter)

<a name="before"></a>

## 実行前の点検順序

`PreToolUse` は、最初に見つかった問題で止まります。一つ解消しても、ほかの規則をすべて通過したことにはなりません。

| 項目 | どう読むか |
| --- | --- |
| 01　規則 [L20](../../crates/codex-harness/src/hooks/pre_tool.rs#L20) | 読めない場合は `POLICY_LOAD_FAILED` で終了 2。まず設定を診断する。 |
| 02　パス [L43](../../crates/codex-harness/src/hooks/pre_tool.rs#L43) | 直接渡された読み書き先やパッチの候補を照合。`PROTECTED_PATH` なら、実データを含まないひな型などで目的を果たせるか検討。 |
| 03　取得と実行 [L179](../../crates/codex-harness/src/hooks/pre_tool.rs#L179) | `DANGEROUS_PIPE_TO_SHELL` は外部から取った内容をそのまま処理系へ渡す形。`DANGEROUS_PROCESS_SUBSTITUTION` は取得内容をプロセス置換で実行する形。出所と内容を確認する。 |
| 04　引数 [L464](../../crates/codex-harness/src/hooks/pre_tool.rs#L464) | 引用符、区切り、入れ子のコマンドを考慮して分解。リダイレクト、代入の右辺、短いスクリプト中のパス候補にも保護規則を当てる。 |
| 05　実行内容 [L239](../../crates/codex-harness/src/hooks/pre_tool.rs#L239) | `DANGEROUS_EVAL` は文字列を命令として評価する処理。`DANGEROUS_RM_RF` は再帰と強制を兼ねた削除。対象を特定できる安全な作業に切り分ける。 |
| 06　Git [L267](../../crates/codex-harness/src/hooks/pre_tool.rs#L267) | 一括追加、フックを飛ばす操作、保護ブランチへのコミットを調べる。該当なしならこのフックでは `allow`。 |

コマンドは文字列として点検します。環境変数の展開結果や実行先プログラムの挙動をすべて再現する処理ではありません。

**原文**　[`pre_tool.rs L14`](../../crates/codex-harness/src/hooks/pre_tool.rs#L14) · [`pre_tool.rs L97`](../../crates/codex-harness/src/hooks/pre_tool.rs#L97)

**関連**　[保護パスの 10 行](#protect) · [Git の 3 つの遮断条件](#gitguard) · [CLI が読む 7 件のコマンド規則](#rules)

[この章の先頭へ](#chapter)

<a name="protect"></a>

## 保護パスの 10 行

`protected_paths.blocked_globs` の上から照合し、最後に一致した指定を採用します。`**/` は階層をまたぐ指定で、直下も対象です。

| パターン | 対象と理由 |
| --- | --- |
| `**/.env` [L17](../../codex/harness-policy.toml#L17) | 環境変数や資格情報を置くことがあるファイル。 |
| `**/.env.*` [L18](../../codex/harness-policy.toml#L18) | 環境ごとの派生ファイルも含める。 |
| `!**/.env.example` [L19](../../codex/harness-policy.toml#L19) | 先頭の ! は除外。値を入れていない配布用の例を想定。 |
| `**/*.pem` [L20](../../codex/harness-policy.toml#L20) | 証明書や鍵を含むことのある拡張子。 |
| `**/*.key` [L21](../../codex/harness-policy.toml#L21) | 鍵ファイルに使われる拡張子。 |
| `**/*id_rsa*` [L22](../../codex/harness-policy.toml#L22) | RSA 鍵の標準的な名前を含むもの。末尾の追加文字も含む。 |
| `**/*id_ed25519*` [L23](../../codex/harness-policy.toml#L23) | Ed25519 鍵の標準的な名前を含むもの。 |
| `**/.aws/credentials` [L24](../../codex/harness-policy.toml#L24) | AWS の認証情報ファイル。 |
| `**/.npmrc` [L25](../../codex/harness-policy.toml#L25) | npm の設定。レジストリの資格情報を含みうる。 |
| `**/.pypirc` [L26](../../codex/harness-policy.toml#L26) | Python パッケージの公開設定。資格情報を含みうる。 |

前後の空白を取り、区切りをスラッシュにそろえ、冒頭の `./` を取り除きます。配布用の例が例外でも中身が無害とは断定できません。Stop では保護対象の変更を読まず、判定を保留します。

**原文**　[`policy.rs L156`](../../crates/codex-harness/src/policy.rs#L156) · [`policy.rs L180`](../../crates/codex-harness/src/policy.rs#L180)

[この章の先頭へ](#chapter)

<a name="gitguard"></a>

## Git の 3 つの遮断条件

`git_guard` の 3 スイッチはすべて真です。実行前の点検では、対象の Git 操作と、その操作をする場所のブランチを確認します。

| 項目 | どう読むか |
| --- | --- |
| ブランチ名 [L30](../../codex/harness-policy.toml#L30) | `protected_branches` は `main`、`master`、`production`。完全一致で比較する。作業用のブランチと、送り先のブランチを取り違えない。 |
| `forbid_no_verify` [L316](../../crates/codex-harness/src/hooks/pre_tool.rs#L316) | `GIT_NO_VERIFY`。フックを飛ばす指定を検出。コミットでは短い指定も調べ、メッセージやファイル名を取るオプションの値は区別する。 |
| `forbid_add_all` [L347](../../crates/codex-harness/src/hooks/pre_tool.rs#L347) | `GIT_ADD_ALL`。全体の追加や現在地を丸ごと追加する指定を検出。必要なファイルを個別に選び、ステージ済み差分を再確認する。 |
| `forbid_commit_on_protected_branch` [L365](../../crates/codex-harness/src/hooks/pre_tool.rs#L365) | 保護ブランチへの直接コミットは `PROTECTED_BRANCH_COMMIT`。現在のローカルブランチを確認できないときは `GIT_CONTEXT_UNKNOWN` で止める。 |
| コマンドの読み方 [L279](../../crates/codex-harness/src/hooks/pre_tool.rs#L279) | 先頭の環境変数指定や一部の補助コマンドを考慮。Git の `-C` を見て作業場所を組み立て、値を取るオプションを読み分ける。 |

`git push` や履歴の強制変更には、常設指示や CLI の規則も関わります。実行前フックが検査する項目と、規則ファイルの項目は一致しません。

**原文**　[`harness-policy.toml L29`](../../codex/harness-policy.toml#L29) · [`pre_tool.rs L267`](../../crates/codex-harness/src/hooks/pre_tool.rs#L267)

[この章の先頭へ](#chapter)

<a name="workdir"></a>

## どのフォルダーのブランチを調べるか

会話を始めた場所が `work` で、隣の `release` は別のリポジトリだとします。`work` では `feat/search`、`release` では `main` を使っています。

| 入力 | どこを見るか | コミットの判定 |
| --- | --- | --- |
| `workdir` は未指定 | 会話の `cwd` である `work` | `feat/search` は保護ブランチの条件に該当しない。 |
| `tool_input.workdir` が `../release` | `work` から一つ上に戻り `release` へ進む | `main` のため `PROTECTED_BRANCH_COMMIT` で止まる。 |
| `tool_input.workdir` が `release` の絶対パス | 指定された `release` | 同じく `main` のため止まる。 |
| `workdir` が `..`、Git の引数が `-C release -C src` | 親フォルダーから `release/src` へ順に進む | `src` が `release` の一部なら `main` のため止まる。 |

1. [実行場所を決める処理](../../crates/codex-harness/src/hooks/mod.rs#L422) は、空の `workdir` や文字列以外の値を無視します。引数全体が JSON 文字列なら、読み取れたオブジェクトを使います。
2. [ブランチを調べる処理](../../crates/codex-harness/src/hooks/pre_tool.rs#L267) は、実行場所を起点に Git の `-C` を左から適用します。途中で絶対パスが出たら、その場所から続けます。
3. [応答を終えるときの検証](stop.md#try-stop) は、会話の `cwd` から対象を選びます。別のリポジトリで作業した場合は、その変更も検証されたかを個別に確認してください。

**関連**　[記録に残る場所](telemetry.md#log) · [判定の回帰テスト](tests.md#guard-cases)

[この章の先頭へ](#chapter)

<a name="rules"></a>

## CLI が読む 7 件のコマンド規則

> [!CAUTION]
> 以下のコマンド例は規則の照合に使う文字列です。実行すると履歴やファイルが失われる操作も含みます。例を端末に貼り付けず、`bash tests/rules_eval.sh` で照合結果だけを確認してください。

`prefix_rule` は、サンドボックス外での実行を判定するため、コマンド先頭の引数の並びを照合します。複数一致なら禁止、確認、許可の順に強い判定を採用します。 [公式の規則仕様](https://developers.openai.com/codex/rules/)

| 照合するもの | 決定 | 理由と該当範囲 |
| --- | --- | --- |
| `git push` [L2](../../codex/rules/10-git-policy.rules#L2) | 確認 | 共有履歴に変更を送るため、承認対象。 |
| 強制 push [L15](../../codex/rules/10-git-policy.rules#L15) | 禁止 | `--force`、`-f`、`--force-with-lease` が指定位置にある場合。通常の push の確認より優先。 |
| `git reset --hard` [L28](../../codex/rules/10-git-policy.rules#L28) | 禁止 | 未保存の変更を失うおそれがある。 |
| `gh pr`／`gh issue` [L40](../../codex/rules/10-git-policy.rules#L40) | 確認 | 続く `create`、`merge`、`close`、`edit` が対象。外部の状態を変える。 |
| `rm` の再帰強制 [L2](../../codex/rules/20-dangerous-ops.rules#L2) | 禁止 | 直後が `-rf` または `-fr` の形。 |
| `curl`／`wget` [L14](../../codex/rules/20-dangerous-ops.rules#L14) | 確認 | 外部との通信のため、承認対象。 |
| `sudo` [L26](../../codex/rules/20-dangerous-ops.rules#L26) | 禁止 | 権限を引き上げる操作を禁止。 |

確認は `prompt`、禁止は `forbidden`。この 2 ファイルに一括の `allow` はありません。試験中の `none` は該当する判定がない印です。通常の権限判定が残ります。

**原文**　[`10-git-policy.rules`](../../codex/rules/10-git-policy.rules) · [`20-dangerous-ops.rules`](../../codex/rules/20-dangerous-ops.rules) · [`rules_eval.sh L26`](../../tests/rules_eval.sh#L26)

**関連**　[規則の試験　Git と検索](tests.md#rulecase1) · [対象を確認できない場合の対処](troubleshooting.md)

[この章の先頭へ](#chapter)

<a name="notify"></a>

## 承認を求める通知の意味

`PermissionRequest` は、すでに発生した承認要求を知らせます。通知が届いたことだけで、許可や拒否を決めることはありません。

| 項目 | どう読むか |
| --- | --- |
| 画面の文面 [L394](../../crates/codex-harness/src/hooks/mod.rs#L394) | `Codex Approval Needed` は「Codex で承認が必要です」。本文は `Review the request in Codex.`。コマンド引数、パス、依頼文を通知画面に出さない。 |
| `NOTIFIED` [L17](../../crates/codex-harness/src/hooks/permission.rs#L17) | 通知用プログラムが成功を返した。利用者が見たか、承認したかはこの記録からは分からない。 |
| `NOTIFY_UNAVAILABLE` [L19](../../crates/codex-harness/src/hooks/permission.rs#L19) | 利用できる手段がない、失敗した、時間切れなど。どちらも決定は `info`。Codex の承認画面で対象と範囲を確認する。 |
| macOS [L10](../../crates/codex-harness/src/notify.rs#L10) | `terminal-notifier` を探し、成功しなければ `osascript` を試す。後者は標準の場所も確認。 |
| Linux など [L46](../../crates/codex-harness/src/notify.rs#L46) | Linux は `notify-send` を探す。その他の OS ではこの実装は失敗扱いを返す。 |
| 時間と後処理 [L77](../../crates/codex-harness/src/notify.rs#L77) | 通知手段ごとに最大 2 秒を目安とし、25 ミリ秒刻みで終了確認。承認フック全体の設定は 3 秒なので、常に両方を待ち切れるとは限らない。 |
| ほかの通知 [L232](../../crates/codex-harness/src/hooks/stop.rs#L232) | Stop の合格時には検査コマンド名と合格を、遮断の上限到達時には結果確認の案内を通知する。 |

**原文**　[`permission.rs`](../../crates/codex-harness/src/hooks/permission.rs) · [`notify.rs L9`](../../crates/codex-harness/src/notify.rs#L9)

[この章の先頭へ](#chapter)

<a name="after"></a>

## ツール実行後の整形

`PostToolUse` は `[post_tool]` の設定が有効で時間が残る場合に、候補に挙がったファイルを整形します。変更した行以外の書式にも影響しうるので、最後に差分を確認します。

| 項目 | どう読むか |
| --- | --- |
| 設定読込 [L30](../../crates/codex-harness/src/hooks/post_tool.rs#L30) | 失敗なら `POLICY_LOAD_FAILED` を警告し、整形も抑制点検も省く。実行前に同じ問題が起きた場合とは対応が違う。 |
| 読み取り専用 [L464](../../crates/codex-harness/src/hooks/post_tool.rs#L464) | `read`、`read_file`、`view_file`、`view_file_outline`、`view_code_item`、`grep`、`grep_search`、`glob`、`find_by_name`、`list_dir`、`ls` は後処理を省く。 |
| 時間の配分 [L68](../../crates/codex-harness/src/hooks/post_tool.rs#L68) | `timeout_ms = 800` ミリ秒。設定が 100 未満なら 100 として扱う。残り 120 以下なら次の整形を始めず、1 回の上限は残りと 350 の短い方。 |
| 対象 [L74](../../crates/codex-harness/src/hooks/post_tool.rs#L74) | `run_targeted_formatter = true`。シェル系を除き、候補が実在するファイルなら拡張子で選ぶ。実行ファイルは `PATH` から探す。 |
| Rust　`.rs` [L347](../../crates/codex-harness/src/hooks/post_tool.rs#L347) | `rustfmt --edition 2021` で対象を整形。 |
| Go　`.go` [L354](../../crates/codex-harness/src/hooks/post_tool.rs#L354) | `gofmt -w` でファイルに反映。 |
| Python　`.py` [L361](../../crates/codex-harness/src/hooks/post_tool.rs#L361) | `ruff format` で対象を整形。 |

未導入・失敗・時間切れでも整形の失敗だけでは遮断しません。800 ミリ秒は処理配分の目安で、一部の Git 確認や入力点検は別に進みます。フック全体の設定は 5 秒です。

**原文**　[`post_tool.rs L329`](../../crates/codex-harness/src/hooks/post_tool.rs#L329) · [`post_tool.rs L429`](../../crates/codex-harness/src/hooks/post_tool.rs#L429)

[この章の先頭へ](#chapter)

<a name="suppression"></a>

## 警告を隠す記述の点検

`rule_beating.patterns` は、ツール実行後の追加行から次の文字列を探します。理由が妥当か、コメントが本当に効くかは判定しません。

| 項目 | どう読むか |
| --- | --- |
| `@ts-ignore` | TypeScript で次の行の問題を無視する指定。 |
| `@ts-nocheck` | TypeScript でファイルの型検査を外す指定。 |
| `@ts-expect-error` | 型エラーの発生を期待する指定。正当なテスト例でも文字列に反応しうる。 |
| `eslint-disable` | ESLint の検査を止める指定。行単位の指定もこの文字列を含む。 |
| `#[allow(` | Rust の警告を許容する属性の書き出し。 |
| `# noqa` | Python などの静的解析で指摘を抑えるコメント。 |
| `type: ignore` | 型検査の指摘を無視するコメント。 |
| `nolint` | Go などでリンターの指摘を抑える指定。 |

空の指定は除き、大文字と小文字を区別して部分一致を調べます。対象とパターンの同じ組を一度だけ数え、先頭 5 件まで案内。記録に残る `RULE_BEATING:検出文字列` は最初の 1 件です。

**原文**　[`harness-policy.toml L35`](../../codex/harness-policy.toml#L35) · [`post_tool.rs L148`](../../crates/codex-harness/src/hooks/post_tool.rs#L148)

**関連**　[追加行で止まる条件](stop.md#diffguard)

[この章の先頭へ](#chapter)

<a name="added"></a>

## 何を「追加行」として扱うか

ツール実行直後は、Git の差分とツールに渡された編集内容の両方を見ます。応答を終える前の Stop はその時点の Git を改めて調べます。

| 項目 | どう読むか |
| --- | --- |
| 候補の有無 [L198](../../crates/codex-harness/src/hooks/post_tool.rs#L198) | 実行後、時間が残れば候補パスの差分を収集する。候補なしなら Git 全体の差分を調べるため、直前の操作以外の変更が出ることもある。 |
| コミット済み [L188](../../crates/codex-harness/src/hooks/post_tool.rs#L188) | `HEAD` があればそこからの差分。なければ通常の差分に加え `--cached` も確認。時間内に得られた結果を使う。 |
| 未追跡 [L255](../../crates/codex-harness/src/hooks/post_tool.rs#L255) | 候補ファイルに差分がなく追跡もされていない場合、256 KiB 以下なら本文を読む。Stop での上限 256,000 バイトとは少し異なる。 |
| 入力も確認 [L281](../../crates/codex-harness/src/hooks/post_tool.rs#L281) | `patch` 等が差分に見えれば `+` の行を抽出。ファイル見出しを除く。差分形式でない編集文字列ならすべての行を候補とする。 |
| 検出後 [L97](../../crates/codex-harness/src/hooks/post_tool.rs#L97) | `decision` は `block`。指摘を返して修正を求める。すでに起きた編集の差し戻しはしない。 |
| Stop との違い [L23](../../crates/codex-harness/src/hooks/stop.rs#L23) | 実行後は設定の文字列との部分一致。Stop は対象拡張子の追加行でコメント形式などを調べる。`biome-ignore` など、片方のみで見るものもある。 |

説明文にたまたま同じ文字列を書いても一致しえます。指摘が出たら該当行と差分を見て、本当に検査を弱めていないかを確認します。

**原文**　[`post_tool.rs L177`](../../crates/codex-harness/src/hooks/post_tool.rs#L177) · [`post_tool.rs L298`](../../crates/codex-harness/src/hooks/post_tool.rs#L298)

[この章の先頭へ](#chapter)

<a name="policyfail"></a>

## 設定ファイルが壊れていたら

`harness-policy.toml` の読み込み処理が何を受け付け、失敗時に各処理がどう応答するかを分けて見ます。

| 項目 | どう読むか |
| --- | --- |
| 形式 [L8](../../crates/codex-harness/src/policy.rs#L8) | `version = 1`。TOML として読み、必須の表と値の型を確認。`followup_stance` と `stop_guard` は省略時に有効な既定値を補う。 |
| 数値 [L113](../../crates/codex-harness/src/policy.rs#L113) | `max_blocks_per_turn`、`verify_timeout_secs`、`timeout_ms` が 0 ならエラー。これらは符号なしの整数。 |
| パターン [L130](../../crates/codex-harness/src/policy.rs#L130) | 保護パスの先頭の `!` を外し、空や不正な指定を拒む。秘密の正規表現も一つずつ構文を確認する。 |
| 依頼・実行の前 | `UserPromptSubmit` と `PreToolUse` は `block`。点検に必要な設定がない状態で先へ進ませない。 |
| 実行の後・Stop | `PostToolUse` は後処理を省いて `warn`。Stop は `warn` と検査結果 `unknown` で終了する。 |
| 開始・終了・承認通知 [L750](../../crates/codex-harness/src/hooks/mod.rs#L750) | 記録用に組み込みの伏せ字設定を使って各処理を続ける。代替設定を使って本来の検査を完走したという意味にはならない。 |

`codex-harness doctor` で環境と配置を、`codex-harness validate` で設定内容を確認します。設定の読込検査だけで、すべての値が意図どおりかまでは確定できません。

**原文**　[`policy.rs L99`](../../crates/codex-harness/src/policy.rs#L99) · [`prompt.rs L32`](../../crates/codex-harness/src/hooks/prompt.rs#L32) · [`stop.rs L67`](../../crates/codex-harness/src/hooks/stop.rs#L67)

[この章の先頭へ](#chapter)

---

[← 13 のスキルと依頼文](skills.md) · [目次](README.md) · [プロジェクトの検証設定 →](project.md)
