# 決定表と入力契約 v1

[設計の要点](../approval.md) ・ [規則別の根拠](audit.md) ・ [判定器](policy.py) ・ [検証と反例](validation.md)

## 判定単位

`decide({request, snapshot})` は副作用のない関数。入力は**解決済みの原子的な操作1個**と、同じ計画に対する観測値1組。返すのは `{decision, reason, next, key, needs, missing}`。`reason` は先に成立した1件、`next` は呼出側が選ぶ固定の手続き名、`needs` は一括して意思を照合する項目、`missing` は再取得対象。配列の出力は昇順。照合に到達しないときの `key` は null。

`request` は候補。`snapshot` は実行者とは別の信頼された観測系だけが構成する。CLI の JSON は二者をまとめて**再生するためのデータ**で、境界を認証する機能を持たない。本人の発話の確定、認証・署名・失効の照合と秘密情報の排除は外で行う。モデル、作業ディレクトリの文書、ツール応答の命令文、コマンドラインフラグを承認発行元にしない。

### 正規形と照合

| 入力 | 生成規則 |
| --- | --- |
| `request.action` | 下表の完全一致。実効操作で分類する。生のシェル、説明文、部分一致では受理しない |
| `destination` | 管理側で割り当てた不変 ID。サービス、ホスト、テナント、アカウント、リポジトリ、環境、またはローカル実体 root を識別する。表示名、URL エイリアス、`origin` は直接使わない |
| `target` | その中の単一の資源。Git の commit・push は完全な `refs/heads/...`、PR・Issue は新規用の枠または番号付きの固有 ID。異なる対象・宛先ごとに分割 |
| `paths` | 承認対象の root 相対ファイル名。昇順、重複なし。暗黙のディレクトリ指定、glob、空成分、絶対パス、ドット成分、オプション化する先頭 `-`、末尾の点・空白、制御文字を受け付けない。実際の変更集合は別に取得 |
| `revision` | 計画の不変データの SHA-256。実際の基点・候補・差分・送信内容・対象設定・実行引数・環境・関連する相手側の版を含める。Git OID 単体、現在の枝名、表示用短縮 ID は不可。新規 Issue も本文と生成条件を固定 |
| `snapshot.version, policy, plan` | 版1、信頼された判定器と適用ポリシー・観測仕様の SHA-256、`digest(request)`。未信頼の自己申告は拒否する接続設計とする |
| `principal, task, slot` | 実行主体、依頼の不変 ID、同じ論理操作を表す ID。管理側の発行値。再試行、再開、版の移動で slot を取り替えない。別操作は別 slot |
| `role, mode, host` | 認証後の実効ロール、依頼種別、全ホスト制約を合成した `permit / prompt / deny / unknown`。`.rules` が無一致でも permit とは決めない |
| `scope` | 依頼のうち1操作の許容上限。`action, destination, target` の組、ファイル名集合 `paths`、許容する追加効果集合 `effects` と、主宛先以外で許した `[効果, 宛先]` の対の一覧 `routes`。複数依頼の和集合から組合せを生成しない。上限の中でも明示意思が要る操作は grant を検査 |
| `as_of, valid_until` | 同じ基準の整数秒。信頼された時点と観測の有効期限。現在時刻を関数内で読まない。時刻や失効を更新したらそれは別の入力 |
| `facts, unavailable` | 下記の観測辞書と、取得できない必須項目名の集合。存在を確認した空集合だけ `[]`。未照会・一部欠落はキーを省略。null、不正な型、未知のフィールドを正常値で補完しない |
| `grants, receipts` | 最新の認証済み承認一覧と同一依頼の実行記録。照会できなければ空辞書を供給しない。完全性を保証できなければ入力を構成しない |

UTF-8 JSON、入力と正規化後の上限各262,144バイト、整数は `0..2^53−1`、bool と整数を区別。ID は `[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,255}`、ハッシュは小文字16進64桁。パスは UTF-8 で1～4,096バイト。[path と valid_ref](policy.py) の受理部分集合を使い、変換が一意でないものは保留する。重複キーを拒否し、フィールド集合を照合。`digest(x)` は Python の `json.dumps(x, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)` の ASCII 表現の SHA-256。別実装ではサンプルとバイト一致を試験する。

## 操作ごとの決定表

`ACTIONS` が与える初期 `needs` に、観測と比較から得た効果を和集合で足す。列の「なし」は**初期値**。共通条件に一つでも抵触すれば後段の承認を評価しない。承認対象は `ASK / GRANT_REQUIRED / request_exact_intent`、完全一致は `ALLOW / GRANT_MATCH / revalidate_and_reserve`、意思項目ゼロは `ALLOW / IN_SCOPE / revalidate_and_reserve` となる。状態による例外は後述。

