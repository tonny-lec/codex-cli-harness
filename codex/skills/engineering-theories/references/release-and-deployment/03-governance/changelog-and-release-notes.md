# CHANGELOG とリリースノート（Changelog and Release Notes）

> CHANGELOG はコミットログの機械的なダンプではなく、利用者・運用担当・サポート担当という「人」が読むために書く変更記録であり、Added / Changed / Deprecated / Removed / Fixed / Security という型と Unreleased 節で運用する、という実務規約。

## 概要
Olivier Lacan が 2014 年に公開した "Keep a Changelog" は、オープンソースプロジェクトの CHANGELOG ファイルが `git log` の出力をそのまま貼り付けたものになりがちな現状に対する反省から生まれた。標語は「あなたの友人に git log を CHANGELOG に流し込ませるな（Don't let your friends dump git logs into changelogs）」であり、CHANGELOG は人間のための文書であって機械のためのものではない、という立場を取る。同時期に整理された Conventional Commits は、コミットメッセージに `feat:`、`fix:`、`BREAKING CHANGE:` のような型を付けることで、CHANGELOG の自動生成とセマンティックバージョニングの自動判定を可能にする規約であり、Angular プロジェクトのコミット規約に起源を持つとされる。GitHub Releases は Git のタグに説明文と成果物を添付する機能で、これらを組み合わせると「自動生成した下書きを人が仕上げる」運用が成立する。

## 提唱者と出典
- Olivier Lacan: "Keep a Changelog"（keepachangelog.com, 初版 2014 年、バージョン 1.1.0 は 2019 年公開）。
- Conventional Commits Specification（コミュニティ仕様、バージョン 1.0.0）。Angular のコミットメッセージ規約に起源を持つとされる。
- GitHub Releases（GitHub 公式ドキュメント "About releases"）。
- Semantic Versioning（semver.org、Tom Preston-Werner）。CHANGELOG の版番号とリリースノートの粒度を対応づける前提として扱う。

## 中核となる考え方
- **CHANGELOG は人が読む文書である**: コミットの内訳や差分の要約ではなく、「利用者にとって何が変わったか」を書く。1 コミット 1 行の機械的な対応は要求しない。粒度は読み手の意思決定に必要な単位にそろえる。
- **型で分類する**: Keep a Changelog は Added（追加）、Changed（変更）、Deprecated（非推奨化）、Removed（削除）、Fixed（修正）、Security（セキュリティ）の 6 分類を定める。分類が固定されているため、書く側は迷わず、読む側は目的の情報（例えば影響のある削除だけ）を拾い読みできる。
- **Unreleased 節を先頭に持つ**: リリース前の変更を `## [Unreleased]` に積んでおき、リリース時にバージョン番号と日付を付けて確定する。これにより「次のリリースに何が入るか」を常に参照でき、リリース作業でまとめて思い出す必要がない。
- **CHANGELOG とリリースノートは読者が違う**: CHANGELOG は開発者・運用担当向けの正確な技術記録、リリースノートは業務側・利用者向けに「何ができるようになったか」「何に注意すべきか」を平易に書いた文書である。同じ変更でも書き方と粒度を変える。
- **自動生成は下書きであって成果物ではない**: Conventional Commits とセマンティックバージョニングを組み合わせれば CHANGELOG の下書きとバージョン番号の候補を自動生成できるが、利用者向けの文言、影響範囲の説明、非互換変更の移行手順は人が書き直す必要がある。
- **バージョン番号と変更点を対応づける**: 破壊的変更は Major、後方互換な機能追加は Minor、修正のみは Patch という対応が保たれていれば、CHANGELOG を読まずとも版番号だけである程度の判断ができる。対応が崩れると CHANGELOG への依存度が上がる。

## 実務での使いどころ
### いつ使うか（トリガー）
- リリースのたびに「今回何が変わったか」を Slack やメールで手作業でまとめ直しており、抜け漏れや表現のばらつきが出ているとき。
- 障害調査で「このバージョンから何が変わったか」を追うのに、コミット履歴を読み解く時間がかかっているとき。
- サポート担当や業務部門から「この不具合はいつのリリースで直ったか」と聞かれて即答できないとき。
- 複数のマイクロサービスやモジュールを持ち、どのバージョンの組み合わせが検証済みかを追跡する必要が出てきたとき。

### 何が得られるか
- 障害調査やサポート対応で、変更履歴を型ごと・時系列で即座に参照できる一次資料。
- リリース作業のたびに文面をゼロから考える手間の削減。Unreleased 節に日々積み上げるだけで、リリース時はバージョン番号を付けるだけになる。
- 業務側との「言った言わない」を減らす記録。特に Deprecated と Removed は、事前告知の証跡として使える。
- Conventional Commits を導入すれば、CHANGELOG の下書きとバージョン番号候補の自動生成がパイプラインに組み込める。

