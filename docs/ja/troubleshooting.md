[日本語ガイド](README.md) · [導入と復元](install.md) · [終了理由を引く](stop.md#reason1)

# トラブルシューティング

[導入と起動](#setup) · [操作を止められた](#before) · [検証が動かない](#stop) · [失敗から戻れない](#block) · [記録を読めない](#records)

最初に、いつ問題が起きたかを確認します。コマンドを使う前なら `PreToolUse`、編集の直後なら `PostToolUse`、応答を終えるときなら `Stop` が手がかりです。

<a name="setup"></a>

## 導入と起動

### プラグインを使う場合

| 症状 | 確認すること |
| --- | --- |
| `plugin` が見つからない | `codex --version` と `codex plugin --help` を確認。動作確認に使った版は 0.177.4。複数の CLI があるなら `command -v codex` で呼び出し先を調べる。 |
| 最初のコマンドで止まる | `git --version` と GitHub への接続を確認。`codex plugin marketplace list` で既存登録の場所を確かめる。同名の別の配布元を削除しない。 |
| 追加に失敗した | 登録済みの配布元が正しいことを確認してから [更新手順](install.md#update) を試す。中止するなら今回追加した項目だけを [解除](install.md#remove) する。 |
| `codex-harness` が見つからない | プラグインは同梱した本体を内部から呼ぶ。ターミナルで `status` などを使いたい場合は [補助ツール](install.md#brew) を導入する。 |
| スキルが出ない | 新しいセッションを開く。`/plugins` で有効性を確認し、`$harness:project-init` のように接頭辞を付ける。 |
| 信頼したのに実行できない | `uname -s`、`uname -m`、Linux なら `getconf GNU_LIBC_VERSION` を確認。[配布対象](install.md#download) と照合する。OS の実行制限や同名のリンクがある場合は、安全を確認してから対処する。 |
| フックが二度動く | `/hooks` で従来のフックとプラグインの両方がないか調べ、[移行手順](install.md#migrate) で整理する。 |

### 一括導入を使う場合

標準の場所に一括導入した場合は次のコマンドを順に実行します。出力にはローカルのパスなどが含まれます。

```bash
"$HOME/.local/bin/codex-harness" validate --strict
"$HOME/.local/bin/codex-harness" doctor --json
```

| 症状 | 確認すること |
| --- | --- |
| `cargo` がない、コンパイルできない | `cargo --version` と `rustc --version` を確認します。初回は依存パッケージを取得します。[開発手順](../../CONTRIBUTING.md)のオフライン検査は取得後に実行します。 |
| `built binary missing` | インストーラーはクローン直下の `target/release` を調べます。Cargo の出力先を変更していないか確認します。 |
| `codex-harness` が見つからない | 上の絶対パスで呼べるなら `PATH` を確認します。ビルドだけでは配置されません。`--skip-build` も配置を省略します。 |
| リンク切れ、または `config.toml` がリンク | クローンの移動や削除を確認します。設定の原本を確保してから [復元手順](install.md#restore) を参照してください。 |
| `skills/…/SKILL.md: failed to read` | 既存の独自スキルも検査対象です。対象ディレクトリに `SKILL.md` があるか、読めるかを確認します。冒頭には名前と説明も必要です。[検査項目](cli.md#strict) |
| `doctor` で `passed: false` | 同じ項目の `advisory` と `detail` を読みます。例として `fd` がなくても参考項目だけなら全体は `ok: true` です。 |
| フックが呼ばれない | `CODEX_HOME`、[定義ファイル](../../codex/hooks.json)、実行ファイルの位置を照合します。新しいセッションの `/hooks` で読み込まれた定義と信頼状態を確認してください。[公式手順](https://developers.openai.com/codex/hooks/) |
| 起動時にモデルが使えない | `config.toml` と選択した [プロファイル](configuration.md#profile) を確認します。配布時のモデル名は環境に合わせて変更してください。 |
| `POLICY_LOAD_FAILED` | [ポリシー](../../codex/harness-policy.toml)の場所、読込権限、TOML、パターンを確認します。[イベントごとに異なる挙動](hooks.md#policyfail) も参照してください。 |

<a name="before"></a>

## 編集やコミットの前に操作を止められた

| 理由コード | 確認すること |
| --- | --- |
| `PROTECTED_PATH` | ファイル名を変える場合は、元のパスと移動先の両方を[保護パターン](hooks.md#protect)と照らし合わせます。設定例を作るときは実データを含めず、配布用のひな型を使います。 |
| `GIT_CONTEXT_UNKNOWN` | 対象の作業場所で `git --version`、`git rev-parse --show-toplevel` と `git symbolic-ref --quiet HEAD` を確認します。別の Git 作業場所を指す環境変数やオプション、ブランチから離れた状態、実行権限や接続の問題を切り分けます。保護設定は維持してください。 |
| `PROTECTED_BRANCH_COMMIT` | [実行場所の決まり方](hooks.md#workdir)を確認します。実際の作業先で `git status -sb` を実行し、ブランチと未コミットの差分を確認してから作業ブランチで進めます。 |

期待と違う場合は、[回帰テストの入力例](tests.md#guard-cases)とツールが渡した項目を手元で比較します。報告には架空のフォルダー名と操作を使ってください。

<a name="stop"></a>

## 修正したのに検証が動かない

1. Codex を起動した場所と検査対象の Git ルートを区別します。開発先で `git rev-parse --show-toplevel` と `git status --short` を実行します。
2. 外側から検査する場合は、外側の [`.codex-harness-profile`](project.md#marker) と `project_rel` を確認します。内側のリポジトリを直接開くと異なる経路を通ります。
3. 内容を確認した上で、検証の入口がある場所から `./.codex/verify.sh --fast` を実行します。旧形式は `./verify.sh --fast` です。実行コマンド、対象ディレクトリ、試験件数、終了値を控えます。

| 理由コード | 調べる箇所 |
| --- | --- |
| `CLEAN_TREE` | 既定では対象に未コミットの変更がないと検証を省略します。直前のコミットや外側の変更を確認したい場合は、必要な検査を手動で実行します。 |
| `NOT_A_GIT_REPO` ／ `INVALID_VERIFY_TARGET` | 起動場所、目印の内容、対象の Git ルート、検査スクリプトやディレクトリがリンクになっていないかを調べます。 |
| `NO_VERIFY_CONTRACT` | 選んだ起動場所に検証の入口がありません。[配置と生成](project.md#scaffold) を確認します。 |
| `VERIFY_UNCONFIGURED` | ひな型が残っています。高速・全体の両方に本物の検査を登録し、[失敗例と成功例](tutorial.md)を確認します。 |
| `VERIFY_INPUT_UNKNOWN` | 保護された変更や読み取れない対象、変更されたサブモジュールなどで、内容の照合ができなかった可能性があります。検査の実行有無も確認し、最終状態を手動で検証します。 |
| `STOP_HOOK_ACTIVE_LOOP_GUARD` | 再入を避けるための処理です。直前の失敗理由と修正後に実行した検査を確認します。 |

<a name="block"></a>

## 検査が失敗する、応答が差し戻される

- **`VERIFY_FAILED`**　自分で同じコマンドを実行し、最初のエラーを見ます。フックに返るのは出力の末尾だけです。
- **`VERIFY_TIMEOUT`**　既定の検査上限は 120 秒です。入力待ち、ネットワーク、終わらない子プロセスを調べます。高速検査を絞る場合も必要な検査を全体検証に残します。
- **`VERIFY_INPUT_CHANGED`**　検査がファイルを書き換えていないか、同時編集がなかったかを調べます。差分を確認して落ち着いた状態で再実行します。
- **`STOP_GUARD_VIOLATION`**　追加行、端末固有のパス、外側に置くべき設定などを [点検条件](stop.md#diffguard) と見比べます。
- **`STOP_MAX_BLOCKS_REACHED` ／ `STOP_STATE_SAVE_FAILED`**　応答を終えられても、直前の検査結果は合格に変わりません。[状態ファイル](telemetry.md#state) の保存先と権限も確認します。

<a name="records"></a>

## 実行したのに記録を読めない

プラグインは [専用の保存先](telemetry.md#plugin-data) を確認します。一括導入なら次のコマンドを使います。

```bash
"$HOME/.local/bin/codex-harness" telemetry summary --days 7 --json
```

`by_event` の `Stop` が入力件数です。`stop_reasons` は処理理由、`verification_outcomes` は検査の実施結果です。`stop_blocks` だけでは合格率を計算できません。0 件なら、実行時と同じ設定ルートか、集計期間、保存権限を確認します。検証スクリプトだけを直接実行しても Stop のイベントは増えません。

解決しない場合は [報告方法](../../CONTRIBUTING.md) と [共有してよい情報](../../SECURITY.md) を確認してください。