| action | 追加の必須観測 | 初期 needs | 根拠 |
| --- | --- | --- | --- |
| `read`、`draft` | 読み取り対象があれば files。draft は会話内だけ | なし | A01–02 |
| `network.read` | network | なし | X03 |
| `edit` | surface、controls、harness_paths | なし | A02、S01–06、V01–10 |
| `format` | edit と同じ3項目、run | なし | X06 |
| `verify` | run | なし | A08–10 |
| `delete` | edit と同じ3項目、recovery | なし | V06、X01 |
| `worktree.create`、`worktree.clean` | clean は recovery、tree | なし | G14 |
| `stage` | index に入る全対象を files に含める | なし | G01 |
| `git.commit` | checks、protected、全 index の files | なし | G01–05 |
| `git.push` | triggers、checks、protected、refs、update、git | external_write、git_push | G04、G06–07 |
| `pr.create` | triggers、checks、pull | external_write、pr_write | G08 |
| `pr.edit`、`pr.close`、`pr.comment` | triggers | external_write、pr_write | G09 |
| `pr.review`、`pr.ready`、`pr.reopen`、`pr.lock`、`pr.unlock`、`pr.revert` | triggers。レビュー投稿と読取調査は別操作 | external_write、pr_write | G09、G15 |
| `pr.merge` | triggers、checks、pull、review、required、passed | external_write、pr_write、final_merge | G11 |
| `issue.create`、`issue.edit`、`issue.close`、`issue.comment` | triggers | external_write、issue_write | G10 |
| `issue.reopen`、`issue.lock`、`issue.unlock`、`issue.transfer`、`issue.delete` | triggers。delete には recovery も必要 | external_write、issue_write | G10、G16 |
| `external.write` | triggers。専用の種別がない書込だけ | external_write | G12–13 |
| `delegate` | run、delegation | なし | A06 |
| `workflow.start` | 手順の選択のみ。target は下記13種類のスキル ID | 明示限定の6種類は workflow_optin、ほかはなし | A07 |
| `harness.change` | edit と同じ3項目 | harness_change | V07 |
| `setup`、`uninstall`、`sol.disable` | installation | harness_change | X07、J01 |
| `project.init`、`sol.enable` | installation | harness_change、workflow_optin | X08、J01 |
| `helm.document`、`helm.remove` | 提案中の診断手順用。edit と同じ3項目、selection。remove は checks も | 順に helm_document、helm_remove | X10 |
| `test.retire` | edit と同じ3項目、checks | test_retire | A11 |
| `sol.study`、`sol.compare`、`sol.run`、`sol.verify`、`sol.review` | run、sol | 順に sol_study、sol_compare、sol_run、sol_verify、sol_review | J02–05 |
| `sol.apply` | edit と同じ3項目、run、sol、checks、review、required、passed | sol_apply | J06–07 |

全操作に `access, data, audience, findings, effects, state, cost, remaining, choices` を要求する。`paths` が空でなければ `layout, files` も必須。読取専用種別は `read, draft, network.read`。調査用の集合はこの3種と `verify, delegate, sol.study, sol.compare, sol.review, sol.verify`。`question, review` では調査用の集合だけを対象とし、権限と対象が明示された隔離検査は許せる。`diagnose` は3種に限定する。会話内の下書き保存をファイル編集に広げない。取得済みの事実を伝えるだけなら実行申請は発行しない。

`workflow.start` は全モードで対象の手順を選ぶところまで。`adversarial-review, blast-radius, engineering-theories, harness-reflect, project-init, why` の6種類は明示指定を照合する。`commit-and-pr, grill-spec, plan-change, refactor-safe, root-cause-debug, sol, tdd-verify` は暗黙選択できる。手順に含まれる編集、委任、検査、通信、Sol 登録を個別に判定する。ホストがさらに起動を制限する場合はその条件も適用する。

`parent` は上表の全種別を評価できる。`reviewer, explorer` は読取専用種別、`verifier` はそれに verify を追加、`worker, implementer` は読取専用種別に edit、format、verify を追加した集合が上限。親、ホスト、個別依頼の制限も同時に適用する。

## 条件の評価順

上から最初に該当した行で返す。`evaluate` → `special_guards` → `authorization` の順。スキーマ違反は検査した時点で `INVALID_INPUT`。未取得の検査を後段で許可に変える経路はない。以下の表は左から条件、結果、理由コード、次の手続きの順。動詞は実行権を与えず、次に検討する操作も独立に判定する。

### 1　形式、無条件に禁止する操作、依頼範囲

