# ゴール指向要求分析（Goal-Oriented Requirements Engineering: KAOS / i*）

> 「なぜそのシステムが必要か」を上位ゴールから段階的に分解し、ゴール木として構造化することで、階層の異なる目的の衝突や矛盾を可視化し、要求の根拠を辿れるようにする分析手法群。

## 概要
ゴール指向要求分析（GORE）は、要求を「システムが何をすべきか」の列挙ではなく、「ステークホルダーが達成したい目的（ゴール）」から導出する考え方である。経営目標のような抽象的なゴールを AND/OR で細分化し、末端の副ゴールをソフトウェアや人間などのエージェントに責任割当てすることで、要求の正当性（なぜ必要か）と完全性（上位ゴールを満たすのに十分か）を体系的に確認できる。代表的な枠組みに、Axel van Lamsweerde らの KAOS と Eric Yu の i* がある。KAOS はゴールの精緻化・障害分析・形式検証に強く、i* はアクター間の依存関係と戦略的な意図のモデリングに強い。

## 提唱者と出典
- **KAOS**: Axel van Lamsweerde（ルーヴァン・カトリック大学）、Anne Dardenne、Stephen Fickas らが 1990 年代初頭に提案。体系的解説は van Lamsweerde "Goal-Oriented Requirements Engineering: A Guided Tour"（RE'01, 2001）および書籍『Requirements Engineering: From System Goals to UML Models to Software Specifications』（Wiley, 2009）。
- **i***: Eric S. K. Yu（トロント大学）の博士論文 "Modelling Strategic Relationships for Process Reengineering"（1995）と論文 "Towards Modelling and Reasoning Support for Early-Phase Requirements Engineering"（ISRE'97, 1997）。後者は RE'07 で「10 年後に最も影響力のあった論文」として表彰された。

## 中核となる考え方
- **ゴールは規範的な意図の記述**: 「システムとその環境にいるエージェントの協調によって達成されるべき目的」（van Lamsweerde）。要求は、単一のソフトウェアエージェントに割り当てられたゴールに他ならない。
- **AND/OR 精緻化（refinement）**: 上位ゴールを AND 分解（すべて満たせば上位が満たされる）と OR 分解（いずれかの選択肢で満たす）で段階的に分解し、ゴール木を作る。OR 分岐は設計上の代替案を表す。
- **障害（obstacle）分析**: KAOS では「ゴールの達成を妨げる事象」を体系的に列挙し、回避・軽減・許容などの対策を新たなゴールとして追加する。
- **エージェントと責任割当て**: 末端ゴールを人・組織・既存システム・開発対象ソフトウェアのいずれに割り当てるかを明示する。ここで初めて「要求」と「前提（環境への期待）」が区別される。
- **ソフトゴールと貢献関係（i*）**: 「セキュアであること」のように達成基準が明確でないソフトゴールに対し、各代替案が正・負にどう貢献するかを記述してトレードオフを分析する。
- **戦略的依存関係（i*）**: アクター間の「誰が誰に何（ゴール・タスク・資源・ソフトゴール）を依存しているか」を Strategic Dependency モデルで表し、依存の脆弱性を検討する。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求が経営目標・部門目標・現場の利便性など複数の階層にまたがり、互いに矛盾しているとき（例: 「コスト削減」と「窓口サービス向上」）。
- 「なぜこの機能が必要か」を問われて答えられない要求が多数あるとき。
- 複数の組織・システムが関わり、誰が何に責任を持つかが曖昧なとき。
- 代替案（人手で行うか自動化するか、どの程度まで自動化するか）を比較検討する必要があるとき。

### 何が得られるか
- ゴール木: 上位目的から個々の要求までの根拠の連鎖（[トレーサビリティ](../08-management/traceability.md)の基盤）。
- 矛盾するゴールの明示と、その解消のための代替案。
- 障害分析による例外要求・堅牢性要求の抽出。
- 責任割当てによる「ソフトウェア要求」「利用者の作業前提」「外部システムへの期待」の区別。

