[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 01　依頼から完了まで

公開版 v0.2.0 の[プラグイン](install.md#plugin) を使う場合は、手元の設定に 12 のスキルと 7 つのフックが加わります。5 種類の起動設定、共通の `AGENTS.md`、4 つの担当役、コマンド規則は [一括導入](install.md#full) で扱う項目です。

[実際に試す](tutorial.md) · [操作に迷ったら](troubleshooting.md)

- [依頼を受けてから、答えるまで](#first)
- [困った場面から探す](#read)
- [どの仕組みが何を決めるか](#layers)

<a name="first"></a>

## 依頼を受けてから、答えるまで

「検索欄で空白だけを送ると落ちます。直してください」<br>この一言を例に、Codex の周りで何が動き、どこで人が判断するかを追います。

| この依頼の段階 | このハーネスで行うこと |
| --- | --- |
| [依頼を読む](../../codex/AGENTS.md) | 入力文を検査し、常設指示に沿って「何が直ればよいか」を決める。例では空白だけの場合と、普通の検索が通る場合を分ける。 |
| [現象を再現する](../../codex/skills/root-cause-debug/SKILL.md) | コードの呼び出し元を調べ、同じ入力で失敗するか確かめる。原因の切り分けには `root-cause-debug` が候補になる。 |
| [直して試す](../../codex/AGENTS.md) | ツールの実行前には操作を点検。実行後には編集内容を調べる。空白だけの入力を含む試験を残し、最終の差分で実行する。 |
| 結果を伝える [L53](../../crates/codex-harness/src/hooks/stop.rs#L53) | どの版で何を実行し、何が通り、何が未確認かを示す。終了前の Stop で検査が省かれた場合は、その事実も分けて扱う。 |

**ハーネスとは**　ここでは Codex CLI に組み合わせた指示、作業手順、設定、判定プログラム、検査と記録の一式です。このガイドの例は説明用で、実際の検索アプリの実行結果ではありません。

**原文**　[`codex/AGENTS.md`](../../codex/AGENTS.md) · [`hooks.json`](../../codex/hooks.json)

**関連**　[いつ、どの処理が呼ばれるか](hooks.md#seven) · [この条件なら、検査は動く？](stop.md#try-stop) · [何を頼むかで選ぶ](skills.md#skill-choice)

<a name="read"></a>

## 困った場面から探す

画面やログに表示される英語の識別子を、そのままブラウザーのページ内検索に使えます。よくある症状は [トラブルシューティング](troubleshooting.md) からも探せます。

| 項目 | どう読むか |
| --- | --- |
| [何の許可を求められた？](../../crates/codex-harness/src/hooks/permission.rs) | `PermissionRequest` で通知の意味を確認し、`prefix_rule` で操作別の判定を調べる。承認先や取り消せない影響は別に確かめる。 |
| [編集したのに止まった](../../codex/hooks.json) | `PreToolUse` は操作前、`PostToolUse` は操作後、`Stop` は応答の終了前。まずいつ起きたかを確認する。 |
| 検査が動かない [L74](../../crates/codex-harness/src/hooks/target.rs#L74) | `CLEAN_TREE`、`NO_VERIFY_CONTRACT`、`VERIFY_UNCONFIGURED` を区別する。入れ子では目印の `project_rel` を確認する。 |
| [どの手順を頼む？](../../codex/AGENTS.md) | 「原因を再現したい」「設計の由来を知りたい」など、問いに合うスキルを選ぶ。例文の `$` も入力に含める。 |
| 原文を読みたい | 表の項目名や行番号を選ぶと、対応するファイルを開ける。コードと設定の行番号はこの版のもの。Markdown はファイル内で見出しや用語を検索する。 |
| 日常の使い方を試したい | [検証のチュートリアル](tutorial.md) で、導入前に未設定・失敗・成功の違いを確かめられる。 |

公開用の配布設定を解説しています。利用中の端末で異なる値を指定した場合は、その設定と CLI の診断結果も確認してください。

**原文**　[`codex/AGENTS.md`](../../codex/AGENTS.md) · [`hooks.json`](../../codex/hooks.json) · [`harness-policy.toml`](../../codex/harness-policy.toml)

**関連**　[承認を求める通知の意味](hooks.md#notify) · [CLI が読む 7 件のコマンド規則](hooks.md#rules) · [起動する場所と、調べる場所](project.md#layout) · [「指定なし」と default の違い](configuration.md#profile)

<a name="layers"></a>

## どの仕組みが何を決めるか

同じ「止まった」という現象でも、判断する主体が違います。例として「レビューだけ頼んだときにファイルが変わらないか」を考えます。

| 項目 | どう読むか |
| --- | --- |
| [常設指示　`AGENTS.md`](../../codex/AGENTS.md) | 人がモデルに伝える方針。「レビューだけなら編集しない」と書いてある。これだけで書き込み権限がなくなるわけではない。 |
| [作業手順　`SKILL.md`](../../codex/skills/adversarial-review/SKILL.md) | 特定の仕事で使う順序や観点。監査なら差分のどこを調べ、どのように根拠を示すかを決める。 |
| [役割　`agents/`](../../codex/agents/reviewer.toml) | 調査、監査、検証、実装を担当する際の指示。実際のアクセス範囲は親セッションと接続先の権限を確かめる。 |
| [権限　`config.toml`](../../codex/readonly.config.toml) | サンドボックスは操作できる範囲、承認設定は追加の許可をどう求めるかを定める。読み取り専用の親で始める選択もある。 |
| [接頭辞規則　`rules/`](../../codex/rules/10-git-policy.rules) | 指定されたコマンド先頭の並びに対し、確認や禁止を判断する。 |
| [イベント処理　`hooks.json`](../../codex/hooks.json) | 決まった場面でプログラムを呼ぶ。内容を点検できるものと、単に知らせるものがある。 |
| [プロジェクト検査　`verify.sh`](../../templates/project-codex/.codex/verify.sh) | その案件で選んだ試験を実行する。どの機能を確かめるかはスクリプトの中身次第。 |

**レビューの頼み方**　「修正はせず、再現できた不具合と未確認の懸念を分け、ファイル名と行番号を付けてください」。強い隔離が必要なら親の権限と外部ツールも事前に確認します。

**原文**　[`config.base.toml`](../../codex/config.base.toml) · [`harness-policy.toml`](../../codex/harness-policy.toml)

---

[目次](README.md) · [配置と起動設定 →](configuration.md)
