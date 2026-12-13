# C4 モデル（C4 Model）

> ソフトウェアアーキテクチャを「地図のズームレベル」のように Context → Container → Component → Code の 4 段の抽象度で描き分け、読者に応じた詳細度の図を提供する、開発者向けの図解手法。

## 概要
C4 モデルは、Simon Brown が 2006〜2011 年頃の講演・執筆活動を通じて発展させ、c4model.com と 2018 年の InfoQ 記事 "The C4 Model for Software Architecture" で広く知られるようになった、アーキテクチャ図の階層化手法である。背景には、アジャイルの普及とともに UML が使われなくなり、ホワイトボードの図が「箱と線の意味が人によって違う」曖昧なものになったという問題意識がある。C4 は静的構造を System Context、Container、Component、Code の 4 つのズームレベルで描く。上位の図ほど広い読者（非技術者を含む）向けで変化が遅く、下位の図ほど開発者向けで変化が速い。特定の記法やツールに依存しない（notation independent / tooling independent）ことも特徴で、必要なのは抽象度の共有と、図ごとの凡例・説明文である。

## 提唱者と出典
- Simon Brown: c4model.com（公式サイト）。定義、各レベルの説明、FAQ、アンチパターンを集約。
- Simon Brown: "The C4 Model for Software Architecture", InfoQ (2018 年 6 月)。モデルの背景と 4 レベルの解説記事。
- Simon Brown: *Software Architecture for Developers*（Leanpub, 2 巻構成）。C4 を含む開発者向けアーキテクチャ実践の書籍。
- 関連ツール: Structurizr（Brown 自身による diagrams-as-code ツール）、PlantUML の C4 拡張、Mermaid の C4 記法など。

## 中核となる考え方
- **4 段の抽象度（コアの 4 図）**:
  - **Level 1: System Context 図** — 対象システムをひとつの箱として中央に置き、利用者（Person）と連携する外部システムとの関係を描く。読者は非技術者を含む全員。最も安定して変化しない図。
  - **Level 2: Container 図** — システムの中身を、独立して実行・デプロイされる単位（Web アプリ、API サーバ、SPA、モバイルアプリ、DB、メッセージブローカーなど）に分解し、技術選択と通信経路を示す。読者は開発者と運用者。※ Docker コンテナのことではない。
  - **Level 3: Component 図** — ひとつの Container の内部を、責務を持つコンポーネント（Controller 群、Service、Repository など論理的なまとまり）に分解する。読者は当該部分を開発する開発者。
  - **Level 4: Code 図** — コンポーネントの実装をクラス図などで示す。IDE やツールで自動生成できるべきもので、手で描き維持する価値は通常ない。多くのチームでは省略される。
- **補助図**: コア 4 図を補うものとして **System Landscape 図**（複数システムを含む組織全体の見取り図）、**Dynamic 図**（特定のユースケースやシナリオにおける実行時の相互作用・順序）、**Deployment 図**（コンテナがどのインフラ（ノード、リージョン、実行環境）に配置されるか）が定義されている。
- **地図のメタファ**: ズームアウトした地図（Context）とズームインした地図（Component）は縮尺と用途が違うだけで矛盾しない。ひとつの図にすべてを詰め込まず、読者と目的ごとに図を分ける。
- **記法より抽象度**: C4 は UML のような記法標準ではない。箱・線・色は自由だが、すべての要素に名前・種別・説明を書き、図にタイトルと凡例を付けることを求める。曖昧な頭字語や裸の矢印を許さない。
- **上ほど安定、下ほど揮発**: Context 図は年単位で安定し、Code レベルは日々変わる。維持コストを考え、手で保守する図は上位に寄せ、下位は自動生成か省略にする。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新メンバーへのシステム説明が、毎回その場しのぎのホワイトボード描画になっているとき。
- アーキテクチャ議論で、参加者ごとに頭の中の「システムの絵」が食い違っていると感じたとき。
- マイクロサービス化やモジュール分割の議論の前に、現状の構造を共通認識にしたいとき。
- デザインドキュメントや arc42 文書に添える図の描き方をチームで標準化したいとき。

### 何が得られるか
- 「どのズームレベルの話をしているか」を明示できる共通語彙。Container の議論と Component の議論の混線が減る。
- 読者別に最適化された図。経営層には Context、運用チームには Container + Deployment、実装者には Component。
- 図の品質基準（凡例、説明文、単一の抽象度）によるレビュー可能性。
- diagrams-as-code（Structurizr、PlantUML/Mermaid の C4 記法）と組み合わせた、版管理された図。

