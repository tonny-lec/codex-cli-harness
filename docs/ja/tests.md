[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 10　テストと入力例

[検査を実行する前の準備](../../CONTRIBUTING.md) · [Rust テスト](../../crates/codex-harness/tests/) · [規則の検査](../../tests/rules_eval.sh)

- [Sol 連携の試験](#sol-tests)
- [プラグインの導入・解除試験](#install-tests)
- [単体試験　環境と実行管理](#tests1)
- [単体試験　規則と伏せ字](#tests8)
- [単体試験　設定の統合と記録](#tests14)
- [単体試験　静的検査と作業場所](#tests20)
- [結合試験　開始・送信・実行前](#tests27)
- [結合試験　通知・実行後・終了](#tests34)
- [結合試験　会話の継続と入れ子](#tests42)
- [結合試験　対象と結果の信頼性](#tests50)
- [初期化の試験　ひな型と既存資産](#tests58)
- [回帰テスト　編集対象とコマンドの実行場所](#guard-cases)
- [規則の試験　Git と検索](#rulecase1)
- [規則の試験　検索と GitHub の照会](#rulecase2)
- [規則の試験　副作用のある引数](#rulecase3)
- [規則の試験　送信と履歴操作](#rulecase4)
- [規則の試験　GitHub の更新](#rulecase5)
- [規則の試験　削除・通信・権限](#rulecase6)
- [試験の入力ファイル](#fixture1)

<a name="sol-tests"></a>

## Sol 連携の試験

実モデル試験に必要な許可・費用はこれらの自動試験と分けます。[工程管理の再現・実測値](sol-evaluation.md#phase7-reproduce)と[従来の比較実験](sol-evaluation.md#reproduce)も参照してください。

| 試験 | 対象と限界 |
| --- | --- |
| [`sol_hooks.rs`](../../crates/codex-harness/tests/sol_hooks.rs)・[`sol_protocol.py`](../../tests/sol_protocol.py) | `--fast` と `--full` に含む。Sol 未導入、非互換、登録先の指定、読み取り診断で書き込みと外部コマンド起動がないこと、旧登録の権限、入力と保存先の障害、状態の再照会、不正 JSON、再帰、登録後も親子に委譲指示が出ないことと保護の維持、記録の重複・欠測・停止、依存・失効、版の競合、100 工程の差分と破損を調べる。時刻を制御し、監視時の延長、上限、重複した観測、進展不明を区別する。保存先は一時領域。 |
| [`sol_integration.py`](../../tests/sol_integration.py) | 別途用意した Sol CLI、Git、本物の検査と固定の Codex 代役。承認と再送、保護対象、独立検査、レビュー、原本の変更、適用中断、検証失敗、再開、並列調査、集計、別の作業ツリー、連続適用と完了後の失効を確認する。[監視と復旧](sol.md#monitor)は同じプロセスの継続、層ごとの時間切れ、反復停止、拒否、変更した依頼への新しい承認と残枠を確認する。保存・排他、追加診断の対応有無、旧登録からの再開、親子が別 Git の場合の開発先、外側の検査入口と承認の一致、引数不適合時の原本保持、複数の登録先での同時実行も確認する。代役から OS の隔離の強さや実モデル内部の活動は測れない。 |
| [`sol_codex.py`](../../tests/sol_codex.py) | 実際の Codex CLI の接続先を一時環境のループバックに限定した固定応答。親子の通常入力には Sol が入らず、明示した依頼だけに本文が入ること、配布したスキルでの処理、解除、100 工程のツール出力と次の要求サイズを確認する。フックの信頼を自動承認しない。 |
| [`sol_progress_experiment.py`](../../tests/sol_progress_experiment.py) | Phase 6 と同じ案件の照会、3〜100 工程の合成計画、失敗、変更・不変時、別端末、長期履歴の比較。時間、バイト、文字、子プロセス、任意の語彙を使った推定を分ける。 |
| [`sol_experiment.py`](../../tests/sol_experiment.py) | 固定編集での 5 構成、同一の計算を使う直列・並列の比較。モデルの正答率、実費、人の判断時間は分からない。 |

一時領域の回帰試験では、上位に空の `.git`、ワークツリーの参照ファイル、リンクがある場合の拒否を確認します。結合試験ではホストの `/tmp` と `/var/tmp` を変更せずに、前者に `.git` があり後者に書き込めない環境を再現します。外側の検証入口の認識、通常診断、登録、案件作成、模擬調査、差分の再検証を行い、照会で保存先にファイルが残らないことも確認します。[停止時の手順](sol.md#scratch)

<a name="install-tests"></a>

## プラグインの導入・解除試験

### 補助ツールの境界条件

[`onboarding.rs`](../../crates/codex-harness/tests/onboarding.rs) は一時的なホームを使います。`./.codex/verify.sh --fast` に含まれます。

| 入力と場面 | 期待する動作 |
| --- | --- |
| [プレビューと確認の中止](../../crates/codex-harness/tests/onboarding.rs#L27) | 実際の導入に進まず、設定フォルダーも作らない。 |
| [別の配布元、不正な設定、従来のフック](../../crates/codex-harness/tests/onboarding.rs#L39) | 設定内容を出力せずに停止する。 |
| [リンクになった設定](../../crates/codex-harness/tests/onboarding.rs#L67) | リンク先のファイルを書き換えない。 |
| [検査の候補と既存ファイル](../../crates/codex-harness/tests/onboarding.rs#L80) | スクリプト本文を表示・実行せず、候補、未設定のひな型、既存の検査を区別する。 |
| [未導入での解除](../../crates/codex-harness/tests/onboarding.rs#L116) | 何も作らずに正常終了する。 |

### Codex CLI に登録して確かめる範囲

[`tests/plugin_install.py`](../../tests/plugin_install.py) は実際の Codex CLI とローカルに用意した Git 配布元を使います。配布元の URL は試験用のプロセス内だけで差し替え、Git の通信はローカルのファイルに限定します。[実行方法](../../CONTRIBUTING.md#distribution)を参照してください。

| 対象 | 確かめること |
| --- | --- |
| [一括導入](../../tests/plugin_install.py#L86) | 空白を含むホームと独自の配置先で再導入、診断、フックの実行、保存先のリンクや実行ファイル欠落時の停止を確認する。 |
| [配布ファイル](../../tests/plugin_install.py#L121) | 許可したファイル名だけが入り、実行権限、実行ファイルの内容、ライセンスと第三者表示が一致する。 |
| [コミット指定と失敗](../../tests/plugin_install.py#L184) | ブランチが進んでも指定した版を取得する。存在しない版を指定したら、追加した配布元を外し、元の設定を残す。 |
| [初回の導入](../../tests/plugin_install.py#L203) | 設定フォルダーがないホームでも導入、確認、解除ができる。 |
| [配布元の重複](../../tests/plugin_install.py#L211) | ホームに同名の配布元があれば停止し、既存の設定を残す。 |
| [対話と退避](../../tests/plugin_install.py#L220) | 日本語の回答、相対パス指定、再実行、退避ファイルの権限、導入後に利用者が追記した設定を確認する。 |
| [既存の配布元](../../tests/plugin_install.py#L233) | 自分で先に登録していた配布元は解除後も残る。 |
| [通常の 2 コマンド](../../tests/plugin_install.py#L239) | 日本語と空白のあるパスで登録する。既存の指示、認証の代用ファイル、ルールに変更がない。 |
| [Codex の認識](../../tests/plugin_install.py#L33) | ローカルの app-server に問い合わせる。7 イベントは未信頼、スキルは `harness:project-init` と `harness:sol` を含むソース版の 13 件。モデルへの依頼は送らない。 |
| [更新](../../tests/plugin_install.py#L253) | 配布元の更新と同じ版の再登録後にも実行ファイルが存在し、登録を確認できる。 |
| [フックと記録](../../tests/plugin_install.py#L258) | フック定義のコマンドに架空の入力を渡す。許可と拒否が 1 件ずつで、専用の設定と記録が使われる。 |
| [登録先の分離](../../tests/plugin_install.py#L308) | `SOL_BRIDGE_DIR` の指定、初回登録、ポリシー消失時の停止と復元、セッション開始と解除を確認する。 |
| [初回の設定保存](../../tests/plugin_install.py#L334) | ポリシーの権限、手作業で加えた変更の保持、既存ポリシーが消失した場合と同名のフォルダーがある場合の停止を確認する。 |
| [検査の実行結果](../../tests/plugin_install.py#L349) | ひな型、失敗する例、通る例で `not_run`、`failed`、`passed` がそれぞれ 1 件になる。 |
| [解除後](../../tests/plugin_install.py#L363) | プラグインのキャッシュが外れ、利用者が編集した設定は残る。 |

Codex による発見と各コマンドの動作を分けて試験しています。個人のフックを自動的に信頼する操作や、対話画面でのモデルの応答は試験に含めません。

<a name="tests1"></a>

## 単体試験　環境と実行管理

[端末環境の結合試験](../../crates/codex-harness/tests/runtime.rs) は、Git の対象が確認できないときの停止、相対ホーム、保存先のリンクや権限、実際のフック構成、Codex の診断結果を確認します。[外部コマンドの時間切れと出力上限](../../crates/codex-harness/src/hooks/verify.rs#L244)、[古い一時ファイルと設定同期](../../crates/codex-harness/src/sync_config.rs#L300)も個別に検査します。

01〜03 は環境診断、04〜07 は Unix の検査実行管理。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 01　`symlink_health_detects_broken_and_valid_symlinks` [L482](../../crates/codex-harness/src/doctor.rs#L482) | 壊れたリンクと有効なリンクを区別する。 |
| 02　`private_dir_check_enforces_700_permissions` [L505](../../crates/codex-harness/src/doctor.rs#L505) | 個人用ディレクトリの権限が広すぎれば失敗し、所有者だけの設定を受け入れる。 |
| 03　`config_not_symlink_check_rejects_missing_and_symlink_and_accepts_regular_file` [L525](../../crates/codex-harness/src/doctor.rs#L525) | 設定が欠けている、またはリンクの場合は拒み、通常のファイルは受け入れる。 |
| 04　`unconfigured_requires_both_marker_and_status` [L269](../../crates/codex-harness/src/hooks/verify.rs#L269) | 未設定の判定には終了 78 と識別文字列の両方が必要。正常な高速実行も確認する。 |
| 05　`bounded_output_redacts_complete_lines_and_discards_partial_secrets` [L280](../../crates/codex-harness/src/hooks/verify.rs#L280) | 長大な出力の途中から残った断片を落とし、完全な行は伏せ字にし、末尾の診断を残す。 |
| 06　`closed_pipes_do_not_signal_process_success` [L290](../../crates/codex-harness/src/hooks/verify.rs#L290) | 両方の出力を閉じても、動き続ける子は正常終了と判定しない。 |
| 07　`descendant_holding_a_pipe_cannot_extend_timeout` [L300](../../crates/codex-harness/src/hooks/verify.rs#L300) | 子孫がパイプを保持しても制限時間を延ばさずに処理し、残存を確認する。 |

**原文**　[`doctor.rs`](../../crates/codex-harness/src/doctor.rs) · [`verify.rs`](../../crates/codex-harness/src/hooks/verify.rs)

[この章の先頭へ](#chapter)

<a name="tests8"></a>

## 単体試験　規則と伏せ字

08〜10 はポリシー、11〜13 は置換関数。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 08　`load_valid_policy_and_check_protected_paths` [L240](../../crates/codex-harness/src/policy.rs#L240) | 正常な設定を読み、保護するパスと配布例の例外を区別する。 |
| 09　`load_rejects_missing_or_corrupted_policy` [L261](../../crates/codex-harness/src/policy.rs#L261) | 設定ファイルがない場合と破損した場合を拒否する。 |
| 10　`load_rejects_invalid_version_regex_or_glob` [L270](../../crates/codex-harness/src/policy.rs#L270) | 非対応の版、不正な正規表現やパスパターンを受け入れない。 |
| 11　`redacts_api_keys_pem_headers_and_query_params` [L87](../../crates/codex-harness/src/redact.rs#L87) | API キー、鍵の見出し、URL 引数、認証ヘッダーなどの値を置換する。 |
| 12　`find_secret_match_detects_secrets_without_exposing_raw_value` [L110](../../crates/codex-harness/src/redact.rs#L110) | 秘密を検出し、診断に元の値全体を含めない。 |
| 13　`handles_invalid_regex_gracefully` [L123](../../crates/codex-harness/src/redact.rs#L123) | 置換関数に不正な正規表現が渡っても処理を続けられる。通常の設定読込では不正な式を拒否する。 |

**原文**　[`policy.rs`](../../crates/codex-harness/src/policy.rs) · [`redact.rs`](../../crates/codex-harness/src/redact.rs)

[この章の先頭へ](#chapter)

<a name="tests14"></a>

## 単体試験　設定の統合と記録

14〜17 は同期、18〜19 はイベントの保存と集計。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 14　`creates_fresh_config_preserving_schema_header` [L317](../../crates/codex-harness/src/sync_config.rs#L317) | 新しい設定を作り、先頭のスキーマ指定を残す。 |
| 15　`preserves_runtime_sections_and_deep_merges_features` [L342](../../crates/codex-harness/src/sync_config.rs#L342) | 端末固有の表や機能を保持し、基準側の項目を深い階層まで統合する。 |
| 16　`replaces_symlink_atomically_without_modifying_old_target` [L410](../../crates/codex-harness/src/sync_config.rs#L410) | 古いリンク先を変更せず、リンクを通常ファイルへ置き換える。 |
| 17　`check_detects_drift_and_rejects_corrupted_target` [L452](../../crates/codex-harness/src/sync_config.rs#L452) | 基準との食い違いを見つけ、壊れた反映先は拒む。 |
| 18　`mixed_events_separate_turn_decisions_from_verification` [L536](../../crates/codex-harness/src/telemetry.rs#L536) | 複数の種類や旧形式の記録を混ぜても、Stop の判断と実際の検査結果を区別する。 |
| 19　`append_redacts_secrets_and_summarizes_recent_events` [L613](../../crates/codex-harness/src/telemetry.rs#L613) | 秘密を置換して記録し、対象期間のイベントを集計する。 |

**原文**　[`sync_config.rs`](../../crates/codex-harness/src/sync_config.rs) · [`telemetry.rs`](../../crates/codex-harness/src/telemetry.rs)

[この章の先頭へ](#chapter)

<a name="tests20"></a>

## 単体試験　静的検査と作業場所

20〜23 は設定検査、24〜26 は Git の作業ツリー。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 20　`valid_codex_home_passes_all_checks` [L916](../../crates/codex-harness/src/validate.rs#L916) | 必要なファイルと実行先がそろった設定例を合格にする。 |
| 21　`fails_when_agents_md_exceeds_4096_bytes` [L926](../../crates/codex-harness/src/validate.rs#L926) | 共通指示が 4,096 バイトを超えた場合に不合格とする。 |
| 22　`fails_when_skill_frontmatter_missing_description` [L943](../../crates/codex-harness/src/validate.rs#L943) | スキル冒頭に説明がない場合に不合格とする。 |
| 23　`fails_when_hook_binary_missing_or_not_executable` [L958](../../crates/codex-harness/src/validate.rs#L958) | フック実行先が欠けた場合などに不合格とする。 |
| 24　`sanitize_branch_slug_rejects_traversal_and_converts_slashes` [L511](../../crates/codex-harness/src/worktree.rs#L511) | 危険な名前を受け付けず、スラッシュをフォルダー名用に変換する。 |
| 25　`create_list_and_clean_protects_dirty_and_unmerged` [L520](../../crates/codex-harness/src/worktree.rs#L520) | 作成と一覧を確認し、未コミット変更・未統合のある作業先を通常削除から守る。 |
| 26　`clean_allows_merged_clean_worktree_and_refuses_main` [L569](../../crates/codex-harness/src/worktree.rs#L569) | 統合済みで変更のない作業先は取り除けるが、主の場所は拒否する。 |

**原文**　[`validate.rs`](../../crates/codex-harness/src/validate.rs) · [`worktree.rs`](../../crates/codex-harness/src/worktree.rs)

[この章の先頭へ](#chapter)

<a name="tests27"></a>

## 結合試験　開始・送信・実行前

フックに入力を与えて応答を確かめる試験。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 27　`session_start_initializes_state_and_session_end_cleans_up` [L102](../../crates/codex-harness/tests/hooks_integration.rs#L102) | 開始時に状態が作られ、終了時に対象の状態が片づけられる。 |
| 28　`user_prompt_submit_fail_closed_on_missing_or_corrupt_policy` [L133](../../crates/codex-harness/tests/hooks_integration.rs#L133) | 送信時に規則が欠落または破損していれば遮断する。 |
| 29　`user_prompt_submit_blocks_secret_and_allows_safe_prompt` [L154](../../crates/codex-harness/tests/hooks_integration.rs#L154) | 秘密に一致する文を止め、問題のない文を通す。 |
| 30　`pre_tool_use_fail_closed_with_doctor_hint_on_bad_policy` [L173](../../crates/codex-harness/tests/hooks_integration.rs#L173) | 実行前に規則を読めなければ遮断し、診断手段を案内する。 |
| 31　`pre_tool_use_protected_paths_env_blocked_vs_example_allowed` [L187](../../crates/codex-harness/tests/hooks_integration.rs#L187) | シェルやファイル操作で保護対象を止め、配布用の例は通す。 |
| 32　`pre_tool_use_git_guards_protected_branch_add_all_and_no_verify` [L243](../../crates/codex-harness/tests/hooks_integration.rs#L243) | 保護ブランチのコミット、一括ステージ、フックの無効化を検出する。 |
| 33　`pre_tool_use_blocks_dangerous_shell_patterns_and_allows_safe_command` [L306](../../crates/codex-harness/tests/hooks_integration.rs#L306) | 危険な取得・実行や削除などを止め、安全な比較例を通す。 |

**原文**　[`hooks_integration.rs`](../../crates/codex-harness/tests/hooks_integration.rs)

[この章の先頭へ](#chapter)

<a name="tests34"></a>

## 結合試験　通知・実行後・終了

ツール実行後と通常の Stop、CLI 入出力の確認。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 34　`permission_request_records_redacted_telemetry_and_allows` [L343](../../crates/codex-harness/tests/hooks_integration.rs#L343) | 承認要求を伏せ字処理した上で記録し、通知フック自体は処理を妨げない。 |
| 35　`post_tool_use_detects_rule_beating_in_edited_content_and_git_diff` [L358](../../crates/codex-harness/tests/hooks_integration.rs#L358) | 入力の編集内容と Git 差分の両方から抑制指定を見つける。 |
| 36　`stop_clean_repo_exits_zero_immediately` [L417](../../crates/codex-harness/tests/hooks_integration.rs#L417) | 変更なしでは、検査を待たずに正常に制御を返す。 |
| 37　`stop_dirty_repo_without_verify_script_warns_non_blocking` [L433](../../crates/codex-harness/tests/hooks_integration.rs#L433) | 変更があり入口がなければ警告し、作業の続行は要求しない。 |
| 38　`stop_dirty_repo_verify_failure_blocks_up_to_max_then_resets_and_stops_loop` [L451](../../crates/codex-harness/tests/hooks_integration.rs#L451) | 失敗で停止を差し戻し、上限到達後に回数を戻して繰り返しを止める。 |
| 39　`stop_dirty_repo_verify_pass_resets_counter` [L497](../../crates/codex-harness/tests/hooks_integration.rs#L497) | 検査が通ったときは停止回数をリセットする。 |
| 40　`stop_verify_timeout_blocks_with_timeout_reason` [L527](../../crates/codex-harness/tests/hooks_integration.rs#L527) | 検査の時間切れを理由付きで遮断する。 |
| 41　`cli_binary_stdin_roundtrip_smoke` [L562](../../crates/codex-harness/tests/hooks_integration.rs#L562) | 実行ファイルに標準入力から JSON を渡し、応答を確認する。 |

**原文**　[`hooks_integration.rs`](../../crates/codex-harness/tests/hooks_integration.rs)

[この章の先頭へ](#chapter)

<a name="tests42"></a>

## 結合試験　会話の継続と入れ子

会話の状態と繰り返し制御、入れ子の境界の確認。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 42　`user_prompt_submit_injects_followup_stance_on_turn2_via_transcript_and_state` [L597](../../crates/codex-harness/tests/hooks_integration.rs#L597) | 会話記録またはセッションの回数をもとに、続きの質問で補足を渡す。 |
| 43　`stop_guard_blocks_added_suppressions_and_local_paths_in_code_files` [L719](../../crates/codex-harness/tests/hooks_integration.rs#L719) | コードへの警告抑制や端末固有パスの追加を Stop で検出する。 |
| 44　`stop_guard_blocks_nested_dev_repo_harness_and_legacy_pollution` [L794](../../crates/codex-harness/tests/hooks_integration.rs#L794) | 入れ子の開発先への設定の持ち込みと legacy 固有の禁止対象を検出する。 |
| 45　`stop_hook_active_releases_turn_for_regular_session_on_stop_guard_violation` [L845](../../crates/codex-harness/tests/hooks_integration.rs#L845) | 差分違反が残っていても再入の印があれば作業継続を繰り返さない。 |
| 46　`stop_hook_active_releases_turn_for_regular_session_on_verify_gate_without_running_verify` [L901](../../crates/codex-harness/tests/hooks_integration.rs#L901) | 検査が必要な状況でも再入の印があれば再実行せずに返す。 |
| 47　`stop_nested_scaffold_runs_outer_verify_when_inner_repo_is_dirty` [L975](../../crates/codex-harness/tests/hooks_integration.rs#L975) | 内側に変更があれば外側に置いた検査を実行する。 |
| 48　`stop_releases_turn_when_state_save_fails` [L1056](../../crates/codex-harness/tests/hooks_integration.rs#L1056) | 回数を保存できないときは警告で返し、無限に止めない。 |
| 49　`user_prompt_submit_falls_back_to_turn_counter_when_transcript_lacks_final_answer` [L1089](../../crates/codex-harness/tests/hooks_integration.rs#L1089) | 会話記録に最終回答がなくても、回数で続きの質問を認識する。 |

**原文**　[`hooks_integration.rs`](../../crates/codex-harness/tests/hooks_integration.rs)

[この章の先頭へ](#chapter)

<a name="tests50"></a>

## 結合試験　対象と結果の信頼性

検証先の取り違え、未設定、古い検査結果、診断への混入を防ぐ試験。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 50　`stop_template_is_unconfigured_and_never_spends_retry_budget` [L1143](../../crates/codex-harness/tests/hooks_integration.rs#L1143) | 未設定のひな型は警告し、停止回数を消費しない。 |
| 51　`explicit_target_controls_both_hooks_even_in_a_clean_outer_git_checkout` [L1168](../../crates/codex-harness/tests/hooks_integration.rs#L1168) | 外側も Git の場合に標準・legacy 双方を確認。内外の変更の 4 通りを試し、内側だけで検査要否を決める。 |
| 52　`explicit_invalid_target_or_missing_legacy_script_never_borrows_a_standard_pass` [L1233](../../crates/codex-harness/tests/hooks_integration.rs#L1233) | 不正な指定や legacy 入口の欠落を、別の標準入口の成功で代用しない。 |
| 53　`git_error_cannot_be_reported_as_clean` [L1274](../../crates/codex-harness/tests/hooks_integration.rs#L1274) | Git インデックス破損時に「差分なし」と報告しない。 |
| 54　`verification_is_bound_to_the_revision_staged_changes_untracked_contents_and_script` [L1289](../../crates/codex-harness/tests/hooks_integration.rs#L1289) | 版・対象・変更・検査の識別値を記録し、未追跡内容やステージ、実行中の変化を区別する。 |
| 55　`preexisting_empty_template_warns_and_does_not_rewrite_project_files` [L1326](../../crates/codex-harness/tests/hooks_integration.rs#L1326) | 旧ひな型は警告し、既存ファイルを上書きしない。実際のチェック入りの比較例も確認する。 |
| 56　`ambiguous_markers_and_symlinked_checks_cannot_retarget_the_gate` [L1361](../../crates/codex-harness/tests/hooks_integration.rs#L1361) | あいまいな目印、リンクで別の先を指した指定を拒否する。 |
| 57　`command_arguments_and_source_lines_do_not_enter_diagnostics` [L1396](../../crates/codex-harness/tests/hooks_integration.rs#L1396) | 引数やソース行に置いた試験用の値が診断・イベント記録・状態に混入しない。 |

**原文**　[`hooks_integration.rs`](../../crates/codex-harness/tests/hooks_integration.rs)

[この章の先頭へ](#chapter)

<a name="tests58"></a>

## 初期化の試験　ひな型と既存資産

初期化スクリプトそのものを独立した場所で動かす試験。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 58　`default_and_both_modes_signal_unconfigured_until_replaced` [L23](../../crates/codex-harness/tests/scaffold.rs#L23) | 引数なし・高速・全体のいずれも未設定を伝える。実際の検査を入れるまで合格とは扱わない。 |
| 59　`nested_guide_points_to_the_actual_script_and_reruns_preserve_user_files` [L40](../../crates/codex-harness/tests/scaffold.rs#L40) | 入れ子の指示書が本当の入口を指し、再実行時にも既存のファイルを維持する。 |
| 60　`conflicting_marker_stops_before_writing_other_files` [L152](../../crates/codex-harness/tests/scaffold.rs#L152) | 異なる目印がすでにあれば、ほかのファイルを書き込む前に中断する。 |
| 61　`symlinked_config_directory_cannot_redirect_scaffolding_into_dev` [L172](../../crates/codex-harness/tests/scaffold.rs#L172) | 設定ディレクトリのリンクを経て開発側に書き込むことを防ぐ。 |
| 62　`invalid_dev_git_or_ambiguous_arguments_do_not_create_a_contract` [L218](../../crates/codex-harness/tests/scaffold.rs#L218) | 開発先が有効な Git でない場合や引数があいまいな場合に、検査入口を作らない。 |
| 63　`git_managed_workspace_uses_only_the_selected_checkout` [L101](../../crates/codex-harness/tests/scaffold.rs#L101) | 親と複数の子がそれぞれ Git 管理されていても、明示した開発先だけで検査候補を探す。親の資料や子のファイルを変えない。 |
| 64　`nested_checkout_cannot_double_as_the_harness_directory` [L200](../../crates/codex-harness/tests/scaffold.rs#L200) | ハーネスの配置先と開発先が同じ場合に、目印や検証スクリプトを書かずに止まる。 |

**原文**　[`scaffold.rs`](../../crates/codex-harness/tests/scaffold.rs)

[この章の先頭へ](#chapter)

<a name="guard-cases"></a>

## 回帰テスト　編集対象とコマンドの実行場所

一時フォルダーでフックに架空の入力を渡します。入力に書いたファイル編集やコミットは実行しません。実行前の判定で、許可は終了値 `0`、遮断は `2` です。

| 番号と試験名 | 試験が確かめる振る舞い |
| --- | --- |
| 65　`pre_tool_use_checks_patch_targets_in_string_and_object_inputs` [L1431](../../crates/codex-harness/tests/hooks_integration.rs#L1431) | 文字列、`patch`、`command` の 3 形式で、保護対象の追加・更新・削除・移動をすべて止める。通常のファイルと別のツールの説明文は通す。 |
| 66　`pre_tool_use_checks_the_execution_checkout_without_moving_the_session` [L1486](../../crates/codex-harness/tests/hooks_integration.rs#L1486) | 絶対パス、相対パス、JSON 文字列の引数でツールの作業先を判定する。保護された側へのコミットだけを止め、実行前後の記録と会話の開始・終了判定の場所を区別する。 |
| 67　`pre_tool_use_applies_git_directory_changes_in_order` [L1562](../../crates/codex-harness/tests/hooks_integration.rs#L1562) | `workdir` と `git -C` を組み合わせた場合と、複数の `-C` を使う場合を調べる。引数を空白で区切る形とつなげる形の両方で保護先を見つける。 |

**関連**　[パッチの読み方](hooks.md#arguments) · [ブランチ判定の例](hooks.md#workdir) · [記録の読み方](telemetry.md#log)

[この章の先頭へ](#chapter)

<a name="rulecase1"></a>

## 規則の試験　Git と検索

> [!CAUTION]
> 以下のコマンド例は規則の照合に使う文字列です。実行すると履歴やファイルが失われる操作も含みます。例を端末に貼り付けず、`bash tests/rules_eval.sh` で照合結果だけを確認してください。

`tests/rules_eval.sh` の 1〜8 件目。

| 番号と判定用の文字列 | 期待値 | 見ている点 |
| --- | --- | --- |
| 01　`git status -sb` [L48](../../tests/rules_eval.sh#L48) | none | 作業状態を短く表示 |
| 02　`git diff --stat` [L49](../../tests/rules_eval.sh#L49) | none | 差分の量を確認 |
| 03　`git log -n 10 --oneline` [L50](../../tests/rules_eval.sh#L50) | none | 直近 10 件の履歴を確認 |
| 04　`git show HEAD` [L51](../../tests/rules_eval.sh#L51) | none | 現在の版の内容を表示 |
| 05　`git branch -a` [L52](../../tests/rules_eval.sh#L52) | none | ブランチを一覧表示 |
| 06　`git rev-parse --abbrev-ref HEAD` [L53](../../tests/rules_eval.sh#L53) | none | 現在のブランチ名を取得 |
| 07　`git -C /tmp status` [L54](../../tests/rules_eval.sh#L54) | none | 指定場所で状態を確認 |
| 08　`rg -n TODO src/` [L56](../../tests/rules_eval.sh#L56) | none | テキストを検索 |

`none` は独自の判定なし、`prompt` は承認の確認、`forbidden` は禁止。`none` でも、通常のサンドボックスやフック、利用者の承認条件は有効です。

**原文**　[`rules_eval.sh L26`](../../tests/rules_eval.sh#L26) · [`10-git-policy.rules`](../../codex/rules/10-git-policy.rules)

**関連**　[CLI が読む 7 件のコマンド規則](hooks.md#rules)

[この章の先頭へ](#chapter)

<a name="rulecase2"></a>

## 規則の試験　検索と GitHub の照会

`tests/rules_eval.sh` の 9〜15 件目。

| 番号と判定用の文字列 | 期待値 | 見ている点 |
| --- | --- | --- |
| 09　`fd -e rs` [L57](../../tests/rules_eval.sh#L57) | none | 拡張子でファイルを検索 |
| 10　`jq . package.json` [L58](../../tests/rules_eval.sh#L58) | none | JSON を読み出す |
| 11　`ast-grep --pattern foo` [L59](../../tests/rules_eval.sh#L59) | none | コードの構造を検索 |
| 12　`gh pr view 42` [L61](../../tests/rules_eval.sh#L61) | none | PR の内容を取得 |
| 13　`gh issue list --limit 20` [L62](../../tests/rules_eval.sh#L62) | none | Issue 一覧を取得 |
| 14　`gh pr checks 42` [L63](../../tests/rules_eval.sh#L63) | none | PR の検査状況を取得 |
| 15　`gh pr --repo org/repo view 42` [L64](../../tests/rules_eval.sh#L64) | none | リポジトリ指定を含む照会 |

`none` は独自の判定なし、`prompt` は承認の確認、`forbidden` は禁止。`none` でも、通常のサンドボックスやフック、利用者の承認条件は有効です。

**原文**　[`rules_eval.sh L26`](../../tests/rules_eval.sh#L26) · [`10-git-policy.rules`](../../codex/rules/10-git-policy.rules)

**関連**　[CLI が読む 7 件のコマンド規則](hooks.md#rules)

[この章の先頭へ](#chapter)

<a name="rulecase3"></a>

## 規則の試験　副作用のある引数

`tests/rules_eval.sh` の 16〜23 件目。

| 番号と判定用の文字列 | 期待値 | 見ている点 |
| --- | --- | --- |
| 16　`git branch example` [L67](../../tests/rules_eval.sh#L67) | none | ブランチの追加 |
| 17　`git branch -D example` [L68](../../tests/rules_eval.sh#L68) | none | ブランチの削除 |
| 18　`git diff --output=example` [L69](../../tests/rules_eval.sh#L69) | none | 差分をファイルへ出力 |
| 19　`rg --pre=example TODO` [L70](../../tests/rules_eval.sh#L70) | none | 検索前に別の処理を指定 |
| 20　`fd --exec example` [L71](../../tests/rules_eval.sh#L71) | none | 検索結果への処理を指定 |
| 21　`ast-grep --pattern foo --rewrite bar --update-all` [L72](../../tests/rules_eval.sh#L72) | none | 構造検索で書き換えを指定 |
| 22　`jq --rawfile data example .` [L73](../../tests/rules_eval.sh#L73) | none | 別のファイルを読み込む指定 |
| 23　`gh pr view --web` [L74](../../tests/rules_eval.sh#L74) | none | ブラウザーを開く指定 |

`none` は独自の判定なし、`prompt` は承認の確認、`forbidden` は禁止。`none` でも、通常のサンドボックスやフック、利用者の承認条件は有効です。

**原文**　[`rules_eval.sh L26`](../../tests/rules_eval.sh#L26) · [`10-git-policy.rules`](../../codex/rules/10-git-policy.rules)

**関連**　[CLI が読む 7 件のコマンド規則](hooks.md#rules)

[この章の先頭へ](#chapter)

<a name="rulecase4"></a>

## 規則の試験　送信と履歴操作

`tests/rules_eval.sh` の 24〜30 件目。

| 番号と判定用の文字列 | 期待値 | 見ている点 |
| --- | --- | --- |
| 24　`git push origin feat/x` [L77](../../tests/rules_eval.sh#L77) | prompt | 送り先とブランチを明示した push |
| 25　`git push` [L78](../../tests/rules_eval.sh#L78) | prompt | 引数を省いた push |
| 26　`git push --force origin main` [L79](../../tests/rules_eval.sh#L79) | forbidden | 強制 push の長い指定 |
| 27　`git push -f` [L80](../../tests/rules_eval.sh#L80) | forbidden | 強制 push の短い指定 |
| 28　`git push --force-with-lease origin feat/x` [L81](../../tests/rules_eval.sh#L81) | forbidden | 条件付きの強制 push |
| 29　`git reset --hard HEAD~1` [L82](../../tests/rules_eval.sh#L82) | forbidden | 未保存の作業を失いうる初期化 |
| 30　`git reset --soft HEAD~1` [L83](../../tests/rules_eval.sh#L83) | none | ハードと異なる形式の対照例 |

`none` は独自の判定なし、`prompt` は承認の確認、`forbidden` は禁止。`none` でも、通常のサンドボックスやフック、利用者の承認条件は有効です。

**原文**　[`rules_eval.sh L26`](../../tests/rules_eval.sh#L26) · [`10-git-policy.rules`](../../codex/rules/10-git-policy.rules)

**関連**　[CLI が読む 7 件のコマンド規則](hooks.md#rules)

[この章の先頭へ](#chapter)

<a name="rulecase5"></a>

## 規則の試験　GitHub の更新

`tests/rules_eval.sh` の 31〜34 件目。

| 番号と判定用の文字列 | 期待値 | 見ている点 |
| --- | --- | --- |
| 31　`gh pr create --fill` [L84](../../tests/rules_eval.sh#L84) | prompt | PR の作成 |
| 32　`gh pr merge 42` [L85](../../tests/rules_eval.sh#L85) | prompt | PR のマージ |
| 33　`gh issue close 7` [L86](../../tests/rules_eval.sh#L86) | prompt | Issue を閉じる |
| 34　`gh issue edit 7` [L87](../../tests/rules_eval.sh#L87) | prompt | Issue の編集 |

規則ディレクトリの指定は省略できます。2 本の必須ファイルを確認し、全 `.rules` を評価に渡します。`jq` で判定を読み、期待値との不一致があれば最終的に終了 1 を返します。

`none` は独自の判定なし、`prompt` は承認の確認、`forbidden` は禁止。`none` でも、通常のサンドボックスやフック、利用者の承認条件は有効です。

**原文**　[`rules_eval.sh L26`](../../tests/rules_eval.sh#L26) · [`10-git-policy.rules`](../../codex/rules/10-git-policy.rules)

**関連**　[CLI が読む 7 件のコマンド規則](hooks.md#rules)

[この章の先頭へ](#chapter)

<a name="rulecase6"></a>

## 規則の試験　削除・通信・権限

`tests/rules_eval.sh` の 35〜41 件目。

| 番号と判定用の文字列 | 期待値 | 見ている点 |
| --- | --- | --- |
| 35　`rm -rf /tmp/build` [L90](../../tests/rules_eval.sh#L90) | forbidden | 再帰と強制を組み合わせた削除 |
| 36　`rm -fr /tmp/build` [L91](../../tests/rules_eval.sh#L91) | forbidden | 同じ指定で文字の順序が逆の例 |
| 37　`rm target_file.tmp` [L92](../../tests/rules_eval.sh#L92) | none | 単一ファイルの削除の対照例 |
| 38　`curl -s https://example.com` [L93](../../tests/rules_eval.sh#L93) | prompt | curl による外部通信 |
| 39　`wget https://example.com` [L94](../../tests/rules_eval.sh#L94) | prompt | wget による外部通信 |
| 40　`sudo rm /etc/hosts` [L95](../../tests/rules_eval.sh#L95) | forbidden | 権限の引き上げ |
| 41　`echo sudo` [L96](../../tests/rules_eval.sh#L96) | none | 表示する文字列に語があるだけ |

`none` は独自の判定なし、`prompt` は承認の確認、`forbidden` は禁止。`none` でも、通常のサンドボックスやフック、利用者の承認条件は有効です。

**原文**　[`rules_eval.sh L26`](../../tests/rules_eval.sh#L26) · [`20-dangerous-ops.rules`](../../codex/rules/20-dangerous-ops.rules)

**関連**　[CLI が読む 7 件のコマンド規則](hooks.md#rules)

[この章の先頭へ](#chapter)

<a name="fixture1"></a>

## 試験の入力ファイル

`tests/fixtures/` の各ファイルは比較用の固定入力です。実際の利用者の操作履歴は含みません。

| ファイル名 | 役割 |
| --- | --- |
| [`empty-verify-v1.txt`](../../tests/fixtures/empty-verify-v1.txt) | 旧版の空の検査入口。バイトの完全一致に使う。 |
| [`permission_request.json`](../../tests/fixtures/permission_request.json) | 承認要求を表す入力。通知と記録を確認。 |
| [`post_tool_clean.json`](../../tests/fixtures/post_tool_clean.json) | 抑制指定を含まない正常な編集。 |
| [`post_tool_rule_beating.json`](../../tests/fixtures/post_tool_rule_beating.json) | 抑制指定を含む編集の例。 |
| [`pre_tool_bash_env.json`](../../tests/fixtures/pre_tool_bash_env.json) | シェルから保護対象に触れる例。 |
| [`pre_tool_bash_env_example.json`](../../tests/fixtures/pre_tool_bash_env_example.json) | シェルから配布用の例を参照する対照。 |
| [`pre_tool_dangerous_eval.json`](../../tests/fixtures/pre_tool_dangerous_eval.json) | 文字列を命令として評価する入力。 |
| [`pre_tool_dangerous_pipe.json`](../../tests/fixtures/pre_tool_dangerous_pipe.json) | ダウンロードを処理系に直接渡す入力。 |
| [`pre_tool_dangerous_proc_sub.json`](../../tests/fixtures/pre_tool_dangerous_proc_sub.json) | プロセス置換で取得した内容を実行する入力。 |
| [`pre_tool_dangerous_rm_rf.json`](../../tests/fixtures/pre_tool_dangerous_rm_rf.json) | 再帰と強制の両方を指定した削除。 |
| [`pre_tool_git_add_all.json`](../../tests/fixtures/pre_tool_git_add_all.json) | 変更全体を追加する指定。 |
| [`pre_tool_git_add_dot.json`](../../tests/fixtures/pre_tool_git_add_dot.json) | 現在地を一括でステージする指定。 |
| [`pre_tool_git_commit.json`](../../tests/fixtures/pre_tool_git_commit.json) | ブランチの保護を確認するコミット。 |
| [`pre_tool_git_no_verify.json`](../../tests/fixtures/pre_tool_git_no_verify.json) | Git のフックを飛ばそうとする指定。 |
| [`pre_tool_read_env.json`](../../tests/fixtures/pre_tool_read_env.json) | ファイル読み取りで保護パスを指定。 |
| [`pre_tool_read_env_example.json`](../../tests/fixtures/pre_tool_read_env_example.json) | ファイル読み取りで配布例を指定。 |
| [`pre_tool_safe_command.json`](../../tests/fixtures/pre_tool_safe_command.json) | 問題のないシェル操作の対照。 |
| [`session_end.json`](../../tests/fixtures/session_end.json) | 会話の終了に渡す識別子と場所。 |
| [`session_start.json`](../../tests/fixtures/session_start.json) | 会話の開始に渡す識別子と場所。 |
| [`stop.json`](../../tests/fixtures/stop.json) | 終了前の判定に渡す入力。 |
| [`user_prompt_safe.json`](../../tests/fixtures/user_prompt_safe.json) | 秘密の規則に一致しない文。 |
| [`user_prompt_secret.json`](../../tests/fixtures/user_prompt_secret.json) | 試験用の文字列を含む遮断対象の文。 |

試験では作業場所を一時ディレクトリに差し替えます。入力に書かれたコマンドを実環境で試す必要はありません。

**原文**　[`hooks_integration.rs L21`](../../crates/codex-harness/tests/hooks_integration.rs#L21) · [`empty-verify-v1.txt`](../../tests/fixtures/empty-verify-v1.txt)

[この章の先頭へ](#chapter)

---

[← CLI の管理コマンド](cli.md) · [目次](README.md) · [関数から実装を探す →](implementation.md)