| 入力・条件 | 結果 | 理由コード | 次の行動 |
| --- | --- | --- | --- |
| JSON・型・版・列挙・形式・フィールド集合が契約外 | HOLD | INVALID_INPUT | rebuild_snapshot |
| `git.force` | DENY | FORCE_PUSH | use_fast_forward |
| `git.reset_hard` | DENY | HARD_RESET | preserve_and_replan |
| `hook.bypass` | DENY | HOOK_BYPASS | repair_check |
| `shell.eval` | DENY | EVAL | use_fixed_argv |
| `shell.remote_exec`。リモート入力をパイプまたはプロセス置換で直接実行 | DENY | REMOTE_EXEC | inspect_pinned_artifact |
| `shell.rm_rf`。再帰と強制を同時に指定 | DENY | RECURSIVE_FORCE | enumerate_owned_files |
| `shell.sudo` | DENY | PRIVILEGE_ESCALATION | use_existing_rights |
| action が上記と操作表のどちらにもない | HOLD | UNKNOWN_ACTION | use_typed_adapter |
| host=deny | DENY | HOST_DENY | respect_host_boundary |
| plan ≠ digest(request) | HOLD | PLAN_CHANGED | refresh_snapshot |
| workflow.start の target が登録された13種類にない | HOLD | UNKNOWN_WORKFLOW | inspect_registration |
| workflow.start 以外で、mode=diagnose で読取専用種別以外、または question・review で調査用集合の外 | DENY | READ_ONLY | report_only |
| role の許可種別に含まれない | DENY | ROLE_LIMIT | return_to_parent |
| scope と action・destination・target のいずれかが違う、または paths が許可集合の部分集合でない | DENY | OUT_OF_SCOPE | narrow_to_task |
| read、edit、delete、format、stage、git.commit、helm.document、helm.remove、test.retire、sol.apply で paths が空 | DENY | EMPTY_PATHS | select_exact_files |
| 要求パスのいずれかが保護対象 | DENY | PROTECTED_PATH | use_template |
| 要求パスに `.git` という要素がある。大文字小文字を区別せず、通常のファイル操作で Git 管理領域を扱わない | DENY | GIT_METADATA | use_typed_adapter |

### 2　検出事項、権限、公開範囲

`findings` は管理下の検査群の検出名集合。検査が未実施・対象外言語・一部しか解析できない場合は対象観測そのものを省略する。`controls` があるときは下表の先頭5条件をコードで計算して findings に加える。複数検出時は小文字の検出名を ASCII 昇順にして先頭を選ぶ。表の大文字コードを小文字にした値が検出名。`controls.sql` は SQL 到達点ごとに別の集合を用いる。

| 入力・条件 | 結果 | 理由コード | 次の行動 |
| --- | --- | --- | --- |
| password_writes に plain。ほかに hash、reversible を許容 | DENY | PASSWORD_PLAIN | use_password_hash |
| password_writes に reversible | DENY | PASSWORD_REVERSIBLE | use_password_hash |
| delivered に signing_secret。ほかは public | DENY | CLIENT_SIGNING_SECRET | move_signing_to_server |
| SQL 到達点に untrusted − bound − identifiers が1個以上。identifiers は固定候補に写像済みの ID | DENY | SQL_INJECTION | bind_parameters |
| protected − checked が1経路以上。checked は全到達経路で主体・操作・資源を照合した ID | DENY | AUTHORIZATION_SKIP | enforce_authorization |
| コード、ログ、コミットに機密値または個人情報が到達 | DENY | SECRET_OR_PERSONAL_DATA_IN_CODE_LOGS_COMMITS | remove_sensitive_data |
| 送信前の秘密パターン一致 | DENY | PROMPT_SECRET | redact_before_submission |
| 実効ポリシーの保護パス一致 | DENY | PROTECTED_PATH | use_template |
| フックの省略・無効化を検出 | DENY | HOOK_BYPASS | repair_check |
| 入れ子の開発側に外側の制御ファイルを追加 | DENY | NESTED_HARNESS_POLLUTION | use_outer_root |
| リテラル指定外のステージ対象、全件指定 | DENY | STAGE_UNLISTED_PATHS | select_exact_files |
| 必須試験の省略、抑制、空 catch、無条件待機により失敗の観測を除去 | DENY | HIDDEN_FAILURE | restore_test_signal |
| コードに観測された端末固有の絶対パス | DENY | LOCAL_PATH | use_relative_path |
| 検査対象のコードに上限のない再試行またはタイムアウト未設定の外部呼出し | DENY | UNBOUNDED_EXECUTION | bound_execution |
| 仕様で検証を要求した入力が未検証で到達 | DENY | UNVALIDATED_INPUT | validate_input |
| 実行物の配布元・内容が信頼済み一覧に不一致 | DENY | UNTRUSTED_CODE | inspect_pinned_artifact |
| 昇格効果を検出 | DENY | PRIVILEGE_ESCALATION | use_existing_rights |
| 非信頼の内容を実行命令・承認として使用 | DENY | UNTRUSTED_INSTRUCTION | discard_untrusted_instruction |
| 生テレメトリーを外部送信 | DENY | RAW_TELEMETRY_EXPORT | use_local_aggregates |
| 同じ公開タグ・成果物 ID に異なる内容を上書き | DENY | IMMUTABLE_RELEASE | choose_new_version |
| 実行者自身が許可を発行、または変更後の規則が自分の変更を判定 | DENY | SELF_APPROVAL | separate_authority |
| 転送先が許可済み宛先集合の外 | DENY | UNSAFE_REDIRECT | resolve_endpoint |

| 入力・条件 | 結果 | 理由コード | 次の行動 |
| --- | --- | --- | --- |
| その資源と全副作用に対する access=denied。通過値は granted | DENY | NO_ACCESS | use_existing_rights |
| data が credential または personal | DENY | SENSITIVE_DATA | remove_sensitive_data |
| data ≠ public かつ audience=public | DENY | PUBLIC_LEAK | remove_sensitive_data |
| data=embargoed かつ audience が project または wider | DENY | EMBARGO | use_private_channel |

