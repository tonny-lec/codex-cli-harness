# 近代化の 7R（Application Modernization: The 7 Rs）

> レガシーの扱いは「作り直すか、放置するか」の二択ではない——Retire（廃止）・Retain（保持）・Rehost（そのまま移設）・Relocate（基盤ごと移設）・Replatform（少し直して移設）・Repurchase（買い替え）・Refactor / Re-architect（作り直し）という 7 つの戦略から、アプリケーションごとに業務価値と技術的健全性を見て選び分けよ、という近代化の意思決定フレームワーク。

## 概要
近代化の 7R は、クラウド移行やレガシー刷新の選択肢を整理するために発展してきたフレームワークである。出発点は Gartner のアナリスト Richard Watson が 2010 年 12 月に発表したレポート "Migrating Applications to the Cloud: Rehost, Refactor, Revise, Rebuild, or Replace?" で示した 5 つの選択肢（5R）で、クラウド移行の相談を受けたアーキテクトが取りうる代表的な戦略を整理したものである。AWS の Stephen Orban は 2016 年 11 月のブログ記事 "6 Strategies for Migrating Applications to the Cloud" で、Gartner の 5R に「Retire（廃止）」を加えた 6R を提示し、ポートフォリオの 1〜2 割は移行せず廃止すべき候補だと指摘した。その後 AWS は、VMware Cloud on AWS のような基盤ごと移す選択肢を独立させた「Relocate」を加え、7R として整理するようになった。共通する主張は、レガシーの扱いを画一的な二択にせず、アプリケーションごとの業務価値と技術的健全性に応じて異なる戦略を選ぶべきだ、という点である。

## 提唱者と出典
- Richard Watson (Gartner): "Migrating Applications to the Cloud: Rehost, Refactor, Revise, Rebuild, or Replace?"（Gartner Research, 2010 年 12 月）。Rehost・Refactor・Revise・Rebuild・Replace の 5R を提示した。
- Stephen Orban (AWS): "6 Strategies for Migrating Applications to the Cloud"（AWS Enterprise Strategy Blog, 2016 年 11 月 1 日）。Gartner の 5R に Retire を加えた 6R を提示した。
- AWS はその後、VMware Cloud on AWS（2017 年後半提供開始）を契機に基盤ごとの移設を指す「Relocate」を独立した戦略として位置づけ、7R として紹介するようになった。7R への整理が確立した正確な時期は複数の資料で表現が揺れており、「2017 年頃以降」とするのが妥当である。

## 中核となる考え方
- **Retire（廃止）**: 使われていない、または業務価値のなくなったアプリケーションは移行・刷新の対象にせず廃止する。Orban はポートフォリオの 1〜2 割がこれに該当しうるとした。
- **Retain（保持）**: 今は移行・刷新せず現状のまま残す。規制上の制約、投資対効果が見合わない、依存関係が複雑すぎるなどの理由で「今は触らない」という積極的な選択である。
- **Rehost（そのまま移設）**: いわゆる「リフト&シフト」。アプリケーションの構成をほぼ変えずに、稼働基盤だけをクラウドやコンテナ基盤へ移す。
- **Relocate（基盤ごと移設）**: ハイパーバイザーレベルでの移設など、アプリケーションや OS に手を入れず、仮想化基盤ごと別の実行環境に移す。Rehost よりさらに変更が少ない移設と位置づけられる。
- **Replatform（少し直して移設）**: 「リフト・ティンカー&シフト」とも呼ばれる。コアのアーキテクチャは変えず、マネージド DB への切り替えなど、移行を機に部分的な最適化を行う。
- **Repurchase（買い替え）**: 自前で保守してきたアプリケーションを SaaS など既製の製品に置き換える。
- **Refactor / Re-architect（作り直し）**: クラウドネイティブな設計に合わせてアプリケーションを再設計・再実装する。効果が最も大きい一方でコストと期間も最大になる。

## 実務での使いどころ
### いつ使うか（トリガー）
- 老朽化したシステム群をどう扱うか、経営層やインフラ部門から近代化計画の提出を求められたとき。
- 「全部作り直すか、全部そのまま延命するか」という二択で議論が止まっているとき。
- クラウド移行やコンテナ化のプロジェクトで、対象アプリケーションが多数あり、優先順位と方針を仕分ける必要があるとき。
- 長年使われていない、あるいは利用者が少ないシステムの扱いを、感情論ではなく基準を持って決めたいとき。

### 何が得られるか
- レガシーへの対応を「作り直す/延命する」の二択から、7 つの具体的な戦略の選択に広げる語彙。
- アプリケーションごとに異なる戦略を選ぶことを前提にした、ポートフォリオ全体の仕分け方法。
- 「なぜこのシステムは Refactor でなく Retain なのか」を、業務価値と技術的健全性という 2 軸で説明できる根拠。
- Retire や Retain を「後ろ向きな放置」ではなく、コストと価値を比較した積極的な意思決定として位置づける視点。

