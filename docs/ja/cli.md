[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 09　CLI の管理コマンド

[CLI の引数定義](../../crates/codex-harness/src/cli.rs) · [導入と復元](install.md) · [問題の切り分け](troubleshooting.md)

- [ソース版の 12 コマンドを区別する](#commands)
- [導入と解除の確認順](#setup)
- [検査候補の選び方](#suggest)
- [validate が確認するファイル](#validate)
- [役・スキルと厳格検査](#strict)
- [doctor で端末を点検する](#doctor)
- [設定同期で変わるもの](#sync)
- [導入スクリプトが行う変更](#installer)
- [個人設定がリンクだった場合](#replacement)
- [作業ツリーを追加するとき](#wtcreate)
- [作業ツリー一覧の各項目](#wtlist)
- [clean が削除するもの](#wtclean)
- [Issue と PR の書式](#github)
- [Rust の構成と依存関係](#cargo)

<a name="commands"></a>

## ソース版の 12 コマンドを区別する

`codex` は対話や実行を担う CLI、`codex-harness` はこのリポジトリが提供する補助プログラムです。下の最初の列は後者に続ける引数です。プラグインを入れただけでは `codex-harness` は PATH に追加されません。ターミナルで使う場合は [補助ツールを導入](install.md#brew) します。

| 項目 | どう読むか |
| --- | --- |
| `sol-guard` | ソース版の[連携スクリプト](sol.md#commands)が標準入力で渡すパス、本文、検査の引数を既存のポリシーで確認。許可なら JSON と終了 0。拒否と判定不能は終了 2。フックを擬似実行せず、記録の重複を防ぐ。 |
| `setup` [L22](../../crates/codex-harness/src/cli.rs#L22) | 日本語で内容を確認し、Codex にプラグインを追加する。 |
| `uninstall` [L24](../../crates/codex-harness/src/cli.rs#L24) | プラグイン登録を解除する。補助ツール、退避、個人データ、プロジェクトの変更は残る。 |
| `status` [L26](../../crates/codex-harness/src/cli.rs#L26) | 登録の有効性、次に確認する項目と現在地の検証設定を表示。実際の信頼状態は `/hooks` で確認する。 |
| `suggest` [L28](../../crates/codex-harness/src/cli.rs#L28) | 開発先で使えそうな検査名を、プロジェクトのコードを動かさずに表示する。 |
| `project-layout` [L30](../../crates/codex-harness/src/cli.rs#L30) | 起動場所から開発先と検証入口への相対パスを JSON で表示する。ソース版の Sol 連携も利用する。 |
| `hook <event>` [L32](../../crates/codex-harness/src/cli.rs#L32) | 標準入力の JSON でフックを一つ実行。状態・記録の更新、通知、整形や検査の実行も起こりうる。 |
| `worktree` [L34](../../crates/codex-harness/src/cli.rs#L34) | Git 作業場所を分ける。`create` は作成、`list` は一覧、`clean` は削除操作。 |
| `validate` [L36](../../crates/codex-harness/src/cli.rs#L36) | 設定ファイルや参照先を点検。`--strict` はインストール済みの Codex 本体による診断も呼ぶ。 |
| `doctor` [L38](../../crates/codex-harness/src/cli.rs#L38) | 端末のツール、実行権、リンク、保存先を診断。`--json` は機械向け表示。`--notify-test` は実際にテスト通知を送る。 |
| `telemetry summary` [L40](../../crates/codex-harness/src/cli.rs#L40) | 月別の記録を集計。`--days N` は遡る日数、`--json` は機械向け表示。 |
| `sync-config` [L42](../../crates/codex-harness/src/cli.rs#L42) | 基準設定を個人の設定へ統合する。確認用の指定を付けない通常実行では設定が変わりうる。 |
| 共通の指定 [L10](../../crates/codex-harness/src/cli.rs#L10) | `--codex-home DIR` で扱う設定の場所を指定。`--help` で引数を確認。`--version` はハーネスのパッケージ版を表示する。 |

フック内部で予期しない停止が起きた場合、メイン処理は送信前と実行前で終了 2、他のフックで終了 1 を返します。設定読込失敗とは区別します。

**原文**　[`cli.rs`](../../crates/codex-harness/src/cli.rs) · [`main.rs L9`](../../crates/codex-harness/src/main.rs#L9) · [`lib.rs L65`](../../crates/codex-harness/src/lib.rs#L65)

[この章の先頭へ](#chapter)

<a name="setup"></a>

## 導入と解除の確認順

[`setup` と `uninstall`](../../crates/codex-harness/src/onboarding/mod.rs) は同じ確認手順を使います。`--dry-run` は予定の表示だけ、`--yes` は確認入力の省略です。両方を同時には指定できません。

| 段階 | 動作 |
| --- | --- |
| 設定の確認 | `config.toml` がリンク、不正な TOML、4 MiB 超の場合は停止する。同名の別の配布元や無効化された同名の設定を勝手に書き換えない。 |
| 重複の確認 | 追加時に `hooks.json` と `config.toml` から従来のコマンド `codex-harness hook ` を探す。別表記のコマンドも含め、最終的には `/hooks` で確かめる。 |
| 確認入力 | `y`、`yes`、`はい` で続行。空行や入力の終了なら中止。入力待ちの間に設定が変わったら停止する。 |
| 退避 | 元の設定があれば `harness-setup/before-*.toml` に保存。ディレクトリは本人専用、ファイルは `600`。退避のみ残る場合がある。 |
| 登録 | Codex が実際に認識した配布元を調べる。配布元が未登録なら追加し、URL、フォルダー、40 桁のコミット指定を検査してからプラグインを追加する。 |
| 確認と復旧 | `codex plugin list` の結果から有効な登録を確認する。途中で失敗したら、追加に成功した項目を Codex のコマンドで解除する。復旧エラーは手動確認を案内する。 |
| 解除 | プラグインを削除。`marketplace-owned` に追加記録があり、同じ配布元に他のプラグイン設定がないときだけ配布元も削除する。 |

[呼び出し処理](../../crates/codex-harness/src/onboarding/client.rs) は 1 回あたり 120 秒を上限にします。出力の読み取りは 1 MiB までです。個人設定や Git の診断出力はそのまま転送しません。登録の成功は終了値 `0`、取り消しや導入失敗は `1` です。`status` は有効な登録を確認できない場合に `1` になります。

<a name="suggest"></a>

## 検査候補の選び方

ソース版の [`suggest`](../../crates/codex-harness/src/onboarding/suggest.rs) は、現在地の [`.codex-harness-profile`](project.md#marker) が指定する開発先だけで候補を探します。目印がなければ現在地だけを読みます。公開版 v0.2.0 では開発先に移動して候補を確認してください。

同じソース版の `codex-harness project-layout` は、たとえば `{"project_rel":"project","verify":"verify.sh"}` を返します。目印がなければ `.` と `.codex/verify.sh` が既定です。検証の実行や合格を示す値ではありません。不正な目印では両コマンドとも終了 2 で止まります。

| 手がかり | 表示する候補 |
| --- | --- |
| `package.json` | `scripts` にある `lint`、`typecheck`、`test`、`build` をこの順で探す。空の処理や `no test specified` を含む処理は除く。処理本文は表示しない。 |
| ロックファイル | `pnpm-lock.yaml`、`yarn.lock`、`bun.lock` または `bun.lockb` の順に確認する。どれもなければ npm。例は `pnpm run test`。 |
| `Cargo.toml` | `cargo test --workspace` と `cargo build --workspace`。 |
| `go.mod` | `go test ./...`。 |
| `pytest.ini`、`pytest.toml`、または `[tool.pytest` を含む `pyproject.toml` | `python3 -m pytest`。 |
| `.codex/verify.sh` | 存在しない、リンク、現行または旧ひな型、その他の既存ファイルを区別。外側の目印 `.codex-harness-profile` があれば先に知らせる。 |

通常ファイルだけを候補にし、本文を読む場合は 1 MiB が上限です。候補がなくても表示処理の終了値は `0`。どの候補も未実行なので、[プロジェクトの確認手順](project.md) と CI に照らして選びます。

<a name="validate"></a>

## validate が確認するファイル

`codex-harness validate` は対象の設定を順に点検します。戻り値は必須項目がすべて通れば 0。各案件の試験そのものを代行するコマンドではありません。

| 項目 | どう読むか |
| --- | --- |
| 主設定 [L63](../../crates/codex-harness/src/validate.rs#L63) | `config.toml` がなければ `config.base.toml` を探す。両方あれば両方を点検。TOML を読み、旧式の `profile` または `profiles` を検出すると失敗。 |
| 役の参照 [L91](../../crates/codex-harness/src/validate.rs#L91) | 各 `config_file` をホーム表記、絶対パス、設定ルート基準の相対パスから解決。ファイルが存在するか確認する。 |
| プロファイル [L141](../../crates/codex-harness/src/validate.rs#L141) | 直下の `*.config.toml` を並べて、個別に TOML として読めるか確認。指定された各値の意味まで検査するわけではない。 |
| 常設指示 [L190](../../crates/codex-harness/src/validate.rs#L190) | `AGENTS.md` は 4,096 バイト以下。この版の配布ファイルは 2,389 バイト。案件指示の 50 行という手順上の目安はここの判定に含まない。 |
| ポリシー [L222](../../crates/codex-harness/src/validate.rs#L222) | `harness-policy.toml` は読み込み、構文、対応版、正の数値、保護パスと秘密のパターンを確認。 |
| フック [L239](../../crates/codex-harness/src/validate.rs#L239) | `hooks.json` を読み、イベント直下と入れ子のコマンドを集める。ルート形式が不正、指令が 0 件、参照する実行ファイルを見つけられない場合などは失敗。 |

フックのコマンドは先頭の語を取り出し、ホームの表記を展開して直接または PATH で調べます。コマンド全体を試しに実行する検査ではありません。

**原文**　[`validate.rs L29`](../../crates/codex-harness/src/validate.rs#L29) · [`validate.rs L378`](../../crates/codex-harness/src/validate.rs#L378)

**関連**　[役・スキルと厳格検査](#strict)

[この章の先頭へ](#chapter)

<a name="strict"></a>

## 役・スキルと厳格検査

`codex-harness validate --strict` は基本の点検に加え、同じ設定場所で本体の `codex --strict-config doctor --json` を実行します。

| 項目 | どう読むか |
| --- | --- |
| 役のファイル [L478](../../crates/codex-harness/src/validate.rs#L478) | `agents/` に 1 件以上の TOML が必要。各ファイルが読め、`description` と `developer_instructions` が空でない文字列かを調べる。 |
| スキル [L576](../../crates/codex-harness/src/validate.rs#L576) | `skills/` の隠しフォルダー以外が対象。空の一覧は失敗。各 `SKILL.md` の冒頭にあるメタデータから名前と説明を確認する。 |
| 冒頭の形式 [L655](../../crates/codex-harness/src/validate.rs#L655) | `---` で始まり `---` で閉じる。改行、引用符、複数行の記法の一部を処理。`name` と `description` を読む簡易解析で、YAML 全体の構文検査ではない。 |
| 通常モード [L749](../../crates/codex-harness/src/validate.rs#L749) | Codex が見つかれば場所を参考表示。なければ本体の追加検査を省く。厳格モードで見つからなければ失敗。 |
| 本体からの応答 [L783](../../crates/codex-harness/src/validate.rs#L783) | `checks/config.load` の状態と設定解析が `ok` で、起動警告がなく、フックとスキルの個別警告数が 0 または未記載なら設定の確認は合格。認証など他の項目の失敗は別途確認する。 |
| 応答が別形式 [L784](../../crates/codex-harness/src/validate.rs#L784) | 期待する結果がない、起動できない、20 秒の期限を超えた、出力が上限を超えた場合は不合格。 |

検査件数は配布元のファイルや利用者側に加えたスキルにより変わります。設定が読めることと、実際の依頼で全フックが呼ばれることは別に確かめます。

**原文**　[`validate.rs L815`](../../crates/codex-harness/src/validate.rs#L815)

[この章の先頭へ](#chapter)

<a name="doctor"></a>

## doctor で端末を点検する

`codex-harness doctor --json` は全体の `ok` と検査ごとの `name`、`passed`、`advisory`、`detail` を返します。参考項目の失敗だけでは全体は失敗になりません。

| 項目 | どう読むか |
| --- | --- |
| 本体 [L110](../../crates/codex-harness/src/doctor.rs#L110) | `codex --version` と `git --version` の実行をそれぞれ 4 秒まで確認する。作業対象の中にあるコマンドは使わない。 |
| リンクの健全性 [L134](../../crates/codex-harness/src/doctor.rs#L134) | 設定ルート直下と、`rules`、`agents`、`skills` 直下の隠し項目以外でリンク切れを調べる。全階層の点検ではない。 |
| 個人の設定 [L213](../../crates/codex-harness/src/doctor.rs#L213) | `config.toml` はリンクでない通常ファイルが必要。消失や別形式も失敗。 |
| 補助プログラム [L255](../../crates/codex-harness/src/doctor.rs#L255) | 一括導入では `hooks.json` の 7 イベントと呼び出し先、プラグインでは有効化設定と一括導入との重複を確認。実際の登録・信頼は `status` や `/hooks` で照合する。 |
| ポリシー [L57](../../crates/codex-harness/src/doctor.rs#L57) | 導入方式に応じた `harness-policy.toml` の存在と読み込みを確認する。 |
| 参考ツール [L337](../../crates/codex-harness/src/doctor.rs#L337) | `jq`、`rg`、`fd`、`gh`、`python3` の有無を表示。`rg` は Codex 同梱の候補も調べる。Sol 連携や開発検査にはそれぞれ必要なツールを用意する。 |
| 保存先 [L374](../../crates/codex-harness/src/doctor.rs#L374) | `state/` と `telemetry/` は実ディレクトリで権限 700 が必要。作成・削除を試す。プラグインで未作成なら親の権限と書き込みを調べる。 |
| 実際の通知 [L89](../../crates/codex-harness/src/doctor.rs#L89) | `--notify-test` を付けたときだけ試す。送信できない場合は参考扱い。 |

`validate` は主にファイルの内容と参照先、`doctor` は主に配置と環境を調べます。両方通っても、検証スクリプトが正しい失敗を拾うかは別の問題です。

**原文**　[`doctor.rs L30`](../../crates/codex-harness/src/doctor.rs#L30) · [`doctor.rs L447`](../../crates/codex-harness/src/doctor.rs#L447)

[この章の先頭へ](#chapter)

<a name="sync"></a>

## 設定同期で変わるもの

`codex-harness sync-config` は、指定した基準ファイルを個人設定に統合します。たとえば独自の推論強度が基準側の `high` に変わることがあります。先に `--check` で違いの有無を確認してください。

| 項目 | どう読むか |
| --- | --- |
| `--base FILE` [L160](../../crates/codex-harness/src/cli.rs#L160) | 必須。取り込む基準ファイル。このリポジトリでは `codex/config.base.toml`。 |
| `--target FILE` [L216](../../crates/codex-harness/src/sync_config.rs#L216) | 反映先。省略時は設定ルートの `config.toml`。空なら空の表として扱い、不正な TOML や壊れたリンクはエラー。 |
| `--check` [L228](../../crates/codex-harness/src/sync_config.rs#L228) | 書き込まない。既存の通常ファイルに基準の全項目が同じ値で入っていれば 0。欠落、値の違い、リンク、読込失敗などは 1。両方指定したときは表示より確認を優先。 |
| `--dry-run` [L245](../../crates/codex-harness/src/sync_config.rs#L245) | 書き込まず統合後の全文を表示。端末固有の設定も含みうるため出力をそのまま共有しない。 |
| 統合の規則 [L19](../../crates/codex-harness/src/sync_config.rs#L19) | 同じキーが双方で表なら中を再帰的に統合。値や配列なら基準側が置き換える。反映先だけにあるキーは残る。 |
| 通常実行 [L135](../../crates/codex-harness/src/sync_config.rs#L135) | 既に合っていれば書き直さない。変更時には基準の先頭の `#:schema` 指示を残し再構成する。他のコメントや元の整形は失われうる。 |

**例**　反映先だけにあるプロジェクトの設定は残ります。同じキーに別の推論強度があれば基準が優先します。単独で同期するときは自分で退避してください。

**原文**　[`sync_config.rs L60`](../../crates/codex-harness/src/sync_config.rs#L60) · [`sync_config.rs L216`](../../crates/codex-harness/src/sync_config.rs#L216)

**関連**　[導入スクリプトが行う変更](#installer)

[この章の先頭へ](#chapter)

<a name="installer"></a>

## 導入スクリプトが行う変更

`scripts/install.sh` は実行ファイル、設定、リンク、記録場所を変更する処理です。検査だけを行うコマンドではありません。

| 項目 | どう読むか |
| --- | --- |
| 引数と場所 [L13](../../scripts/install.sh#L13) | `-h`、`--help` は説明を表示。未知の引数は 2。`CODEX_HOME` と `BIN_DIR` が未指定なら `~/.codex` と `~/.local/bin`。 |
| ビルド [L61](../../scripts/install.sh#L61) | 通常は Cargo で `--release --locked` ビルド。`CARGO_TARGET_DIR` にも対応し、成果物を権限 755 で配置。`--skip-build` は既に `BIN_DIR` に実行可能な本体がある場合に使う。 |
| 退避 [L89](../../scripts/install.sh#L89) | 必要になったときだけ `backup-pre-harness-日時.識別子` を設定ルートに作る。同じリンクなら維持。置換が必要な既存項目は相対位置を保って移し、欠けた元はスキップ。 |
| 共通の 5 項目 [L129](../../scripts/install.sh#L129) | `AGENTS.md`、`hooks.json`、`harness-policy.toml`、`rules`、`agents` のリンクを作る。独自の `BIN_DIR` では `hooks.json` に実際の実行先を書き込んで配置する。個人用 TOML は別に同期する。 |
| プロファイルと手順 [L218](../../scripts/install.sh#L218) | プロファイルはファイルごと、各スキルはディレクトリごとにリンク。`skills` 自体がリンクなら退避して実ディレクトリを作る。システム用は対象外。 |
| 状態と記録 [L246](../../scripts/install.sh#L246) | `state/` と `telemetry/` を作り、700 にする。最後に退避の有無と厳格検査・診断の案内を表示する。 |

`--skip-build` でも設定側の処理は進みます。途中の失敗で、それ以前のすべての変更が自動的に戻る保証はありません。退避対象は設定類であり、旧バイナリの自動退避は含みません。

**原文**　[`install.sh`](../../scripts/install.sh) · [`install.sh L136`](../../scripts/install.sh#L136)

[この章の先頭へ](#chapter)

<a name="replacement"></a>

## 個人設定がリンクだった場合

通常ファイルの `config.toml` を残すため、導入スクリプトと同期処理で役割を分けています。

| 項目 | どう読むか |
| --- | --- |
| 通常ファイル [L207](../../scripts/install.sh#L207) | 導入処理は先に `--check` を呼ぶ。基準と異なるなどで確認が通らなければ、同期前に現在のファイルをコピーして退避。 |
| 読めるリンク [L174](../../scripts/install.sh#L174) | 導入処理はリンク先の内容をコピーして退避。同期処理はリンク元の位置に通常ファイルを置く。元のリンク先を書き換えない。 |
| リンク切れ [L180](../../scripts/install.sh#L180) | 配布元の旧 `codex/config.toml` を指している場合のみ、Git の履歴から最新の追加・変更時点の内容を探す。退避先に元の参照と回収結果を残す。 |
| 復旧できない場合 [L96](../../crates/codex-harness/src/sync_config.rs#L96) | 自動回収できなければエラーで中断。同期コマンド単独も、壊れたリンクの先を空とみなして書き込むことはしない。 |
| 置き換え方 [L158](../../crates/codex-harness/src/sync_config.rs#L158) | 親ディレクトリを用意。同じ場所に専用の一時ファイルを新規作成し、権限を整えてから名前を変更する。既存の一時ファイルは使わない。 |
| 権限 [L144](../../crates/codex-harness/src/sync_config.rs#L144) | Unix では現行の通常ファイルの許可ビットを引き継ぐ。新規やリンクからの変換は原則 600。権限設定や置換の失敗時は一時物の除去を試みる。 |

同期コマンド単独に導入スクリプトの退避手順は含まれません。設定のコピーにも個人情報が含まれうるので扱いに注意します。

**原文**　[`install.sh L157`](../../scripts/install.sh#L157) · [`sync_config.rs L33`](../../crates/codex-harness/src/sync_config.rs#L33)

[この章の先頭へ](#chapter)

<a name="wtcreate"></a>

## 作業ツリーを追加するとき

Git の worktree は履歴を共有しながら、ブランチごとに別の作業ディレクトリを持つ仕組みです。ここでは配布元の補助コマンドの動作を説明します。

| 項目 | どう読むか |
| --- | --- |
| `worktree create <branch>` [L71](../../crates/codex-harness/src/worktree.rs#L71) | 現在地を含む Git のルートを特定。ブランチ名をもとに新しい作業先を用意する。 |
| 名前 [L20](../../crates/codex-harness/src/worktree.rs#L20) | 前後の空白を除き、空、途中の空白、不正な区切り、連続するドットなどを拒否。スラッシュはハイフンに変える。`feat/search` は `feat-search` になる。 |
| 作成先 [L91](../../crates/codex-harness/src/worktree.rs#L91) | `<親>/<リポジトリ名>-wt/<変換した名前>`。同じ先がすでにあれば中断。異なるブランチ名から同じフォルダー名になることがある。 |
| `--base <ref>` [L111](../../crates/codex-harness/src/worktree.rs#L111) | 新しいローカルブランチの出発点。既存ブランチならそのブランチを使うため、基準を同時指定するとエラー。 |
| `--launch` [L135](../../crates/codex-harness/src/worktree.rs#L135) | 作成先で Codex を起動して終了を待つ。起動失敗が返っても、作業場所の作成自体は済んでいる場合がある。 |
| `--profile <名前>` [L392](../../crates/codex-harness/src/worktree.rs#L392) | 起動時の `codex -p` に渡す。起動しない場合は移動と起動の案内に反映される。 |

作業場所は分かれますが、アクセス権や外部サービスまで分離されるわけではありません。アプリや案件に別の配置規約がある場合はそちらも確かめます。

**原文**　[`cli.rs L92`](../../crates/codex-harness/src/cli.rs#L92) · [`worktree.rs L378`](../../crates/codex-harness/src/worktree.rs#L378)

[この章の先頭へ](#chapter)

<a name="wtlist"></a>

## 作業ツリー一覧の各項目

`codex-harness worktree list --json` の各要素は作業場所 1 件です。通常表示では種類、ブランチ、変更の有無、場所を表示します。

| 項目 | どう読むか |
| --- | --- |
| `path` | 作業ディレクトリ。実体のパスを取得できたときはその値を使う。 |
| `branch` ／ `head` | ローカルブランチ名と先端の版。特定のブランチを指していなければ通常表示は `(detached)`。 |
| `bare` | 作業用ファイルを持たない Git リポジトリかどうか。 |
| `locked` | Git がロック中と報告しているか。 |
| `prunable` | Git が不要な管理情報を整理できると報告しているか。ここでは削除しない。 |
| `dirty` ／ `changed_files` [L241](../../crates/codex-harness/src/worktree.rs#L241) | `git status --porcelain` の空でない行の有無とその数。未追跡のディレクトリなどが 1 行にまとまる場合がある。 |
| `is_main` | Git の一覧の最初の作業場所を主とみなす。ブランチの名前が main かどうかとは別。 |
| `managed_by_harness` | 親ディレクトリの名前が `-wt` で終わるかによる推定。作った人や管理権限を保証しない。 |

**注意**　この一覧は Git 状態取得に失敗した場合も `false` と 0 を返します。削除の安全性や変更がないことを一覧表示だけで確定しないでください。Stop の判定では別の取得処理を使います。

**原文**　[`worktree.rs L6`](../../crates/codex-harness/src/worktree.rs#L6) · [`worktree.rs L161`](../../crates/codex-harness/src/worktree.rs#L161) · [`worktree.rs L408`](../../crates/codex-harness/src/worktree.rs#L408)

[この章の先頭へ](#chapter)

<a name="wtclean"></a>

## clean が削除するもの

`codex-harness worktree clean` は一覧を整理するだけの処理ではありません。作業場所を取り除き、その後ローカルブランチの削除も試みます。

| 項目 | どう読むか |
| --- | --- |
| 対象 [L312](../../crates/codex-harness/src/worktree.rs#L312) | 入力したブランチ、または名前を変換したフォルダー名に最初に一致する項目。`managed_by_harness` が真のものだけに限定する条件はない。 |
| 主の作業場所 [L323](../../crates/codex-harness/src/worktree.rs#L323) | 一覧で最初の作業場所は対象にできない。 |
| 通常の拒否条件 [L330](../../crates/codex-harness/src/worktree.rs#L330) | 変更ありなら中断。ブランチ名があれば統合済みかも調べる。ブランチに属さない状態では名前による統合確認は行わない。 |
| 統合の判定 [L260](../../crates/codex-harness/src/worktree.rs#L260) | ブランチの先端が主の `HEAD` または存在するローカルの `main`、`master` の祖先か調べる。同じ内容を別のコミットにまとめた場合は未統合と見えることがある。 |
| `--force-dirty` | 未コミットや未統合に対する事前確認を省いて Git に強制削除を要求する指定。未保存の作業を失うおそれがあるので明示的な承認が必要。 |
| 取り除いた後 [L366](../../crates/codex-harness/src/worktree.rs#L366) | Git の通常のブランチ削除を試みる。この追加削除の終了結果は返り値に含まれず、成功表示でもブランチが残りうる。 |

対象のパス、ブランチ、未保存の変更、統合の根拠を確認し、利用者の意図した対象以外を巻き込まないようにします。

**原文**　[`worktree.rs L303`](../../crates/codex-harness/src/worktree.rs#L303) · [`worktree.rs L453`](../../crates/codex-harness/src/worktree.rs#L453)

[この章の先頭へ](#chapter)

<a name="github"></a>

## Issue と PR の書式

GitHub に用意された入力欄を日本語にすると次の意味です。共通スキルの下書き用資料と、このリポジトリの提出用書式は別のファイルです。

| 項目 | どう読むか |
| --- | --- |
| [不具合　`bug`](../../.github/ISSUE_TEMPLATE/bug.md) | 題名の接頭辞は `fix`。期待と現実の違い、再現手順、不具合を捕まえる試験が通ること、回避策で済ませず原因を直したこと。 |
| [機能　`enhancement`](../../.github/ISSUE_TEMPLATE/feature.md) | 題名の接頭辞は `feat`。何を解決したいか、できたと判断できる条件、含めないこと。 |
| [開発作業　`chore`](../../.github/ISSUE_TEMPLATE/task.md) | 整理、道具、文書などの作業。必要な理由、合格条件、対象外の範囲。 |
| [`Closes #` ／ `Why`](../../.github/PULL_REQUEST_TEMPLATE.md) | 対応する Issue 番号と、なぜこの変更が必要だったか。 |
| [`What changed` ／ `Scope`](../../.github/PULL_REQUEST_TEMPLATE.md) | 変更内容と、今回含めた範囲・含めなかった範囲。 |
| [`Tradeoffs` ／ `Blast Radius`](../../.github/PULL_REQUEST_TEMPLATE.md) | 何を優先して何を譲ったか。影響を受ける利用者、機能、連携先。 |
| [`Verification`](../../.github/PULL_REQUEST_TEMPLATE.md) | 実行したテスト、静的検査や型検査をコマンドとともに記す。未実行のものにチェックを入れない。 |

外部への送信には明示承認が必要です。書式が存在すること自体は、書き込みやマージの許可を意味しません。

**原文**　[`pr-template.md`](../../codex/skills/commit-and-pr/references/pr-template.md) · [`commit-and-pr/SKILL.md`](../../codex/skills/commit-and-pr/SKILL.md)

[この章の先頭へ](#chapter)

<a name="cargo"></a>

## Rust の構成と依存関係

ルートの `Cargo.toml` は作業単位を `crates/codex-harness` に指定。依存解決方式は 2。実行ファイルの入口は `src/main.rs` です。

| 項目 | どう読むか |
| --- | --- |
| [パッケージ](../../crates/codex-harness/Cargo.toml) | `codex-harness 0.2.0`、Rust の版指定は `1.85`、エディションは `2021`。同じパッケージ版でも中身は変わるのでコミットも確認する。 |
| `chrono` | 時刻と期間の計算。既定機能を外し、時計と標準ライブラリの機能を使う。 |
| `clap` ／ `dirs` | コマンドの引数、サブコマンドの解析と、利用者のホームディレクトリの取得。 |
| `globset` ／ `regex` | ファイルパスのパターン照合と、文字列の正規表現による点検や置換。 |
| `serde` ／ `serde_json` | Rust のデータ構造と保存・受信形式の変換。フック入力、状態ファイル、記録、診断出力に使う。 |
| `toml` | 設定ファイルの読み取り、統合、書き出し。 |
| `tempfile` [L23](../../crates/codex-harness/Cargo.toml#L23) | 開発・試験用。独立した一時ディレクトリを作って動作を確かめる。 |
| [`Cargo.lock`](../../Cargo.lock) | 間接的な依存も含めて解決した版を固定。`--locked` は更新が必要なら失敗、`--offline` はネットワークから取得しない指定。 |

配布元の `.gitignore` はビルド先、macOS の管理ファイル、`codex/tmp/`、個人用 `codex/config.toml`、作業ツリー・作業用ディレクトリを対象にしています。

**原文**　[`Cargo.toml`](../../Cargo.toml) · [`crates/codex-harness/Cargo.toml`](../../crates/codex-harness/Cargo.toml) · [`.gitignore`](../../.gitignore)

[この章の先頭へ](#chapter)

---

[← 状態と記録の読み方](telemetry.md) · [目次](README.md) · [テストと入力例 →](tests.md)
