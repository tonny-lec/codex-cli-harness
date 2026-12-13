# パッチ管理と脆弱性対応（Patch and Vulnerability Management）

> 脆弱性の通知はすべて同じ優先度では扱えない。深刻度（CVSS）・実際に悪用されているかどうか（EPSS、CISA KEV）・自分たちのシステムから実際に到達可能かを組み合わせて優先順位を付け、深刻度に応じた対応期限を決め、計画的なメンテナンスと緊急対応を使い分けよ、という運用の規律。

## 概要
パッチ管理（Patch Management）は、OS・ミドルウェア・言語ランタイム・ライブラリ・コンテナベースイメージに対して発行される修正プログラムを、識別・優先順位付け・取得・適用・検証するまでの一連のプロセスを指す。米国 NIST は SP 800-40 Rev. 4（2022 年）で「Guide to Enterprise Patch Management Planning」として、組織単位でのパッチ管理戦略の立て方を体系化している。並行して、脆弱性の深刻度を数値化する CVSS（Common Vulnerability Scoring System、FIRST 策定）、実際に悪用される確率を機械学習で推定する EPSS（Exploit Prediction Scoring System、同じく FIRST）、そして現実に悪用が確認された脆弱性を米国 CISA（Cybersecurity and Infrastructure Security Agency）が一覧化する KEV（Known Exploited Vulnerabilities）カタログが、優先順位付けの実務で広く参照される。日本では IPA（独立行政法人情報処理推進機構）が JVN iPedia として国内外の脆弱性情報を日本語で提供している。8 人の Java 業務システムチームにとってパッチ管理の本質は、「すべて即座に当てる」でも「様子見して当てない」でもなく、リスクに応じて対応の速さを変える基準を持つことにある。

## 提唱者と出典
- NIST SP 800-40 Rev. 4, "Guide to Enterprise Patch Management Planning: Preventive Maintenance for Technology"（Murugiah Souppaya, Karen Scarfone 著、2022 年 4 月）。
- CVSS（Common Vulnerability Scoring System）: FIRST（Forum of Incident Response and Security Teams）の CVSS Special Interest Group が策定。初版は 2005 年、現行版は v4.0（2023 年）。
- EPSS（Exploit Prediction Scoring System）: 同じく FIRST が策定する、公開された CVE が今後 30 日以内に実際に悪用される確率を推定するモデル。
- CISA の Known Exploited Vulnerabilities（KEV）カタログ: 実際に悪用が確認された脆弱性の一覧で、米国連邦機関向けの Binding Operational Directive の根拠情報としても使われる。
- IPA（独立行政法人情報処理推進機構）の JVN iPedia: 国内外の脆弱性対策情報を集約した日本語データベース。

## 中核となる考え方
- **深刻度だけでは優先順位を決められない**: CVSS スコアが高くても実際に悪用されていない、あるいは自社構成では到達不能な脆弱性は多い。逆に CVSS が中程度でも攻撃コードが出回っていれば緊急度は高い。CVSS（深刻度）・EPSS（悪用可能性の予測）・CISA KEV（実際の悪用実績）を組み合わせて評価する。
- **到達可能性（reachability）を確認する**: 脆弱なライブラリを含んでいても、その機能を自社コードが実際に呼び出していなければ実害は限定的である。ネットワーク到達性（インターネット公開か内部専用か）と合わせて優先順位を調整する。
- **深刻度別の対応期限をあらかじめ決めておく**: 例えば Critical は 7 日以内、High は 30 日以内、Medium は次回の定期メンテナンスまで、といった基準を事前に合意しておくと、個別の通知のたびに緊急度を議論する時間を節約できる。
- **層ごとに管理主体と手段が異なる**: OS、JVM・ミドルウェア、依存ライブラリ（Maven/Gradle）、コンテナのベースイメージはそれぞれ検知手段と適用手順が異なる。層を横断した一覧化がないと見落としが生まれる。
- **計画的メンテナンスと緊急パッチを区別する**: 通常の月次メンテナンスウィンドウで当てる定例パッチと、Critical かつ KEV 掲載のような緊急パッチは承認プロセスとロールバック手順を分けて扱う。緊急時に通常の変更承認フローをそのまま適用すると対応が遅れる。

## 実務での使いどころ
### いつ使うか（トリガー）
- OS ベンダーや依存関係スキャナ（OWASP Dependency-Check、GitHub Dependabot など）から新しい脆弱性の通知が届いたとき。
- CISA KEV カタログや JVN iPedia に自社が利用している製品・ライブラリが追加されたとき。
- 定期メンテナンスの計画を立てるとき、または前回のパッチ適用から一定期間が経過したとき。
- セキュリティ監査や取引先からの質問票で、パッチ適用状況の説明を求められたとき。

### 何が得られるか
- 「なぜ今すぐ対応し、あれは次回でよいのか」を、担当者の勘ではなく合意された基準で説明できる。
- 緊急対応が必要な脆弱性を見落とさない仕組み。CVSS だけを見ると、悪用が始まっている脆弱性への対応が定例メンテナンスまで先送りされるリスクがある。
- 監査・取引先対応での説明責任の履行。
- パッチ適用にともなう障害リスクを、緊急度に応じた検証プロセスの使い分けで管理できる。

