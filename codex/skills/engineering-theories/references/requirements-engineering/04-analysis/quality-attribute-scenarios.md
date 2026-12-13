# 品質特性シナリオ（Quality Attribute Scenarios）

> 「速いこと」「安全であること」といった非機能要求を、刺激・刺激源・環境・成果物・応答・応答尺度の 6 要素で記述し、測定・検証可能にする。

## 概要
品質特性シナリオ（Quality Attribute Scenario, QAS）は、カーネギーメロン大学ソフトウェア工学研究所（SEI）の Len Bass、Paul Clements、Rick Kazman が *Software Architecture in Practice* で体系化した非機能要求の記述形式である。「高性能であること」「使いやすいこと」といった要求は、そのままでは設計の指針にもテストの合否基準にもならない。QAS は、非機能要求を「ある環境下で、ある刺激源から、ある刺激が、ある成果物に届いたとき、システムはこう応答し、それをこの尺度で測る」という具体的な状況記述に変換する。これにより、アーキテクチャ評価手法（ATAM など）の入力として使えるだけでなく、要求定義の段階で非機能要求の抜けや曖昧さを検出できる。

## 提唱者と出典
- Len Bass, Paul Clements, Rick Kazman, *Software Architecture in Practice*, Addison-Wesley（SEI Series in Software Engineering）。初版 1998、第 2 版 2003、第 3 版 2012、第 4 版 2021。6 要素シナリオは第 2 版以降で明示。
- SEI の ATAM（Architecture Tradeoff Analysis Method）や Quality Attribute Workshop（QAW）で標準的に用いられる。

## 中核となる考え方
- **刺激源（Source of stimulus）**: 刺激を発生させる主体。人間、外部システム、センサー、時間経過など。刺激源によって扱いが変わる。
- **刺激（Stimulus）**: システムに到達する事象。性能なら「リクエスト到着」、可用性なら「障害発生」、セキュリティなら「攻撃」、変更容易性なら「機能追加の要求」。
- **環境（Environment）**: 刺激が発生したときのシステムの状態や条件。通常運用時、過負荷時、縮退運転時、開発時など。
- **成果物（Artifact）**: 刺激を受ける対象。システム全体、特定のコンポーネント、データストア、通信経路など。
- **応答（Response）**: 刺激に対してシステムが取るべき振る舞い。
- **応答尺度（Response measure）**: 応答が要求を満たしたかを判定する定量的な基準。時間、割合、件数、工数など。
- **一般シナリオと具体シナリオ**: 品質特性ごとに要素の選択肢を列挙した「一般シナリオ」をテンプレートとし、そこから対象システム固有の「具体シナリオ」を導出する。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求文書の非機能要求が「高速」「堅牢」「拡張性がある」のような形容詞で書かれ、テスト方法が決められないとき。
- アーキテクチャ設計の前に、設計判断を左右する品質要求を優先順位付けしたいとき。
- 品質特性間のトレードオフ（性能 vs セキュリティなど）をステークホルダーと議論する共通の土台が必要なとき。

### 何が得られるか
- 検証可能な非機能要求と、それに対応する受け入れテストの雛形。
- 「どの環境で」「どの部分に対して」を問うことで、見落とされていた運用状況（縮退時、ピーク時）の要求が発見される。
- アーキテクチャ評価（ATAM）や設計レビューの入力となるシナリオ集。

### 使い方の手順
1. 対象システムに重要な品質特性（性能、可用性、セキュリティ、変更容易性、使いやすさ等）をステークホルダーと選定する。
2. 各品質特性の一般シナリオ表を参照し、6 要素それぞれの候補を洗い出す。
3. ステークホルダーごとに具体シナリオを起票する（ワークショップ形式が効果的）。
4. 応答尺度が定量的で測定可能かを確認し、測定不能なものは尺度を再定義する。
5. シナリオを事業上の重要度と実現の難易度で評価し、優先順位を付ける。
6. 優先度の高いシナリオを要求仕様書の非機能要求節に記載し、受け入れテストと対応付ける。

## 具体例
オンライン決済 API の要求定義で「高い可用性を持つこと」という要求があった。QAS に変換すると次のようになる。
- 刺激源: データセンター内のハードウェア障害
- 刺激: 決済処理ノード 1 台が応答不能になる
- 環境: ピーク時間帯（毎秒 500 件の決済リクエスト）の通常運用中
- 成果物: 決済処理サービス
- 応答: 障害ノードを切り離し、残りのノードで処理を継続する。処理中だった決済は失敗として呼び出し元に通知され、二重課金は発生しない
- 応答尺度: 切り離し完了まで 30 秒以内、その間のリクエスト失敗率 1% 以下、二重課金ゼロ
このシナリオはそのまま障害注入テストの仕様になり、「30 秒」「1%」が設計上の冗長構成やタイムアウト値を決める根拠となった。

## 注意点と限界
- 応答尺度を決めるには実測データや事業判断が必要で、根拠のない数値を置くとかえって設計を誤らせる。
- シナリオは状況の切り出しであり、網羅性は保証されない。一般シナリオ表を使って抜けを点検する必要がある。
- 6 要素を機械的に埋めると形式的になりがちで、ステークホルダーの真の関心事から離れることがある。
- 使いやすさや変更容易性など、定量化しにくい品質特性では尺度の設定に工夫が要る。

## 関連する理論
- [FURPS / ISO 25010](../03-elicitation/furps-iso25010.md) — 品質特性の分類体系。シナリオの対象となる特性を選ぶ際の参照。
- [EARS 記法](../05-specification/ears-notation.md) — 要求文の構文パターン。QAS を文章化する際に併用できる。
- [ソフトゴールとトレードオフ分析](softgoal-tradeoff-analysis.md) — 品質特性間の対立を分析する。
- [ATDD / BDD](../09-acceptance/atdd-bdd.md) — シナリオを受け入れテストに落とし込む。
- [目標指向要求工学](../03-elicitation/goal-oriented-requirements.md) — 品質目標を分解する枠組み。

## 参考文献・リンク
- Bass, Clements, Kazman, *Software Architecture in Practice*, 4th ed.: https://www.amazon.com/Software-Architecture-Practice-SEI-Engineering/dp/0136886094
- Bass, Clements, Kazman, *Software Architecture in Practice* (Google Books): https://books.google.com/books/about/Software_Architecture_in_Practice.html?id=-II73rBDXCYC
- ScienceDirect Topics, "Quality Attribute Scenario": https://www.sciencedirect.com/topics/computer-science/quality-attribute-scenario
- Carnegie Mellon University, "Achieving Product Qualities" (SEI, 2004, PDF): https://pdfs.semanticscholar.org/4b08/fbf54d9076ed9def783d51fc13597577afcc.pdf
- RIT SWEN-440 Lecture, "Quality Attributes" (PDF): https://www.se.rit.edu/~swen-440/slides/instructor-specific/Kuehl/Lecture%2011%20Quality%20Attributes.pdf
