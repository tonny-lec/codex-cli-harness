# 腐敗防止層（Anti-Corruption Layer / ACL）

> 意味論の異なる外部システム・レガシーシステムと連携するときは、翻訳専任の層を間に挟み、相手のモデルや用語が自分たちのドメインモデルへ漏れ込んで「腐敗」させるのを防げ、という統合パターン。

## 概要
腐敗防止層（Anticorruption Layer）は、Eric Evans が *Domain-Driven Design* (2003) の第 14 章「モデルの整合性を維持する」で、境界づけられたコンテキスト間の関係パターン（コンテキストマップ）のひとつとして提唱した。自分たちが制御できない上流システム——古いスキーマや時代遅れの API を持つレガシー、意味論の異なる外部サービス——と素直につながると、新しいシステムの設計が相手の用語・データ構造・暗黙の前提に侵食されていく。ACL はファサードやアダプタからなる翻訳層を両者の間に置き、通信の意味変換をそこに集中させることで、双方のモデルを無傷に保つ。クラウド時代にはレガシー移行の定番手段として再評価され、Microsoft Azure Architecture Center や AWS Prescriptive Guidance がクラウド設計パターンとして収録している。

## 提唱者と出典
- Eric Evans: *Domain-Driven Design: Tackling Complexity in the Heart of Software* (Addison-Wesley, 2003) 第 14 章。Anticorruption Layer を、Shared Kernel、Customer/Supplier、Conformist、Open Host Service、Published Language、Separate Ways と並ぶコンテキスト間関係のパターンとして定義。
- Microsoft Azure Architecture Center: "Anti-Corruption Layer pattern"。Evans を出典として明記し、レガシー統合・段階的移行の文脈でファサード/アダプタ層として解説。
- AWS Prescriptive Guidance: "Anti-corruption layer pattern"（Cloud Design Patterns）。モノリスからマイクロサービスへの移行時の実装例（ACL クラス、API Gateway + Lambda）とトレードオフを解説。
- Chris Richardson: microservices.io "Anti-corruption layer"。モノリスのドメインモデルが新サービスのモデルを汚染するのを防ぐリファクタリングパターンとして位置づけ。

## 中核となる考え方
- **統合は「意味の汚染」の経路である**: 外部システムと接続すると、そのデータモデル・API・用語に少なくとも部分的に従わされる。相手の品質問題（複雑なスキーマ、時代遅れの API、曖昧な用語）を素通しにすると、せっかく綺麗に設計したモデルが腐敗していく。問題は技術的な接続そのものではなく、意味論（semantics）の混入である。
- **翻訳を一枚の層に集中させる**: ACL は両システムの間に立ち、片側とは自分たちのモデルと言葉で、もう片側とは相手のモデルと言葉で会話し、内部で双方向の変換を行う。翻訳ロジックがアプリケーション全体に散らばらず、相手の型やコード値が ACL より内側に現れないことが成立条件である。
- **実装はファサード・アダプタ・変換器の組み合わせ**: Evans の記述に沿えば、ACL は相手システムへの入口を単純化するファサード、インターフェースを自分たち流に読み替えるアダプタ、オブジェクトとデータの変換器（translator）で構成される。アプリケーション内のクラスとしても、独立したサービスとしても実装できる。
- **一方向の防御で足りる**: Shared Kernel（モデルの一部共有）や Conformist（相手モデルへの追従）と違い、ACL は相手に変更を要求しない。相手が変えられないレガシー・外部 SaaS・他社システムであっても、自分たちの側だけで防御を築ける。これがコンテキストマップ上での ACL の使いどころである。
- **移行の道具としての ACL**: ストラングラーフィグ式の段階移行では、新旧システムが長期間共存する。ACL を挟めば、呼び出し側を変更せずに移行済み機能へ呼び出しを振り向けられ、変更リスクと業務中断を抑えられる。この場合の ACL は移行完了後に撤去する暫定物であり、技術的負債として記録し廃止計画を持つべきである（AWS のガイダンスが強調する点）。
- **翻訳に徹し、業務ロジックを持たせない**: ACL の責務は意味変換である。ここに業務ルールやオーケストレーションを置き始めると、ACL 自体が第三のドメインモデルと化して新たな腐敗源になる。両システムに意味論の差がほとんどないなら、そもそも ACL は不要である。

## 設計での使いどころ
### いつ使うか（トリガー）
- レガシーシステムや外部 SaaS と統合する新システムを設計していて、相手のコード値・型・用語がドメイン層まで貫通しそうなとき。
- モノリスからマイクロサービスへの段階的移行で、新旧のドメインモデルの意味論がずれているのに相互呼び出しが必要なとき。
- 外部 API の仕様変更のたびに、修正が自システムの広範囲へ波及しているとき（翻訳が散在しているサイン）。
- コンテキストマップを描いていて、上流が変えられない・信頼できない関係（Conformist になりたくない関係）を見つけたとき。

### 何が得られるか
- 自分たちのドメインモデルとユビキタス言語を、外部の意味論から独立に進化させられる自由。
- 外部仕様変更の影響範囲が ACL 内に閉じることによる、変更コストの予測可能性。
- 段階的移行での呼び出し側無変更・業務無停止という、移行リスクの低減。
- 「相手に合わせる（Conformist）か、防御を築く（ACL）か」というコスト意識のある統合戦略の議論。

