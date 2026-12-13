# ヘキサゴナルアーキテクチャとクリーンアーキテクチャ（Hexagonal and Clean Architecture）

> ビジネスロジックを中心に置き、UI・DB・外部システムはすべて「差し替え可能な外側」として扱い、依存の向きを常に外から内へ揃えよ、という同心円系アーキテクチャの総称。

## 概要
ヘキサゴナルアーキテクチャ（Ports and Adapters）は、Alistair Cockburn が 2005 年に自身のサイトで発表したパターンで、「アプリケーションはユーザー・プログラム・自動テスト・バッチのいずれからも同じように駆動でき、実行時のデバイスや DB から隔離して開発・テストできるべきだ」という意図を持つ。2008 年には Jeffrey Palermo が同趣旨の Onion Architecture を発表し、2012 年に Robert C. Martin がこれらを統合する形で "The Clean Architecture" をブログで示した。三者は図の描き方こそ違うが、「ビジネスロジックは技術詳細を知らない」「依存は外から内へ」という中核は共通しており、実務では同一系統のパターンとして扱われる。

## 提唱者と出典
- Alistair Cockburn: "Hexagonal architecture (Ports and Adapters)", HaT Technical Report 2005.02 (2005 年 9 月 4 日), alistair.cockburn.us。2020 年代に入って書籍 *Hexagonal Architecture Explained* (2024, Cockburn & Bertilsson) として増補された。
- Jeffrey Palermo: "The Onion Architecture" part 1–4 (2008 年 7 月〜, part 4 は 2013 年), jeffreypalermo.com。
- Robert C. Martin: "The Clean Architecture" (2012 年 8 月 13 日, 8th Light ブログ、現在は blog.cleancoder.com)。後に書籍 *Clean Architecture: A Craftsman's Guide to Software Structure and Design* (2017, Prentice Hall) に展開。
- AWS Prescriptive Guidance "Hexagonal architecture pattern" など、クラウドベンダーの公式ガイドにも収録されている。

## 中核となる考え方
- **依存の向きは常に外から内（The Dependency Rule）**: ソースコードの依存は同心円の内側（ビジネスロジック）にだけ向けてよい。内側の円は外側の円（フレームワーク、DB、UI）の名前すら知ってはならない。これが三者に共通する唯一かつ最重要のルールである。
- **ポート＝アプリケーションが定義する会話の窓口**: Cockburn のポートは「アプリケーションと外部の間の目的別インターフェース」であり、USB ポートのように、規約を満たすアダプタなら何でも接続できる。ポートの所有者はあくまでアプリケーション側である。
- **アダプタ＝技術ごとの変換器**: REST コントローラ、CLI、テストハーネスは駆動側（driving/primary）アダプタ、DB アクセスやメール送信は被駆動側（driven/secondary）アダプタとして、ポートとの間でデータ形式とプロトコルを変換する。1 つのポートに複数のアダプタを挿せる（本番 DB とインメモリのフェイクなど）。
- **左右対称、上下ではない**: 六角形という形に技術的意味はなく、「上下の層」ではなく「内と外」で考えさせるための図法である。従来の層状図では UI が上・DB が下と非対称に描かれ、ビジネスロジックが DB へ直接依存する違反を誘発しやすい、というのが Cockburn の問題意識だった。
- **Clean Architecture の 4 円**: Martin は内側から Entities（企業全体の業務ルール）、Use Cases（アプリケーション固有のルール）、Interface Adapters（MVC やゲートウェイなどの変換層）、Frameworks & Drivers（Web、DB）の 4 円に整理した。円の数は本質ではなく、Dependency Rule が守られていればよいと明言している。
- **制御の流れと依存の向きの分離**: ユースケースが DB を「呼ぶ」のに依存は内向き、という矛盾は依存関係逆転の原則（DIP）で解決する。内側がインターフェース（ポート）を定義し、外側がそれを実装することで、実行時の呼び出しの向きとコンパイル時の依存の向きを逆にできる。

## 設計での使いどころ
### いつ使うか（トリガー）
- ビジネスロジックのユニットテストに DB やコンテナ起動が必要になっており、テストが遅い・書かれないという状態のとき。
- DB・外部 API・フレームワークの差し替えや大規模バージョンアップが視野にあり、影響範囲を閉じ込めたいとき。
- コントローラや `@Service` クラスに業務ルールと SQL・HTTP 呼び出しが混在し、レビューで「どこに何を書くべきか」の基準が示せないとき。
- 同じ業務ロジックを REST・バッチ・メッセージング受信など複数の入口から使いたいとき。

### 何が得られるか
- フレームワーク・DB・UI から独立してビジネスロジックだけをテストできる構造。
- 「ポートの内か外か」「依存は内向きか」という、レビューで機械的に判定できる基準。
- アダプタ差し替えによる技術移行の局所化（例: JPA → JDBC、REST → gRPC）。
- ArchUnit などで自動検査できる明文化された依存ルール。