### 使い方の手順
1. ステークホルダーのインタビューや既存文書から上位ゴールを抽出する。「〜を達成する」「〜を維持する」「〜を避ける」の形で記述する。
2. 各ゴールに「どうやって（HOW）」を問い、副ゴールへ AND/OR 分解する。逆に「なぜ（WHY）」を問って、見落としていた上位ゴールを補う。
3. 分解を続け、単一のエージェントが単独で達成できる粒度（要求または前提）に到達したら止める。
4. 各末端ゴールをエージェントに割り当て、ソフトウェアに割り当てられたものを要求、人や外部システムに割り当てられたものを前提として記録する。
5. ゴール間の矛盾（片方を満たすと他方が満たせない）を検出し、優先順位づけや代替案の選択で解消する。ソフトゴールへの貢献をたどって比較する。
6. 各ゴールに対する障害を列挙し、対策ゴールを追加して木を更新する。
7. ゴール木を要求仕様書に添付し、変更要求が来たときに影響範囲を辿れるようにする。

## 具体例
オンライン診療予約システムの要求定義で、経営側は「予約業務の人件費を 30% 削減する」、医事課は「予約変更の電話対応を減らす」、患者団体は「高齢患者が電話で予約できる状態を維持する」を求め、要望リストは互いに食い違っていた。ゴール木を作ると、上位ゴール「予約業務コストの削減」は「電話予約の削減（OR 分岐: 廃止／自動応答化）」と「変更処理の自動化」に分解でき、「高齢患者の予約手段を維持する」は電話予約の「廃止」と矛盾するが「自動応答化」とは両立することが分かった。さらに障害分析で「自動応答の音声を高齢者が聞き取れない」を挙げ、「ゆっくり再生モード」と「一定時間操作がなければ職員に転送する」という要求を追加した。責任割当てにより、「職員への転送先の配置」は医事課の運用前提として要求仕様から分離された。

## 注意点と限界
- ゴール木は容易に肥大化する。すべてを形式的に記述しようとせず、矛盾や責任の不明確な領域に絞って深掘りするのが実践的。
- 上位ゴールの抽出はステークホルダーの本音に依存する。建前のゴールしか得られないと木全体が的外れになるため、[Contextual Inquiry](contextual-inquiry.md) や[なぜなぜ分析](five-whys.md)と併用する。
- KAOS の形式的側面（時相論理による記述）は習得コストが高く、実務では半形式的な記述に留めることが多い。
- i* の記法は表現力が高い反面、図が複雑になりやすく、非技術者への説明には要約が必要。

## 関連する理論
- [インパクトマッピング](../01-problem-framing/impact-mapping.md) — Why/Who/How/What の階層はゴール木の軽量版と見なせる。
- [ソフトゴールのトレードオフ分析](../04-analysis/softgoal-tradeoff-analysis.md) — i* の NFR フレームワークによる貢献関係の分析。
- [トレーサビリティ](../08-management/traceability.md) — ゴール木は要求の根拠を辿る仕組みそのもの。
- [ステークホルダー分析](../02-stakeholders/stakeholder-analysis.md) — i* のアクターの特定に用いる。
- [前提と制約](../05-specification/assumptions-and-constraints.md) — エージェント割当てで分離された環境側の前提の記述先。
- [なぜなぜ分析](five-whys.md) — WHY を繰り返して上位ゴールを見つける操作と対応する。

## 参考文献・リンク
- van Lamsweerde, A., "Goal-Driven Requirements Engineering: the KAOS Approach"（著者ページ） — https://webperso.info.ucl.ac.be/~avl/gore.php
- van Lamsweerde, A., "Goal-Oriented Requirements Engineering: A Guided Tour"（RE'01, PDF） — https://webperso.info.ucl.ac.be/~avl/files/RE01.pdf
- Yu, E., "Towards Modeling and Reasoning Support for Early-Phase Requirements Engineering"（ISRE'97, ACM DL） — https://dl.acm.org/doi/10.5555/827255.827807
- i* — Intentional STrategic Actor Relationships modelling（トロント大学） — https://www.cs.toronto.edu/km/istar/
- Lapouchnian, A., "Goal-Oriented Requirements Engineering: An Overview of the Current Research"（PDF） — https://www.cs.utoronto.ca/~alexei/pub/Lapouchnian-Depth.pdf
- Yu, E., "Strategic Actors Modeling for Requirements Engineering - the i* framework"（チュートリアル PDF） — http://www.cs.toronto.edu/km/istar/istar05-London-tut.pdf