### 使い方の手順
1. コンテキストマップで対象の統合関係を特定し、双方のモデルの意味論の差（用語、コード値、単位、状態の意味）を書き出す。差が小さければ ACL を作らない判断も記録する。
2. 自分たちのドメインが必要とする理想のインターフェース（自分たちの型と言葉だけで表現されたポート）を先に定義する。
3. その裏側に ACL を実装する。相手の DTO・型・例外は ACL の外に出さず、変換表（コード値マッピングなど）は ACL 内に集約する。
4. 相手の障害・遅延への防御（タイムアウト、リトライ、サーキットブレーカ）と、変換失敗を診断するためのログ・相関 ID を ACL に組み込む。
5. 移行用の ACL なら、廃止条件（すべての呼び出し元の移行完了）と撤去タスクを負債として管理する。
6. ArchUnit などで「ドメイン層から相手システムのパッケージへの依存禁止」を自動検査し、防止層の迂回を防ぐ。

## 具体例
Java + Spring の受注管理システムを作る 8 人チームは、20 年物の基幹在庫システム（固定長電文、品目コードは意味の詰まった 12 桁、状態は "1"〜"9" の数字コード）と連携する必要があった。初期実装では基幹の `ZaikoDenbun` DTO と数字コードが受注ドメインの `Order` 周辺まで流れ込み、`if ("3".equals(zaiko.getJotai()))` のような判定が 20 か所以上に散らばって、基幹側のコード追加のたびに修正漏れが起きた。レビュー基準が未整備だったチームは Evans の ACL を導入し、まずドメイン側が欲しいポート `InventoryGateway`（`StockAvailability check(ProductCode, Quantity)` を公開、`StockAvailability` は AVAILABLE / BACKORDERED / DISCONTINUED の enum）を定義した。実装 `LegacyInventoryAcl` は `inventory.acl` パッケージに閉じ、電文の組み立て・パース、数字コードから enum への変換表、Resilience4j によるタイムアウトとサーキットブレーカを内包する。ArchUnit で `..domain..` から `..acl..` の内部型への依存を禁止した結果、基幹のコード体系変更は変換表 1 か所の修正で済むようになり、将来の在庫システム刷新も `InventoryGateway` の実装差し替えとして計画できるようになった。

## 注意点と限界
- **コストは小さくない**: ACL は追加のホップとしてレイテンシを生み、保守・監視・リリース対象がひとつ増える。負荷が高い経路では ACL 自体がスケーリングのボトルネックや単一障害点になりうるため、相手サービスに合わせたスケール設計と、リトライ・サーキットブレーカによる防御が要る。
- **意味論の差がなければ過剰**: 新旧システムの意味論に大差がないのに ACL を挟むのは、変換のない転送層を増やすだけである。その場合は Conformist（相手モデルへの追従）や共有された Published Language の方が安い。ACL は「守る価値のあるモデルがある」ことが前提である。
- **業務ロジックの流入による肥大化**: 変換のついでに業務判断を ACL に書き始めると、テスト困難な第三のモデルが育つ。「翻訳か、業務ルールか」をレビューで問い続け、業務ルールはドメイン層へ戻す。
- **暫定 ACL の永続化**: 移行用に作った ACL は、移行が終わっても撤去されずに残りがちである。負債として台帳に載せ、廃止条件を明記しないと、誰も知らない翻訳層が永久に残る。
- **整合性とトランザクションの断絶**: ACL を挟んだ両側は別システムであり、データ整合性は自動では保たれない。変換の失敗・重複・順序の問題を監視し、必要なら結果整合性の仕組み（イベント、リコンサイル処理）を別途設計する。

## 関連する理論
- [境界づけられたコンテキスト](../../requirements-engineering/04-analysis/bounded-context.md) — ACL はコンテキスト境界を守るための関係パターンのひとつ。
- [ユビキタス言語](../../requirements-engineering/04-analysis/ubiquitous-language.md) — ACL が守る対象。外部の用語が混ざると言語の一貫性が崩れる。
- [エンティティ・値オブジェクト・集約](entity-value-object-aggregate.md) — 守るべきドメインモデルの中身。ACL は外部 DTO をこれらの型へ翻訳する。
- [ストラングラーフィグ](../08-change-and-evolution/strangler-fig.md) — 段階的移行で ACL と組み合わせて使われる代表的パターン。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](../02-layers-and-dependencies/hexagonal-and-clean-architecture.md) — ポートとアダプタという実装構造は ACL の置き場所を与える。
- [安定性パターン](../06-distributed-systems/stability-patterns.md) — ACL に組み込むタイムアウト・サーキットブレーカなどの防御手段。

## 参考文献・リンク
- Microsoft Azure Architecture Center "Anti-Corruption Layer pattern": https://learn.microsoft.com/en-us/azure/architecture/patterns/anti-corruption-layer
- AWS Prescriptive Guidance "Anti-corruption layer pattern": https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/acl.html
- Chris Richardson, microservices.io "Anti-corruption layer": https://microservices.io/patterns/refactoring/anti-corruption-layer.html
- DDD Practitioners Guide "Anticorruption Layer": https://ddd-practitioners.com/home/glossary/anticorruption-layer/
- Eric Evans *Domain-Driven Design* (Addison-Wesley, 2003): https://www.informit.com/store/domain-driven-design-tackling-complexity-in-the-heart-9780321125217
