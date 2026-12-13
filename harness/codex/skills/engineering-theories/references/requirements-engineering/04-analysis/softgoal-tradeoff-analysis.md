# ソフトゴールとトレードオフ分析（Softgoals & Tradeoff Analysis — NFR Framework / i*）

> 「セキュリティ」「使いやすさ」のように明確な充足基準を持たない要求をソフトゴールとして扱い、分解と寄与関係のグラフで対立と相乗効果を分析し、設計判断の根拠を残す。

## 概要
NFR Framework は、Lawrence Chung、Brian Nixon、Eric Yu、John Mylopoulos が提唱した非機能要求のための目標指向分析手法である。非機能要求は「満たした／満たしていない」を二値で判定できないことが多いため、「十分に満たされた（satisficed）」という概念を導入し、要求をソフトゴール（softgoal）として表す。ソフトゴールを下位のソフトゴールへ分解し、設計上の選択肢（運用化ソフトゴール）がそれぞれのソフトゴールにどう寄与するかを、正負の寄与リンクで結んだソフトゴール相互依存グラフ（Softgoal Interdependency Graph, SIG）に描く。同じ考え方は Eric Yu の i* フレームワークにも組み込まれており、アクター間の依存関係の中でソフトゴールと寄与リンクを扱う。要求工学では、対立する要求を早期に可視化し、どの選択肢を採るか、その根拠は何かを記録するために用いる。

## 提唱者と出典
- Lawrence Chung, Brian A. Nixon, Eric Yu, John Mylopoulos, *Non-Functional Requirements in Software Engineering*, Kluwer Academic Publishers, 2000（初版刊行は 1999 年 10 月）。
- Eric Yu, "Modelling Strategic Relationships for Process Reengineering", Ph.D. thesis, University of Toronto, 1995（i* フレームワークの原典）。
- iStar 2.0 Language Guide（2016）で i* の記法が標準化され、寄与リンクの種別が整理されている。

## 中核となる考え方
- **ソフトゴールと satisficing**: 非機能要求は絶対的な充足ではなく「十分に満たす」ことを目指す。達成度は「満たされた」「弱く満たされた」「未定」「弱く否定」「否定」などの段階で評価する。
- **分解**: ソフトゴールを AND / OR で下位ソフトゴールに分解する。「セキュリティ」を「機密性」「完全性」「可用性」に、さらに「アカウントの機密性」のように対象を限定して具体化する。
- **運用化（Operationalization）**: 設計や運用の具体策（暗号化、二要素認証、キャッシュ等）を運用化ソフトゴールとして表し、上位のソフトゴールへの寄与を示す。
- **寄与リンク**: Make（十分に満たす）、Help（部分的に正の寄与）、Hurt（部分的に負の寄与）、Break（否定する）、および強さ不明の Some+ / Some− で寄与の向きと強さを表す。
- **主張（Claim）と根拠**: 寄与の判断や優先順位の根拠を主張ソフトゴールとして図に残し、後から見直せるようにする。
- **ラベル伝播**: 葉の運用化ソフトゴールに評価ラベルを付け、寄与リンクに沿って上位へ伝播させて、選択肢の組み合わせごとに上位目標の達成度を比較する。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- セキュリティと使いやすさ、性能と保守性のように、複数の非機能要求が対立し、ステークホルダー間で決着がつかないとき。
- 「なぜこの方式を選んだか」が後の変更時に分からなくなることを避けたいとき。
- アーキテクチャ選択肢を複数の品質目標で横並びに評価したいとき。

### 何が得られるか
- 対立する要求と、それぞれの選択肢の影響が一枚のグラフで共有される。
- どの要求が犠牲になるかを明示した上での合意形成と、その根拠の記録（設計判断のトレーサビリティ）。
- 分解の過程で、抽象的な非機能要求が測定可能な下位目標へ具体化される。

