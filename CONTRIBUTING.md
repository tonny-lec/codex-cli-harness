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

Git、Bash、Rust と Cargo、rustfmt、Clippy、Codex CLI、`jq` が必要です。`doctor` や検索には `rg`、一部の補助スクリプトには Python 3 を使います。リポジトリのルートから実行します。

```bash
cargo fetch --locked --target "$(rustc -vV | sed -n 's/^host: //p')"
./.codex/verify.sh --fast
```

検査は Cargo をオフラインで呼ぶため、初回は事前に対象環境の依存パッケージを取得します。高速検査は Rust のテストとコマンド規則の照合です。規則の試験は `codex execpolicy check` に判定対象の文字列を渡します。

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

## 変更を提案する

1. 変更する振る舞いや資料の範囲を Issue で共有します。自分のフォークまたは書き込み権限のあるリポジトリで作業ブランチを作ります。
2. 動作を変える場合は、変更前に失敗する例と、引き続き通る例をテストに残します。フックとプロジェクト生成には [結合テスト](crates/codex-harness/tests/) が使えます。
3. 文書を変えたら、該当するコマンド例を試験用の場所で確かめ、相対リンクと参照行を確認します。スキル名、設定項目、理由コードを変更した場合は [日本語の索引](docs/ja/README.md) も確認します。
4. 最後の編集後に高速検査を実行し、必要な全体検査を行います。対象のファイルだけを選び、ステージした差分を確認してコミットします。
5. [PR の書式](.github/PULL_REQUEST_TEMPLATE.md) に目的、影響、確認した版、実行したコマンドと結果、未確認の範囲を書きます。関連する Issue を閉じる場合は `Closes #番号` を使います。

このリポジトリの検査入口は [`.codex/verify.sh`](.codex/verify.sh) です。利用者のプロジェクトに配る [ひな型](templates/project-codex/.codex/verify.sh) は検査を設定するまで終了値 `78` を返します。
