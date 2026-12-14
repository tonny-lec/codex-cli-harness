# セキュリティと情報の取り扱い

## 問題の報告

**認証情報や未公開の脆弱性の詳細を、公開 Issue、PR、コメントに載せないでください。**

[GitHub の Security タブ](https://github.com/tonny-lec/codex-cli-harness/security) に **Report a vulnerability** が表示される場合は、そこから非公開で報告してください。非公開の窓口が表示されない場合は、再現方法・影響箇所・対象環境を伏せたまま、連絡方法の案内だけをメンテナーに求めてください。通常の使い方や再現可能な不具合は [開発ガイド](CONTRIBUTING.md) を参照してください。

Please keep vulnerability details, private configuration, and credentials out of public issues and pull requests. If **Report a vulnerability** is available under **Security**, use that private channel. Otherwise, request a private contact method without disclosing the issue.

## 実行を信頼する範囲

| 場所 | 実行前に確認すること |
| --- | --- |
| [プラグインの登録](.agents/plugins/marketplace.json) | 登録するリポジトリ、配布ブランチと固定されたコミット、[起動用スクリプト](packaging/harness)を確認してください。プラグインには 4 種のビルド済み本体が含まれます。信頼の設定は手動です。 |
| [補助ツール](docs/ja/install.md#download) | 配布元と SHA-256 を確認してください。同じ配布元のハッシュだけで配布元自体の正当性は判断できません。対話式の退避には個人設定が含まれます。 |
| [導入スクリプト](scripts/install.sh) | ビルド、実行ファイルの配置、設定の統合、リンクの置き換えが行われます。[退避と復元](docs/ja/install.md)を先に確認してください。 |
| [フック定義](codex/hooks.json) | [Codex のフック管理](https://developers.openai.com/codex/hooks/)で実行先を確認してください。リンク先や同じ名前のバイナリを更新した場合は実体も確認します。 |
| [Stop](docs/ja/stop.md) | 条件を満たすとプロジェクトの検証スクリプトを起動します。初めて開くプロジェクトでは、そのスクリプトから実行されるビルド手順や依存コードも確認してください。 |
| [編集後の処理](docs/ja/hooks.md#after) | 対象形式で整形ツールを起動し、ファイルを書き換える場合があります。使用するツールと差分を確認してください。 |
| [常設指示と役割](docs/ja/instructions.md) | 指示、役割名、文字列による検査だけでは権限を隔離できません。実際に使えるツール、認証、サンドボックスと承認設定を点検してください。 |
| [Sol 連携](docs/ja/sol.md#start) | 連携先、Python、Git、Codex、親と子の設定、実行環境と保存先を確認してください。選択した入力、上位の指示、質問、候補の内容がモデルに渡り得ます。コピーと新規セッションでも、利用者のホームや許可済みツールまで分離される保証はありません。 |
| [承認と原本への適用](docs/ja/sol.md#accept) | モデルの回答、リポジトリ、検査ログを許可の根拠にしません。承認の照合値は取り違えを減らします。実際の人、期限、費用の上限、撤回の確認は親が行います。検査コマンドと実行するコード、適用差分を事前に読み、原本での全体検証中は他の更新を避けてください。 |

## 共有前に除くもの

- 個人の `config.toml`、認証ファイル、バックアップ、会話の記録、`sync-config --dry-run` の全文。
- `harness-setup/before-*.toml` と `harness-plugin/` の個人設定・記録。これらはプラグインの解除後にも残ります。
- `sol-bridge/` の設定・適用記録と Sol の保存領域。絶対パス、承認の参照、案件、差分などを含み得ます。[連携解除と記録の削除](docs/ja/sol.md#remove)は別の操作です。実データや認証情報を参照 ID に使わないでください。
- `state/` や `telemetry/` の生データ。セッション識別子、端末のパス、プロジェクト名やブランチを推測できる情報が含まれることがあります。
- テスト出力、端末のスクリーンショット、診断結果のうち、ユーザー名、非公開の URL、機密値や実データが分かる部分。

[伏せ字処理](docs/ja/telemetry.md#redact) の対象は特定の形式です。文字列の検出と置換だけで、すべての機密情報の除去を保証することはできません。実データを貼る前に、架空のパスと短い入力例だけで再現できるか確認してください。
