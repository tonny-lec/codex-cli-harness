# アーキテクチャ特性の上位 3 つ（Top Three Architecture Characteristics）

> アーキテクチャが支えるべき「〜性（-ilities）」は数十種類あるが、すべてを満たそうとすると汎用で複雑な設計に陥る。本当に構造を左右する特性を見極め、上位 3 つ程度に絞って優先順位をつけ、「最良」ではなく「最悪ではない」アーキテクチャを狙え、という指針。

## 概要
アーキテクチャ特性（architecture characteristics）は、Mark Richards と Neal Ford が *Fundamentals of Software Architecture: An Engineering Approach*（O'Reilly, 2020）で、非機能要件や品質特性と呼ばれてきた概念を「アーキテクトが設計判断の根拠にするもの」として再定義した用語である。同書の第 4 章「Architecture Characteristics Defined」と第 5 章「Identifying Architectural Characteristics」は、特性を三つの条件で定義し、要件に明示される特性と暗黙に求められる特性を区別したうえで、「優先順位付けは難しいので、上位 3 つ（順不同）に集中せよ」「特定した特性のうち 1〜2 個は落とせないか考えよ」と助言する。背景には同書の第一法則「ソフトウェアアーキテクチャのすべてはトレードオフである」があり、多くの特性を同時に最大化することは原理的にできない、という認識がある。

## 提唱者と出典
- Mark Richards, Neal Ford: *Fundamentals of Software Architecture: An Engineering Approach* (2020), O'Reilly Media。第 4 章で特性の定義と分類（operational / structural / cross-cutting）、第 5 章で特性の特定と絞り込みを扱う。
- Mark Richards: Developer to Architect の「Software Architecture Monday」シリーズ。Lesson 102 "Architecture Characteristics FAQ"（2020 年 12 月）、Lesson 188 "Identifying Architectural Characteristics"（2024 年 6 月）などで、特性の特定と関係者への伝え方を解説している。同サイトでは「Architecture Characteristics Worksheet」も配布されている。
- 品質特性の体系そのものは ISO/IEC 25010 の製品品質モデルなどが先行するが、Richards と Ford は「一覧を網羅すること」ではなく「設計を左右する少数を選ぶこと」に焦点を移した。

## 中核となる考え方
- **アーキテクチャ特性の三条件**: 同書は、ある関心事がアーキテクチャ特性であるためには (1) ドメインに属さない設計上の考慮事項であること、(2) 設計の構造的側面に影響すること、(3) アプリケーションの成功にとって重要であること、の三つを満たす必要があるとする。「あると嬉しい」程度の性質は特性に含めない。
- **明示的特性と暗黙的特性**: 要件文書に書かれる特性（explicit）に加え、要件には現れないが必要な特性（implicit）がある。同書は可用性・信頼性・セキュリティを暗黙的特性の例に挙げ、アーキテクトはドメイン知識から暗黙的特性を読み取る責任を負うとする。
- **汎用アーキテクチャの罠**: 支えようとする特性が増えるほど、アーキテクチャは汎用的になり、汎用的なアーキテクチャは複雑になる。複雑さは変更コストと理解コストを押し上げるため、特性の追加はそれ自体がトレードオフである。
- **上位 3 つに集中する**: 特性間の厳密な順位付けは合意が取りにくい。そこで「最も重要な 3 つ（順不同）」を選ぶという緩い優先付けにとどめる。3 つに絞る過程で、要件を出した側との対話が生まれ、なぜその特性が重要なのかという「why」が言語化される。
- **最良ではなく最悪ではない設計**: "Never shoot for the best architecture, but rather the least worst architecture." すべての特性を高水準で満たす設計は存在しないので、選んだ特性で許容できない失敗を避けることを目標にする。
- **落とせるものは落とす**: 特性を特定したら、そのうち 1〜2 個を落とせないか検討する。落とす判断は、後で特性が必要になった時に再設計する費用と、今それを支える費用の比較として行う。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新規システムやサブシステムの立ち上げで、アーキテクチャスタイル（モジュラーモノリス、イベント駆動、マイクロサービスなど）を選ぼうとしている。
- 「高性能で、拡張性があり、セキュアで、保守しやすく、可用性が高い」といった非機能要件の羅列を渡され、どれも同じ重みに見える。
- 既存システムの再設計で、何を守り何を諦めるかについてチームや経営層と合意が取れていない。
- 設計レビューで、ある判断が「なぜ」そうなっているかを説明できない。

### 何が得られるか
- スタイル選定や技術選定を説明する共通の語彙。「上位 3 つは可用性・弾力性・データ整合性」と言えれば、選択肢のふるい落としが速くなる。
- 特性を落とす判断を明示的に記録できる。ADR に「この特性は今回対象外」と書けば、後からの手戻りが「想定内」になる。
- 品質特性シナリオや適応度関数へ接続する起点。上位 3 つが決まれば、それぞれに測定可能なシナリオと自動検査を用意する対象が定まる。
- 「すべてを満たす」設計に向かうチームの圧力に対する防波堤。