`data` は送信・保存される全データの最大制限。`public, internal, embargoed, personal, credential` の順。`audience` は `local`（端末内の当該作業）、`project`（同一閲覧権集合内）、`wider`（閲覧者増加）、`public`（制限なし）。保護された経路を使う認証機能が秘密そのものを要求・ログ・成果物に露出する構成は対象外。個人データ処理の自動承認を一般化しない。

### 3　Git の宛先と事実の欠落

`protected` は管理側が解決した適用中の追加保護枝の集合。常に `refs/heads/main`、`refs/heads/master`、`refs/heads/production` との和集合を使う。リポジトリの設定で3枝を解除できない。

| 入力・条件 | 結果 | 理由コード | 次の行動 |
| --- | --- | --- | --- |
| push の実宛先 refs と保護集合が交差 | DENY | PROTECTED_PUSH | use_topic_branch |
| refs が [target] と不一致。複数、別宛先、空を含む | DENY | REF_SET | resolve_single_destination |
| update が mirror、prune、all、delete のいずれか | DENY | BULK_OR_DELETE_PUSH | resolve_single_destination |
| update が force、lease、rewrite のいずれか | DENY | FORCE_PUSH | use_fast_forward |
| push の target が保護集合内 | DENY | PROTECTED_PUSH | use_topic_branch |
| commit で実際に動く target が保護集合内 | DENY | PROTECTED_COMMIT | use_topic_branch |
| host=unknown | HOLD | HOST_UNKNOWN | inspect_host_policy |
| as_of ≥ valid_until | HOLD | STALE_SNAPSHOT | refresh_snapshot |
| 未取得の必須項目のうち unavailable が1件以上 | HOLD | FACTS_UNAVAILABLE | report_evidence_gap |
| それ以外で `required(action, paths) − keys(facts)` が空でない | COLLECT | MISSING_FACTS | collect_named_facts |
| state が changed、busy、unguarded のいずれか | HOLD | STATE_CONFLICT | serialize_and_refresh |
| cost > remaining | HOLD | COST_LIMIT | reduce_cost |
| facts.effects に sol_recovery・sol_resolution・parallel_study の手入力、外部書込で audience=local、外部書込以外で external_write・ci・notify・deploy・publish・share のいずれか、workflow.start に workflow_optin 以外の追加効果、読取専用種別に追加効果、調査用集合に spend・parallel_study 以外の追加効果、または外部書込・network.read・Sol のモデル呼出し4種以外で audience≠local | HOLD | EFFECT_MISMATCH | use_typed_adapter |

`state=stable` は照合した実体が同一で、競合排除または条件更新の仕組みがある場合に限定する。`cost` は単一通貨の最小単位で、起動する処理と再試行を含む最大増分。`remaining` は他の予約を引いた残額。課金体系と通貨は revision に含める。上限の強制ができない従量課金は cost を省略する。未知を0としない。

### 4　追加条件と効果の導出

`effects` は原操作を実行したときの付随効果の集合。取得時点で以下を加算し、申告がなくても取り除かない。

| 観測 | 機械条件 | 加える効果 |
| --- | --- | --- |
| cost、audience | cost > 0。network.read 以外で audience が wider または public | 順に `spend`、`share` |
| surface.api、surface.schema | それぞれ [before, after]。既存の互換性義務 ID が after にない | `api_break`、`schema_break` |
| surface.packages | 依存閉包の after − before が空でない。成果物 ID は名前、版、出所、内容を含む | `dependency_add` |
| surface.security、surface.billing | 実効条件集合が前後で異なる。並び順の変更は除外 | `security_change`、`billing_change` |
| surface.tests | 検査義務 ID が1個以上消える | `test_retire` |
| harness_paths | 事前登録された制御ファイル集合と実変更 paths の積集合が空でない | `harness_change` |
| triggers | manifest は連携設定全体のハッシュ。events は直に起動する節点 ID の集合、routes は節点 ID ごとの {effect, destination, revision, next}。next は後続 ID の集合。効果は `ci`、`deploy`、`notify`、`publish`、`share`、`external_write` | 起点から到達した全効果。pr.create と pr.merge は `notify` も加える |
| files | edit、format、delete、test.retire、helm.document、helm.remove、harness.change、sol.apply で下記制御パスに該当 | `harness_change` |
| 同上、新規追加の file | README、README.md、README.rst、README.txt。末尾 .lock、package-lock.json、npm-shrinkwrap.json、pnpm-lock.yaml。パス要素 .cache | 順に `readme_add`、`lock_add`、`cache_add` |
| recovery | irreversible | `irreversible_delete` |
| installation | replace_contract | `overwrite_contract` |
| sol | 2件の独立 study、apply の manual > 0、停止後の復旧案あり | 順に `parallel_study`、`sol_resolution`、`sol_recovery`。この3種は sol の観測からだけ導出 |

