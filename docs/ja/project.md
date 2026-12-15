[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 06　プロジェクトの検証設定

**検査の候補だけを知りたいとき**　プロジェクトのルートで Codex に `$harness:project-init 検査候補だけを提示してください。ファイルの変更や検査の実行は不要です。` と依頼します。ターミナルからは補助ツールの [`codex-harness suggest`](cli.md#suggest) を使えます。以下の `scripts/scaffold.sh` はスキルに含まれます。プラグインではスキルが配置場所を解決するため、ソースのクローンは不要です。

[実際のコマンドで試す](tutorial.md) · [展開元のひな型](../../templates/project-codex/) · [生成スクリプト](../../codex/skills/project-init/scripts/scaffold.sh)

- [起動する場所と、調べる場所](#layout)
- [親にツールと資料を置く手順](#workspace)
- [初期化すると何ができるか](#scaffold)
- [初期化が中断したとき](#scaffold-errors)
- [目印の 2 行を読む](#marker)
- [検証スクリプトが返す値](#contract)
- [アプリまで動かす場合](#appcheck)
- [このリポジトリの検査](#selfcheck)

<a name="layout"></a>

## 起動する場所と、調べる場所

ハーネスのルートは検査の入口を置く場所。開発リポジトリは Git の変更を調べる場所です。この二つが別々になる構成があります。

| 配置 | 起動・対象・実行 | 使う場面 |
| --- | --- | --- |
| 同じ場所 | `app/` で起動。`app/` の Git を調べ、同じ場所で `./.codex/verify.sh --fast` を実行。 | プロジェクトに検査の設定を置ける。 |
| 入れ子の標準型 | `outer/` で起動。`outer/dev/` の Git を調べ、外側で `./.codex/verify.sh --fast` を実行。 | 開発側に指示や設定を持ち込みたくない。 |
| 入れ子の legacy | `outer/` で起動。`outer/dev/` の Git を調べ、外側で `./verify.sh --fast` を実行。 | 新しい試験と README も開発側から分離する。 |
| 兄弟フォルダー | `outer/` と `dev/` が同じ親の下。外側で起動し、`../dev` の Git を調べる。 | 標準か legacy を選び、それぞれの入口を使う。 |

**例**　外側だけを編集し、指定した内側に差分がなければ、標準の Stop は `CLEAN_TREE` を返します。外側の修正を確かめる検査は自分で実行します。

**原文**　[`project-init/SKILL.md`](../../codex/skills/project-init/SKILL.md) · [`target.rs L147`](../../crates/codex-harness/src/hooks/target.rs#L147) · [`scaffold.sh L141`](../../codex/skills/project-init/scripts/scaffold.sh#L141)

**関連**　[目印の 2 行を読む](#marker) · [どのリポジトリを調べるか](stop.md#target-order)

[この章の先頭へ](#chapter)

<a name="workspace"></a>

## 親にツールと資料を置く手順

開発先に製品コードだけを置く場合は、親で Codex を起動し、`--nested --profile legacy` を使います。親はローカル Git 管理でも構いません。ここでは既存の `project/` が開発先です。実際の名前に読み替えてください。

```text
workspace/                     ← Codex の起動場所、親の Git ルート
├── docs/                     ← 親が参照する既存の仕様書など
├── tools/                    ← 任意のツール置き場
├── AGENTS.md                 ← 親への指示
├── .codex-harness-profile    ← 検査する開発先の指定
├── verify.sh                 ← 親から実行
├── harness-tests/            ← 追加の検査
└── project/                  ← 別の Git ルート、製品コード
```

**ローカル配布物から新規導入する場合**は、OS と CPU に合うカタログを親の `tools/` などに展開します。以下は展開したフォルダーを `harness-local` と名付け、直下に `.agents/plugins/marketplace.json` と `harness/` がある場合の例です。既にハーネスを使っている場合はフックを二重に登録せず、[更新手順](sol.md#remove)を確認してください。

```bash
codex plugin marketplace add "$PWD/tools/harness-local"
codex plugin add harness@harness-local
```

登録中はカタログを残します。親で新しい Codex セッションを開き、`/hooks` で実行内容を確認します。Sol の導入や登録は任意です。

**プラグイン導入済みの場合**は、親で次のように依頼します。

> $harness:project-init 開発先は ./project です。親の docs/ を参照し、入れ子の legacy 構成で検証を設定してください。開発先のファイルと Git 設定には手を加えず、失敗例と正常例を確認してください。

手動でひな型を用意する場合は、`workspace/` から次を実行します。例ではソースを `tools/codex-cli-harness/` に置いています。別の場所にある場合はスクリプトのパスだけ変えます。

```bash
bash tools/codex-cli-harness/codex/skills/project-init/scripts/scaffold.sh \
  --nested --profile legacy . ./project
git -C ./project status --short
```

1. 親に `profile=legacy` と `project_rel=project` の目印ができます。複数の Git リポジトリがあるときも開発先を明示できます。親の `AGENTS.md` や検査スクリプトが既にあれば保持します。既存の指示がある場合は、資料と開発先の場所をその指示と照合してください。
2. `./verify.sh` の `--fast` と `--full` に実際の検査を設定します。子で動かすコマンドには `(cd -- "./project" && …)` のように実行場所を指定します。親の `harness-tests/` から子を指定して調べる方法も使えます。両方のモードで、失敗する入力と通る入力を確認します。未設定のひな型は終了 78 です。
3. 親で Codex を開き、製品の差分は `git -C ./project diff` で確認します。親の Git で子を追跡する必要はありません。既存の除外設定やサブモジュールには手を加えません。親の資料は必要な範囲で参照し、子にコピーしません。

新しいテストは製品側に置ける場合、`--profile legacy` を省くと親の `.codex/verify.sh` を使います。いずれの配置も [Stop](stop.md#target-order) は指定した子の差分だけを調べます。親の資料だけを変更したときは必要な検査を別に実行します。

**ソース版**では、親で [`project-layout` と `suggest`](cli.md#suggest) を使えます。任意の [Sol 連携](sol.md#workspace) も同じ目印を使います。利用には親での明示的な登録と依頼が必要です。

<a name="scaffold"></a>

## 初期化すると何ができるか

`$project-init` は名前を指定して呼び出す手順です。以下は [スキルのディレクトリ](../../codex/skills/project-init/) から実行する例です。対象を確認してから実行してください。クローン直下から試す場合は [検証チュートリアル](tutorial.md) を参照してください。

| 目的 | 呼び出し例と作成物 |
| --- | --- |
| 通常 | `scripts/scaffold.sh app`<br>`AGENTS.md`、`.codex/verify.sh`、`.codex/config.toml`、`.codex/skills/verify-app/SKILL.md` を不足分だけ作る。 |
| 標準の入れ子 | `scripts/scaffold.sh --nested outer outer/dev`<br>外側に `AGENTS.md`、`.codex/verify.sh` と配置の目印を置く。プロジェクト用の設定とスキルはコピーしない。 |
| legacy | `scripts/scaffold.sh --nested --profile legacy outer outer/dev`<br>外側に `AGENTS.md`、`verify.sh`、目印と `harness-tests/` を用意する。新規の指示書ではコマンドのパスも直す。 |
| ひな型の元 [L6](../../codex/skills/project-init/scripts/scaffold.sh#L6) | 既定は配布元の `templates/project-codex`。環境変数 `CODEX_HARNESS_TEMPLATE_DIR` があればそちらを使う。 |
| 既存ファイル [L57](../../codex/skills/project-init/scripts/scaffold.sh#L57) | 通常のファイルは `[skip]`、新規は `[create]`。新規の検査には実行権を付ける。既存の内容や古い案内までは更新しない。 |

対象省略時は現在地です。`--profile=legacy` も使え、legacy は `--nested` の有無にかかわらず外側の処理に入ります。`-h` と `--help` は使い方を表示します。

**原文**　[`scaffold.sh`](../../codex/skills/project-init/scripts/scaffold.sh) · [`project-init/SKILL.md`](../../codex/skills/project-init/SKILL.md)

[この章の先頭へ](#chapter)

<a name="scaffold-errors"></a>

## 初期化が中断したとき

`scaffold.sh` は既存の配置を黙って切り替えません。先にフォルダーや目印が作られる場合があります。やり直す前に、どこまで作られたかを見ます。

| 項目 | どう読むか |
| --- | --- |
| 引数 [L12](../../codex/skills/project-init/scripts/scaffold.sh#L12) | 未知のオプション、標準と legacy 以外のプロファイル、値の欠落、位置引数の超過は終了 2。ひな型のディレクトリがなければ終了 1。 |
| リンク [L91](../../codex/skills/project-init/scripts/scaffold.sh#L91) | 標準では `.codex`、legacy では `harness-tests` を確認。開発先との重複やリンクを拒否する。通常配置ではさらに `skills` と `verify-app` も確認。検査ファイル自体を含め、該当するリンクは終了 2。 |
| 開発先の省略 [L109](../../codex/skills/project-init/scripts/scaffold.sh#L109) | 外側直下の通常の子フォルダーから `.git` を持つ候補を探す。候補が複数なら対象を明示。見つからない場合も中断。 |
| 位置関係 [L128](../../codex/skills/project-init/scripts/scaffold.sh#L128) | `git rev-parse --show-toplevel` が開発先の実体と一致すること。外側と開発先が同一、または外側が開発先の中にある指定は中断。 |
| 相対パス [L141](../../codex/skills/project-init/scripts/scaffold.sh#L141) | 直下以外も扱える。必要時は Python 3 で相対化し、改行・復帰・前後の空白がある値は書かない。 |
| 既存の目印 [L150](../../codex/skills/project-init/scripts/scaffold.sh#L150) | 生成予定の 2 行と比較する。末尾の改行を除き不一致、非通常ファイル、リンクは中断。通常配置で目印がある場合も中断。 |

既存ファイルを保持しても、そこで正しい検査が動く保証はありません。`--fast` と `--full` の両方で、意図的に失敗する例と通る例を確認します。

**原文**　[`scaffold.sh`](../../codex/skills/project-init/scripts/scaffold.sh)

[この章の先頭へ](#chapter)

<a name="marker"></a>

## 目印の 2 行を読む

`.codex-harness-profile` は検証対象の指定です。CLI の推論強度を選ぶ `--profile` とは別の仕組みです。

```ini
profile=standard
project_rel=dev
```

| 項目 | どう読むか |
| --- | --- |
| `profile` [L108](../../crates/codex-harness/src/hooks/target.rs#L108) | `standard` なら `.codex/verify.sh`、`legacy` なら `verify.sh`。読み取り側では省略時に標準を選ぶ。 |
| `project_rel` [L113](../../crates/codex-harness/src/hooks/target.rs#L113) | 外側を起点とする相対パス。必須。`dev`、`team/app`、`../dev` が例。`.` は同じ場所を表す。引用符で囲む形式ではない。 |
| 行の形式 [L93](../../crates/codex-harness/src/hooks/target.rs#L93) | 最初の `=` で分け、前後の空白を取る。空行と先頭が `#` の行を無視。未知のキー、重複、空の場所、絶対パスは不正。 |
| ファイルの条件 [L53](../../crates/codex-harness/src/hooks/target.rs#L53) | 通常ファイルで 4,096 バイト以下。Git ルートと異なる現在地に目印がある場合も対象の指定エラーになる。 |
| 場所の条件 [L119](../../crates/codex-harness/src/hooks/target.rs#L119) | 冒頭の親方向への移動は可能。子へ下りてから戻る指定、親自体の指定、実体と異なる経路、Git の最上位と違う先は採用しない。 |

無効な指定を無視して、たまたま近くにある別のリポジトリを合格にすることはありません。`INVALID_VERIFY_TARGET` なら場所とリンクを確認します。

**原文**　[`target.rs L47`](../../crates/codex-harness/src/hooks/target.rs#L47) · [`scaffold.sh L150`](../../codex/skills/project-init/scripts/scaffold.sh#L150)

[この章の先頭へ](#chapter)

<a name="contract"></a>

## 検証スクリプトが返す値

ひな型はテスト未登録を明示します。既存プロジェクトではまず CI やツールの設定から本物の検査コマンドと起動場所を確かめます。

| 項目 | どう読むか |
| --- | --- |
| 引数なし／`--fast` [L15](../../templates/project-codex/.codex/verify.sh#L15) | 省略すると高速検査。最後の編集のあとに実行する、変更に関係する短い検査を登録する。 |
| `--full` [L18](../../templates/project-codex/.codex/verify.sh#L18) | 提出前などの広い検査。高速検査を含めるかもスクリプトが決める。両方の仮処理を実際のコマンドに置き換える。 |
| `2` [L4](../../templates/project-codex/.codex/verify.sh#L4) | このひな型では未知の引数、または 2 個以上の引数。使い方を標準エラーに出す。 |
| `78` ＋ 識別文字列 [L9](../../templates/project-codex/.codex/verify.sh#L9) | `CODEX_VERIFY_UNCONFIGURED` を出し 78 で終了。Stop は両方が揃ったとき未設定と認識。片方だけではこの特例にならない。 |
| `0` | プログラムの正常終了。実際に何件を検査したか、正しいプロジェクトを見たかは別途確かめる。 |
| その他の失敗 | 本来の失敗を上位へ返す。コマンドの失敗を握りつぶすと、Stop も実際の不具合を見落としうる。 |

**入れ子**　入口は外側で起動します。検査側で開発先へ移るか、検査コマンドに対象を明示します。内側を自動的に作業ディレクトリにする処理はありません。

**原文**　[`templates/project-codex/AGENTS.md`](../../templates/project-codex/AGENTS.md) · [`templates/project-codex/.codex/verify.sh`](../../templates/project-codex/.codex/verify.sh) · [`verify.rs L65`](../../crates/codex-harness/src/hooks/verify.rs#L65)

[この章の先頭へ](#chapter)

<a name="appcheck"></a>

## アプリまで動かす場合

通常配置に付く `verify-app` は、プロジェクト固有の動作確認を補う手順です。ソース版の共通 13 スキルには含めません。

| 項目 | どう読むか |
| --- | --- |
| [適用範囲](../../templates/project-codex/.codex/skills/verify-app/SKILL.md) | 起動、画面操作、API、CLI など利用者から見える一連の動作を確認するとき。別のプロジェクトや高速検査で足りる単体試験には使わない。 |
| [前提](../../templates/project-codex/.codex/skills/verify-app/SKILL.md) | `./.codex/verify.sh --fast` が通った状態で、`./.codex/verify.sh --full` を実行して終了 0 を確認する。 |
| [起動](../../templates/project-codex/.codex/skills/verify-app/SKILL.md) | その案件で使うサーバー起動方法、稼働確認 URL、CLI の最小動作確認のいずれかを具体的に決める。 |
| 観測 | HTTP の応答番号、画面を構成する要素の状態、または CLI の出力を実行して確かめる。例としてフォーム送信後に保存名が表示されるかを見る。 |
| [片づけ](../../templates/project-codex/.codex/skills/verify-app/SKILL.md) | 自分が起動したサーバーや作成した試験データを片づける。利用者の既存データは対象に含めない。 |
| [`.codex/config.toml`](../../templates/project-codex/.codex/config.toml) | 外部ツールとつなぐ MCP サーバーの設定例はコメント。ひな型だけでは Playwright は起動しない。共通の規則とフックは利用者側に置く。 |

指示書を配置しただけでは試験は実行されません。起動コマンドと期待する結果を具体化し、実行場所・終了値・観測結果を残します。

**原文**　[`templates/project-codex/.codex/skills/verify-app/SKILL.md`](../../templates/project-codex/.codex/skills/verify-app/SKILL.md) · [`templates/project-codex/.codex/config.toml`](../../templates/project-codex/.codex/config.toml)

[この章の先頭へ](#chapter)

<a name="selfcheck"></a>

## このリポジトリの検査

リポジトリ直下の [`.codex/verify.sh`](../../.codex/verify.sh) は、このハーネス自体を検査します。プロジェクトに配るひな型とは内容が異なります。初回は [開発手順](../../CONTRIBUTING.md) で必要なツールと依存関係を準備してください。

| 項目 | どう読むか |
| --- | --- |
| 準備 [L3](../../.codex/verify.sh#L3) | スクリプト位置を基準に配布元へ移動。引数は 0 個か指定の 1 個。不正なら 2。必要なら `$HOME/.cargo/bin` を検索先の先頭に加える。 |
| 高速 ① [L12](../../.codex/verify.sh#L12) | `cargo test --workspace --locked --offline`<br>固定した依存関係を使い、ネットワークから取得せずに Rust の試験を実行。 |
| 高速 ② [L13](../../.codex/verify.sh#L13) | `bash tests/rules_eval.sh`<br>規則にコマンド文字列を渡し、結果を期待値と比較。例にある操作は実行しない。 |
| 全体 ③ [L15](../../.codex/verify.sh#L15) | `cargo fmt --all -- --check`<br>全体の書式を確認。ファイルの自動修正はしない。 |
| 全体 ④ [L16](../../.codex/verify.sh#L16) | `cargo clippy --workspace --all-targets --locked --offline -- -D warnings`。静的解析の警告を失敗として扱う。 |
| 全体 ⑤ [L17](../../.codex/verify.sh#L17) | `cargo build --release --locked --offline`。配布用バイナリを作る。既定の出力先は `target/release`。 |
| 全体 ⑥ [L18](../../.codex/verify.sh#L18) | ビルドした実行ファイルで `--codex-home "$PWD/codex" validate`。配布元の静的設定を検査。`--strict` はここに含まれない。 |

既定・`--fast` は ① ②。`--full` は ① から ⑥。途中の失敗で打ち切るので、後続の検査は実行済みと数えません。

**原文**　[`.codex/verify.sh`](../../.codex/verify.sh)

[この章の先頭へ](#chapter)

---

[← 7 つのフックとコマンド規則](hooks.md) · [目次](README.md) · [Stop の判定と理由コード →](stop.md)
