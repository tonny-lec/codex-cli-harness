# コンテキストマップ（Context Map）

> 境界づけられたコンテキスト同士がどう関係しているか（対等な協力か、力関係のある上流・下流か、征服者と征服された側の腐敗防止か）を、Partnership・Shared Kernel・Customer-Supplier・Conformist・Anticorruption Layer・Open Host Service・Published Language・Separate Ways・Big Ball of Mud という型の名前で図に描き出し、組織の力学まで含めて明示せよ、という戦略的設計のための地図。

## 概要
コンテキストマップは、Eric Evans が『Domain-Driven Design: Tackling Complexity in the Heart of Software』(2003) 第 14 章「Maintaining Model Integrity」で示した、複数の境界づけられたコンテキストが存在するシステムにおいて、コンテキスト間の関係を明示するための図と語彙である。単一の統一モデルを前提にできない大規模なシステムでは、コンテキストごとにモデルが異なることを受け入れた上で、コンテキスト間の変換・依存・力関係を可視化する必要がある。Evans はこの関係を Partnership、Shared Kernel、Customer-Supplier、Conformist、Anticorruption Layer、Open Host Service、Published Language、Separate Ways、Big Ball of Mud という 9 種類のパターンで分類した。Vaughn Vernon は『Implementing Domain-Driven Design』(2013) で、これを戦略的設計の実践手順の中核として位置づけている。

## 提唱者と出典
- Eric Evans: *Domain-Driven Design: Tackling Complexity in the Heart of Software*, Addison-Wesley (2003) 第 4 部「Strategic Design」、第 14 章。
- Vaughn Vernon: *Implementing Domain-Driven Design*, Addison-Wesley (2013)。コンテキストマップの作成をチームでのワークショップとして実践する手順を解説している。
- Martin Fowler は bliki の "Bounded Context"（2014）でコンテキストマップに触れ、複数の境界づけられたコンテキストの関係を描く図として簡潔に紹介している。

## 中核となる考え方
- **統一モデルの放棄を前提にする**: コンテキストマップは、システム全体を単一モデルで表現することを最初から諦め、コンテキストごとに異なるモデルが併存することを地図として受け入れる。
- **Partnership / Shared Kernel**: Partnership は 2 チームが対等に協調し、互いの成功に依存し合う関係。Shared Kernel は一部のモデルを複数のコンテキストで共有し、変更には両チームの合意を要する関係で、共有範囲は最小限に抑えるべきとされる。
- **Customer-Supplier / Conformist**: Customer-Supplier は上流が下流の要求に応える力関係を持つ関係。Conformist は、上流が要求に応える気がない、または調整コストが見合わない場合に、下流が上流のモデルにそのまま従う関係である。
- **Anticorruption Layer / Open Host Service / Published Language**: 腐敗防止層は、下流が上流モデルの侵食を防ぐために変換層を挟む関係。Open Host Service は上流が多数の下流に標準化された API を公開する関係。Published Language は、文書化された共通の交換フォーマット（XML、JSON スキーマなど）を用いる関係で、Open Host Service と組み合わされることが多い。
- **Separate Ways / Big Ball of Mud**: Separate Ways は、統合コストが利益に見合わないと判断し意図的に統合しない関係。Big Ball of Mud は、境界が実質存在せず複数のモデルが無秩序に絡み合っている状態で、望ましい関係ではなく「現状の追認」として地図に描かれることが多い。
- **組織関係の可視化でもある**: 上流・下流の関係は、多くの場合、実際のチーム間の力関係や組織構造を反映している。技術的な統合方式の選択である以上に、組織の現実を可視化する道具でもある。

## 設計での使いどころ
### いつ使うか（トリガー）
- 複数のチームがそれぞれ別のシステム・サービスを担当しており、そのデータやモデルをどう連携させるかが曖昧なまま統合が進んでいるとき。
- 「あのチームの API 仕様が変わるたびにこちらが壊れる」という不満が繰り返されているとき。
- 新しいコンテキスト（サービス、外部システム連携）を追加する際に、既存コンテキストとの関係の型を決める必要があるとき。
- 組織再編やチーム分割の前後で、コンテキスト間の依存関係を棚卸しする必要があるとき。

### 何が得られるか
- コンテキスト間の関係を「なんとなく連携している」ではなく、9 種類の型のどれかとして名指しできる語彙。
- どちらが上流でどちらが下流か、力関係を明示することで、変更の影響範囲と調整コストの所在を事前に合意できる。
- 腐敗防止層が必要な境界と、Conformist で妥協してよい境界を区別し、防御にかける労力を適切に配分できる。