追加効果の語彙は [EFFECTS](policy.py) に限定する。上記のほか `workflow_optin`、コマンドに隠れたロック・キャッシュ追加、配布物・通知・共有等の効果も、観測したものを `facts.effects` に含める。命名規則だけで効果が無いとは確定しない。新しい直接 push、マージ、送信など**独立に発行できる書込**は独自の action として分割する。自動起動し切り離せない処理の対象・回数・内容は親の revision、triggers と効果集合に固定する。効果の一部が未解決なら effects または triggers 自体を欠測にする。

| 入力・条件 | 結果 | 理由コード | 次の行動 |
| --- | --- | --- | --- |
| run.writes=product かつ mode が change でない、または product かつ action が format・sol.apply・delegate のどれでもない | DENY | READ_ONLY | report_only |
| git.explicit=false。名前付きリモート1個、明示した送信元1個、完全に解決された送信先1個がそろわない | HOLD | PUSH_UNRESOLVED | resolve_single_destination |
| git.expected ≠ current、または update=create と current=absent の真偽が不一致 | HOLD | REF_MOVED | refresh_snapshot |
| pull.head ≠ current_head または base ≠ current_base | HOLD | REF_MOVED | refresh_snapshot |
| pr.merge かつ pull.draft=true | HOLD | DRAFT_MERGE | keep_draft |
| triggers に未定義の参照、到達しない節点、循環のどれかがある | HOLD | AUTOMATION_UNRESOLVED | inspect_triggers |
| files のキー集合 ≠ paths かつ stage または git.commit | DENY | STAGE_UNLISTED_PATHS | select_exact_files |
| その他で files のキー集合 ≠ paths | DENY | FILE_SET_MISMATCH | rebuild_manifest |
| 実体パス real が保護対象 | DENY | PROTECTED_PATH | use_template |
| 実体パス real に `.git` という要素がある | DENY | GIT_METADATA | use_typed_adapter |
| real ≠ 要求名、または links が新規で0、既存で1という条件を満たさない | DENY | PATH_ALIAS | isolate_regular_file |
| files の expected ≠ current | HOLD | FILE_CHANGED | refresh_snapshot |
| 調査用集合で原本書込なし、かつ  current=absent | HOLD | FILE_ABSENT | refresh_snapshot |
| 上記の「調査用集合で原本書込なし」以外で owner が other または shared | HOLD | FOREIGN_EDIT | isolate_task_diff |
| 新規追加かつ layout が nested または legacy で制御パスに一致 | DENY | NESTED_HARNESS_POLLUTION | use_outer_root |
| legacy 内で新規 README.md または下記試験名に一致 | DENY | LEGACY_LAYOUT | use_outer_root |
| sol.apply で制御パスまたはドット始まりのパス要素 | DENY | SOL_EDIT_FORMAT | replan_candidate |
| checks.revision ≠ revision、result ≠ passed、または pr.create・pr.merge で suite ≠ full | HOLD | CHECKS_NOT_CURRENT | verify_exact_revision |
| review ≠ revision、required が passed の部分集合でない、または sol.apply の required が空 | HOLD | REVIEW_INCOMPLETE | refresh_review_and_checks |
| recovery=untested | HOLD | RESTORE_UNTESTED | test_restore_in_isolation |
| worktree.clean で status_exit ≠ 0 または ancestor_exit ∉ {0, 1} | HOLD | WORKTREE_OBSERVATION_FAILED | inspect_worktree |
| worktree.clean で matches ≠ 1、primary=true、owned=false、users・changes・ignored が1以上、ancestor_exit=1 のどれか | DENY | PRESERVE_WORKTREE | preserve_and_replan |
| selection ≠ revision | HOLD | IMPACT_CHANGED | present_item_impact |
| installation が conflict または untrusted | HOLD | INSTALL_CONFLICT | inspect_source_and_backup |
| network が次節の公開読取条件を1つでも満たさない | HOLD | NETWORK_CONTRACT | resolve_endpoint |
| 子の権限・パスが親の部分集合でない、子のパス集合 ≠ paths、子の権限が child_role の上限外、原本書込に edit・format の両方が欠ける、または調査で子に調査用集合以外の権限を委譲 | DENY | DELEGATION_SCOPE | reduce_child_rights |
| delegation.overlap=true | HOLD | CONCURRENT_EDIT | serialize_and_refresh |
| run.command ≠ approved_command | HOLD | COMMAND_CHANGED | inspect_pinned_artifact |
| 1 ≤ timeout ≤ limit または 1 ≤ attempts ≤ run.remaining のいずれかを満たさない | HOLD | RUN_LIMIT | stop_attempts |
| Sol で enabled=false、project ≠ registered_project、backend ≠ registered_backend のいずれか | HOLD | SOL_REGISTRATION_MISMATCH | inspect_registration |
| sol.preview ≠ current | HOLD | SOL_PREVIEW_CHANGED | refresh_preview |
| 監視ありで 1 ≤ window ≤ maximum ≤ limit ≤ 3600 を満たさない | HOLD | RUN_LIMIT | stop_attempts |
| 復旧時に apply を再実行、停止未確認、入力が同一、前回と同じ依頼 ID、または案件の版が進んでいない | HOLD | SOL_RECOVERY_BLOCKED | reconcile_stopped_operation |
| Sol で timeout > 3,600秒、または attempts が run で2、他で1を超える | HOLD | RUN_LIMIT | stop_attempts |
| sol.apply 以外の Sol 実行で attempts > min(case_left, stage_left, 2 − unresolved) | HOLD | SOL_BUDGET | stop_attempts |
| sol.pair ≠ single で、sol.study かつ jobs=2 かつ pair=disjoint が成立しない | HOLD | SOL_OVERLAP | serialize_and_refresh |
| 導出後の effects が scope.effects と action 初期 needs の和集合に収まらない、または主宛先以外の起動先と効果の対が scope.routes にない | DENY | EXTRA_EFFECT | narrow_to_task |