### 使い方の手順
1. 管理対象を層ごとに棚卸しする: OS、JVM・アプリケーションサーバ、DB（PostgreSQL/Oracle）、Java の依存ライブラリ、コンテナベースイメージ。
2. 各層に脆弱性の検知手段を用意する（OS のセキュリティ更新通知、Maven/Gradle 向けの依存関係スキャナ、コンテナイメージスキャナ、JVN iPedia や CISA KEV の定期確認）。
3. 深刻度（CVSS）・悪用可能性（EPSS、KEV 掲載の有無）・到達可能性を組み合わせて優先度を判定する基準を文書化する。
4. 深刻度別の対応期限（例: Critical 7 日、High 30 日、Medium 次回定期メンテナンス）を業務側と合意し、ランブックに落とす。
5. 定例メンテナンスウィンドウを設定し、通常のパッチはそこでまとめて適用・検証する。緊急パッチは別ルートで最小限の検証で先行適用できるようにしておく。
6. 適用結果（適用日、バージョン、検証結果）を記録し、次回の棚卸しと監査対応に使えるようにする。

## 具体例
8 人チームが運用する Java 業務システムは、Spring Boot と PostgreSQL の構成で、社内向けの調達管理機能をインターネットに一部公開していた。ある月、依存関係スキャナが Jackson のあるバージョンに Critical の CVSS スコアが付いた脆弱性を検出したが、悪用報告は確認されていなかった。同じ週、別のライブラリの脆弱性が CISA KEV カタログに追加され、EPSS のスコアも急上昇した。チームは事前の基準（KEV 掲載かつ到達可能な脆弱性は 3 営業日以内に対応）に従い、Jackson の対応は次回の月次メンテナンス（2 週間後）に回す一方、KEV 掲載のライブラリは緊急対応チケットを起票し、依存バージョンの更新とリグレッションテストを 2 日で終えて本番に適用した。基準がなければ CVSS の数値だけで Jackson を先に緊急対応し、実際に悪用が進行していたライブラリへの対応が遅れていたはずだった。

## 注意点と限界
- **スコアリングは絶対ではない**: CVSS も EPSS も一般的な傾向を示す指標であり、自社の実装や構成によっては評価がずれることがある。機械的にスコアだけで対応順を決めず、到達可能性の確認を必ず組み合わせる。
- **パッチ適用自体が障害を起こしうる**: 緊急度を優先し検証を省略すると、パッチ適用そのものが新たな障害の原因になる。緊急対応でも最低限のスモークテストとロールバック手順は用意する。
- **やりすぎると疲弊する**: すべての脆弱性通知に Critical 相当の緊急対応で反応していると、常に緊急対応をしている状態になり通常の開発が止まる。深刻度別の期限とメンテナンスウィンドウの併用が、8 人チームでは特に重要になる。
- **可視化されない層が抜け落ちる**: スキャナが対応していない言語・フレームワークや手動構築したサーバは棚卸しから漏れやすい。管理対象の一覧化は定期的に更新しないと陳腐化する。
- **ゼロデイには基準が通用しない**: CVSS や EPSS がまだ算出されていない新規の脆弱性は、通常の優先順位付けの枠組みに乗らない。ベンダーの緊急告知に個別に反応する体制も別途必要になる。

## 関連する理論
- [依存関係の管理](../../implementation/02-integration/dependency-management.md) — 依存ライブラリのバージョン管理とアップデート戦略。パッチ管理の実装面の土台。
- [サプライチェーンセキュリティ](../../release-and-deployment/04-verification-and-security/supply-chain-security.md) — 依存関係やビルド成果物の改ざん・混入への対策で、脆弱性検知の仕組みと重なる。
- [セキュリティテストの層](../../testing-and-acceptance/04-integration-and-nonfunctional/security-testing-layers.md) — 脆弱性を検知する具体的なテスト手法の分類。
- [Toil の削減とランブック](toil-and-runbooks.md) — パッチ適用の定例化・自動化は、手動反復作業を減らす Toil 削減の実践例のひとつ。
- [最小権限と多層防御](../../architecture-design/07-quality-attributes/least-privilege-and-defense-in-depth.md) — パッチが遅れても被害を局所化する、防御の別の層としての設計原則。

## 参考文献・リンク
- NIST SP 800-40 Rev. 4, "Guide to Enterprise Patch Management Planning" (2022): https://csrc.nist.gov/pubs/sp/800/40/r4/final
- FIRST "Common Vulnerability Scoring System SIG": https://www.first.org/cvss/
- FIRST "Exploit Prediction Scoring System (EPSS)": https://www.first.org/epss/
- CISA "Known Exploited Vulnerabilities Catalog": https://www.cisa.gov/known-exploited-vulnerabilities-catalog
- IPA/JVN iPedia「脆弱性対策情報データベース」: https://jvndb.jvn.jp/index.html
