[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 11　関数から実装を探す

関数名から定義行へ移動できます。同じ名前の関数は型、対象 OS、ファイルで区別します。[試験名と検査内容](tests.md) も参照してください。

- [プログラムの入口と会話の処理](#fn-dispatch)
- [Sol との連携](#fn-sol)
- [プラグインの管理と検査の提案](#fn-install)
- [共通の入出力と状態](#fn-mod-1)
- [ツール実行前の解析](#fn-pre_tool-1)
- [編集の点検と整形](#fn-post_tool-1)
- [終了判断と差分の検査](#fn-stop-1)
- [検査場所の決定と照合](#fn-target-1)
- [検査用プロセスの実行](#fn-verify-1)
- [ポリシーを読み込む処理](#fn-policy-1)
- [秘密の置換と端末への通知](#fn-safe)
- [イベント保存と集計](#fn-telemetry-1)
- [設定の反映と保存](#fn-sync_config-1)
- [環境診断の処理](#fn-doctor-1)
- [静的検査と本体への照会](#fn-validate-1)
- [Git 作業場所の処理](#fn-worktree-1)
- [結合試験の準備と観測](#fn-testutils)
- [シェルと Python の補助処理](#fn-tools)

<a name="fn-dispatch"></a>

## プログラムの入口と会話の処理

| ファイルと定義名 | 何をするか |
| --- | --- |
| `main.rs`<br>`main` [L9](../../crates/codex-harness/src/main.rs#L9) | 引数を読み、各コマンドに振り分け、フックの異常を捕捉して終了値を返す。 |
| `lib.rs`<br>`resolve_codex_home` [L65](../../crates/codex-harness/src/lib.rs#L65) | 指定引数、環境変数、標準の場所の順で設定ルートを決める。 |
| `cli.rs`<br>`as_str` [L72](../../crates/codex-harness/src/cli.rs#L72) | フックの種類を記録用の正式なイベント名に変換する。 |
| `session.rs`<br>`handle_start` [L98](../../crates/codex-harness/src/hooks/session.rs#L98) | Git と検査入口を調べ、会話の初期状態を記録する。 |
| `session.rs`<br>`handle_end` [L143](../../crates/codex-harness/src/hooks/session.rs#L143) | 会話の状態ファイルの削除を試み、終了を記録する。 |
| `permission.rs`<br>`handle` [L11](../../crates/codex-harness/src/hooks/permission.rs#L11) | 承認への注意を OS に通知し、その成否を記録する。 |
| `prompt.rs`<br>`handle` [L16](../../crates/codex-harness/src/hooks/prompt.rs#L16) | 秘密を検出して遮断し、必要なときは質問への応じ方を補足する。 |
| `prompt.rs`<br>`record_prompt` [L101](../../crates/codex-harness/src/hooks/prompt.rs#L101) | 会話の回数を更新し、過去の回答の有無と合わせて続きか判断する。 |
| `prompt.rs`<br>`transcript_has_final_answer` [L116](../../crates/codex-harness/src/hooks/prompt.rs#L116) | 会話記録を 1 行ずつ読み、以前の最終回答を探す。 |

**原文**　[`main.rs`](../../crates/codex-harness/src/main.rs) · [`lib.rs`](../../crates/codex-harness/src/lib.rs) · [`cli.rs`](../../crates/codex-harness/src/cli.rs) · [`session.rs`](../../crates/codex-harness/src/hooks/session.rs) · [`permission.rs`](../../crates/codex-harness/src/hooks/permission.rs) · [`prompt.rs`](../../crates/codex-harness/src/hooks/prompt.rs)

**関連**　[ソース版の 12 コマンドを区別する](cli.md#commands) · [最初の依頼と、続きの質問](hooks.md#prompt)

[この章の先頭へ](#chapter)

<a name="fn-sol"></a>

## Sol との連携

[設計と判断の根拠](sol-evaluation.md#design) · [工程管理の設計](sol-evaluation.md#phase7) · [回帰試験](tests.md#sol-tests) · [公開 CLI の扱い](sol.md#commands)

| 定義 | 確認できること |
| --- | --- |
| [`sol_worker`](../../crates/codex-harness/src/hooks/session.rs#L11)・[`sol_enabled`](../../crates/codex-harness/src/hooks/session.rs#L23)・[`role`](../../crates/codex-harness/src/hooks/session.rs#L84) | 起動場所、子の目印、登録状況から記録する役割を決める。会話に委譲指示を加えない。 |
| [`project_layout`](../../crates/codex-harness/src/hooks/target.rs#L19)・[`Workspace.read`](../../codex/skills/sol/scripts/protocol.py#L125) | 親の目印から開発先と検証入口を選ぶ。外部コマンドを使わない診断と、Git を含む確認を分ける。 |
| [`sol_guard`](../../crates/codex-harness/src/hooks/pre_tool.rs#L141)・[`Client.guard`](../../codex/skills/sol/scripts/protocol.py#L568) | ファイル名、入力と検査コマンドを既存ポリシーに照らす。 |
| [`dispatch`](../../codex/skills/sol/scripts/bridge.py#L352)・[`setup`](../../codex/skills/sol/scripts/startup.py#L158)・[`effect`](../../codex/skills/sol/scripts/bridge.py#L182) | 操作を選び、設定、承認対象、入力と応答を照合する。 |
| [`location`](../../codex/skills/sol/scripts/registration.py#L37)・[`registration`](../../codex/skills/sol/scripts/registration.py#L107)・[`local_report`](../../codex/skills/sol/scripts/startup.py#L85) | 指定された登録先とプロジェクト・保存先を照合する。`doctor --read-only` は書き込みも外部コマンドの起動もしない。 |
| [`outer_dispatch`](../../codex/skills/sol/scripts/acceptance.py#L96)・[`inspect_verification`](../../codex/skills/sol/scripts/acceptance.py#L174) | 外側の検証入口で `--full` を確認できなければ、承認要求と原本の適用を止める。 |
| [`diagnose`](../../codex/skills/sol/scripts/startup.py#L107)・[`environment`](../../codex/skills/sol/scripts/protocol.py#L311)・[`verification`](../../codex/skills/sol/scripts/acceptance.py#L207) | 保存と排他、起動元の環境、外側の検証先と開発対象の対応を調べる。 |
| [`temporary`](../../codex/skills/sol/scripts/protocol.py#L266) | 一時領域の候補と拒否理由を照合する。通常の候補が使えないときだけ、確認済みの保存先側で一時ディレクトリを管理する。 |
| [`Client.call`](../../codex/skills/sol/scripts/protocol.py#L616)・[`admit`](../../codex/skills/sol/scripts/budget.py#L61)・[`lease`](../../codex/skills/sol/scripts/budget.py#L101) | 公開 JSON と終了値、試行枠、同時に実行してよい範囲を確認する。 |
| [`execute`](../../codex/skills/sol/scripts/protocol.py#L340)・[`Monitor` と `prepare_recovery`](../../codex/skills/sol/scripts/monitor.py) | 進展と親の観測を照合し、同じプロセスの待機期限、反復による停止、復旧の承認対象を扱う。[使い方と制限](sol.md#monitor) |
| [`screen_review`](../../codex/skills/sol/scripts/acceptance.py#L302)・[`apply`](../../codex/skills/sol/scripts/acceptance.py#L361) | レビューに渡すパッチを点検する。適用時は対象と証拠を照合し、原本の結果を別途記録する。 |
| [`dashboard`](../../codex/skills/sol/scripts/dashboard.py#L322)・[`details`](../../codex/skills/sol/scripts/dashboard.py#L175)・[`reflect`](../../codex/skills/sol/scripts/reflection.py#L186) | 進捗、再開時の判断材料、期間内の集計を読み取る。 |
| [`track`](../../codex/skills/sol/scripts/progress.py#L529)・[`observe`](../../codex/skills/sol/scripts/progress.py#L446)・[`view_work`](../../codex/skills/sol/scripts/progress.py#L587) | 変更した工程だけを登録し、案件ごとの公開情報と適用時の根拠から状態を導く。再開・差分表示では工程表を書き換えない。 |
| [`recording_disabled`](../../crates/codex-harness/src/telemetry.rs#L82)・[`append_for_role`](../../crates/codex-harness/src/telemetry.rs#L92)・[`report`](../../crates/codex-harness/src/telemetry.rs#L243) | 記録の停止、役割別保存、集計の分母と欠測を扱う。 |
| [`plugin`](../../scripts/package.py#L50) | 配布に含めるファイルと明示指定した開発用ファイルを選ぶ。 |

<a name="fn-install"></a>

## プラグインの管理と検査の提案

[操作方法](cli.md#setup) · [導入試験](tests.md#install-tests) · [配布の構成](../../CONTRIBUTING.md#distribution)

### 登録の変更と復旧

| `mod.rs` の関数 | 何をするか |
| --- | --- |
| `optional_config` [L23](../../crates/codex-harness/src/onboarding/mod.rs#L23) | 設定ファイルの種類と大きさを確認し、元の内容を読み取る。 |
| `registration` [L34](../../crates/codex-harness/src/onboarding/mod.rs#L34) | 配布元・有効状態と、同じ配布元を使う他の登録を区別する。 |
| `legacy_present` [L70](../../crates/codex-harness/src/onboarding/mod.rs#L70) | 従来のフックを重ねて動かさないように、既存の 2 ファイルを調べる。 |
| `private_dir` [L87](../../crates/codex-harness/src/onboarding/mod.rs#L87) | 退避先を用意し、ほかの利用者からアクセスできる場合は停止する。 |
| `save_new` [L109](../../crates/codex-harness/src/onboarding/mod.rs#L109) | 退避ファイルや登録記録を新規に作り、書き込みを同期する。 |
| `backup` [L121](../../crates/codex-harness/src/onboarding/mod.rs#L121) | 現在の設定があれば日時とプロセス ID を使った名前で退避する。 |
| `confirm` [L137](../../crates/codex-harness/src/onboarding/mod.rs#L137) | 確認入力を読む。空の返事なら中止する。 |
| `next_steps` [L148](../../crates/codex-harness/src/onboarding/mod.rs#L148) | 新しいセッションでのフック確認と、検証設定用のスキル名を案内する。 |
| `rollback` [L153](../../crates/codex-harness/src/onboarding/mod.rs#L153) | 失敗した導入で新規に登録した内容の解除を試みる。 |
| `install` [L164](../../crates/codex-harness/src/onboarding/mod.rs#L164) | 配布元、取得対象、有効状態を順に確認し、自分で配布元を追加した場合は記録する。 |
| `change` [L198](../../crates/codex-harness/src/onboarding/mod.rs#L198) | 導入と解除に共通の確認、重複の検査、退避、登録の変更をまとめる。 |
| `report` [L274](../../crates/codex-harness/src/onboarding/mod.rs#L274) | 結果を終了値に変換し、失敗したら説明を標準エラーに出す。 |
| `manage` [L284](../../crates/codex-harness/src/onboarding/mod.rs#L284) | 設定先を絶対パスにして導入または解除を開始する。 |
| `status` [L292](../../crates/codex-harness/src/onboarding/mod.rs#L292) | 登録の有効性と現在の場所にある検証設定の手がかりを表示する。 |

### Codex CLI への問い合わせ

| `client.rs` の関数 | 何をするか |
| --- | --- |
| `plugin` [L11](../../crates/codex-harness/src/onboarding/client.rs#L11) | Codex CLI のサブプロセスを実行する。時間と出力の読み取り量を制限する。 |
| `list` [L60](../../crates/codex-harness/src/onboarding/client.rs#L60) | Codex が返した一覧を JSON として読み取る。 |
| `check_market` [L66](../../crates/codex-harness/src/onboarding/client.rs#L66) | 設定ファイルにない同名の配布元も含めて、登録先が想定通りか調べる。 |
| `pinned` [L81](../../crates/codex-harness/src/onboarding/client.rs#L81) | プラグイン名、配布元、Git の URL、取得するフォルダー、コミット指定の書式を照合する。 |
| `check_payload` [L94](../../crates/codex-harness/src/onboarding/client.rs#L94) | 追加できる対象が 1 つで、配布先を確認できることを確かめる。 |
| `installed` [L110](../../crates/codex-harness/src/onboarding/client.rs#L110) | 対象がインストールされ、有効になっていることを Codex の一覧で確認する。 |

### プロジェクトの読み取り

| `suggest.rs` の関数 | 何をするか |
| --- | --- |
| `regular` [L5](../../crates/codex-harness/src/onboarding/suggest.rs#L5) | リンクをたどらず、通常のファイルであることを調べる。 |
| `contents` [L9](../../crates/codex-harness/src/onboarding/suggest.rs#L9) | 1 MiB までのファイルを読み込む。大きすぎる場合は候補から外す。 |
| `node_commands` [L24](../../crates/codex-harness/src/onboarding/suggest.rs#L24) | ロックファイルと scripts の名前から候補を作る。処理本文は出力しない。 |
| `verification_hint` [L50](../../crates/codex-harness/src/onboarding/suggest.rs#L50) | 外側の指定、リンク、未設定のひな型、既存の検査を区別する。 |
| `print_suggestions` [L79](../../crates/codex-harness/src/onboarding/suggest.rs#L79) | Node.js、Rust、Go、Python の候補を並べ、実行前に確認することを案内する。 |

### 配布ファイルを作る処理

| [`scripts/package.py`](../../scripts/package.py) の関数 | 何をするか |
| --- | --- |
| `dump` [L27](../../scripts/package.py#L27) | 日本語をそのまま読める JSON に整える。 |
| `catalog` [L31](../../scripts/package.py#L31) | 完全なコミット ID を確認して [配布元の一覧](../../.agents/plugins/marketplace.json) を作る。 |
| `copy` [L42](../../scripts/package.py#L42) | 通常ファイルだけをコピーし、実行するものにだけ実行権を付ける。 |
| `plugin` [L50](../../scripts/package.py#L50) | フックの呼び出し先を変換し、スキル、ひな型、実行ファイル、ライセンスを集める。 |
| `archive` [L105](../../scripts/package.py#L105) | OS と CPU 別のアーカイブを作り、SHA-256 とファイル名を出力する。 |
| `main` [L124](../../scripts/package.py#L124) | 作成対象を選び、配布先の識別名と実行ファイルの組を確認する。 |

<a name="fn-mod-1"></a>

## 共通の入出力と状態

| 関数・メソッド | 何をするか |
| --- | --- |
| `allow` [L37](../../crates/codex-harness/src/hooks/mod.rs#L37) | 終了 0 だけを返す応答を作る。 |
| `allow_with_stderr` [L45](../../crates/codex-harness/src/hooks/mod.rs#L45) | 終了 0 に標準エラーのメッセージを添える。 |
| `block_exit2` [L53](../../crates/codex-harness/src/hooks/mod.rs#L53) | 実行前に遮断するため終了 2 と理由を返す。 |
| `json_stdout` [L61](../../crates/codex-harness/src/hooks/mod.rs#L61) | 終了 0 と機械が読める JSON、必要なら警告も返す。 |
| `run_hook` [L71](../../crates/codex-harness/src/hooks/mod.rs#L71) | 標準入力を読み、処理の結果を標準出力と標準エラーに振り分ける。 |
| `run_hook_with_input` [L96](../../crates/codex-harness/src/hooks/mod.rs#L96) | 入力の解析エラーをイベント別に扱い、各フックの処理へ渡す。 |
| `parse` [L136](../../crates/codex-harness/src/hooks/mod.rs#L136) | 受け取った JSON から会話の識別子と作業場所を取り出す。 |
| `tool_name` [L178](../../crates/codex-harness/src/hooks/mod.rs#L178) | 複数の項目名やツールオブジェクトからツール名を選ぶ。 |
| `tool_input_value` [L198](../../crates/codex-harness/src/hooks/mod.rs#L198) | 呼び出し引数を抽出。必要に応じて JSON 文字列を再解釈する。 |
| `command` [L227](../../crates/codex-harness/src/hooks/mod.rs#L227) | 最上位または引数から実行コマンドを探し、配列の形式にも対応する。 |
| `command_head` [L269](../../crates/codex-harness/src/hooks/mod.rs#L269) | 記録対象のコマンド名に一致した先頭語だけを返す。 |
| `candidate_paths` [L280](../../crates/codex-harness/src/hooks/mod.rs#L280) | 直接指定や差分から対象パスを集める。`apply_patch` では文字列の引数と `command` 内のパッチも読む。 |
| `prompt_text` [L319](../../crates/codex-harness/src/hooks/mod.rs#L319) | ユーザーの依頼を本文または構造化されたメッセージから読み取る。 |
| `edited_content` [L351](../../crates/codex-harness/src/hooks/mod.rs#L351) | 差分、置換文字列、複数の編集を取り出して一つにまとめる。 |
| `permission_summary` [L394](../../crates/codex-harness/src/hooks/mod.rs#L394) | ロック画面に機密を出さないよう、固定の通知文を返す。 |
| `transcript_path` [L398](../../crates/codex-harness/src/hooks/mod.rs#L398) | 過去の会話記録がある場合にそのパスを返す。 |
| `stop_hook_active` [L402](../../crates/codex-harness/src/hooks/mod.rs#L402) | 複数形式の再入の印を真偽値として読む。 |
| `tool_cwd` [L422](../../crates/codex-harness/src/hooks/mod.rs#L422) | 会話の作業場所を保ち、ツールの `workdir` から[その操作の実行場所](hooks.md#workdir)を求める。 |
| `is_shell_tool_name` [L438](../../crates/codex-harness/src/hooks/mod.rs#L438) | 名前の表記をそろえ、シェル系ツールか判定する。 |
| `first_string` [L448](../../crates/codex-harness/src/hooks/mod.rs#L448) | 候補のキーを順番に見て最初の空でない文字列を返す。 |
| `collect_paths_from_value` [L461](../../crates/codex-harness/src/hooks/mod.rs#L461) | 個別のパス項目と配列の中から空でない候補を取り出す。 |
| `extract_patch_paths` [L487](../../crates/codex-harness/src/hooks/mod.rs#L487) | パッチの更新、追加、削除、移動先と差分の見出しから名前を取る。 |
| `dedup_preserve_order` [L508](../../crates/codex-harness/src/hooks/mod.rs#L508) | 初出の順序を維持したまま重複する候補を外す。 |
| `inspect` [L530](../../crates/codex-harness/src/hooks/mod.rs#L530) | Git 情報に検査入口の有無も加える。 |
| `for_tool` [L538](../../crates/codex-harness/src/hooks/mod.rs#L538) | 通常のツール処理で必要な Git 情報を調べる。子の探索は行わない。 |
| `is_dirty` [L576](../../crates/codex-harness/src/hooks/mod.rs#L576) | 互換用の変更判定。既知のリポジトリで状態取得に失敗したら変更あり側に倒す。 |
| `detect_is_worktree` [L583](../../crates/codex-harness/src/hooks/mod.rs#L583) | 個別の Git 管理先と共通管理先の違いなどから別作業ツリーか判断する。 |
| `git_command` [L607](../../crates/codex-harness/src/hooks/mod.rs#L607) | 対象外の Git 設定を引き継がず、対話や任意の書き込みを求めない形で照会を用意する。 |
| `local_branch` [L618](../../crates/codex-harness/src/hooks/mod.rs#L618) | HEAD の参照先がローカルブランチと確認できたときだけ名前を返す。 |
| `run_git` [L624](../../crates/codex-harness/src/hooks/mod.rs#L624) | 指定場所で Git を期限付きで実行。正常に取得できた 1 行の結果を返す。 |
| `new` [L659](../../crates/codex-harness/src/hooks/mod.rs#L659) | 会話開始時の時刻・Git 情報と検査入口の有無で状態を作る。 |
| `load_or_init` [L673](../../crates/codex-harness/src/hooks/mod.rs#L673) | 既存の状態を読み、使えなければ新しく初期化する。 |
| `state_path` [L680](../../crates/codex-harness/src/hooks/mod.rs#L680) | 安全なファイル名を使って状態の保存パスを組み立てる。 |
| `load` [L685](../../crates/codex-harness/src/hooks/mod.rs#L685) | 会話の状態を JSON として読み、利用できない場合は値なしを返す。 |
| `save` [L694](../../crates/codex-harness/src/hooks/mod.rs#L694) | 保存先とリンクを確認し、所有者専用で作成した一時ファイルを状態ファイルに置き換える。 |
| `remove` [L723](../../crates/codex-harness/src/hooks/mod.rs#L723) | 会話の終了時に該当する状態ファイルを取り除く。 |
| `sanitize_session_id` [L731](../../crates/codex-harness/src/hooks/mod.rs#L731) | 識別子をファイル名に使える文字と長さに制限する。 |
| `fallback_redaction_policy` [L750](../../crates/codex-harness/src/hooks/mod.rs#L750) | ポリシーの読み込みに失敗したときの記録用の置換規則を用意する。 |
| `record_telemetry` [L793](../../crates/codex-harness/src/hooks/mod.rs#L793) | Stop 以外のイベントに時刻や Git の識別値を付け記録を依頼する。 |

**原文**　[`mod.rs L10`](../../crates/codex-harness/src/hooks/mod.rs#L10)

**関連**　[終了値と JSON の読み方](hooks.md#io) · [コマンド・パス・編集内容の取り出し](hooks.md#arguments) · [会話の間だけ使う状態](telemetry.md#state)

[この章の先頭へ](#chapter)

<a name="fn-pre_tool-1"></a>

## ツール実行前の解析

| 関数・メソッド | 何をするか |
| --- | --- |
| `handle` [L14](../../crates/codex-harness/src/hooks/pre_tool.rs#L14) | 規則、保護パス、コマンドを順に調べて許可か遮断を返す。 |
| `block_and_log` [L97](../../crates/codex-harness/src/hooks/pre_tool.rs#L97) | 遮断理由を記録し、終了 2 を返す。 |
| `pipe_to_shell_regex` [L123](../../crates/codex-harness/src/hooks/pre_tool.rs#L123) | 取得した内容を直接処理系へ送る形を探す正規表現を用意する。 |
| `proc_sub_regex` [L133](../../crates/codex-harness/src/hooks/pre_tool.rs#L133) | 遠隔の内容をプロセス置換で実行する形を調べる。 |
| `inspect_command` [L179](../../crates/codex-harness/src/hooks/pre_tool.rs#L179) | コマンド全体と個々の区間で禁止される操作を探す。 |
| `inspect_git_command` [L267](../../crates/codex-harness/src/hooks/pre_tool.rs#L267) | Git の `-C` を左から順に適用し、サブコマンド、フックや追加範囲、保護ブランチを確認する。 |
| `short_flag_contains` [L393](../../crates/codex-harness/src/hooks/pre_tool.rs#L393) | 短いオプションの組に調べたい文字が含まれるか確かめる。 |
| `is_rm_rf` [L397](../../crates/codex-harness/src/hooks/pre_tool.rs#L397) | 削除に再帰と強制の両指定があるか調べる。 |
| `is_env_assignment` [L421](../../crates/codex-harness/src/hooks/pre_tool.rs#L421) | コマンド先頭の変数代入らしい語を識別する。 |
| `is_transparent_wrapper` [L430](../../crates/codex-harness/src/hooks/pre_tool.rs#L430) | 命令本体に先行する一部の補助コマンドを識別する。 |
| `extract_path_candidates_from_token` [L438](../../crates/codex-harness/src/hooks/pre_tool.rs#L438) | 引数、代入、リダイレクト、短い式からパス候補を取り出す。 |
| `collect_command_segments` [L464](../../crates/codex-harness/src/hooks/pre_tool.rs#L464) | 引用や区切り、入れ子を考慮してコマンドを区間と語に分ける。 |
| `extract_paren_subshell` [L589](../../crates/codex-harness/src/hooks/pre_tool.rs#L589) | 丸かっこで囲まれた子コマンドの範囲を求める。 |
| `extract_backtick_subshell` [L612](../../crates/codex-harness/src/hooks/pre_tool.rs#L612) | バッククォートに囲まれた子コマンドの範囲を求める。 |

**原文**　[`pre_tool.rs`](../../crates/codex-harness/src/hooks/pre_tool.rs)

**関連**　[実行前の点検順序](hooks.md#before) · [Git の 3 つの遮断条件](hooks.md#gitguard)

[この章の先頭へ](#chapter)

<a name="fn-post_tool-1"></a>

## 編集の点検と整形

| 関数・メソッド | 何をするか |
| --- | --- |
| `handle` [L24](../../crates/codex-harness/src/hooks/post_tool.rs#L24) | 制限時間を配分し、整形と追加行の点検、応答と記録を行う。 |
| `detect_rule_beating` [L148](../../crates/codex-harness/src/hooks/post_tool.rs#L148) | 抑制の文字列を探し、同じ対象の同じパターンを一度だけ残す。 |
| `collect_git_added_lines` [L177](../../crates/codex-harness/src/hooks/post_tool.rs#L177) | Git 差分と条件に合う未追跡ファイルから追加行を集める。 |
| `collect_edited_added_lines` [L281](../../crates/codex-harness/src/hooks/post_tool.rs#L281) | 受信した編集文字列が差分か本文かを見分け、候補に加える。 |
| `parse_unified_diff_added_lines` [L298](../../crates/codex-harness/src/hooks/post_tool.rs#L298) | 統一差分とパッチのファイル見出しを読み、追加行をファイルに対応させる。 |
| `run_targeted_formatters` [L329](../../crates/codex-harness/src/hooks/post_tool.rs#L329) | 実在する該当拡張子のファイルを、残り時間の範囲で整形する。 |
| `resolve_candidate_path` [L372](../../crates/codex-harness/src/hooks/post_tool.rs#L372) | 絶対パスを維持し、相対パスは作業場所から解決する。 |
| `run_git_with_deadline` [L381](../../crates/codex-harness/src/hooks/post_tool.rs#L381) | Git の出力を別に読みつつ、期限を見て終了を確認する。 |
| `run_silent_with_timeout` [L429](../../crates/codex-harness/src/hooks/post_tool.rs#L429) | 整形コマンドの入出力を閉じ、制限内に成功したかを返す。 |
| `find_in_path` [L453](../../crates/codex-harness/src/hooks/post_tool.rs#L453) | PATH 内で指定名のファイルを探す。 |
| `is_readonly_tool_name` [L464](../../crates/codex-harness/src/hooks/post_tool.rs#L464) | 読み取り専用として扱い、後処理を省くツール名を判別する。 |

**原文**　[`post_tool.rs`](../../crates/codex-harness/src/hooks/post_tool.rs)

**関連**　[ツール実行後の整形](hooks.md#after) · [何を「追加行」として扱うか](hooks.md#added)

[この章の先頭へ](#chapter)

<a name="fn-stop-1"></a>

## 終了判断と差分の検査

| 関数・メソッド | 何をするか |
| --- | --- |
| `suppression_regex` [L23](../../crates/codex-harness/src/hooks/stop.rs#L23) | 追加された警告抑制のコメントや属性を見つける式を準備する。 |
| `local_path_regex` [L33](../../crates/codex-harness/src/hooks/stop.rs#L33) | 端末に固有の絶対パスを探す式を準備する。 |
| `legacy_test_regex` [L41](../../crates/codex-harness/src/hooks/stop.rs#L41) | legacy で外側へ置く試験ファイル名やディレクトリを判別する。 |
| `handle` [L53](../../crates/codex-harness/src/hooks/stop.rs#L53) | 再入、検証先、差分、入口、実行、前後の照合を順に判断する。 |
| `finish` [L247](../../crates/codex-harness/src/hooks/stop.rs#L247) | 判断、理由、検査結果をまとめ、記録失敗なら警告を追加する。 |
| `unconfigured` [L279](../../crates/codex-harness/src/hooks/stop.rs#L279) | 未設定を通知し、回数をリセットして作業の続行を要求せず返す。 |
| `warn` [L290](../../crates/codex-harness/src/hooks/stop.rs#L290) | 警告を標準エラーに載せ、終了を認める。 |
| `block` [L299](../../crates/codex-harness/src/hooks/stop.rs#L299) | 停止回数を保存し、差し戻すか上限や保存失敗で解放するか決める。 |
| `inspect_repo_stop_guard` [L334](../../crates/codex-harness/src/hooks/stop.rs#L334) | 各開発先の新規ファイル名と追加行を点検し、違反の説明を作る。 |
| `is_harness_pollution_path` [L424](../../crates/codex-harness/src/hooks/stop.rs#L424) | 外側に配置すべきファイル名・ディレクトリかを判断する。 |
| `is_code_path` [L441](../../crates/codex-harness/src/hooks/stop.rs#L441) | 拡張子で追加行を検査するコードかを判別する。 |
| `collect_added_lines_by_file` [L448](../../crates/codex-harness/src/hooks/stop.rs#L448) | HEAD からの差分と、初回・未追跡の本文をファイル別に集める。 |
| `reset_stop_blocks` [L519](../../crates/codex-harness/src/hooks/stop.rs#L519) | 既存の停止回数と直近の検査エラーを消して保存を試みる。 |

**原文**　[`stop.rs L2`](../../crates/codex-harness/src/hooks/stop.rs#L2)

**関連**　[この条件なら、検査は動く？](stop.md#try-stop) · [追加行で止まる条件](stop.md#diffguard)

[この章の先頭へ](#chapter)

<a name="fn-target-1"></a>

## 検査場所の決定と照合

| 関数・メソッド | 何をするか |
| --- | --- |
| `resolve` [L36](../../crates/codex-harness/src/hooks/target.rs#L36) | 検証先を決定し、検査入口がリンクであれば拒否する。 |
| `discover` [L47](../../crates/codex-harness/src/hooks/target.rs#L47) | 目印、Git ルート、直下の子の順で検証先を探す。 |
| `from_marker` [L93](../../crates/codex-harness/src/hooks/target.rs#L93) | 配置指定を読み、相対パス・実体・Git の起点を照らし合わせる。 |
| `nested` [L143](../../crates/codex-harness/src/hooks/target.rs#L143) | 検証対象とスクリプトを置く場所が違うかを返す。 |
| `script_rel` [L147](../../crates/codex-harness/src/hooks/target.rs#L147) | 標準と legacy のどちらの検査入口を使うか決める。 |
| `script` [L155](../../crates/codex-harness/src/hooks/target.rs#L155) | ルートと検査の相対パスを結ぶ。 |
| `status` [L159](../../crates/codex-harness/src/hooks/target.rs#L159) | すべての対象で状態を取得し、どれかで失敗したらエラーを返す。 |
| `evidence` [L166](../../crates/codex-harness/src/hooks/target.rs#L166) | 対象、版、変更内容、検査自体の照合値を組み立てる。 |
| `read` [L209](../../crates/codex-harness/src/hooks/target.rs#L209) | 機械向けの Git 状態を解析し、基準の版と変更一覧を作る。 |
| `id` [L256](../../crates/codex-harness/src/hooks/target.rs#L256) | 内部で照合するため短い 16 進の識別値にする。 |
| `hash_path` [L262](../../crates/codex-harness/src/hooks/target.rs#L262) | 不在・種類・権限・長さ・通常ファイルの内容やリンク先を照合に加える。 |

**原文**　[`target.rs L2`](../../crates/codex-harness/src/hooks/target.rs#L2)

**関連**　[どのリポジトリを調べるか](stop.md#target-order) · [同じ内容を検査したか](stop.md#snapshot)

[この章の先頭へ](#chapter)

<a name="fn-verify-1"></a>

## 検査用プロセスの実行

| 関数・メソッド | 何をするか |
| --- | --- |
| `capture` [L114](../../crates/codex-harness/src/hooks/verify.rs#L114) | 期限内に正常終了し、上限内で取得できた標準出力だけを返す。 |
| `capture_output` [L119](../../crates/codex-harness/src/hooks/verify.rs#L119) | 個別の判定が必要な診断向けに終了状態も返す。 |
| `run_verify_script` [L17](../../crates/codex-harness/src/hooks/verify.rs#L17) | 検査を起動し、終了・期限切れ・未設定と表示する末尾をまとめる。 |
| `drain` [L144](../../crates/codex-harness/src/hooks/verify.rs#L144) | 一つの出力を別スレッドで読み、区切って待ち行列に渡す。 |
| `collect` [L165](../../crates/codex-harness/src/hooks/verify.rs#L165) | 両方の出力を読み終えた後も残り時間内に本体の終了を確認する。 |
| `append` [L207](../../crates/codex-harness/src/hooks/verify.rs#L207) | 保持する末尾にバイト列を加え、上限を超えた部分を捨てる。 |
| `text` [L216](../../crates/codex-harness/src/hooks/verify.rs#L216) | 途中で切れた先頭行を避けて出力を文字列に戻す。 |
| `run` [L235](../../crates/codex-harness/src/hooks/verify.rs#L235) | 試験用。実行権のない一時スクリプトで Bash による再試行も確認する。 |

**原文**　[`verify.rs`](../../crates/codex-harness/src/hooks/verify.rs)

**関連**　[120 秒と 130 秒の違い](stop.md#runtime) · [失敗の出力と未設定の見分け方](stop.md#tails)

[この章の先頭へ](#chapter)

<a name="fn-policy-1"></a>

## ポリシーを読み込む処理

| 関数・メソッド | 何をするか |
| --- | --- |
| `default_true` [L22](../../crates/codex-harness/src/policy.rs#L22) | 設定項目がないときの真の値を返す。 |
| `default` [L33](../../crates/codex-harness/src/policy.rs#L33) | 続きの質問に対する補足を有効にする既定値を返す。 |
| `default` [L51](../../crates/codex-harness/src/policy.rs#L51) | 終了前点検と個別項目をすべて有効にする既定値を返す。 |
| `load` [L99](../../crates/codex-harness/src/policy.rs#L99) | 設定ルートのポリシーを読み込む。 |
| `parse_and_validate` [L106](../../crates/codex-harness/src/policy.rs#L106) | TOML をデータに変換し、検査してから返す。 |
| `validate` [L113](../../crates/codex-harness/src/policy.rs#L113) | 対応する版、数値の下限、パスのパターンと正規表現を確認する。 |
| `is_path_protected` [L152](../../crates/codex-harness/src/policy.rs#L152) | 一つのパスが保護対象か返す。 |
| `protected_path_matcher` [L156](../../crates/codex-harness/src/policy.rs#L156) | 繰り返し使える照合処理を用意。最後に一致した規則を採用する。 |
| `normalize_path_for_glob` [L180](../../crates/codex-harness/src/policy.rs#L180) | 空白や冒頭の相対表記を除き、パスの区切りをそろえる。 |
| `sample_policy_toml` [L193](../../crates/codex-harness/src/policy.rs#L193) | 試験用。正常な設定を文字列で用意する。 |

**原文**　[`policy.rs L8`](../../crates/codex-harness/src/policy.rs#L8)

**関連**　[設定ファイルが壊れていたら](hooks.md#policyfail) · [保護パスの 10 行](hooks.md#protect)

[この章の先頭へ](#chapter)

<a name="fn-safe"></a>

## 秘密の置換と端末への通知

| ファイルと定義名 | 何をするか |
| --- | --- |
| `redact.rs`<br>`builtin_redactors` [L6](../../crates/codex-harness/src/redact.rs#L6) | 認証ヘッダー、URL 引数、環境変数の置換規則を準備する。 |
| `redact.rs`<br>`redact_text` [L34](../../crates/codex-harness/src/redact.rs#L34) | 設定の規則と組み込み規則で、該当する値を伏せる。 |
| `redact.rs`<br>`find_secret_match` [L49](../../crates/codex-harness/src/redact.rs#L49) | 最初に一致した秘密の規則と、伏せた見本を返す。 |
| `redact.rs`<br>`mask_preview` [L62](../../crates/codex-harness/src/redact.rs#L62) | 最長 4 文字の先頭だけを残して元の値を隠す。 |
| `redact.rs`<br>`default_regexes` [L76](../../crates/codex-harness/src/redact.rs#L76) | 試験用。置換と検出に使う規則の一覧を用意する。 |
| `notify.rs`<br>`send_notification` [L9](../../crates/codex-harness/src/notify.rs#L9) | OS ごとに対応する手段を使って通知を試みる。 |
| `notify.rs`<br>`find_in_path` [L66](../../crates/codex-harness/src/notify.rs#L66) | PATH から通知用プログラムの候補を探す。 |
| `notify.rs`<br>`run_with_timeout` [L77](../../crates/codex-harness/src/notify.rs#L77) | 通知用プログラムの成功を確認し、期限を超えると終了処理を行う。 |

**原文**　[`redact.rs`](../../crates/codex-harness/src/redact.rs) · [`notify.rs`](../../crates/codex-harness/src/notify.rs)

**関連**　[何が伏せられ、何が残るか](telemetry.md#redact) · [承認を求める通知の意味](hooks.md#notify)

[この章の先頭へ](#chapter)

<a name="fn-telemetry-1"></a>

## イベント保存と集計

| 関数・メソッド | 何をするか |
| --- | --- |
| `append_event` [L88](../../crates/codex-harness/src/telemetry.rs#L88) | 記録を伏せ字処理し、月ごとのファイルへ 1 行を追記する。 |
| `outcome` [L182](../../crates/codex-harness/src/telemetry.rs#L182) | 現行と旧形式の情報を 5 種類の検査結果へ分類する。 |
| `summarize` [L239](../../crates/codex-harness/src/telemetry.rs#L239) | 指定期間の記録を読み、種類・決定・理由・検査結果を集計する。 |
| `cmd_summary` [L413](../../crates/codex-harness/src/telemetry.rs#L413) | 集計結果をテキストまたは JSON で表示し、終了値を返す。 |
| `extract_year_month` [L488](../../crates/codex-harness/src/telemetry.rs#L488) | 記録時刻から年と月を取り、必要なときは現在月を使う。 |
| `test_policy` [L507](../../crates/codex-harness/src/telemetry.rs#L507) | 試験用。イベントの保存と伏せ字を検査するための規則を返す。 |

**原文**　[`telemetry.rs`](../../crates/codex-harness/src/telemetry.rs)

**関連**　[一回の処理が残す 1 行](telemetry.md#log) · [集計結果の各項目](telemetry.md#summary)

[この章の先頭へ](#chapter)

<a name="fn-sync_config-1"></a>

## 設定の反映と保存

| 関数・メソッド | 何をするか |
| --- | --- |
| `merge_toml_tables` [L19](../../crates/codex-harness/src/sync_config.rs#L19) | 基準の項目を反映先へ再帰的に統合する。 |
| `check_base_applied` [L33](../../crates/codex-harness/src/sync_config.rs#L33) | 基準の項目がすべて反映先にも同じ値であるか確認する。 |
| `sync_config` [L60](../../crates/codex-harness/src/sync_config.rs#L60) | 両方の設定を解析し、差分とリンクを判断して必要なときだけ保存する。 |
| `extract_schema_line` [L135](../../crates/codex-harness/src/sync_config.rs#L135) | 基準の最初の空でない行からスキーマ指定を取り出す。 |
| `existing_regular_file_mode` [L144](../../crates/codex-harness/src/sync_config.rs#L144) | Unix で既存の通常ファイルから許可ビットを取得する。 |
| `existing_regular_file_mode` [L154](../../crates/codex-harness/src/sync_config.rs#L154) | Unix 以外では権限の引き継ぎ値を空にする。 |
| `write_atomic_regular_file` [L158](../../crates/codex-harness/src/sync_config.rs#L158) | 同じ親の一時ファイルへ書き、権限を整えてから名前を変更する。 |
| `cmd_sync_config` [L216](../../crates/codex-harness/src/sync_config.rs#L216) | 対象の既定値を補い、確認・表示・反映の結果を返す。 |
| `sample_base` [L280](../../crates/codex-harness/src/sync_config.rs#L280) | 試験用。統合元の設定例を用意する。 |

**原文**　[`sync_config.rs L5`](../../crates/codex-harness/src/sync_config.rs#L5)

**関連**　[設定同期で変わるもの](cli.md#sync) · [個人設定がリンクだった場合](cli.md#replacement)

[この章の先頭へ](#chapter)

<a name="fn-doctor-1"></a>

## 環境診断の処理

| 関数・メソッド | 何をするか |
| --- | --- |
| `run_doctor` [L30](../../crates/codex-harness/src/doctor.rs#L30) | 診断項目を順に組み立て、必須項目の成否で全体を判定する。 |
| `check_version` [L110](../../crates/codex-harness/src/doctor.rs#L110) | Codex と Git のバージョンを期限付きで問い合わせる。 |
| `check_symlink_health` [L134](../../crates/codex-harness/src/doctor.rs#L134) | 設定の直下と規則、役、スキルの下でリンク切れを探す。 |
| `check_symlink_entry` [L201](../../crates/codex-harness/src/doctor.rs#L201) | 一つの参照について、調査数と壊れたリンクの一覧を更新する。 |
| `check_config_not_symlink` [L213](../../crates/codex-harness/src/doctor.rs#L213) | 個人の設定が通常ファイルかを調べる。 |
| `check_installation` [L255](../../crates/codex-harness/src/doctor.rs#L255) | 導入方式とフックの登録先、重複を調べる。 |
| `check_rg_cli` [L290](../../crates/codex-harness/src/doctor.rs#L290) | 検索プログラム rg を PATH と同梱先で探す。 |
| `find_codex_bundled_rg` [L317](../../crates/codex-harness/src/doctor.rs#L317) | Codex の配置場所から同梱の rg の候補を組み立てる。 |
| `check_advisory_cli` [L337](../../crates/codex-harness/src/doctor.rs#L337) | 任意のコマンドの有無を参考情報として返す。 |
| `check_runtime_directory` [L374](../../crates/codex-harness/src/doctor.rs#L374) | プラグインで未作成の保存先は親で書き込みを試す。 |
| `check_private_dir` [L392](../../crates/codex-harness/src/doctor.rs#L392) | 状態と記録の保存先でリンク・権限とファイル作成・削除を確認する。 |
| `cmd_doctor` [L447](../../crates/codex-harness/src/doctor.rs#L447) | 診断結果を JSON または人向けの形式で表示する。 |

**原文**　[`doctor.rs`](../../crates/codex-harness/src/doctor.rs)

**関連**　[doctor で端末を点検する](cli.md#doctor)

[この章の先頭へ](#chapter)

<a name="fn-validate-1"></a>

## 静的検査と本体への照会

| 関数・メソッド | 何をするか |
| --- | --- |
| `validate_codex_home` [L29](../../crates/codex-harness/src/validate.rs#L29) | 検査項目を集め、参考項目を除いた成否を決める。 |
| `check_config_toml` [L63](../../crates/codex-harness/src/validate.rs#L63) | 主設定を選ぶ。なければ基準設定を使えるか調べる。 |
| `check_named_config_toml` [L73](../../crates/codex-harness/src/validate.rs#L73) | TOML の構文、旧プロファイル指定、役の設定参照先を確認する。 |
| `check_profile_configs` [L141](../../crates/codex-harness/src/validate.rs#L141) | 名前付きのプロファイルファイルを並べて構文を確認する。 |
| `check_agents_md` [L190](../../crates/codex-harness/src/validate.rs#L190) | 共通指示ファイルの読み取りとバイト数の上限を確認する。 |
| `check_policy` [L222](../../crates/codex-harness/src/validate.rs#L222) | ポリシーの読込結果を検査項目にする。 |
| `check_hooks_json` [L239](../../crates/codex-harness/src/validate.rs#L239) | フック定義を解析し、コマンドがあり実行先を解決できるか調べる。 |
| `collect_hook_commands` [L343](../../crates/codex-harness/src/validate.rs#L343) | イベントと入れ子からコマンドを収集する。 |
| `verify_command_executable` [L378](../../crates/codex-harness/src/validate.rs#L378) | 指令の先頭を取り出し、パスまたは PATH から実行先を解決する。 |
| `extract_first_token` [L398](../../crates/codex-harness/src/validate.rs#L398) | 引用符を考慮してコマンドの最初の語だけを切り出す。 |
| `expand_home_vars` [L412](../../crates/codex-harness/src/validate.rs#L412) | ホームを表す記法を端末上の場所に置き換える。 |
| `is_executable` [L435](../../crates/codex-harness/src/validate.rs#L435) | 実行できる通常ファイルかを確認する。 |
| `find_executable_in_path` [L452](../../crates/codex-harness/src/validate.rs#L452) | 指定名の実行ファイルを PATH から探す。 |
| `external_executable` [L467](../../crates/codex-harness/src/validate.rs#L467) | 端末の診断や Git 照会に作業対象内のプログラムを使わないよう場所を照合する。 |
| `check_agents_dir` [L478](../../crates/codex-harness/src/validate.rs#L478) | 役の定義を読み、説明と役別指示の有無を調べる。 |
| `check_skills_dir` [L576](../../crates/codex-harness/src/validate.rs#L576) | 対象のスキルディレクトリを列挙し、各手順書の冒頭を確認する。 |
| `parse_skill_frontmatter` [L655](../../crates/codex-harness/src/validate.rs#L655) | 開始・終了の記号に挟まれたメタデータから名前と説明を読む。 |
| `unquote_yaml_scalar` [L739](../../crates/codex-harness/src/validate.rs#L739) | 単一の値を囲む引用符を取り除く。 |
| `check_codex_cli_schema` [L749](../../crates/codex-harness/src/validate.rs#L749) | 厳格モードでは Codex の診断結果から設定解析と起動警告を確認する。 |
| `cmd_validate` [L815](../../crates/codex-harness/src/validate.rs#L815) | 検査結果と不合格を表示し、全体の終了値を返す。 |
| `write_valid_fixture` [L839](../../crates/codex-harness/src/validate.rs#L839) | 試験用。必要な設定や指示を備えた一時環境を作る。 |
| `make_executable_stub` [L907](../../crates/codex-harness/src/validate.rs#L907) | 試験用。実行できる代役のファイルを作る。 |

**原文**　[`validate.rs`](../../crates/codex-harness/src/validate.rs)

**関連**　[validate が確認するファイル](cli.md#validate) · [役・スキルと厳格検査](cli.md#strict)

[この章の先頭へ](#chapter)

<a name="fn-worktree-1"></a>

## Git 作業場所の処理

| 関数・メソッド | 何をするか |
| --- | --- |
| `sanitize_branch_slug` [L20](../../crates/codex-harness/src/worktree.rs#L20) | ブランチ名を検査し、フォルダー名用の表記に直す。 |
| `git_repo_root` [L43](../../crates/codex-harness/src/worktree.rs#L43) | 現在地を含む Git の最上位を求める。 |
| `local_branch_exists` [L59](../../crates/codex-harness/src/worktree.rs#L59) | ローカルのブランチがすでにあるか調べる。 |
| `create_worktree` [L71](../../crates/codex-harness/src/worktree.rs#L71) | 既存または新規のブランチで作業場所を追加し、指定時だけ Codex を起動する。 |
| `list_worktrees` [L161](../../crates/codex-harness/src/worktree.rs#L161) | Git の一覧から各作業先の状態と管理上の印を取り出す。 |
| `worktree_dirty_status` [L241](../../crates/codex-harness/src/worktree.rs#L241) | Git 状態出力の行数で変更の有無を推定する。取得失敗時の 0 に注意する。 |
| `is_branch_merged` [L260](../../crates/codex-harness/src/worktree.rs#L260) | 対象が主の HEAD または既定ブランチの祖先かを確認する。 |
| `clean_worktree` [L303](../../crates/codex-harness/src/worktree.rs#L303) | 対象を選び、主の作業場所、未保存、未統合を確認して除去処理を呼ぶ。 |
| `cmd_create` [L378](../../crates/codex-harness/src/worktree.rs#L378) | 追加の引数を渡し、作成場所と必要に応じて次の操作を案内する。 |
| `cmd_list` [L408](../../crates/codex-harness/src/worktree.rs#L408) | 一覧をテキストまたは JSON で出力する。 |
| `cmd_clean` [L453](../../crates/codex-harness/src/worktree.rs#L453) | 除去の結果を表示し、成否を終了値にする。 |
| `init_temp_repo` [L479](../../crates/codex-harness/src/worktree.rs#L479) | 試験用。一時リポジトリを初期化する。 |

**原文**　[`worktree.rs L3`](../../crates/codex-harness/src/worktree.rs#L3)

**関連**　[作業ツリーを追加するとき](cli.md#wtcreate) · [作業ツリー一覧の各項目](cli.md#wtlist) · [clean が削除するもの](cli.md#wtclean)

[この章の先頭へ](#chapter)

<a name="fn-testutils"></a>

## 結合試験の準備と観測

| ファイルと定義名 | 何をするか |
| --- | --- |
| `hooks_integration.rs`<br>`fixtures_dir` [L13](../../crates/codex-harness/tests/hooks_integration.rs#L13) | 試験用入力のディレクトリを求める。 |
| `hooks_integration.rs`<br>`load_fixture_with_cwd` [L21](../../crates/codex-harness/tests/hooks_integration.rs#L21) | 試験入力の作業場所を一時リポジトリへ差し替える。 |
| `hooks_integration.rs`<br>`write_default_policy` [L35](../../crates/codex-harness/tests/hooks_integration.rs#L35) | 試験の設定ルートに配布元の規則を置く。 |
| `hooks_integration.rs`<br>`init_git_repo` [L46](../../crates/codex-harness/tests/hooks_integration.rs#L46) | 指定ブランチの一時 Git リポジトリを用意する。 |
| `hooks_integration.rs`<br>`run_git_ok` [L60](../../crates/codex-harness/tests/hooks_integration.rs#L60) | Git 操作が成功したことを確認する。 |
| `hooks_integration.rs`<br>`install_verify_script` [L76](../../crates/codex-harness/tests/hooks_integration.rs#L76) | 試験用の検査スクリプトを用意する。 |
| `hooks_integration.rs`<br>`read_all_telemetry` [L87](../../crates/codex-harness/tests/hooks_integration.rs#L87) | 月別のイベント記録を読み出して検査に使う。 |
| `hooks_integration.rs`<br>`last_event` [L1138](../../crates/codex-harness/tests/hooks_integration.rs#L1138) | 直近のイベントを JSON として取り出す。 |
| `scaffold.rs`<br>`scaffold` [L9](../../crates/codex-harness/tests/scaffold.rs#L9) | 指定引数で初期化処理を起動し、試験用に結果を返す。 |

**原文**　[`hooks_integration.rs`](../../crates/codex-harness/tests/hooks_integration.rs) · [`scaffold.rs`](../../crates/codex-harness/tests/scaffold.rs)

**関連**　[結合試験　開始・送信・実行前](tests.md#tests27) · [試験の入力ファイル](tests.md#fixture1)

[この章の先頭へ](#chapter)

<a name="fn-tools"></a>

## シェルと Python の補助処理

| 関数名 | 役割 |
| --- | --- |
| `resolve_cargo` [L29](../../scripts/install.sh#L29) | PATH とホーム下からビルド用の Cargo を探す。 |
| `ensure_backup_dir` [L89](../../scripts/install.sh#L89) | 退避が必要になった最初の 1 回だけ保存先を作る。 |
| `link_item` [L97](../../scripts/install.sh#L97) | 同じ参照を再利用し、異なる既存項目を退避してリンクを作る。 |
| `resolve_link_abs` [L157](../../scripts/install.sh#L157) | リンクの相対参照を解決し、旧設定を指すか比較できるようにする。 |
| `copy_if_missing` [L57](../../codex/skills/project-init/scripts/scaffold.sh#L57) | 既存項目を維持し、足りないひな型のコピー、legacy の入口置換、実行権の付与を行う。 |
| `usage` [L4](../../templates/project-codex/.codex/verify.sh#L4) | 配布用の検査に誤った引数が来たとき、使い方を示し終了 2 を返す。 |
| `unconfigured` [L9](../../templates/project-codex/.codex/verify.sh#L9) | 配布用の検査が未設定であることを伝え、終了 78 を返す。 |
| `assert_decision` [L26](../../tests/rules_eval.sh#L26) | 実行方針の判定を期待値と比べ、合格数か失敗数に加える。 |
| `parse` [L16](../../codex/skills/engineering-theories/references/tools/build_index.py#L16) | 工程別 README の場面表から、理論名・場面・参照パスを索引へ加える。 |

**原文**　[`install.sh`](../../scripts/install.sh) · [`scaffold.sh`](../../codex/skills/project-init/scripts/scaffold.sh) · [`rules_eval.sh`](../../tests/rules_eval.sh)

[この章の先頭へ](#chapter)

---

[← テストと入力例](tests.md) · [目次](README.md) · [設計・開発の理論索引 →](theories.md)
