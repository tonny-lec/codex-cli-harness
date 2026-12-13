[日本語ガイド](README.md) · [検証スクリプトの仕様](project.md) · [終了理由の一覧](stop.md#reason1)

# ひな型から検証を動かす

検索欄に空白だけを送ったときは `empty`、検索語があるときは `search` を返す小さな Bash プログラムを作ります。ひな型のまま、バグのある状態、修正後の 3 回で、`Stop` の記録がどう変わるかを観察します。

[README の開発者向けのビルド](../../README.md#sample)を終えたら、リポジトリのルートで次のブロックをまとめて実行してください。Git、Bash、`mktemp` を使います。Codex には接続しません。作業先と記録先は一時ディレクトリ内で分けています。成功時には OS の通知が出ることがあります。

## 1 回の実験で 3 通りの結果を見る

```bash
(
  set -eu
  root=$(pwd -P)
  h="$root/target/release/codex-harness"
  test -x "$h"
  demo=$(mktemp -d)
  printf '実験用ディレクトリ %s\n' "$demo"
  mkdir "$demo/settings"
  cp codex/harness-policy.toml "$demo/settings/"
  git init -q "$demo/app"
  bash codex/skills/project-init/scripts/scaffold.sh "$demo/app"
  cd "$demo/app"

  run_stop() {
    "$h" --codex-home "$demo/settings" hook stop < "$root/tests/fixtures/stop.json"
  }

  echo '1. ひな型のまま検証する'
  if ./.codex/verify.sh --fast; then
    echo '未設定を検出できませんでした' >&2
    exit 1
  else
    test "$?" -eq 78
  fi
  run_stop

  echo '2. 空白だけの入力で失敗することを確認する'
  cat > search.sh <<'APP'
printf '%s\n' search
APP

  cat > .codex/verify.sh <<'CHECK'
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$#" -gt 1 ]; then exit 2; fi
if [ "$#" -eq 0 ]; then set -- --fast; fi
case "$1" in
  --fast) ;;
  --full) bash -n search.sh ;;
  *) exit 2 ;;
esac
normal=$(bash search.sh 'codex')
blank=$(bash search.sh '   ')
if [ "$normal" != search ]; then echo '通常の検索に失敗' >&2; exit 1; fi
if [ "$blank" != empty ]; then echo '空白を検索語として受け付けた' >&2; exit 1; fi
echo '2 件合格'
CHECK

  for mode in --fast --full; do
    if ./.codex/verify.sh "$mode"; then
      echo "失敗を検出できませんでした $mode" >&2
      exit 1
    else
      test "$?" -eq 1
    fi
  done
  run_stop

  echo '3. 空白と通常の検索を分け、同じ検証を再実行する'
  cat > search.sh <<'APP'
case "$1" in
  *[![:space:]]*) printf '%s\n' search ;;
  *) printf '%s\n' empty ;;
esac
APP

  ./.codex/verify.sh --fast
  ./.codex/verify.sh --full
  run_stop
  "$h" --codex-home "$demo/settings" telemetry summary --days 1 --json
)
```

## どの結果を確認するか

| 回 | スクリプトの終了値 | `stop_reasons` の項目 | `verification_outcomes` の項目 |
| --- | --- | --- | --- |
| 1 | `78` と専用の識別文字列 | `VERIFY_UNCONFIGURED` | `not_run` が 1 件 |
| 2 | `1`、空白の検査が失敗 | `VERIFY_FAILED` | `failed` が 1 件 |
| 3 | `0`、2 件合格 | `VERIFY_PASSED` | `passed` が 1 件 |

2 回目の `run_stop` は `"decision":"block"` を含む JSON を返します。フックのプロセスはこの JSON を正常に返したので終了値は `0` です。**テスト自体の終了値とフックの終了値は別々に読みます。**

3 回目はスクリプトの成功に加え、実行の前後で変更内容が同じだったことを確認しています。直接実行した `--fast` と `--full` はフックの集計に含まれません。`run_stop` が起動するのは毎回 `--fast` だけです。

実験のファイルは最初に表示された一時ディレクトリに残ります。中の `app/` と `settings/` を確認してから、一時ディレクトリ単位で片付けられます。

## 自分のプロジェクトに移す

1. CI やビルド設定から、実際に使っている試験・静的解析・ビルドのコマンドを確認します。
2. 設定をプロジェクトに置けるなら通常配置、別に保ちたいなら外側のディレクトリを使います。[配置の例](project.md#layout)を確認して、次のうち該当する一つを選びます。
3. 作成されたスクリプトの `--fast` と `--full` の両方を案件のコマンドに置き換えます。ひな型の `78` が消えただけで完了にはできません。

| 置き方 | ハーネスのクローンから実行する例 | Codex を起動する場所 |
| --- | --- | --- |
| 通常 | `bash codex/skills/project-init/scripts/scaffold.sh ../app` | `../app` |
| 入れ子 | `bash codex/skills/project-init/scripts/scaffold.sh --nested ../outer ../outer/app` | `../outer` |
| 兄弟 | `bash codex/skills/project-init/scripts/scaffold.sh --nested ../outer ../app` | `../outer` |
| 旧形式 | `bash codex/skills/project-init/scripts/scaffold.sh --nested --profile legacy ../outer ../outer/app` | `../outer` |

ここでの `app` は既存の Git リポジトリのルートです。外側のスクリプトは外側で起動するため、検査前に開発先へ移動します。たとえば入れ子の標準配置なら `.codex/verify.sh` で `cd "$(dirname "$0")/../app"` と書けます。兄弟配置や旧形式ではスクリプトの位置から移動先を計算し直してください。

既存のファイルは自動更新されません。作業コピーで既知の失敗と正常な入力の両方を試し、対象ディレクトリ、試験件数、終了値を確かめます。通常の起動で反応がなければ [検証が動かないとき](troubleshooting.md#stop) を参照してください。
