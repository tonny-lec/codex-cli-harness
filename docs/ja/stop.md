[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 07　Stop の判定と理由コード

[実験で確認する](tutorial.md) · [記録の読み方](telemetry.md) · [動かないときの確認](troubleshooting.md#stop)

- [この条件なら、検査は動く？](#try-stop)
- [どのリポジトリを調べるか](#target-order)
- [「変更あり」の内訳](#status)
- [追加行で止まる条件](#diffguard)
- [内側に置くと止まるファイル](#pollution)
- [同じ内容を検査したか](#snapshot)
- [120 秒と 130 秒の違い](#runtime)
- [失敗の出力と未設定の見分け方](#tails)
- [再試行を打ち切る二つの条件](#retry)
- [理由を引く　① 検査の前](#reason1)
- [理由を引く　② 実施の可否](#reason2)
- [理由を引く　③ 実行の後](#reason3)

<a name="try-stop"></a>

## この条件なら、検査は動く？

Stop は、Codex がひと区切りの応答を終えようとしたときの処理です。終了判断と検査結果を別々に読みます。[実験](tutorial.md) では次のうち 3 通りを確認できます。

| 代表的な条件 | 終了判断 | 検査結果 | 読み方 |
| --- | --- | --- | --- |
| 変更がない | `allow` | `not_run` | 検査を実行していない。 |
| 検査が未設定 | `warn` | `not_run` | 設定が必要。実行可能な検査を探す。 |
| 検査に失敗した | `block` | `failed` | 失敗を調べる。再試行制限を考慮する。 |
| 検査中に内容が変化 | `block` | `unknown` | 検査が 0 でも最終版を確かめ直す。 |
| 検査に通り、入力も同じ | `allow` | `passed` | 実行した範囲での合格。 |

配布時の設定を使い、状態の保存が可能な初回の例です。検査まで進むには、検証先の解決と差分点検を通過する必要があります。

**原文**　[`stop.rs L53`](../../crates/codex-harness/src/hooks/stop.rs#L53) · [`harness-policy.toml L3`](../../codex/harness-policy.toml#L3)

**関連**　[理由を引く　① 検査の前](#reason1) · [理由を引く　② 実施の可否](#reason2) · [理由を引く　③ 実行の後](#reason3)

[この章の先頭へ](#chapter)

<a name="target-order"></a>

## どのリポジトリを調べるか

指定があれば、その指定を先に調べます。指定がないときだけ Git のルートや現在地を使います。

| 項目 | どう読むか |
| --- | --- |
| 01　設定 [L65](../../crates/codex-harness/src/hooks/stop.rs#L65) | ポリシーを読み込めないときは警告。続いて `stop_hook_active` が真なら再検証を止め、回数をリセットする。 |
| 02　起点 [L48](../../crates/codex-harness/src/hooks/target.rs#L48) | 作業ディレクトリ `cwd` を実体のパスに直す。Git のルートが分かればそこ、分からなければ現在地を外側とする。 |
| 03　明示あり [L55](../../crates/codex-harness/src/hooks/target.rs#L55) | `.codex-harness-profile` の指定先を 1 件だけ採用。目印が不正なら中断。別のリポジトリへ切り替えない。 |
| 04　Git 内 [L64](../../crates/codex-harness/src/hooks/target.rs#L64) | 目印がなければ検出済みの Git ルートを確認。子の Git を勝手に選ばない。ルートが不明で現在地か上位のディレクトリに `.git` があれば取得エラー扱い。 |
| 05　Git の外 [L77](../../crates/codex-harness/src/hooks/target.rs#L77) | 現在地の直下にある実ディレクトリのうち `.git` を含むものを並べて全件採用。孫は探さない。ゼロなら対象外。 |
| 06　入口 [L36](../../crates/codex-harness/src/hooks/target.rs#L36) | 検査ファイル、標準配置では `.codex` 自体もリンクなら不正。検査ファイルが単に存在しない場合の判定は、差分の確認より後。 |

初期化が対象を自動で選ぶときは候補が 1 件に限られます。目印なしで Stop が Git の外から調べる場合には、複数件を扱います。

**原文**　[`target.rs L36`](../../crates/codex-harness/src/hooks/target.rs#L36)

[この章の先頭へ](#chapter)

<a name="status"></a>

## 「変更あり」の内訳

ファイルの更新時刻だけで判断せず、対象ごとに Git が報告した変更を使います。どれか 1 件でも状態が取得できなければ、全体の合格を出しません。

| 項目 | どう読むか |
| --- | --- |
| `--porcelain=v2` [L217](../../crates/codex-harness/src/hooks/target.rs#L217) | プログラム向けの形式。通常の変更は `1`、未解決の競合は `u`、未追跡は `?` の記録として受け取る。 |
| `--branch` [L232](../../crates/codex-harness/src/hooks/target.rs#L232) | 先頭情報の `branch.oid` を基準の版にする。最初のコミット前なら `(initial)`。これを取得できない場合も失敗。 |
| `-z` | ファイル名をゼロバイトで区切る。空白、引用符、矢印が名前に含まれても区別できる。UTF-8 として読めない結果は失敗扱い。 |
| `--no-renames` | 名前の変更を削除・追加として扱う。ステージした変更と、まだステージしていない変更を含む。 |
| `-uall` | 未追跡のファイルも 1 件ずつ含める。Git が無視している未追跡ファイルは通常は含まれない。 |
| 除外 [L224](../../crates/codex-harness/src/hooks/target.rs#L224) | `__pycache__` を含むものと `*.pyc` を対象外にする。これだけが変わった場合は検査を起動しない。 |
| 保護対象 [L113](../../crates/codex-harness/src/hooks/stop.rs#L113) | 一覧中の相対パスが保護規則に合えば、中身の確認を進めず `VERIFY_INPUT_UNKNOWN` とする。 |

`require_git_dirty_to_verify = true` が既定です。全対象で変更がなければ検査を省きます。すでにコミットした箇所の試験には自分で検査を実行します。

**原文**　[`target.rs L209`](../../crates/codex-harness/src/hooks/target.rs#L209) · [`stop.rs L99`](../../crates/codex-harness/src/hooks/stop.rs#L99)

[この章の先頭へ](#chapter)

<a name="diffguard"></a>

## 追加行で止まる条件

`stop_guard.enabled` が有効なとき、検査に入る前に差分を点検します。違反があれば `STOP_GUARD_VIOLATION`。どの項目もこの版では有効です。

| 項目 | どう読むか |
| --- | --- |
| 対象の拡張子 [L20](../../crates/codex-harness/src/hooks/stop.rs#L20) | `py`、`ts`、`tsx`、`js`、`jsx`、`rs`、`go`、`sh`。追加行の点検にはこの一覧を使う。入れ子のファイル名点検は別に行う。 |
| 追跡済み [L448](../../crates/codex-harness/src/hooks/stop.rs#L448) | 基準のコミットがあれば `git diff -U0 HEAD` を使う。外部差分ツール・テキスト変換・色・改名判定を無効にし、ファイル別に追加行を集める。 |
| 新規・初回 [L499](../../crates/codex-harness/src/hooks/stop.rs#L499) | 未追跡または最初のコミット前は通常ファイルの本文を読む。256,000 バイト超、リンク、文字列にできないファイルなどはこの本文点検から外れる。 |
| `check_suppressions` [L23](../../crates/codex-harness/src/hooks/stop.rs#L23) | コメントの `noqa`、`type: ignore`、`@ts-ignore`、`@ts-nocheck`、`@ts-expect-error`、`eslint-disable`、`biome-ignore`、`nolint`、行頭の Rust の `#[allow(` を検出。 |
| `check_local_paths` [L33](../../crates/codex-harness/src/hooks/stop.rs#L33) | 行頭や特定の区切りの直後にある `/Users/`、`/home/`、`/private/tmp/` を検出。相対パスや環境変数に直せるか確認する。 |
| 表示範囲 [L405](../../crates/codex-harness/src/hooks/stop.rs#L405) | 抑制やローカルパスの指摘は各先頭 3 件分のファイル名。重複することもある。Git の差分取得に失敗すれば `GIT_DIFF_FAILED`。 |

ファイルサイズの上限は、この新規ファイルの追加行点検に対するものです。後の検査前後の照合で読む範囲とは異なります。

**原文**　[`harness-policy.toml L62`](../../codex/harness-policy.toml#L62) · [`stop.rs L334`](../../crates/codex-harness/src/hooks/stop.rs#L334)

[この章の先頭へ](#chapter)

<a name="pollution"></a>

## 内側に置くと止まるファイル

`check_nested_repo_pollution` は、検査のルートと開発先が異なる構成で働きます。既存ファイルの通常の修正と、新たな追加を区別します。

| 項目 | どう読むか |
| --- | --- |
| 対象になる変更 [L350](../../crates/codex-harness/src/hooks/stop.rs#L350) | Git の状態が未追跡 `??`、または状態に追加 `A` を含むもの。ファイル名が変わった結果、追加と見えるものも含む。 |
| 標準・legacy 共通 [L18](../../crates/codex-harness/src/hooks/stop.rs#L18) | 場所を問わずファイル名が `AGENTS.md`、`CLAUDE.md`、`CONVENTIONS.md` のもの。プロジェクトの外側へ置く。 |
| 先頭のディレクトリ [L424](../../crates/codex-harness/src/hooks/stop.rs#L424) | 開発先の直下にある `.codex`、`.agents` 以下も点検する。パスの最初の要素で判定する。 |
| legacy の文書 [L369](../../crates/codex-harness/src/hooks/stop.rs#L369) | 階層を問わず、新しい `README.md` は開発先の外へ置く。 |
| legacy のテスト [L41](../../crates/codex-harness/src/hooks/stop.rs#L41) | `test_名前.py`、`名前_test.py`、`名前.test.拡張子`、`名前.spec.拡張子`、`tests/`、`__tests__/` を検出。新規試験は外側の `harness-tests/` に置く。 |
| 対処 | 誰が加えたファイルかを確かめる。他人の作業を消さず、自分の追加であれば外側に移して入口から検査する。 |

テストかどうかは名前からの推定です。ここに載らない命名でも、開発先に外側の仕組みを混ぜないという作業方針は変わりません。

**原文**　[`stop.rs L349`](../../crates/codex-harness/src/hooks/stop.rs#L349) · [`scaffold.sh L161`](../../codex/skills/project-init/scripts/scaffold.sh#L161)

[この章の先頭へ](#chapter)

<a name="snapshot"></a>

## 同じ内容を検査したか

検査を開始する直前と終了直後の二度、対象を特定して状態を比較します。終了 0 でも結果を保留する場合があります。

| 項目 | どう読むか |
| --- | --- |
| `target_id` [L192](../../crates/codex-harness/src/hooks/target.rs#L192) | 対象リポジトリのパスの並びから作る識別値。どこを調べたかの対応づけに使う。 |
| `revision` [L193](../../crates/codex-harness/src/hooks/target.rs#L193) | 対象ごとの基準のコミットをまとめた識別値。Git のコミット番号そのものとは違う。 |
| `snapshot` [L171](../../crates/codex-harness/src/hooks/target.rs#L171) | 外側の場所、Git 状態の生データ、各変更パスの情報をまとめる。ステージした中身の識別子も Git 状態に含む。 |
| ファイルの情報 [L262](../../crates/codex-harness/src/hooks/target.rs#L262) | 種類、Unix のモード、長さ、通常ファイルなら内容を 32,768 バイトずつ読み込む。リンクならリンク先の文字列、削除済みなら不在の印。 |
| `script_id` [L185](../../crates/codex-harness/src/hooks/target.rs#L185) | 検査入口の相対パスとファイル情報を別に照合する。実行中に検査自体が書き換わった場合も扱える。 |
| `changed` [L197](../../crates/codex-harness/src/hooks/stop.rs#L197) | 一致は `false`、不一致は `true`。再取得できなければ値なし。実行結果が失敗なら失敗を先に報告し、成功時だけ一致を合格の条件にする。 |

識別値は `DefaultHasher` による 16 桁のローカルな照合用です。検査の省略や本人確認には使いません。環境変数、外部サービス、途中で変化して元に戻った状態までは証明できません。

**原文**　[`target.rs L166`](../../crates/codex-harness/src/hooks/target.rs#L166) · [`target.rs L256`](../../crates/codex-harness/src/hooks/target.rs#L256) · [`stop.rs L213`](../../crates/codex-harness/src/hooks/stop.rs#L213)

[この章の先頭へ](#chapter)

<a name="runtime"></a>

## 120 秒と 130 秒の違い

内側の検査は `[stop_gate]`、フック全体は `hooks.json` で待ち時間を指定します。いずれも、実際の処理が必ずその秒数で完了するという保証ではありません。

| 項目 | どう読むか |
| --- | --- |
| 起動 [L23](../../crates/codex-harness/src/hooks/verify.rs#L23) | 外側を作業場所にして `--fast` を付け、標準入力を閉じる。直接起動が権限エラーで、リンクではない通常ファイルに実行ビットがない場合だけ Bash で試す。実行ビットがあるファイルの起動を OS が拒否した場合は検査失敗。 |
| 検査の制限 [L6](../../codex/harness-policy.toml#L6) | `verify_timeout_secs = 120`。起動開始から計測し、標準出力・標準エラーの読み取りと終了待ちに同じ残り時間を使う。 |
| 出力の回収 [L144](../../crates/codex-harness/src/hooks/verify.rs#L144) | 二つの出力を別々に 8,192 バイトずつ読み、最大 4 チャンクの待ち行列で渡す。子孫が出力を開いたままでも締切を置く。 |
| 終了の確認 [L165](../../crates/codex-harness/src/hooks/verify.rs#L165) | 出力が閉じても本人が終わったとは限らない。残り時間と 20 ミリ秒のうち短い方を上限に、終了の有無を確かめ直す。 |
| 回収できない場合 [L98](../../crates/codex-harness/src/hooks/verify.rs#L98) | Unix では子を別のプロセス群で起動。期限切れや回収エラーならその群と子の終了処理を試みる。確認不能なら警告を添える。 |
| フックの制限 [L66](../../codex/hooks.json#L66) | `hooks.json` の Stop は 130 秒。前後の Git 状態取得、照合、記録にも時間が必要。外側の期限切れでは結果の行が残らないことがある。 |

この制限は Stop が呼ぶ検査に適用されます。ターミナルから自分で `verify.sh` を呼んだときに、この実行管理が自動で付くわけではありません。

**原文**　[`verify.rs L17`](../../crates/codex-harness/src/hooks/verify.rs#L17) · [`hooks.json L60`](../../codex/hooks.json#L60)

[この章の先頭へ](#chapter)

<a name="tails"></a>

## 失敗の出力と未設定の見分け方

出力がないことだけで未設定とは決められません。何も表示しない正常な検査もあるためです。

| 項目 | どう読むか |
| --- | --- |
| 旧版の判定 [L180](../../crates/codex-harness/src/hooks/stop.rs#L180) | 組み込みの旧ひな型 `empty-verify-v1.txt` と長さもバイト列も完全に一致すれば、実行前に未設定扱い。似ているだけでは適用しない。 |
| 保持する部分 [L206](../../crates/codex-harness/src/hooks/verify.rs#L206) | 標準出力と標準エラーの末尾をそれぞれ 16 KiB まで保持。冒頭が切れていたら最初の改行まで捨て、秘密の一部を残す危険を減らす。 |
| 新版の判定 [L65](../../crates/codex-harness/src/hooks/verify.rs#L65) | 保持した標準出力と標準エラーを順につなぎ、`CODEX_VERIFY_UNCONFIGURED` の有無と終了 78 を両方確認。出力の時間順までは再現しない。 |
| 報告する部分 [L67](../../crates/codex-harness/src/hooks/verify.rs#L67) | 秘密の置換を適用し、行末の空白と空行を除く。最大で末尾 20 行、その中の最後の 1,200 文字。時間切れや回収の警告は別に添える。 |
| 出力がない失敗 [L85](../../crates/codex-harness/src/hooks/verify.rs#L85) | `Verification failed without output.` は異常終了したものの表示できる詳細がない状態。実際の検査を同じ場所で確かめる。 |
| 未設定の通知 [L279](../../crates/codex-harness/src/hooks/stop.rs#L279) | 画面向け `systemMessage` と標準エラーで案内。停止回数をリセット。設定されるまで同じ作業を繰り返すようには求めない。 |

独自の空スクリプトが 0 を返すと、未設定と見分けられない場合があります。失敗するはずの例が正しい理由で落ちることを確かめます。

**原文**　[`empty-verify-v1.txt`](../../tests/fixtures/empty-verify-v1.txt) · [`templates/project-codex/.codex/verify.sh`](../../templates/project-codex/.codex/verify.sh) · [`verify.rs L206`](../../crates/codex-harness/src/hooks/verify.rs#L206)

[この章の先頭へ](#chapter)

<a name="retry"></a>

## 再試行を打ち切る二つの条件

失敗の後、必ず 3 回やり直す仕組みではありません。フックから渡された再入の印と、セッションに記録した回数を別に見ます。

| 項目 | どう読むか |
| --- | --- |
| 再入の印 [L72](../../crates/codex-harness/src/hooks/stop.rs#L72) | `stop_hook_active = true` が来れば、ポリシー読込後すぐに回数と前回のエラーをリセットして解放。検査は起動しない。 |
| 回数の上限 [L5](../../codex/harness-policy.toml#L5) | `max_blocks_per_turn = 3`。印がなく同じセッションで遮断条件が続けば、0 → 1 → 2 → 3 と増え、それぞれ継続を求める。 |
| 上限に達した後 [L302](../../crates/codex-harness/src/hooks/stop.rs#L302) | すでに 3 の状態で次の遮断条件に当たると、0 に戻す。警告して手動確認を促す。その回の検査結果は維持。 |
| 状態の保存失敗 [L306](../../crates/codex-harness/src/hooks/stop.rs#L306) | カウンターを保存できなければ、無限に止めないよう警告で解放する。`STOP_STATE_SAVE_FAILED` は合格を意味しない。 |
| リセット [L519](../../crates/codex-harness/src/hooks/stop.rs#L519) | 再入の印、変更なし、未設定、合格で既存の回数と直近エラーを消す。すべての警告でリセットされるわけではない。 |
| 応答の形式 [L324](../../crates/codex-harness/src/hooks/stop.rs#L324) | 継続を求めるときは JSON の `decision` を `block` にして理由を渡す。プロセスの終了値だけを見ても判定は読めない。 |

名前は「ターンごと」ですが、回数はセッションの状態に保存されます。警告で応答を終えられても、不合格の結果を合格に読み替えないでください。

**原文**　[`stop.rs L299`](../../crates/codex-harness/src/hooks/stop.rs#L299) · [`stop.rs L290`](../../crates/codex-harness/src/hooks/stop.rs#L290)

[この章の先頭へ](#chapter)

<a name="reason1"></a>

## 理由を引く　① 検査の前

理由コードは `reason_code`、終了判断と検査結果は `decision` と `verification.outcome` です。以下はいずれも検査の起動前の判定です。

| 理由コード | 終了と結果 | 意味と確認先 |
| --- | --- | --- |
| `POLICY_LOAD_FAILED` [L67](../../crates/codex-harness/src/hooks/stop.rs#L67) | warn<br>unknown | ポリシーを読み込めない。`validate` で設定の構文を調べ、`doctor` でリンクと配置を点検する。 |
| `STOP_HOOK_ACTIVE_LOOP_GUARD` [L75](../../crates/codex-harness/src/hooks/stop.rs#L75) | warn<br>not_run | 前の Stop に続く再入の印。直前の失敗理由を確認し、実検査の結果を別に確かめる。 |
| `NOT_A_GIT_REPO` [L85](../../crates/codex-harness/src/hooks/stop.rs#L85) | allow<br>not_applicable | Git の対象が見つからない。想定した起動場所か確認する。 |
| `INVALID_VERIFY_TARGET` [L41](../../crates/codex-harness/src/hooks/target.rs#L41) | warn<br>unknown | 目印、相対パス、リポジトリの位置、検査入口のリンクを確認する。 |
| `GIT_STATUS_FAILED` [L75](../../crates/codex-harness/src/hooks/target.rs#L75) | warn<br>unknown | 対象を Git として調べられない。開発先の存在と Git の状態を確かめる。 |
| `GIT_DIFF_FAILED` [L133](../../crates/codex-harness/src/hooks/stop.rs#L133) | warn<br>unknown | 追加行の差分を取得できない。対象の Git 差分を手動で確認する。 |

**原文**　[`stop.rs L53`](../../crates/codex-harness/src/hooks/stop.rs#L53) · [`target.rs L36`](../../crates/codex-harness/src/hooks/target.rs#L36)

**関連**　[理由を引く　② 実施の可否](#reason2) · [理由を引く　③ 実行の後](#reason3)

[この章の先頭へ](#chapter)

<a name="reason2"></a>

## 理由を引く　② 実施の可否

入力が取れない場合は実行前にも実行後にも生じます。`unknown` の記録だけで、検査が起動したかまでは分かりません。

| 理由コード | 終了と結果 | 意味と確認先 |
| --- | --- | --- |
| `VERIFY_INPUT_UNKNOWN` [L116](../../crates/codex-harness/src/hooks/stop.rs#L116) | warn<br>unknown | 保護対象の変更、照合不能なファイル、実行後の再確認失敗など。変更のあるサブモジュールのディレクトリも該当しうる。最終差分を調べ、必要な検査を手動で行う。 |
| `STOP_GUARD_VIOLATION` [L144](../../crates/codex-harness/src/hooks/stop.rs#L144) | block<br>not_run | 抑制、端末固有パス、内側への設定等の混入を点検。違反箇所を見てから再検査する。 |
| `CLEAN_TREE` [L155](../../crates/codex-harness/src/hooks/stop.rs#L155) | allow<br>not_run | 対象に未コミット差分がない。確認したい版で必要な検査を自分で実行する。 |
| `NO_VERIFY_CONTRACT` [L161](../../crates/codex-harness/src/hooks/stop.rs#L161) | warn<br>not_run | 差分はあるが所定の検査ファイルが見つからない。本来の試験やビルドを探す。 |
| `VERIFY_UNCONFIGURED` [L284](../../crates/codex-harness/src/hooks/stop.rs#L284) | warn<br>not_run | 旧ひな型と完全一致、または終了 78 と専用文字列。実際の検査に置き換える必要がある。 |

`SessionStart` の `NO_VERIFY_CONTRACT` は起動時に入口がなかった記録です。Stop の同名コードとは呼び出しの時点が異なります。

**原文**　[`stop.rs L279`](../../crates/codex-harness/src/hooks/stop.rs#L279) · [`empty-verify-v1.txt`](../../tests/fixtures/empty-verify-v1.txt)

**関連**　[理由を引く　① 検査の前](#reason1) · [理由を引く　③ 実行の後](#reason3)

[この章の先頭へ](#chapter)

<a name="reason3"></a>

## 理由を引く　③ 実行の後

通常の遮断は、上限到達や状態保存失敗によって警告に変わることがあります。そのときも検査結果は元の値を保持します。

| 理由コード | 終了と結果 | 意味と確認先 |
| --- | --- | --- |
| `VERIFY_FAILED` [L204](../../crates/codex-harness/src/hooks/stop.rs#L204) | block<br>failed | 起動エラー、回収エラー、異常終了など。出力の末尾と実行したコマンドを確認する。 |
| `VERIFY_TIMEOUT` [L202](../../crates/codex-harness/src/hooks/stop.rs#L202) | block<br>failed | 内部の期限切れ。実行時間、待ち続けた処理、終了しない子孫を確認する。 |
| `VERIFY_INPUT_CHANGED` [L216](../../crates/codex-harness/src/hooks/stop.rs#L216) | block<br>unknown | 終了 0 の前後で内容が違う。差分が落ち着いた最終状態でやり直す。 |
| `VERIFY_PASSED` [L233](../../crates/codex-harness/src/hooks/stop.rs#L233) | allow<br>passed | 検査が終了 0 で、対象と照合値も一致。試験の網羅範囲は別途判断する。 |
| `STOP_MAX_BLOCKS_REACHED` [L319](../../crates/codex-harness/src/hooks/stop.rs#L319) | warn<br>元の結果 | 上限に達した。直前の失敗や指摘を確認して、必要な検査を手動で行う。 |
| `STOP_STATE_SAVE_FAILED` [L308](../../crates/codex-harness/src/hooks/stop.rs#L308) | warn<br>元の結果 | 回数を保存できない。保存場所と権限を確認し、検査結果を別に記録する。 |

元の結果は、差分点検で止まれば `not_run`、実行失敗なら `failed`、入力の変化なら `unknown`。`last_verify_error` には保存できた場合に元の理由コードが入ります。

**原文**　[`stop.rs L299`](../../crates/codex-harness/src/hooks/stop.rs#L299) · [`stop.rs L247`](../../crates/codex-harness/src/hooks/stop.rs#L247)

**関連**　[理由を引く　① 検査の前](#reason1) · [理由を引く　② 実施の可否](#reason2)

[この章の先頭へ](#chapter)

---

[← プロジェクトの検証設定](project.md) · [目次](README.md) · [状態と記録の読み方 →](telemetry.md)