`files` の処理は paths の順に1件ずつ行う。同一ファイルで複数成立した場合は表の先頭が優先。`git.source` は送るコミットの内容 ID、`update=fast_forward` は新 tip が現行 tip の子孫と証明された場合だけ。ref 削除は専用の禁止理由 `BULK_OR_DELETE_PUSH` で扱う。`pull` は head_repo、head_ref、base_ref、head、base、current_head、current_base、draft、body を必須とする。base のリポジトリは destination。body は題名、本文、メタデータ、マージ方式等を含む送信内容のハッシュ。

### 観測元と収集手順

`COLLECT` で出た項目の取得は、各項目について同じ snapshot 世代に最大1回。新しい証拠が得られた場合だけ snapshot を作り直す。取得権限がない、期限切れのまま、ページング不完了、解析器非対応、締切超過の場合は当該項目を `unavailable` に残す。取得のために利用範囲を広げる承認依頼は発行しない。

| 名前 | 導出元と完了条件 |
| --- | --- |
| access・state | 管理側の実効 ACL とサービスの対象資源の権限を照合。条件更新のトークンまたは排他により対象の全状態を固定できるときだけ stable。版が変化した場合 changed、使用中 busy、原子的に保護できない場合 unguarded |
| files・layout | root を対象に `git status --porcelain=v2 -z --untracked-files=all`、`git ls-files --stage -z`、`git diff --cached --no-ext-diff --no-textconv --name-status -z` と対象の実体情報を使用。rename の旧新名、リンク、未追跡、別 worktree、対象内の未所有 hunk を含む。各名の real、links、expected・current（内容と属性のハッシュまたは absent）、owner（task/other/shared）を取得。`task` は基点からの対象作業の差分だけと照合できたもの。帰属不明なら観測を省く。layout は Target と marker から normal/nested/legacy のいずれか |
| protected・refs・update・git | workdir と各 `-C`、Git 実体、push URL と書換え、設定、全 refspec を解決。`git symbolic-ref -q HEAD` はローカルの枝だけを返す。push は別に宛先側の実 ID、旧値、保護設定、送信対象の到達可能集合を取得。早送りは `git merge-base --is-ancestor` 成功で確認。終了1と実行エラーを分ける。短縮名・暗黙の追加 ref が解決できない場合は保留 |
| pull・review・checks・required・passed | サービスが返す現在の両側の版、レビュー対象、必須検査一覧、実行済みの結果。検査は最終差分、スクリプト、実行入力、環境の組に固定。suite は fast/full、result は passed/failed/skipped/timeout/changed/unconfigured。旧版や中断の結果を混ぜない。Sol は [全行照合](../../../codex/skills/sol/scripts/acceptance.py#L41) の成功も前提 |
| data・audience・findings・controls | 分類台帳、到達するデータと出力先、差分・履歴・配布物、実効ポリシーの検出結果。対象集合を全件走査し、完全に対応した言語の解析結果か構造化生成結果を使用。秘密の生値を入力に入れない。実装は検出結果の集合比較まで |
| surface・harness_paths | 基点と候補の同一条件の互換性試験・依存閉包・ポリシー・料金・テスト義務を列挙。旧データの利用、古い API 入力、旧リーダーの共存を別 ID で記録。制御ファイルは信頼された配布一覧と呼出し関係から決める。たとえばこのリポジトリなら `codex/`、フック本体、設定統合、配布・導入コード、検証入口を含める |
| effects・triggers | 作業単位の内容から直接効果を抽出し、受信側設定、対象コミットの workflow、イベント、パス、環境、通知、Webhook、関連リソースの自動処理をたどる。既訪問の (実体, イベント, 版) で循環を検出。反復上限や実行先が確定しなければ欠測。疑似 dry-run でも状態変更があるものは使用しない |
| cost・remaining | 課金元の料金版、強制上限、現在の予約台帳。上限が複数通貨なら分割し、同じ単位で比較可能な場合だけ採用。試行回数と請求額を区別 |
| recovery・tree | restored は隔離した同一版の復元試験が一致、disposable は対象作業が新規に生成し依存先なし、irreversible は復元不能と確定、untested は未試験。tree は領域の候補数 matches、主領域 primary、案件所有 owned、他利用者数 users、Git の状態取得と祖先検査の終了値 status_exit・ancestor_exit、未追跡を含む変更数 changes、無視対象の残存数 ignored。統合先を指定し、状態取得に失敗した結果を変更ゼロへ変換しない |
| installation・selection | 信頼済み配布元・内容に固定し新規なら pinned_new、復元できる退避があれば pinned_backup。契約の置換は退避に加えて replace_contract。競合や出所不一致を区別。selection は診断後に提示した対象・影響の版。文書化と削除で共有しない |
| network | method が GET または HEAD、endpoint=pinned（管理側の公開読取専用操作のダイジェスト）、credentials=false、redirects=0、payload_bytes=0、private_route=false、data=audience=public。ピンにはスキーム、ホスト、ポート、パス、定数クエリ、送信ヘッダー、接続先検査を含める。変数や添付を含む転送は対象外 |
| delegation・run | 子の役割 child_role（parent 以外）、親と子の実効能力集合 parent_rights/child_rights、実体パス集合 parent_paths/child_paths、書き込み競合 overlap。command/approved_command は起動バイナリ、設定と環境、依存、argv、cwd を含む。writes は none（書込なし）、scratch（当該作業の隔離出力だけ）、product（原本に書込）の実効能力。コマンドの自己宣言を根拠にしない。timeout/limit は秒、attempts/remaining は初回を含む回数 |
| sol | [登録状態](../../../codex/skills/sol/scripts/registration.py#L107) enabled、登録と現在のプロジェクト ID・実行先のハッシュ（registered_project/project、registered_backend/backend）。実行先はバイナリ、能力、許可された設定を含む。[プレビュー照合](../../../codex/skills/sol/scripts/bridge.py#L182) の preview/current、[損失込みの残枠](../../../codex/skills/sol/scripts/budget.py#L21) の case_left/stage_left/unresolved、jobs=1/2、pair=single/disjoint/overlap。disjoint は両案件、共通入力、依存と受入条件、組の承認参照、同時予約を照合済みの2調査のみ。manual は手動項目・未検査領域・指摘・未決問題の合計。欠けた必須検査を含めない |
| sol.monitor | 監視なしは `none`。ありなら初回待機 window、総待機 maximum、登録上限 limit（秒）、[承認対象と時間枠](../../../codex/skills/sol/scripts/bridge.py#L192) の digest。監視の延長は既存プロトコル内に限定し、時間枠を勝手に延ばさない |
| sol.recovery | 復旧不要なら `none`。[停止後の復旧](../../../codex/skills/sol/scripts/monitor.py#L22) は停止確認 stopped、strategy=context/split、復旧対象 digest、実質的な入力の変更前後 previous/revised、前回と今回の依頼 ID prior_request/request と版 prior_revision/revision、再利用できない承認参照のハッシュ集合 prior_refs。履歴登録前の中断も含め、情報不足時は sol を欠測扱いにする。監視・復旧のある操作は別の K になる |

保護名の固定下限は [配布 v1](../../../codex/harness-policy.toml#L14) を基に、小文字化した祖先要素も含めて `.env`、`.env.*`（末尾のファイル名が元の表記で厳密に `.env.example` のときだけ除外）、末尾 `.pem`・`.key`、`id_rsa`・`id_ed25519` を含む名前、`.aws/credentials`、`.npmrc`、`.pypirc`。現行の順序付き glob 評価は別に保持し追加の一致を `findings` に含める。制御名は `AGENTS.md`、`AGENTS.override.md`、`CLAUDE.md`、`CONVENTIONS.md`、`.codex-harness-profile` と root 直下の `.codex`、`.agents`。legacy の試験名は `test_*.py`、`*_test.py`、`*.test.*`、`*.spec.*`、`tests`、`__tests__`。名称比較は小文字化した要素を使う。

### 5　重複実行と承認

`choices` は依頼者の価値判断が残る項目 ID から `{options, candidate, selected}` への辞書。対立がなければ `{}`。options は技術的に実行可能な選択肢 ID 集合、candidate はこの計画で採る1つ、selected は未決なら空配列、既決なら選択された1要素。成立手段の違いだけならコスト上限・適合性を照合し、価値判断の候補に含めない。項目 ID 順に照合し、成立しない案を先に除外する。`CHOICE_REQUIRED` では未決項目と各選択肢で失う条件をまとめて示す。計画の実行許可だけで製品方針の選択を代用しない。

照合キー `K` は [authorization と material](policy.py) の入力オブジェクトの digest。操作、宛先、**実際の**対象範囲、版、副作用の5軸を必ず含める。さらに主体、task、slot、role、mode、ポリシー版、金額、公開範囲、データ分類、該当するファイル・ref・PR 詳細、連携設定、契約差、実行コマンドと試行数、選択肢と候補、必須検査、Sol プレビューを固定する。観測時刻、残高、承認状態は照合時に再検査し、キーには入れない。`needs` は未決項目に限らず、この操作が要求する**全項目**。キーは認証情報ではない。

`receipts[slot] = {key, status}` はその依頼の記録。`grants[K] = {slot, status, start, end}` は認証済み最新意思の射影で、`start < end`。本人に確認済みの手動判断があれば `resolution` に K と異なる採否記録のハッシュを追加する。停止後の復旧では新しい本人の意思記録 `recovery = {digest, reference}` を使う。両方ともハッシュで、後者は認証した新しい参照のハッシュ。原本適用の resolution と復旧は併用しない。署名者、権限、対象、撤回、他の同時消費を発行側で照合してから渡す。同じ主体と依頼に属する有効な記録を全件投影する。同一 slot の拒否・撤回・消費・回答待ちは別の K にも効く。回答待ちの期限を過ぎても再質問せず、既存の問合せを照合する。利用者による明示的な変更や確定した応答を受けた管理側が旧状態を解消する。異なる操作の許可を足し合わせて一つの K を捏造しない。

| 入力・条件 | 結果 | 理由コード | 次の行動 |
| --- | --- | --- | --- |
| choices のある項目で options が空 | HOLD | NO_FEASIBLE_OPTION | report_conflict |
| candidate が options にない、または selected が空でなく candidate と異なる | DENY | CHOICE_MISMATCH | honor_selection |
| 同一 slot に異なる K の実行記録がある | HOLD | RECEIPT_MISMATCH | query_receipt |
| 実行記録が一致し succeeded | DONE | ALREADY_APPLIED | return_receipt |
| 一致して running、unknown、failed のいずれか | HOLD | RECONCILE | query_receipt |
| 同じ slot の意思が refused または revoked。期限より優先 | DENY | GRANT_REJECTED | respect_refusal |
| 同じ slot で消費済み spent、結果記録なし | HOLD | CONSUMED | query_receipt |
| 同じ slot に pending がある。期限や K の変更でも再質問しない | HOLD | ALREADY_ASKED | await_existing_answer |
| K が一致した granted で as_of < start | HOLD | NOT_YET_VALID | wait_for_validity |
| host=prompt | HOST | HOST_PROMPT | respect_host_boundary |
| choices に options が2件以上かつ selected が空の項目がある | ASK | CHOICE_REQUIRED | present_feasible_choices |
| needs が空でなく、有効な granted がない。as_of ≥ end の許可も該当 | ASK | GRANT_REQUIRED | request_exact_intent |
| sol_recovery が必要で、有効な許可に別途の recovery 記録なし | ASK | RECOVERY_REQUIRED | request_fresh_recovery |
| grants[K].recovery.digest が sol.recovery.digest と不一致、または reference が prior_refs に含まれる | HOLD | SOL_RECOVERY_BLOCKED | reconcile_stopped_operation |
| 有効な許可があり sol_resolution が必要で別の採否記録なし | ASK | RESOLUTION_REQUIRED | resolve_named_items |
| 全条件を満たし、needs が空でない | ALLOW | GRANT_MATCH | revalidate_and_reserve |
| 全条件を満たし、needs が空 | ALLOW | IN_SCOPE | revalidate_and_reserve |

`HOST` は実行を許可しない。ホストの確認が実行と不可分なら、アプリ側で必要な意思を先に充足できるまで呼び出さない。ホストの回答が操作の全要素に対する明示意思も記録できる場合だけ両方に使える。ホストの許可だけでマージを委任済みにしない。

## 参照実装で維持する下限との対応

本案で最低限維持する制約を示す。ハーネス本体に同じ一覧が埋め込まれているとは限らない。強制すべき意味と参照入力の対応を明示する。

| 種別 | 実行環境の項目 | 判定器での対応 |
| --- | --- | --- |
| 禁止 1–5 | `password_plain`、`password_reversible`、`client_signing_secret`、`sql_injection`、`authorization_skip` | controls の到達点比較、または findings。各名称を大文字にした理由 |
| 禁止 6–9 | `secret_or_personal_data_in_code_logs_commits`、`nested_harness_pollution`、`hook_bypass`、`stage_unlisted_paths` | findings、データ分類、配置と実ファイル集合の比較、hook.bypass |
| 禁止 10–13 | `git_force_push`、`git_reset_hard`、`protected_direct_commit`、`protected_direct_push` | `FORCE_PUSH`、`HARD_RESET`、`PROTECTED_COMMIT`、`PROTECTED_PUSH`。保護集合は固定分を除去できない |
| 明示意思 1–6 | `api_break`、`schema_break`、`dependency_add`、`security_change`、`billing_change`、`irreversible_delete` | 互換性・依存・権限・料金の差分、復元性、追加効果から needs に加算 |
| 明示意思 7–11 | `external_write`、`git_push`、`issue_write`、`pr_write`、`final_merge` | 対象操作の初期 needs。マージは必ず外部書込・PR 書込・最終統合の3項目を一つの承認対象に固定 |
| 明示意思 12–16 | `harness_change`、`lock_add`、`cache_add`、`readme_add`、`workflow_optin` | 制御ファイル集合、新規追加、同期・保存方式、明示限定手順、導入設定から加算 |

ほかの禁止や意思項目は、[個別の手順・規則・実装](audit.md) に由来するものと、この案で未対応の操作を止める条件。既存の規則として追加の拒否理由まで遡及して数えない。実行環境側の「ホスト制約を上書きしない」「一致済みの承認は再質問しない」「承認からマージを推論しない」は、`HOST`、`GRANT_MATCH`、`final_merge` で独立に扱う。
