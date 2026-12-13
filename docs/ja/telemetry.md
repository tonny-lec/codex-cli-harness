[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 08　状態と記録の読み方

<a name="plugin-data"></a>

## 自分の導入方法に合う記録を読む

プラグインでは Codex に `$harness:harness-reflect 直近 7 日の記録を集計してください。変更はしないでください。` と送れます。スキルは同梱の [集計スクリプト](../../codex/skills/harness-reflect/scripts/summarize.sh) を使います。

[補助ツール](install.md#brew) で同じ記録を集計するには、専用の保存先を指定します。

```bash
codex-harness --codex-home "${CODEX_HOME:-$HOME/.codex}/harness-plugin" telemetry summary --days 7 --json
```

一括導入の場合は `codex-harness telemetry summary --days 7 --json` で確認できます。以下の表の `<CODEX_HOME>` は一括導入での設定ルートです。プラグインではその下の `harness-plugin/` に読み替えます。共有する前に [含まれる情報](../../SECURITY.md) を確認してください。

- [会話の間だけ使う状態](#state)
- [一回の処理が残す 1 行](#log)
- [何が伏せられ、何が残るか](#redact)
- [集計結果の各項目](#summary)
- [検査結果の 5 分類](#outcome)

<a name="state"></a>

## 会話の間だけ使う状態

`<CODEX_HOME>/state/<識別子>.json` にセッション単位で保存します。Git の名前などを含むため、状態ファイルをそのまま共有しないでください。

| 項目 | どう読むか |
| --- | --- |
| `session_id` [L701](../../crates/codex-harness/src/hooks/mod.rs#L701) | 会話の識別子。ファイル名では英数字・ハイフン・下線以外を下線に置換し、96 文字まで。空なら `unknown-session`。異なる入力が同じ名前になることもある。 |
| `started_at` | 状態を作成した UTC の時刻。`SessionStart` を受けると新しく初期化される。 |
| `last_updated_at` | 初期化や会話回数の追加、停止回数の保存や解除で更新する時刻。 |
| `repo` ／ `branch` [L538](../../crates/codex-harness/src/hooks/mod.rs#L538) | 作成時に分かったリポジトリ名とブランチ名。Git の外ではフォルダー名等と `unknown` を使う。月別記録の識別値とは異なる。 |
| `is_worktree` [L585](../../crates/codex-harness/src/hooks/mod.rs#L585) | `.git` がファイルか、個別の Git 管理先が共通の管理先と別かで推定する。 |
| `has_verify_script` | 状態を作った時点で検査ファイルがあったか。Stop は実行時に対象を再取得する。 |
| `stop_blocks` ／ `prompt_turns` | 停止を差し戻した回数と、続きの質問を判別する回数。いずれも初期値は 0。 |
| `last_verify_error` | 最後の遮断理由コード。検査の全出力は入れない。リセット時は値なし。 |

読めなければ必要時に初期化します。Unix では保存先を 700、ファイルを 600 にする処理を試み、SessionEnd で削除を試みます。異常終了後に残る可能性があります。

**原文**　[`mod.rs L621`](../../crates/codex-harness/src/hooks/mod.rs#L621) · [`mod.rs L675`](../../crates/codex-harness/src/hooks/mod.rs#L675) · [`session.rs L56`](../../crates/codex-harness/src/hooks/session.rs#L56)

<a name="log"></a>

## 一回の処理が残す 1 行

保存先は `<CODEX_HOME>/telemetry/events-YYYY-MM.jsonl`。月ごとに 1 ファイル、1 行に 1 件の JSON を追記します。これは利用者の会話本文を読み返すためのファイルではありません。

| 項目 | どう読むか |
| --- | --- |
| `ts` ／ `session_id` | UTC の記録時刻とセッションの識別子。識別子には置換処理を適用するが、個々の会話をひもづけられる場合がある。 |
| `repo` ／ `branch` [L779](../../crates/codex-harness/src/hooks/mod.rs#L779) | 作業場所の Git ルートとブランチを短い識別値にしたもの。入れ子の検査対象は `verification.target_id` で区別。 |
| `is_worktree` ／ `event` | 別の作業ツリーと推定したか、何のフックか。例は `PreToolUse` や `Stop`。 |
| `tool` | ツール名。利用しないイベントでは項目そのものを省く。 |
| `command_head` [L269](../../crates/codex-harness/src/hooks/mod.rs#L269) | 通常は先頭語が `git`、`gh`、`cargo`、`npm`、`rg`、`fd`、`jq`、`go`、`python3` の場合だけ。Stop は検査名や `stop_guard` を別に設定。 |
| `decision` ／ `reason_code` | 処理の判断と任意の理由。判断は `allow`、`block`、`warn`、`info`、`inject`。理由がない場合は省略できる。 |
| `duration_ms` | 計測開始から記録を組み立てるまでのミリ秒。依頼全体の所要時間や検査単体の時間とは異なる。 |
| `verification` [L34](../../crates/codex-harness/src/telemetry.rs#L34) | Stop に追加する検査記録。`outcome`、`target_id`、`revision`、`snapshot`、`script_id`、`changed` の 6 項目。 |

**同じ会話で `repo` が変わる場合**　`PreToolUse`、`PermissionRequest`、`PostToolUse` は、シェルの引数に `workdir` があればその場所を記録します。Git の `-C` はブランチの判定にだけ使い、記録の起点は変えません。`SessionStart` や `Stop` は会話の `cwd` を使います。[具体例](hooks.md#workdir)

イベント記録の書き込みが失敗した場合、Stop は警告を追加します。その他のフックでは記録に失敗しても先に進みます。記録がないことは、操作しなかった証明にはなりません。

**原文**　[`telemetry.rs L14`](../../crates/codex-harness/src/telemetry.rs#L14) · [`stop.rs L247`](../../crates/codex-harness/src/hooks/stop.rs#L247)

**関連**　[同じ内容を検査したか](stop.md#snapshot)

<a name="redact"></a>

## 何が伏せられ、何が残るか

`redact_text` は設定した 5 種類を先に置換し、さらに次の 3 種類の書式で値を `[REDACTED]` にします。出力や記録を共有する前には人の確認も必要です。

| 項目 | どう読むか |
| --- | --- |
| 認証ヘッダー [L11](../../crates/codex-harness/src/redact.rs#L11) | `Authorization` の Bearer または Basic に続く、空白を含まない値。ヘッダー名と方式は残す。 |
| URL の引数 [L16](../../crates/codex-harness/src/redact.rs#L16) | `token`、`api_key`、`apikey`、`secret`、`password`、`passwd`、`auth`、`access_token`、`refresh_token`、`client_secret` の値。引数名の大文字・小文字は区別しない。 |
| 環境変数 [L23](../../crates/codex-harness/src/redact.rs#L23) | 大文字の変数名で `API_KEY`、`SECRET_KEY`、`ACCESS_KEY`、`AUTH_TOKEN`、`GITHUB_TOKEN`、`GH_TOKEN`、`PASSWORD`、`PRIVATE_KEY`、`TOKEN` で終わる代入の値を対象とする。 |
| 照合値 [L86](../../crates/codex-harness/src/telemetry.rs#L86) | 検査記録では `target_id`、`revision`、`snapshot`、`script_id` に 16 進文字以外を含む値を残さない。結果の分類も確認し直す。 |
| 保存 [L303](../../crates/codex-harness/src/telemetry.rs#L303) | Unix ではディレクトリを 700、ファイルを 600 にする処理を試みる。月は時刻の先頭から取り、形式が合わなければ現在の UTC の月を使う。 |
| 残りうるもの | 固有名詞、利用者が入力した説明、未知の形式の秘密などを一律に検出する処理ではない。通知、状態ファイル、検査出力、集計の共有範囲を分けて考える。 |

公開する例は配布設定とテストデータに基づいています。実際の記録を他の人に渡す際は、[情報の取り扱い](../../SECURITY.md) を確認してください。

**原文**　[`redact.rs L34`](../../crates/codex-harness/src/redact.rs#L34) · [`telemetry.rs L64`](../../crates/codex-harness/src/telemetry.rs#L64)

<a name="summary"></a>

## 集計結果の各項目

`codex-harness telemetry summary --days 30 --json` で、直近 30 日の記録を項目別に読みます。日数の既定は 30。`--json` を省くと、人が読む形式で空でない内訳が表示されます。

| 項目 | どう読むか |
| --- | --- |
| `days` ／ `total_events` | 指定した日数と、読み込まれたフック記録の総件数。 |
| `by_event` | フックの種類ごとの件数。1 回の依頼でもツールの数に応じて増える。 |
| `by_decision` | 全イベントの判断別の件数。承認通知 `info` と補足 `inject` も分けて数える。 |
| `pre_tool_blocks` | 実行前に遮断した理由別の件数。理由なしは `UNSPECIFIED`。 |
| `rule_beating_hits` | 実行後の `RULE_BEATING:…` の件数。検出行数とは違う。 |
| `post_tool_warnings` | 実行後の許可以外で、上記の抑制検出に該当しないもの。理由がなければ判断名で数える。 |
| `stop_reasons` | すべての Stop の理由別件数。許可と警告も含む。 |
| `verification_outcomes` | Stop の実際の検査結果を 5 種類に分けたもの。 |
| `stop_blocks` ／ `stop_block_reasons` | Stop で `block` になった件数とその理由の内訳。警告での解放は含めない。 |
| `permission_requests_by_tool` | ツール別の承認要求数。名前がなければ `unknown`。承認された数とは限らない。 |

集計単位は各フック呼び出しです。案件数、作業の成功率、手動検査の実施率はこの表からは分かりません。

**原文**　[`telemetry.rs L44`](../../crates/codex-harness/src/telemetry.rs#L44) · [`telemetry.rs L154`](../../crates/codex-harness/src/telemetry.rs#L154) · [`telemetry.rs L251`](../../crates/codex-harness/src/telemetry.rs#L251)

**関連**　[検査結果の 5 分類](#outcome)

<a name="outcome"></a>

## 検査結果の 5 分類

`verification` がある現在の形式と、理由だけがある旧形式で分類方法が異なります。過去の行も同じ集計に含まれます。

| 結果 | 現在の検査記録 | 旧形式の読み方 |
| --- | --- | --- |
| `passed` | 結果が合格で、理由が `VERIFY_PASSED`、`changed = false` の三つが揃う。 | 理由が `VERIFY_PASSED` のとき。 |
| `failed` | 実行した検査の失敗・起動失敗・時間切れ等。解放されても保持される。 | `VERIFY_FAILED`、`VERIFY_TIMEOUT`。 |
| `not_run` | 未実施。変更なし、未設定、差分段階での指摘など。 | `CLEAN_TREE`、入口なし、差分違反、再入、未設定。 |
| `not_applicable` | 検査の対象外。 | `NOT_A_GIT_REPO`。 |
| `unknown` | 入力不明、検査中の変更、合格条件の不足など。 | 上記以外と理由不明。 |

**計算例**　Stop が 4 回あり、変更なし 2 回、検査失敗 1 回、合格 1 回なら、未実施 2、失敗 1、合格 1。最初の 2 回を合格に足しません。

**期間の注意**　UTC の現在から指定日数を引いて比較。空行、読めない行、形式違いの JSON は飛ばします。時刻文字列を解析できない行は日付で除外されません。保存先がない場合は 0 件です。

**原文**　[`telemetry.rs L130`](../../crates/codex-harness/src/telemetry.rs#L130) · [`telemetry.rs L165`](../../crates/codex-harness/src/telemetry.rs#L165)

---

[← Stop の判定と理由コード](stop.md) · [目次](README.md) · [CLI の管理コマンド →](cli.md)