### 使い方の手順
1. アプリケーションの「業務の言葉だけで書ける部分」を特定し、ドメイン＋ユースケースとして内側に置く。
2. 外部とのやり取りを目的単位で洗い出し、駆動側ポート（例: `PlaceOrderUseCase`）と被駆動側ポート（例: `OrderRepository`、`PaymentGateway`）をアプリケーション側のパッケージにインターフェースとして定義する。
3. アダプタを外側のパッケージに実装する（REST コントローラ、JPA 実装、外部 API クライアント）。DTO・エンティティの変換はアダプタ内で行い、内側の型を外に漏らさない。
4. ユニットテストでは被駆動側ポートにフェイク実装を挿し、DB なしでユースケースを検証する。
5. パッケージ構成（例: `domain` / `application` / `adapter.in.web` / `adapter.out.persistence`）と依存ルールを ADR に記録し、ArchUnit のテストで内向き依存を強制する。

## 具体例
Java + Spring の受発注システムを開発する 8 人チームで、`@Service` クラスが JPA エンティティを直接返し、コントローラがそのままレスポンスに使っていたため、テーブル変更のたびに API 仕様まで揺れ、テストは全件 `@SpringBootTest` で 15 分かかっていた。テックリード役を任された開発者は、まず発注確定ユースケースだけをヘキサゴナル構成に切り出した。`application` パッケージに `PlaceOrderUseCase`（駆動側ポート）と `OrderRepository`・`InventoryGateway`（被駆動側ポート）をインターフェースとして置き、実装 `PlaceOrderService` は業務ルール（与信枠チェック、在庫引当）だけを持つ。JPA 実装は `adapter.out.persistence` に隔離し、REST コントローラは `adapter.in.web` でリクエスト DTO をドメイン型に変換する。さらに ArchUnit で `classes().that().resideInAPackage("..application..").should().onlyDependOnClassesThat().resideInAnyPackage("..application..", "..domain..", "java..")` という検査を CI に入れた。結果、ユースケースのテストはフェイクリポジトリで数秒になり、「業務ルールはどこに書くか」というレビュー基準もパッケージ名で説明できるようになった。

## 注意点と限界
- **CRUD 中心の画面には過剰**: 業務ルールがほぼなく DB の出し入れだけのシステムでは、ポート・アダプタ・DTO 変換の層がボイラープレートにしかならない。Transaction Script で十分な領域に一律適用しない。AWS のガイドも「入出力先が複数ある・変わるときに限り正当化される」と注意している。
- **円の数や用語の教条化**: 「4 層ちょうどでなければならない」「Presenter を必ず作る」といった図の字義通りの適用は Martin 自身が否定している。守るべきは Dependency Rule だけである。
- **変換コードの増殖**: 層ごとに DTO を作ると同じデータの詰め替えが 3〜4 回発生する。境界として意味のある箇所（内⇔外）だけで変換し、内側同士では型を共有するなどの調整が要る。
- **フレームワークからの完全独立は幻想になりがち**: 実務では JPA のアノテーションや Spring のトランザクション境界が内側に染み出しやすい。どこまで純血主義を貫くかはチームで決め、ADR に理由ごと残すべきである。
- **貧血ドメインとの併発**: 層だけ分けてもロジックが Service に集中すればドメイン層は空になる。アーキテクチャの形とドメインモデルの充実は別問題である。

## 関連する理論
- [依存関係逆転の原則（DIP）](dependency-inversion-principle.md) — 内向き依存を実現する基礎メカニズム。
- [厳格な層と緩やかな層](strict-and-relaxed-layering.md) — 同心円系が乗り越えようとした従来の層状アーキテクチャの整理。
- [Transaction Script と Domain Model の使い分け](transaction-script-vs-domain-model.md) — 内側に置く「ドメイン」をどう実装するかの選択。
- [貧血ドメインモデル](../04-domain-modeling/anemic-domain-model.md) — 層構造だけ整えたときに起きがちな症状。
- [腐敗防止層（ACL）](../04-domain-modeling/anti-corruption-layer.md) — 被駆動側アダプタに変換責務を持たせる発想の DDD 版。
- [アーキテクチャテスト（ArchUnit）](../10-governance-and-review/archunit.md) — 依存ルールを自動で守らせる手段。

## 参考文献・リンク
- Alistair Cockburn "Hexagonal architecture"（原典, HaT Technical Report 2005.02）: https://alistair.cockburn.us/hexagonal-architecture
- Robert C. Martin "The Clean Architecture" (2012): https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html
- Jeffrey Palermo "The Onion Architecture : part 1" (2008): https://jeffreypalermo.com/2008/07/the-onion-architecture-part-1/
- AWS Prescriptive Guidance "Hexagonal architecture pattern": https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/hexagonal-architecture.html
- Wikipedia "Hexagonal architecture (software)": https://en.wikipedia.org/wiki/Hexagonal_architecture_(software)