### 使い方の手順
1. まず System Context 図を 1 枚描く。対象システム、利用者の種類、外部システムを列挙し、全員で合意する。
2. Container 図を描き、実行・デプロイ単位と技術選択（Spring Boot、PostgreSQL、Redis など）と通信プロトコルを明示する。
3. 複雑な Container、または議論が必要な Container に限って Component 図を描く。全 Container に描こうとしない。
4. 必要に応じて Dynamic 図（重要ユースケースの流れ）と Deployment 図(本番環境への配置)を追加する。
5. 図を Mermaid/PlantUML/Structurizr でコード化してリポジトリに置き、構造を変えるプルリクエストで図も更新する運用にする。

## 具体例
8 人の Java チームの受注システムは、口頭では「モノリスと言いつつバッチと連携サーバがある」状態で、新人への説明が毎回 30 分のホワイトボード劇場になっていた。テックリード役は C4 を導入し、まず Context 図に「受注システム／営業担当・経理担当／外部与信 API・会計 SaaS・倉庫管理システム」を描いて全員の認識を揃えた。次に Container 図で「Spring Boot の Web API、React SPA、夜間バッチ（Spring Batch）、PostgreSQL、Redis、SFTP 連携デーモン」の 6 コンテナと通信経路を明示したところ、「SFTP デーモンの存在を半数が知らなかった」ことが判明した。Component 図は最も複雑な Web API についてだけ描き、`order`、`billing`、`inventory` モジュールの依存方向を示して ArchUnit のルールと対応させた。図は Mermaid の C4 記法で `docs/architecture/` に置かれ、コンテナ構成を変える PR では図の更新が必須になった。オンボーディング説明は 30 分の即興から、図 3 枚を順に見せる 15 分に変わった。

## 注意点と限界
- **図の陳腐化＝形骸化の最大の兆候**: 実物と食い違った図は無いより有害である。「最後に更新されたのはいつか」「直近の構成変更が反映されているか」を定期的に点検し、維持できない詳細レベルの図は潔く捨てる。Code 図を手で維持しようとするのは典型的な失敗。
- **Container の誤解**: Docker コンテナと混同され、Kubernetes の Pod 図のようなものが Container 図として描かれがちである。C4 の Container は「独立して実行・デプロイ可能な単位」という抽象である。
- **抽象度の混在**: 1 枚の図に Context レベルの外部システムと Component レベルのクラスが同居すると、C4 を使う意味が消える。1 図 1 抽象度を守る。
- **静的構造中心の限界**: コアの 4 図は静的構造の図であり、実行時の振る舞い、データフローの詳細、非同期の複雑なやり取りの表現は Dynamic 図だけでは足りないことがある。シーケンス図やイベントストーミングの成果物で補完してよい。
- **図を描くこと自体が目的化する**: 全 Container の Component 図を義務化するなど網羅主義に走ると、維持コストで破綻する。「議論と説明に使う図だけ描く」に立ち返る。

## 関連する理論
- [arc42](arc42.md) — arc42 の第 3・5・7 章の図として C4 の Context / Container / Deployment 図がそのまま使える。
- [デザインドキュメント（Google 式）](design-docs.md) — システム概要節に C4 の上位図を添えると効果的。
- [ADR（Architecture Decision Records）](adr.md) — 図が「何があるか」を示し、ADR が「なぜそうなったか」を示す補完関係。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](../02-layers-and-dependencies/hexagonal-and-clean-architecture.md) — Component 図で依存の向きを表現する対象となる構造論。
- [依存グラフの可視化](../10-governance-and-review/dependency-graph-visualization.md) — 実コードから図を生成して C4 の下位レベルを補う手段。
- [認知負荷](../01-decomposition/cognitive-load.md) — 読者ごとに情報量を絞るという C4 の動機を説明する理論。

## 参考文献・リンク
- Simon Brown "C4 model"（公式サイト）: https://c4model.com/
- Simon Brown "The C4 Model for Software Architecture" (InfoQ, 2018): https://www.infoq.com/articles/C4-architecture-model/
- Simon Brown *Software Architecture for Developers* (Leanpub): https://leanpub.com/software-architecture-for-developers
- Structurizr（C4 のための diagrams-as-code ツール）: https://structurizr.com/