### 使い方の手順
1. 対象アプリケーションを一覧化し、それぞれの業務価値（利用頻度、事業への貢献度、代替可能性）と技術的健全性（老朽化の度合い、保守コスト、既知のリスク）を評価する。
2. 業務価値が低く技術的健全性も低いものは Retire の候補とし、実際の利用実績を確認した上で廃止計画に載せる。
3. 業務価値・技術的健全性がともに問題ない、または今すぐ触る理由がないものは Retain とし、見直し時期だけ決めておく。
4. 業務価値は高いが技術的健全性が低いものについて、変更の緊急度と投資できる規模に応じて Rehost / Relocate / Replatform / Repurchase / Refactor のいずれかを選ぶ。
5. 各アプリケーションに割り当てた戦略と選定理由を記録し、後から「なぜこの戦略にしたか」を追跡できるようにする。
6. 定期的にポートフォリオ全体を見直し、Retain としていたものが老朽化で Retire や Refactor の候補に変わっていないかを確認する。

## 具体例
8 人チームが、社内で使われている 9 個の業務アプリケーションの近代化計画を任された。棚卸しの結果、経費精算用の古い Java EE アプリは利用ログを見ると月間アクセスが 3 件しかなく、後継の SaaS ですでに代替が進んでいたため Retire と決定し、3 か月かけてデータをアーカイブして停止した。在庫管理システムは業務価値が高い一方で Java 6 のまま稼働し脆弱性対応もできない状態だったため、まず Rehost でコンテナ基盤に移してランタイムを Java 17 に上げ、その後 6 か月かけて主要モジュールを段階的に Refactor する計画にした。勤怠管理システムは業務価値は中程度だが独自要件が少なく、既製の SaaS への Repurchase で置き換える方が総コストが低いと判断した。社内向けの帳票出力ツールのように業務価値・技術的健全性ともに問題のないものは Retain とし、見直しは 1 年後とだけ決めた。9 個のうち Refactor を選んだのは 1 個だけで、残りを Retire・Retain・Rehost・Repurchase に振り分けたことで、8 人チームの工数を最も価値の高い 1 件に集中できた。

## 注意点と限界
- **7R は移行の分類であって設計手法ではない**: どの戦略を取るかを決める枠組みであり、Refactor / Re-architect を選んだ後の具体的な進め方は別途、置換のパターンや移行手法で検討する必要がある。
- **Refactor への偏りに注意**: 業務価値が高いという理由だけで安易に Refactor を選ぶと、コストと期間が見積もりを超えやすい。Rehost や Replatform で当面の課題を解消しつつ、Refactor は本当に必要な範囲に絞る判断が要る。
- **Retain を「先送り」にしない**: Retain は積極的な選択であるべきで、見直し時期を決めずに放置すると緊急対応が必要な老朽化に発展する。
- **年号・系譜の細部には資料間で揺れがある**: 5R から 6R、7R への発展の正確な時期は資料によって表現が異なる。大枠の系譜（Gartner の 5R が起点、AWS が Retire・Relocate を加えた）は確認できるが、細部の年号は「〜頃」と留保すべきである。
- **8 人チームでは 7 区分の厳密な使い分けは過剰**: ポートフォリオが小さい少人数チームで 7 つの戦略を全部使い分けようとすると分類自体に時間を取られる。実務では Retire・Retain・Rehost・Refactor の 4 区分に絞って運用しても十分機能することが多い。

## 関連する理論
- [ストラングラーフィグ](../../architecture-design/08-change-and-evolution/strangler-fig.md) — Refactor / Re-architect を選んだ後、一括切替せず段階的に置き換える具体的な手法。
- [レガシー置換のパターン](legacy-displacement-patterns.md) — Refactor 戦略を実行する際の、より詳細な置換パターン集。
- [システムの廃止と退役](system-decommissioning.md) — Retire を選んだ後に必要になる、データ保全や連携切り離しを含む具体的な廃止プロセス。
- [コア・サポート・汎用サブドメイン](../../architecture-design/04-domain-modeling/core-supporting-generic-subdomains.md) — 業務価値の高低を見極める際の、ドメインの重要度分類という補助線。
- [セカンドシステム症候群](../../architecture-design/08-change-and-evolution/second-system-effect.md) — Refactor / Re-architect を選んだ際に陥りやすい、過剰な作り直しへの警鐘。

## 参考文献・リンク
- Stephen Orban (AWS) "6 Strategies for Migrating Applications to the Cloud"（2016 年 11 月 1 日）: https://aws.amazon.com/blogs/enterprise-strategy/6-strategies-for-migrating-applications-to-the-cloud/
- Jonathan Allen (AWS) "New possibilities: Seven strategies to accelerate your application migration to AWS"（2021 年 11 月 30 日）: https://aws.amazon.com/blogs/enterprise-strategy/new-possibilities-seven-strategies-to-accelerate-your-application-migration-to-aws/
- Richard Watson (Gartner)「Migrating Applications to the Cloud: Rehost, Refactor, Revise, Rebuild, or Replace?」(Gartner Research, 2010)