### 使い方の手順
1. ドメイン要件、ステークホルダーの関心事、運用制約から候補となる特性を洗い出す。Richards の Worksheet のように operational / structural / cross-cutting に分類すると漏れに気づきやすい。
2. 三条件（非ドメイン、構造への影響、成功に不可欠）で候補をふるい、暗黙的特性（可用性、セキュリティなど）を補う。
3. 候補が 7 つを超えるなら、それぞれについて「これを満たさないと事業として何が起きるか」を関係者に問い、上位 3 つ（順不同）を選ぶ。
4. 上位 3 つのそれぞれに品質特性シナリオ（刺激・環境・応答・応答測定）を書き、測定可能にする。
5. 残った特性のうち落とせるものを検討し、落とす理由と再検討の条件を ADR に残す。
6. 上位 3 つの間に衝突があるか（例: 一貫性と可用性）を確認し、衝突の解決方針をスタイル選定に反映する。

## 具体例
8 人の Java チームが、社内の経費精算システムを Spring Boot + JPA/Hibernate + PostgreSQL のモノリスとして刷新する場面を考える。要件文書には「高速」「拡張性」「セキュア」「24 時間稼働」「モバイル対応」「監査対応」と並んでいた。テックリードが三条件で整理すると、「モバイル対応」は UI の話で構造には影響せず、「高速」は月末以外の負荷が小さいため成功条件ではないと分かった。暗黙的特性として「監査対応」から派生する記録の改竄困難性を加え、最終的に上位 3 つを「監査可能性（誰がいつ何を承認したかを 7 年追える）」「保守性（法改正で年 2 回はルールが変わる）」「可用性（月末締めの 3 日間は停止不可）」に定めた。この結果、マイクロサービス化は見送り、承認履歴をイベントとして追記専用テーブルに残すモジュラーモノリスを選び、可用性は Tomcat インスタンス 2 台と RDS の Multi-AZ で満たすことにした。落とした「弾力性」については「月末以外のトラフィックが月末の 3 倍を超えたら再検討」と ADR に記した。

## 注意点と限界
- 「3」という数は目安であり、同書自身も順不同でよいとしている。3 つに機械的に切ると、本当に構造を左右する 4 つ目の特性（たとえば法規制による監査要件）を落とす危険がある。数より「構造を左右するか」の判定を優先する。
- 特性の名称（scalability, elasticity, availability など）は文献や組織で意味がずれる。名称だけで合意した気になると、実装段階で「想定していた拡張性と違う」という衝突が起きる。必ず測定可能なシナリオに落とす。
- 上位 3 つは時間とともに変わる。立ち上げ期は保守性、成長期は弾力性、成熟期はコストというように、事業フェーズで優先度が入れ替わることを前提に、定期的に再評価する。
- 暗黙的特性であるセキュリティや可用性を「上位 3 つに入らなかったから考慮しない」と誤読してはならない。3 つはアーキテクチャスタイルの選定を駆動する特性であって、それ以外の特性の最低水準を放棄する免罪符ではない。
- 特性の絞り込みは ATAM のようなトレードオフ分析の代替ではない。絞り込んだ後で、特性間の感度点やトレードオフ点を評価する工程は別に必要である。

## 関連する理論
- [アーキテクチャの定義とトレードオフの第一・第二法則](../09-decision-and-documentation/architecture-tradeoff-laws.md) — 同じ著者の「すべてはトレードオフ」が、特性を絞る根拠になる。
- [ATAM](atam.md) — 絞り込んだ特性の間の感度点・トレードオフ点を評価する方法。
- [品質特性シナリオ](../../requirements-engineering/04-analysis/quality-attribute-scenarios.md) — 上位 3 つを測定可能な形に書き下す道具。
- [適応度関数と進化的アーキテクチャ](../10-governance-and-review/fitness-functions.md) — 選んだ特性を継続的に検査する仕組み。
- [ADR](../09-decision-and-documentation/adr.md) — 落とした特性と再検討条件を記録する場所。
- [YAGNI と投機的汎用性](../08-change-and-evolution/yagni-and-speculative-generality.md) — 「汎用アーキテクチャの罠」のコードレベルでの対応物。

## 参考文献・リンク
- Richards, M., Ford, N. "Fundamentals of Software Architecture"（書籍公式サイト）: https://fundamentalsofsoftwarearchitecture.com/
- Mark Richards, Developer to Architect "Lesson 102 - Architecture Characteristics FAQ": https://developertoarchitect.com/lessons/lesson102.html
- Mark Richards, Developer to Architect "Lesson 188 - Identifying Architectural Characteristics": https://developertoarchitect.com/lessons/lesson188.html
- Mark Richards, Developer to Architect "Architecture Worksheets"（Architecture Characteristics Worksheet）: https://www.developertoarchitect.com/downloads/worksheets.html
- Christian B. B. Houmann "Notes on Fundamentals of Software Architecture"（三条件、暗黙的特性、上位 3 つ、least worst の抜粋）: https://bagerbach.com/books/fundamentals-of-software-architecture/
- Dan Lebrero "Book notes: Fundamentals of Software Architecture": https://danlebrero.com/2021/11/17/fundamentals-of-software-architecture-summary/
- iso25000.com "ISO/IEC 25010"（製品品質モデルの特性一覧）: https://iso25000.com/index.php/en/iso-25000-standards/iso-25010
