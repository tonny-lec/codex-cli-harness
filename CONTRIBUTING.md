# 開発と貢献の手引き

[日本語ガイド](docs/ja/README.md) · [テストの一覧](docs/ja/tests.md) · [実装の索引](docs/ja/implementation.md) · [Security](SECURITY.md)

日本語・英語のどちらでも報告や提案を受け付けます。説明でつまずいた箇所、実行環境による違い、再現できる不具合は、コードの修正がなくても有用な情報です。

## まず報告する

[既存の Issue](https://github.com/tonny-lec/codex-cli-harness/issues) を検索してから、[不具合](.github/ISSUE_TEMPLATE/bug.md)、[機能提案](.github/ISSUE_TEMPLATE/feature.md)、[文書や開発作業](.github/ISSUE_TEMPLATE/task.md) の書式を選びます。

- 不具合なら OS、`codex --version`、`rustc --version`、対象コミット、最小の再現手順、期待した結果、実際の結果を含めます。
- フックの問題ならイベント名、`decision`、`reason_code` と、該当する場合は `verification.outcome` を添えます。再現用には [架空のデータ](tests/fixtures/) を使います。
- 文書ならファイル名と見出し、どの操作で困ったかを教えてください。
- 個人設定、会話、認証情報、未公開の脆弱性は [情報の取り扱い](SECURITY.md) に従い、公開の Issue や PR に書かないでください。

## 開発環境を確認する

Git、Bash、Rust と Cargo、rustfmt、Clippy、Codex CLI、`jq` が必要です。検索には `rg`（`doctor` では参考情報）、連携の境界試験と補助スクリプトには Python 3.10 以上を使います。リポジトリのルートから実行します。

```bash
cargo fetch --locked --target "$(rustc -vV | sed -n 's/^host: //p')"
./.codex/verify.sh --fast
```

検査は Cargo をオフラインで呼ぶため、初回は事前に対象環境の依存パッケージを取得します。高速検査は Rust のテスト、Sol がなくても動く Python の境界試験、コマンド規則の照合です。規則の試験は `codex execpolicy check` に判定対象の文字列を渡します。

### Sol 連携を試す

[操作ガイド](docs/ja/sol.md)も参照してください。`cargo build --locked --offline` 後、別途用意した Sol の実行ファイルを `python3 -B tests/sol_integration.py --sol /absolute/path/to/sol` で指定します。架空のデータと Codex の代役を使うためモデルと認証は不要です。承認した実モデル試験とは分けます。配布試験は Git 管理下のファイルで行い、開発用 `scripts/package.py local` は明示した連携ファイルをコミット前にも収録できます。通常の配布元・実行ファイル・認証情報を変更しないでください。

[試験の種類](docs/ja/tests.md#sol-tests)と[実 CLI・比較実験の再現手順](docs/ja/sol-evaluation.md#reproduce)を確認してください。連携の公開契約を拡張する場合は、未導入・旧版での挙動、承認前の停止、故障時の原本の状態も対にして試します。

### 全体検査を普段の設定から分離する

`--full` は上記に加えて書式検査、警告をエラー扱いにした Clippy、リリース用ビルド、配布設定の `validate` を行います。最後の検査では、[フック定義](codex/hooks.json) が指定する実行ファイルの存在と実行権限も確認します。クローンだけの環境では次のように試験用のホームを使えます。

```bash
(
  set -eu
  trial=$(mktemp -d)
  printf '試験用ホーム %s\n' "$trial"
  export PATH="$HOME/.cargo/bin:$PATH"
  export CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
  export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
  export CARGO_TARGET_DIR="$PWD/target"
  export HOME="$trial"
  export CODEX_HOME="$HOME/.codex"
  export BIN_DIR="$HOME/.local/bin"
  cargo build --locked --offline --release
  mkdir -p "$BIN_DIR"
  install -m 0755 target/release/codex-harness "$BIN_DIR/codex-harness"
  bash scripts/install.sh --skip-build
  ./.codex/verify.sh --full
  "$BIN_DIR/codex-harness" validate --strict
  "$BIN_DIR/codex-harness" doctor --json
)
```

この例は依存キャッシュとクローンの `target/` を共有します。未確認のコードを安全に実行するための隔離環境ではありません。手順の終了後は表示された一時ディレクトリを確認し、不要になった試験用ホームを片付けます。

<a name="distribution"></a>

## プラグインと配布物を確認する

対象ファイルを開発ブランチへ push すると、[Distribution](.github/workflows/distribution.yml) が Linux の arm64 と x86_64 で全テスト、リリースビルド、導入試験を実行します。同じブランチへの次の対象 push で古い実行を中止します。`main` への push と手動実行では macOS の arm64 と x86_64 も検査し、各実行の成果物を残します。`main` の手動実行では公開済みの Homebrew formula も試験します。

macOS 固有の変更はマージ前に Actions → Distribution → Run workflow で作業ブランチを選んで確認してください。完了した実行の ID を `RUN_ID` に指定すると、GitHub CLI で検査対象と成否を照合できます。

```bash
gh run view "$RUN_ID" --json event,headBranch,jobs,conclusion | jq -e -f tests/distribution.jq
```

Git、Python 3.10 以降、Codex CLI 0.177.4 で試験できます。手元の CPU 向けにビルドし、リポジトリのルートから実行します。プロジェクトの作業ツリーにある現在のファイルが対象です。

```bash
cargo build --release --locked --offline
python3 -B tests/plugin_install.py target/release/codex-harness
```

[導入試験](tests/plugin_install.py) は一時的な Git リポジトリとホームを作ります。モデルの利用や普段の設定の変更はありません。配布先を実際に更新する操作もありません。[試験ごとの期待値](docs/ja/tests.md#install-tests)を確認できます。

### 配布元と配布ファイルの対応

| ファイル・場所 | 確認すること |
| --- | --- |
| [Distribution](.github/workflows/distribution.yml) | 標準ランナーで対象ごとにテストし、成功したビルドのアーカイブだけを出力する。権限はリポジトリの読み取りのみ。公式アクションはコミット ID で、試験用 Codex CLI は版と SHA-256 で固定する。 |
| [`scripts/package.py`](scripts/package.py) の `archive` | `darwin-arm64`、`darwin-x86_64`、`linux-arm64`、`linux-x86_64` それぞれの実行ファイル、[LICENSE](LICENSE)、[第三者表示](THIRD_PARTY_NOTICES.txt) を格納する。ファイル名と SHA-256 を照合する。 |
| 同スクリプトの `plugin` | 引数は新規の出力先と、1 つ以上の `対象名=実行ファイル`。検証済みの実行ファイル、[起動コマンド](packaging/harness)、フック、ポリシー、Git 管理下のスキルとひな型、ライセンスを集める。 |
| `dist/v0.2.0` | プラグインを `harness/` にだけ置く。中身を生成したソースのコミット、CI の実行番号、4 種の実行ファイルが配布アーカイブと一致することを確認する。 |
| [`marketplace.json`](.agents/plugins/marketplace.json) | `python3 -B scripts/package.py catalog <配布コミットの完全な ID>` の出力と一致すること。バイナリを含む配布ブランチと、利用者が登録する既定ブランチは別である。 |
| [Homebrew](Formula/codex-cli-harness.rb) | 版、OS、CPU、アーカイブの名前、SHA-256 が [Releases](https://github.com/tonny-lec/codex-cli-harness/releases) と一致すること。公開後は既定ブランチで Distribution の手動実行を選ぶと、macOS の 2 種の標準ランナーで実際の tap を試験できる。 |

配布に使う版では、作業ツリーが対象のコミットと一致することを確認します。依存関係が変わったらライセンスやソースの案内も見直します。公開済みのタグや配布物は上書きせず、修正には新しい版を使います。

## 変更を提案する

1. 変更する振る舞いや資料の範囲を Issue で共有します。自分のフォークまたは書き込み権限のあるリポジトリで作業ブランチを作ります。
2. 動作を変える場合は、変更前に失敗する例と、引き続き通る例をテストに残します。フックとプロジェクト生成には [結合テスト](crates/codex-harness/tests/) が使えます。
3. 文書を変えたら、該当するコマンド例を試験用の場所で確かめ、相対リンクと参照行を確認します。スキル名、設定項目、理由コードを変更した場合は [日本語の索引](docs/ja/README.md) も確認します。
4. 最後の編集後に高速検査を実行し、必要な全体検査を行います。対象のファイルだけを選び、ステージした差分を確認してコミットします。
5. [PR の書式](.github/PULL_REQUEST_TEMPLATE.md) に目的、影響、確認した版、実行したコマンドと結果、未確認の範囲を書きます。関連する Issue を閉じる場合は `Closes #番号` を使います。

このリポジトリの検査入口は [`.codex/verify.sh`](.codex/verify.sh) です。利用者のプロジェクトに配る [ひな型](templates/project-codex/.codex/verify.sh) は検査を設定するまで終了値 `78` を返します。
