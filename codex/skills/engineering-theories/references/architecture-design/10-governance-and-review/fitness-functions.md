# 適応度関数と進化的アーキテクチャ（Fitness Functions / Evolutionary Architecture）

> 「アーキテクチャの重要な特性が守られているか」を客観的に評価する自動チェック（適応度関数）を継続的に走らせることで、アーキテクチャを壊さずに漸進的な変更を続けられるようにする、というガバナンス手法。

## 概要
適応度関数（fitness function）は、Neal Ford、Rebecca Parsons、Patrick Kua が *Building Evolutionary Architectures*（O'Reilly, 2017。2nd ed. 2022 では Pramod Sadalage が共著に加わる）で提唱した概念である。進化的計算における「解が目標にどれだけ近いかを測る関数」を借用し、「あるアーキテクチャ特性の完全性を客観的に評価するもの」と定義した。背景には、アーキテクチャ図やレビュー会議だけでは変更のたびに設計意図が侵食されていくという問題意識がある。テスト・メトリクス・監視などの形で適応度関数を自動化し、デプロイパイプラインに組み込むことで、ビジネスや技術の変化に応じてアーキテクチャを「導かれた漸進的変更（guided, incremental change）」で進化させられる、というのが進化的アーキテクチャの中心的主張である。

## 提唱者と出典
- Neal Ford, Rebecca Parsons, Patrick Kua: *Building Evolutionary Architectures: Support Constant Change* (O'Reilly, 2017)。
- Neal Ford, Rebecca Parsons, Patrick Kua, Pramod Sadalage: *Building Evolutionary Architectures*, 2nd Edition (O'Reilly, 2022)。自動化されたソフトウェアガバナンスとしての適応度関数を拡充。
- ThoughtWorks Technology Radar: "Architectural fitness function"（2017 年 11 月版で初掲載、Trial）。
- Paula Paul, Rosemary Wang: "Fitness function-driven development" (ThoughtWorks, 2019)。TDD の発想をアーキテクチャ特性に拡張した実践記事。

## 中核となる考え方
- **客観的な完全性評価**: 適応度関数は「あるアーキテクチャ特性（性能、セキュリティ、依存の向き、耐障害性など）の完全性を客観的に評価するもの」であり、単体テスト・メトリクス・監視・ログなど既存の検証手段を包含する広い概念である。主観的なレビュー所見を、合否が機械判定できるチェックに置き換える。
- **atomic / holistic の軸**: atomic な適応度関数は単一のコンテキストで 1 つの特性だけを検査する（例: 循環依存がないことのテスト）。holistic な適応度関数は共有コンテキストで複数特性の組み合わせを検査する（例: セキュリティとスケーラビリティが同時に成り立つか）。実際のシステムでは多数の atomic と少数の重要な holistic を持つのが典型とされる。
- **triggered / continual の軸**: triggered はイベント起点で実行される（開発者のテスト実行、CI パイプライン）。continual は本番システムに対して常時実行される（監視、Netflix の Chaos Monkey のような常駐エージェント）。
- **導かれた漸進的変更**: 進化的アーキテクチャとは「複数の次元にわたる導かれた漸進的変更を第一原理として支えるアーキテクチャ」である。適応度関数が「導く」役割を、CI/CD とデプロイパイプラインが「漸進的変更」を担う。
- **ガバナンスの自動化**: アーキテクトが会議とレビューで規律を守らせる代わりに、守りたい特性を適応度関数としてコード化しパイプラインに置く。これにより意図が明文化され、違反は人ではなく仕組みが検出する。
- **特性の選択とトレードオフ**: すべてを適応度関数にするのではなく、ビジネス・運用・セキュリティの関係者から重要な特性（-ilities）を聞き取り、守る価値が高いものから自動化する。

## 設計での使いどころ
### いつ使うか（トリガー）
- レビューで「層をまたぐ参照はやめよう」と何度指摘しても、数ヶ月後には同じ違反が再発しているとき。
- アーキテクチャ上の合意（依存の向き、命名、レスポンスタイム目標）が口頭やスライドにしかなく、新メンバーに伝わっていないとき。
- リファクタリングやライブラリ更新のたびに「何かを壊していないか」の確認が人手の全体レビューに頼っているとき。
- マイクロサービス化やモジュール分割を進めており、境界の侵食を早期に検出したいとき。

### 何が得られるか
- アーキテクチャ上の意図の実行可能な明文化。ドキュメントと違い、違反すればビルドが落ちるので陳腐化しない。
- レビュー負荷の軽減。機械が検査できる規律は機械に任せ、人は設計判断そのものの議論に集中できる。
- 変更への安心感。適応度関数が通る限り、内部構造の改善を積極的に行える。
- 特性間のトレードオフ（例: キャッシュ導入がセキュリティを損なわないか)の早期検出。

### 使い方の手順
1. ビジネス・運用・セキュリティの関係者とともに、守るべきアーキテクチャ特性を洗い出し、重要度で 3〜5 個に絞る。
2. 各特性について「何を測れば守られていると言えるか」を定義し、atomic/holistic、triggered/continual のどの型で実装するかを決める。
3. まず triggered かつ atomic なもの（ArchUnit による依存検査、カバレッジ、静的解析、性能スモークテスト）から CI パイプラインに組み込む。
4. 監視・アラート・カオスエンジニアリングなど continual な適応度関数を、運用の成熟に合わせて追加する。
5. 適応度関数自体をレビュー対象とし、ビジネス変化で守るべき特性が変わったら関数も更新・廃止する。

## 具体例
Java + Spring Boot の販売管理システムを開発する 8 人チームでは、「Controller から Repository を直接呼ばない」「ドメイン層は Spring に依存しない」という合意が口頭でしか存在せず、レビューのたびに同じ指摘が繰り返されていた。テックリード役を置けないため、チームは合意を適応度関数としてコード化することにした。ArchUnit で層の依存規則と循環依存の禁止を JUnit テストにし（triggered/atomic）、Gatling による主要 API の応答時間検査を夜間パイプラインに置き（triggered/holistic）、本番では Actuator メトリクスにエラー率と p99 レイテンシのアラートを設定した（continual）。以後、依存規則違反はプルリクエストの CI で自動的に落ちるようになり、レビューコメントは「この境界の引き方でよいか」という設計判断の議論に変わった。半年後に検索機能を Elasticsearch に切り出した際も、適応度関数が通ることを確認しながら段階的に移行できた。

## 注意点と限界
- **測れるものしか守れない**: 概念的整合性や可読性のような定量化しにくい特性は適応度関数にしづらい。自動チェックできる特性だけが「アーキテクチャ」だと錯覚すると、設計議論が痩せる。
- **関数の陳腐化と過剰防衛**: ビジネスが変わっても古い適応度関数を残すと、正当な変更を妨げる「守りすぎ」になる。関数自体に所有者とレビューの機会を設ける必要がある。
- **導入コストと誤検知**: holistic・continual な関数（カオスエンジニアリング等）は環境整備のコストが高い。誤検知が多いとチームが結果を無視するようになり、形骸化する。
- **銀の弾丸ではない**: 適応度関数はガバナンスの自動化であって設計の代替ではない。何を守るべきかの判断、トレードオフの検討は依然として人間の仕事である。
- **チェックの意図の共有**: なぜその規則があるかを説明しないまま CI で落とすだけだと、開発者は規則を回避する方向に学習する。ADR などで意図を記録し、関数と紐付けることが重要である。

## 関連する理論
- [アーキテクチャテスト（ArchUnit）](archunit.md) — triggered/atomic な適応度関数の代表的な実装手段。
- [依存グラフの可視化](dependency-graph-visualization.md) — 検査の前段として現状の依存を把握する。
- [アーキテクチャ特性の上位 3 つ](../07-quality-attributes/top-three-architecture-characteristics.md) — どの特性を適応度関数で守るかを絞る考え方。
- [ATAM](../07-quality-attributes/atam.md) — 特性とトレードオフを洗い出す評価手法。適応度関数の対象選定に使える。
- [安定性パターン](../06-distributed-systems/stability-patterns.md) — continual な適応度関数（監視・カオス実験）が守る対象の典型。
- [ADR](../09-decision-and-documentation/adr.md) — 適応度関数が守る判断の「なぜ」を記録する。

## 参考文献・リンク
- Neal Ford "Building Evolutionary Architectures"（著者サイト）: https://nealford.com/books/buildingevolutionaryarchitectures.html
- ThoughtWorks Technology Radar "Architectural fitness function": https://www.thoughtworks.com/radar/techniques/architectural-fitness-function
- ThoughtWorks "Building Evolutionary Architectures: 2nd Edition": https://www.thoughtworks.com/en-us/insights/books/building-evolutionaryarchitectures-second-edition
- Paula Paul, Rosemary Wang (ThoughtWorks) "Fitness function-driven development": https://www.thoughtworks.com/en-us/insights/articles/fitness-function-driven-development
- ThoughtWorks Decoder "Fitness functions": https://www.thoughtworks.com/insights/decoder/f/fitness-functions