### 使い方の手順
1. リポジトリ直下に `CHANGELOG.md` を置き、Keep a Changelog の型（Added / Changed / Deprecated / Removed / Fixed / Security）と `## [Unreleased]` 節を用意する。
2. プルリクエストのマージ時に、Unreleased 節へ 1〜2 行で利用者視点の変更点を追記することをレビューの完了条件に含める。
3. コミットメッセージに Conventional Commits の型（`feat`、`fix`、`chore` など）を使う運用にし、CI で自動生成した下書きを Unreleased 節と突き合わせる。
4. リリース時に Unreleased 節へ日付とバージョン番号を確定し、新しい空の Unreleased 節を追加する。
5. 業務側向けのリリースノートは CHANGELOG から必要な項目を抜き出し、影響のある利用者向けに「何が変わり、何をすべきか」を平易な文で書き直す。
6. GitHub Releases などのプラットフォーム機能を使う場合も、自動生成された一覧をそのまま使わず、上記の型分類と要約に整形してから公開する。

## 具体例
8 人チームが保守する Spring Boot の受発注システムでは、月 2 回のリリースのたびに「今回何が変わったか」をリリース担当が前日にコミット履歴を遡って手作業でまとめており、平均 40 分かかっていた。ある月、サポート担当が「先月の請求金額の丸め誤差の修正がどのリリースに入っているか」を問い合わせたが、記録がなく特定に半日を要した。これを受けてチームは `CHANGELOG.md` を導入し、プルリクエストのテンプレートに「Unreleased 節への追記」をチェック項目として追加した。3 か月間で 52 件のプルリクエストのうち 49 件が追記され、リリース作業の所要時間は 40 分から 8 分に短縮した。さらに Conventional Commits を導入して `fix:` と `feat:` の接頭辞を必須化し、CI で下書きを自動生成するようにした結果、業務側向けリリースノートは CHANGELOG の Added/Fixed 項目から 15 分程度で書き起こせるようになり、請求関連の修正がどのリリースで入ったかも即座に検索できるようになった。

## 注意点と限界
- **形式だけ整えて中身が空になる**: テンプレートと分類だけを導入し、「バグ修正」「機能改善」のような具体性のない一行で埋めると、記録としての価値がほとんど残らない。分類の型は手段であり、目的は読み手が判断できる情報量を残すことである。
- **すべてのコミットを載せる必要はない**: 内部リファクタリングや依存ライブラリの些末な更新まですべて CHANGELOG に載せると、重要な変更が埋もれる。利用者の意思決定に関係する変更だけを残す取捨選択が要る。
- **自動生成への過信**: Conventional Commits からの自動生成は文言の一貫性は保証するが、内容の正確さや利用者への配慮は保証しない。自動生成した文面をそのまま公開すると、開発者向けの表現が業務側に届いてしまう。
- **8 人チームで過剰になる条件**: リリースが月 1 回未満で、利用者もチーム内のみといった小規模な社内ツールでは、Keep a Changelog の 6 分類や Unreleased 節の運用まで整えるコストが便益を上回ることがある。その場合は簡易な箇条書きの更新履歴で足り、型分類は本番の業務システムに導入対象を絞るのが妥当である。
- **CHANGELOG とリリースノートを混同する**: 開発者向けの技術的な記録をそのまま業務側に渡すと、専門用語や内部実装の詳細が混乱を招く。読者ごとに書き分ける手間を惜しんではならない。

## 関連する理論
- [コミットの粒度](../../implementation/02-integration/commit-granularity.md) — CHANGELOG の元データとなるコミット履歴の質を左右する規律。
- [セマンティックバージョニング](../../architecture-design/08-change-and-evolution/semantic-versioning.md) — CHANGELOG の変更分類とバージョン番号の上げ方を対応づける基準。
- [リリース頻度とリリーストレイン](release-cadence.md) — CHANGELOG の Unreleased 節を確定させるタイミングを決める運用リズム。
- [ADR](../../architecture-design/09-decision-and-documentation/adr.md) — 「なぜ変更したか」の意思決定記録。CHANGELOG が「何を変えたか」を記録するのと相補的。
- [トレーサビリティ](../../requirements-engineering/08-management/traceability.md) — 要求・変更・リリースを追跡する仕組みの一部として CHANGELOG を位置づけられる。

## 参考文献・リンク
- Keep a Changelog（Olivier Lacan）: https://keepachangelog.com/en/1.1.0/
- Conventional Commits: https://www.conventionalcommits.org/en/v1.0.0/
- GitHub Docs "About releases": https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases
- Semantic Versioning 2.0.0（Tom Preston-Werner）: https://semver.org/