### 使い方の手順
1. 主要な非機能要求をソフトゴールとして列挙し、「品質特性＋対象」の形（例: 「取引データの機密性」）で書く。
2. 各ソフトゴールを AND / OR で下位ソフトゴールに分解し、ステークホルダーの優先度を付ける。
3. 候補となる設計・運用の具体策を運用化ソフトゴールとして挙げる。
4. 各具体策から各ソフトゴールへの寄与リンク（Make / Help / Hurt / Break）を、根拠となる主張とともに描く。
5. 選択肢の組み合わせごとに評価ラベルを伝播させ、上位目標の達成状況を比較する。
6. 採用した組み合わせと却下した理由を記録し、要求仕様書の設計判断・根拠の節に反映する。
7. 要求や環境が変わったら、影響を受ける寄与リンクから再評価する。

## 具体例
オンラインバンキングのログイン要求では、「不正アクセス防止（セキュリティ）」と「高齢者を含む利用者の使いやすさ」が対立した。SIG を作成し、運用化の選択肢として「毎回の SMS ワンタイムパスワード」「端末登録による初回のみ二要素認証」「生体認証」を挙げた。毎回の SMS は機密性に Make だが使いやすさに Break、端末登録は機密性に Help かつ使いやすさに Help、生体認証は使いやすさに Make だが対応端末を持たない利用者のアクセシビリティに Hurt という寄与が整理された。ラベル伝播の結果、「端末登録＋高リスク操作時のみ追加認証」の組み合わせが両ソフトゴールを弱く満たすとして採用され、「高リスク操作」の定義が新たな機能要求として追加された。「毎回 SMS」を却下した根拠は主張として図に残された。

## 注意点と限界
- 寄与の向きと強さは分析者の判断に依存し、定量的根拠が乏しい。品質特性シナリオなどで尺度を補う必要がある。
- ソフトゴールを細かく分解しすぎるとグラフが巨大化し、保守も読解も困難になる。分析の目的に応じて範囲を絞る。
- 評価ラベルの伝播は簡便な定性評価であり、精密な最適化ではない。最終判断は人間が行う。
- ステークホルダーの権限や政治的な力関係は図に現れにくい。i* のアクター依存モデルと併用すると補える。

## 関連する理論
- [目標指向要求工学](../03-elicitation/goal-oriented-requirements.md) — i* / KAOS を含む目標指向手法の全体像。
- [品質特性シナリオ](quality-attribute-scenarios.md) — ソフトゴールの達成基準を測定可能にする。
- [FURPS / ISO 25010](../03-elicitation/furps-iso25010.md) — 分解の出発点となる品質特性の分類。
- [ステークホルダー分析](../02-stakeholders/stakeholder-analysis.md) — 対立する要求の持ち主を明らかにする。
- [MoSCoW](../07-prioritization/moscow.md) — 対立解消後の優先順位付け。
- [トレーサビリティ](../08-management/traceability.md) — 設計判断の根拠を追跡する。

## 参考文献・リンク
- Chung, Nixon, Yu, Mylopoulos, *Non-Functional Requirements in Software Engineering*（著者ページ）: https://personal.utdallas.edu/~chung/BOOK/book.html
- 同書（Springer）: https://link.springer.com/book/10.1007/978-1-4615-5269-7
- 同書 第 3 章 "Softgoal Interdependency Graphs"（Springer）: https://link.springer.com/chapter/10.1007/978-1-4615-5269-7_3
- Sam Supakkul / Lawrence Chung, "NFR Framework Support" (RE-Tools): https://personal.utdallas.edu/~chung/Sam_Supakkul/RE-Tools/NFR-Framework.html
- Eric Yu, "Social Modeling and i*" (PDF): https://www.cs.toronto.edu/pub/eric/JMfest09-EY.pdf
- iStar 2.0 Language Guide 概要 (PDF): https://www.cin.ufpe.br/~if716/arquivos20161/Overview-iStar-20-Language-Guide.pdf
