[リポジトリのトップ](../../README.md) · [English](../../README.en.md)

# Codex CLI ハーネス 日本語ガイド

「ハーネス」は、Codex CLI に組み合わせる作業の指示、ツールの実行を点検するプログラム、プロジェクトの検証手順を指します。このガイドから、設定ファイル、判定を行う Rust の関数、実際のテストへ進めます。

初めて使う方は [2 コマンドで導入](install.md#plugin) へ進んでください。普段の設定を変えずに登録を確かめる [試用手順](install.md#sandbox) もあります。

## やりたいことから探す

| やりたいこと | 最初に開くページ | 分かること |
| --- | --- | --- |
| 親から Sol に調査や修正を依頼する | [ソース版の導入](sol.md#start)・[登録先の診断](sol.md#registration)・[工程](sol.md#work)・[監視と時間切れ](sol.md#monitor)・[復旧](sol.md#recover)・[案件の再開](sol.md#dashboard) | 連携を選ぶ方法、承認、候補の検査と原本への適用、解除 |
| Sol 連携の採用を判断する | [設計と検証記録](sol-evaluation.md)・[工程と情報量の比較](sol-evaluation.md#phase7) | 責務分担、比較した方式、実測値、反例と制限 |
| エージェントの承認条件を検討する | [再設計案](approval.md)・[決定表](approval/decisions.md)・[反例と検証](approval/validation.md) | 現行の規則、再生用の判定器、未適用の改訂差分 |
| 普段の設定を変えずに試す | [2 件の入力を判定する](../../README.md#sample) | 操作が許可された場合と、拒否された場合の見分け方 |
| 失敗するテストを直してみる | [検証チュートリアル](tutorial.md) | 未設定・失敗・合格の違いと、ログの見方 |
| 検査候補を知りたい | [検査の選び方](cli.md#suggest) | Node.js、Rust、Go、Python で候補にする条件 |
| 登録を見直したい | [更新](install.md#update)・[解除](install.md#remove) | 配布元、補助ツール、プロジェクトの設定を分けて扱う方法 |
| 自分の端末で使う | [導入・更新・復元](install.md) | 必要なツール、変更箇所、退避、フックの確認 |
| 作業中の疑問を解決する | [トラブルシューティング](troubleshooting.md) | 症状ごとの確認順、終了理由、実行先の誤り |
| 別のフォルダーで作業する | [ブランチの判定例](hooks.md#workdir) | ツールの実行場所と応答終了時の検証先の違い |
| チームで使う前に点検する | [信頼範囲と記録](../../SECURITY.md) | スクリプトが動く条件、端末に残る情報、共有時の注意 |
| 自分で改良する | [開発ガイド](../../CONTRIBUTING.md) | 検査の準備、変更の確かめ方、報告・提案の方法 |

## 13 章の詳解

| 章 | 内容 | よく使う項目 |
| --- | --- | --- |
| 01 | [依頼から完了まで](overview.md) | [誰が何を判断するか](overview.md#layers) |
| 02 | [配置と起動設定](configuration.md) | [設定ファイルの位置](configuration.md#where) · [5 種類のプロファイル](configuration.md#profile) |
| 03 | [常設指示と 4 つの担当役](instructions.md) | [承認が必要な操作](instructions.md#authority) · [担当役の権限](instructions.md#roles) |
| 04 | [13 のスキルと依頼文](skills.md) | [不具合調査](skills.md#s-root-cause-debug) · [変更の影響](skills.md#s-blast-radius) · [レビュー](skills.md#s-adversarial-review) |
| 05 | [7 つのフックとコマンド規則](hooks.md) | [呼び出しの順番](hooks.md#seven) · [保護パス](hooks.md#protect) · [承認通知](hooks.md#notify) |
| 06 | [プロジェクトの検証設定](project.md) | [通常配置と入れ子](project.md#layout) · [どこを検査するか](project.md#marker) · [終了値](project.md#contract) |
| 07 | [Stop の判定と理由コード](stop.md) | [実行前](stop.md#reason1) · [実施の可否](stop.md#reason2) · [実行後](stop.md#reason3) |
| 08 | [状態と記録の読み方](telemetry.md) | [伏せ字の範囲](telemetry.md#redact) · [集計](telemetry.md#summary) · [検証結果の 5 分類](telemetry.md#outcome) |
| 09 | [CLI の管理コマンド](cli.md) | [プラグイン管理](cli.md#setup) · [一括導入の診断](cli.md#doctor) · [設定の同期](cli.md#sync) · [Git 作業ツリー](cli.md#wtcreate) |
| 10 | [テストと入力例](tests.md) | [プラグインの導入試験](tests.md#install-tests) · [Rust の試験](tests.md#tests1) · [編集と Git の回帰テスト](tests.md#guard-cases) · [規則評価](tests.md#rulecase1) · [入力データ](tests.md#fixture1) |
| 11 | [関数から実装を探す](implementation.md) | [導入の処理](implementation.md#fn-install) · [コマンドの入口](implementation.md#fn-dispatch) · [検査の実行](implementation.md#fn-verify-1) |
| 12 | [設計・開発の理論索引](theories.md) | [要求工学](theories.md#requirements-engineering) · [設計](theories.md#architecture-design) · [テスト](theories.md#testing-and-acceptance) など 9 工程 |
| 13 | [英日用語集](glossary.md) | [基本用語](glossary.md#words-basic) · [Git](glossary.md#words-git) · [ログ](glossary.md#words-log) |

## 読み方の例

「変更したのにテストが走らない」という場合、まず [終了理由の表](stop.md#reason2) で `reason_code` を探します。`CLEAN_TREE` なら [対象リポジトリの決め方](stop.md#target-order)、`VERIFY_UNCONFIGURED` なら [ひな型の置き換え方](tutorial.md) に進みます。動作をコードで確認するには、表にある `L155` などの行番号を選びます。

GitHub では、各ファイルの上にある見出し一覧やブラウザーのページ内検索も使えます。スキル名の先頭の `$` は Codex への呼び出しに含めます。`--fast` などの引数は、記載されたコマンドに渡します。
