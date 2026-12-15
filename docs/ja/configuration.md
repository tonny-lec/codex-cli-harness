[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 02　配置と起動設定

**プラグインを導入した方へ**　現在のモデルや権限がそのまま使われます。この章の基準設定、5 つの起動設定、担当役は個別に導入しない限り適用されません。プラグインの登録先と設定の置き場所は [導入ガイド](install.md#plugin) にあります。

[導入と復元](install.md) · [設定の統合](cli.md#sync) · [Codex の公式設定ガイド](https://developers.openai.com/codex/config-advanced/)

- [クローン・個人設定・プロジェクトの違い](#where)
- [基準設定を 1 行ずつ読む](#baseconfig)
- [「指定なし」と default の違い](#profile)
- [担当を割り当てる設定](#agentconf)

<a name="where"></a>

## クローン・個人設定・プロジェクトの違い

同じ名前のファイルがあっても置き場所で役割が変わります。`~` は利用者のホーム、先頭の `./` は今いるディレクトリです。

| 項目 | どう読むか |
| --- | --- |
| [配布元](../../Cargo.toml) | このリポジトリのクローン。`codex/` に共通の指示・規則・設定、`crates/codex-harness/` に Rust の処理、`templates/` に配布用のひな型がある。 |
| 利用者の設定 [L129](../../scripts/install.sh#L129) | 既定の `~/.codex/`。共通の `AGENTS.md`、`harness-policy.toml`、`rules/`、`agents/` は導入後にクローンを指すリンクになる。`hooks.json` も既定ではリンク。`BIN_DIR` を変更した場合は実行先を反映した通常ファイルを配置する。 |
| 利用者の追加設定 [L218](../../scripts/install.sh#L218) | 5 つの `*.config.toml` と 12 のスキルも配布元を参照。`skills/` 自体は実ディレクトリで、別のスキルを置ける。 |
| 独立した設定 [L214](../../scripts/install.sh#L214) | `~/.codex/config.toml` は通常ファイル。基準の `config.base.toml` を直接参照するリンクではない。端末固有の情報はこのガイドの対象外。 |
| 実行ファイル [L10](../../scripts/install.sh#L10) | 既定は `~/.local/bin/codex-harness`。フックは導入先の実行ファイルを起動する。Rust のソースを変更しても、すでに配置した実行ファイルは勝手に更新されない。 |
| [案件のルート](../../templates/project-codex/AGENTS.md) | その案件の `AGENTS.md` と検査の入口を置く場所。入れ子構成では外側がここに当たる。 |

ハーネスが設定を探す順番は、引数 `--codex-home DIR`、空でない環境変数 `CODEX_HOME`、ホーム下の `.codex`。明示した `--codex-home` の相対パスは起動時に解決します。環境変数には絶対パスを指定してください。設定先を絶対パスで確定できない場合は、設定を使う操作を[開始前に停止](../../crates/codex-harness/src/main.rs#L18)します。

**原文**　[`install.sh`](../../scripts/install.sh) · [`lib.rs L65`](../../crates/codex-harness/src/lib.rs#L65)

<a name="baseconfig"></a>

## 基準設定を 1 行ずつ読む

`codex/config.base.toml` は管理側が定めた値です。先頭の `#:schema` は編集ツールに設定形式を知らせる注記です。個人のファイルや起動時の指定も区別して読みます。

| 項目 | どう読むか |
| --- | --- |
| `model` [L4](../../codex/config.base.toml#L4) | `gpt-6.3-astra`。ここで選ぶモデルの識別名。 |
| `model_reasoning_effort` [L5](../../codex/config.base.toml#L5) | `high`。基準の推論強度。プロファイルを指定すると別の値を選べる。 |
| `sandbox_mode` [L8](../../codex/config.base.toml#L8) | `workspace-write`。作業領域への書き込みを基本とする。個々の許可範囲は実行時の設定に依存。 |
| `approval_policy` [L9](../../codex/config.base.toml#L9) | `on-request`。必要な操作について追加の許可を求められる設定。 |
| `project_doc_max_bytes` [L12](../../codex/config.base.toml#L12) | `32768` バイト。複数の作業指示を読む際の指定。日本語では文字数とバイト数が一致しない。 |
| `sandbox_workspace_write.network_access` [L16](../../codex/config.base.toml#L16) | `false`。作業領域向けのサンドボックス内から自由に外部へ通信できる設定にはしていない。 |
| `features.hooks` [L19](../../codex/config.base.toml#L19) | `true`。この設定でフック機能を有効にする。個々の呼び出し先と時間は `hooks.json` が持つ。 |
| `features.multi_agent_v2` [L20](../../codex/config.base.toml#L20) | `true`。複数の担当に分ける機能に関する指定。毎回の委任を指示しているわけではない。 |

**異なる上限**　常設の `AGENTS.md` 単体にはこのハーネスの検査で 4,096 バイトの上限があります。基準設定の 32 KiB とは対象が違います。

**原文**　[`config.base.toml`](../../codex/config.base.toml)

<a name="profile"></a>

## 「指定なし」と default の違い

配布する基準ファイルと、明示して選ぶ 5 つの設定を比べます。モデル例は `gpt-6.3-astra`、承認方針は `on-request` です。実際の値は利用環境や明示したオプションにも依存します。

| 起動の書き方 | 推論強度 | 目的と書き込みの設定 |
| --- | --- | --- |
| `codex` [L5](../../codex/config.base.toml#L5) | high | 配布時の基準設定を他の指定で変更しない場合。作業領域に書き込み可。 |
| [`codex -p fast`](../../codex/fast.config.toml) | low | 小さな編集、定型作業、書式調整。作業領域に書き込み可。 |
| [`codex -p default`](../../codex/default.config.toml) | medium | 日常の機能追加、試験追加、不具合修正。作業領域に書き込み可。 |
| [`codex -p deep`](../../codex/deep.config.toml) | high | 構成の検討、原因調査、複雑な整理。作業領域に書き込み可。 |
| [`codex -p readonly`](../../codex/readonly.config.toml) | high | 調査や独立した監査向け。親のサンドボックスに `read-only` を指定。 |
| [`codex -p web-debug`](../../codex/web-debug.config.toml) | medium | 画面動作の確認向け。作業領域に書き込み可。ブラウザーと接続する設定は案件側で別途必要。 |

`-p` は `--profile` の短縮形。`fast` は CLI の推論設定で、`verify.sh --fast` は実行する検査の範囲です。名前が似ていても連動しません。

**原文**　[`config.base.toml L5`](../../codex/config.base.toml#L5) · [`install.sh L218`](../../scripts/install.sh#L218)

**関連**　[検証スクリプトが返す値](project.md#contract)

<a name="agentconf"></a>

## 担当を割り当てる設定

`[agents]` には並行作業の設定と、各担当の案内・設定ファイルの場所があります。実際の利用可否は利用中の CLI と親の許可で決まります。

| 項目 | どう読むか |
| --- | --- |
| `max_threads = 6` [L23](../../codex/config.base.toml#L23) | この構成での並行スレッド数の指定。公式資料では旧名としても説明される。必ず 6 人が起動する意味ではない。 |
| `max_depth = 1` [L24](../../codex/config.base.toml#L24) | 設定に書かれた委任の深さ。これだけを強制の根拠にしない。常設指示と各役の指示でも親だけが委任する。 |
| `description` [L26](../../codex/config.base.toml#L26) | その役をどのような仕事で選ぶかを示す説明。名前、強度、役別の指示は個別ファイルにもある。 |
| `config_file` [L28](../../codex/config.base.toml#L28) | `agents/explorer.toml`、`agents/reviewer.toml`、`agents/verifier.toml`、`agents/implementer.toml` を参照。 |
| `developer_instructions` [L6](../../codex/agents/verifier.toml#L6) | その担当の行動、触れてよい範囲、返すべき根拠の指定。たとえば検証担当は製品の修正をしない。 |
| 実際の権限 | 親のサンドボックスと承認設定を引き継ぐ。役別のファイルにある `sandbox_mode` を独立した隔離の保証として扱わない。 [公式のサブエージェント仕様](https://developers.openai.com/codex/subagents/) |

親は作業を分ける前に、対象、変更できる場所、合格条件、受け取る証拠を決めます。結果を合わせた後の確認も親が担当します。

**原文**　[`config.base.toml L22`](../../codex/config.base.toml#L22) · [`codex/AGENTS.md`](../../codex/AGENTS.md)

**関連**　[4 つの担当役と返すもの](instructions.md#roles)

---

[← 依頼から完了まで](overview.md) · [目次](README.md) · [常設指示と 4 つの担当役 →](instructions.md)