### 使い方の手順
1. システムに存在する境界づけられたコンテキストを洗い出す（既存サービス、外部システム、他チームが管理する領域を含む）。
2. コンテキストごとのペアについて、実際にどのようにやり取りしているか（API 呼び出し、共有 DB、ファイル連携、人手のやり取り）を確認する。
3. 各ペアの関係を 9 種類のパターンのいずれかに分類し、どちらが上流かを明示する。
4. Conformist や Big Ball of Mud のように望ましくない関係になっている箇所を洗い出し、腐敗防止層の追加や関係の再設計を検討する。
5. マップを図として書き出し、関係するチーム全員でレビューし、認識を合わせる。
6. 組織変更やチーム編成の見直しに合わせて、定期的にマップを更新する。

## 具体例
8 人チームが担当する受注管理コンテキストは、社外ベンダーが提供する会計パッケージの API と、社内の別チームが管理する会員管理コンテキストの 2 つと連携していた。統合方針が文書化されておらず、会計パッケージの API 仕様変更のたびに受注側のコードが壊れ、直近半年で 4 回の障害が発生していた。テックリード役がコンテキストマップを作成したところ、会計パッケージとの関係は事実上「相手の都合に無防備に従う Conformist」になっていたことが判明した。そこで会計パッケージとの間に腐敗防止層を新設し、パッケージ固有のデータ形式を受注側の語彙に変換する層を挟むことで、以後の API 変更の影響をこの層の中に閉じ込めた。一方、会員管理コンテキストとは同じ会社の別チームが月次で仕様調整の場を持っており、対等な協調関係が実態としてできていたため、これを Partnership として明示し、共有していた会員 ID の生成ロジックだけを Shared Kernel として切り出して合意文書に残した。マップ作成には計 3 時間のワークショップを要したが、以後 4 か月間、会計パッケージ側の仕様変更による障害はゼロになった。

## 注意点と限界
- **マップを作って終わりにする害**: コンテキストマップは一度描いたら固定の成果物ではなく、組織やシステムの変化に合わせて更新し続けるべき「地図」である。放置すると、現実の関係とずれた古い地図が誤った前提を生む。
- **すべての関係を Anticorruption Layer で守ろうとする過剰防御**: 腐敗防止層は変換コードの保守コストを伴う。信頼できる Partnership の関係にまで防御層を挟むと、開発速度を不必要に落とす。
- **8 人チームでの過剰**: コンテキストが 2〜3 個程度の小規模なシステムで、正式なワークショップ形式のマップ作成に何日もかけるのは過剰である。ホワイトボード 1 枚と 1〜2 時間の会話で十分なことが多い。
- **組織の力関係を可視化することへの抵抗**: マップが「あのチームには従うしかない」という力関係を明示すると、政治的な軋轢を生むことがある。技術的な関係の整理であることを丁寧に説明し、責任追及の道具にしない配慮が要る。
- **Shared Kernel の乱用**: 共有範囲を安易に広げると、変更のたびに複数チームの合意が必要になり、両チームの開発速度を同時に落とす。共有は最小限にとどめるという原則を軽視しやすい。
- **図の詳細度の判断が難しい**: 全コンテキストのすべての関係を同じ精度で描こうとすると図が肥大化し、逆に読まれなくなる。頻繁に問題が起きている境界や、これから変更が入る境界を優先して詳細化するとよい。

## 関連する理論
- [境界づけられたコンテキスト](../../requirements-engineering/04-analysis/bounded-context.md) — コンテキストマップが関係を描く対象そのものである、モデルの境界の定義。
- [腐敗防止層](anti-corruption-layer.md) — コンテキストマップ上の Anticorruption Layer 関係を実装するパターン。
- [Conway の法則](../01-decomposition/conways-law.md) — コンテキストマップに現れる上流・下流の力関係が、しばしば組織構造をそのまま反映するという背景。
- [Team Topologies](../01-decomposition/team-topologies.md) — コンテキストマップで明らかになったチーム間の関係を、望ましいチームインタラクションモードの設計に接続する枠組み。
- [コア・支援・汎用サブドメイン](core-supporting-generic-subdomains.md) — どのコンテキストに厚い防御（腐敗防止層）を割くべきかの優先順位づけを補う分類。

## 参考文献・リンク
- Eric Evans『Domain-Driven Design: Tackling Complexity in the Heart of Software』Addison-Wesley (2003)。
- Vaughn Vernon『Implementing Domain-Driven Design』Addison-Wesley (2013)。
- Martin Fowler "BoundedContext" (2014): https://martinfowler.com/bliki/BoundedContext.html
- Wikipedia "Domain-driven design"（Context Mapping patterns の一覧を含む）: https://en.wikipedia.org/wiki/Domain-driven_design
- Domain Language "DDD Reference": https://www.domainlanguage.com/ddd/reference/
