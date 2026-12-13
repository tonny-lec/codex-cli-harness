# 保護された変動性（Protected Variations）

> 変わりそうな箇所（変動点）を予測し、その周りに安定したインターフェースを設けて、変化の波及を他の要素から遮断せよ。

## 概要
保護された変動性（Protected Variations, PV）は Craig Larman が *Applying UML and Patterns* (初版 1997) で提示した GRASP（General Responsibility Assignment Software Patterns）の 9 パターンの 1 つで、「変動や不安定さが他の要素に望ましくない影響を及ぼさないように、オブジェクト・サブシステム・システムをどう設計するか」という問題に対し、「予測される変動点や不安定点を特定し、その周りに安定したインターフェースを作る責務を割り当てる」と答える。Larman は 2001 年の IEEE Software 誌の記事 "Protected Variation: The Importance of Being Closed" で、この原則が Parnas の情報隠蔽（1972）や Meyer の開放閉鎖の原則と本質的に同じものであり、多くの設計パターンや設計機構はこの一つの原則の具体化だと論じた。PV は「何を隠すか」を変動点として明示する点で、設計判断の根拠を言語化しやすい。

## 提唱者と出典
- Craig Larman: *Applying UML and Patterns: An Introduction to Object-Oriented Analysis and Design and Iterative Development* (初版 1997、第 3 版 2004), Prentice Hall。GRASP の一つとして Protected Variations を収録。
- Craig Larman: "Protected Variation: The Importance of Being Closed", *IEEE Software*, Vol. 18, No. 3 (2001 年 5–6 月), pp. 89–91。Martin Fowler が編集していた Design コラムに掲載。
- 先行研究として David Parnas "On the Criteria To Be Used in Decomposing Systems into Modules" (1972) と Bertrand Meyer の開放閉鎖の原則 (1988) を Larman 自身が挙げている。

## 中核となる考え方
- **変動点と進化点**: Larman は、現在の要求で既に分かっている変化を「変動点（variation point）」、将来生じるかもしれない変化を「進化点（evolution point）」と区別する。PV は主に前者に対して適用し、後者への過剰な対応は投機的汎用性になる。
- **安定したインターフェースで包む**: 変動点を直接参照させず、インターフェースや抽象の背後に置く。呼び出し側はインターフェースにだけ依存し、実装が差し替わっても影響を受けない。
- **情報隠蔽・OCP との同一性**: Larman は、Parnas の情報隠蔽は「データのカプセル化」ではなく「設計上の決定を隠すこと」であり、Meyer の OCP「拡張に開き修正に閉じる」と PV は同じ原則の別表現だと述べる。
- **多様な機構**: PV を実現する手段は、データのカプセル化、インターフェース、ポリモーフィズム、間接化（Indirection）、標準規格（SQL や JDBC など）、仮想マシン、リフレクション、設定ファイル、Liskov 置換など多岐にわたる。「どの機構か」より「どの変動点を守るか」が先に来る。
- **保護のコスト**: 変動点を包むには間接化のコストがかかる。Larman は、変わらないものを保護するのは無駄であり、「シンプルな設計」を優先して、変化が現実になってから保護を追加するリファクタリングも正当な選択だと注意している。

## 設計での使いどころ
### いつ使うか（トリガー）
- 外部システム、ミドルウェア、ライブラリなど、自チームの制御外で変わる可能性が高いものに依存する箇所を設計している。
- 同じ概念に対して複数の実装（決済手段、通知チャネル、帳票形式）が既に要求として存在する。
- レガシーシステムで、ある部分の変更が予想外の箇所まで波及して壊れる、という経験が繰り返されている。
- 設計レビューで「この抽象は何を守るためにあるのか」が説明できない抽象を見つけた。

### 何が得られるか
- 変化の波及範囲を限定し、変更のたびに全体をテストし直す必要を減らす。
- 「この抽象は変動点 X を守る」という設計の根拠が言語化され、ADR や設計ドキュメントに残せる。
- 投機的汎用性との線引き。変動点が実在するなら PV、しないなら YAGNI という判断基準になる。
- Parnas、Meyer、GoF のパターン群を一つの原則として統一的に理解する枠組み。

### 使い方の手順
1. 要求とリスク分析から、既に分かっている変動点（複数の実装、外部依存、規制変更など）を列挙する。
2. 各変動点について、変化した場合の影響範囲を見積もり、保護する価値があるか判断する。
3. 保護すると決めた変動点に対し、安定したインターフェースを定義し、呼び出し側がそれにだけ依存するようにする。
4. 機構を選ぶ（インターフェース＋ポリモーフィズム、Adapter、Facade、設定、標準規格など）。最も単純なもので済ませる。
5. 変動点が未確定の「進化点」については保護せず、変化が現実になった時点でリファクタリングして保護を追加する。
6. 設計判断として「何を守るか」「なぜ今か」を記録し、後から不要になった保護は削る。

## 具体例
8 人のチームが保守する Java の物流管理システムでは、配送業者への集荷依頼が特定業者の SOAP API に直接結合していた。業者側の API 改版のたびに業務ロジック内の 30 か所以上が修正対象になり、回帰テストに 1 週間かかっていた。ここで営業から「来期に 2 社目の業者を追加する」という確定した要求が出たため、チームは配送業者連携を変動点と特定し、`CarrierGateway` インターフェース（集荷依頼、追跡番号照会、キャンセル）を定義して、既存の SOAP 連携を `LegacyCarrierAdapter` として背後に隠した。業務ロジックはインターフェースにだけ依存するよう段階的に置き換え、2 社目は REST 連携の実装クラスを追加するだけで済んだ。一方、「将来は国際配送にも対応するかもしれない」という話は進化点に留まるとして、通貨や関税の抽象は入れなかった。

## 注意点と限界
- **投機的汎用性との紙一重**: 進化点まで守ろうとすると、実装が 1 つしかないインターフェースや使われない設定が増える。Larman 自身が「変わらないものを保護するな」と警告している。
- **間接化のコスト**: インターフェースを一枚挟むたびにコードを追う手間が増える。特に小規模チームでは、保護の価値と読みにくさのバランスを意識する必要がある。
- **変動点の予測は外れる**: 予測した軸とは別の軸で変化が起きることは珍しくない。PV は「予測できる変動」に対する原則であり、予測を万能にするものではない。
- **インターフェースの安定性は設計努力で保つもの**: 変動点を包んでも、インターフェース自体が頻繁に変わるなら保護になっていない。インターフェースは実装より変わりにくい抽象度で定義する必要がある。
- **組織や外部の制約は技術では守れない**: 規制変更や取引先の仕様変更のように、インターフェースの意味自体が変わる変動は、技術的な間接化では吸収しきれないことがある。

## 関連する理論
- [情報隠蔽](../01-decomposition/information-hiding.md) — Larman が PV の源流として挙げる Parnas の原則。
- [開放閉鎖の原則（OCP）](open-closed-principle.md) — PV と本質的に同じ原則。Larman は OCP を PV の別表現と位置づける。
- [YAGNI と投機的汎用性](yagni-and-speculative-generality.md) — 進化点まで保護しようとしたときに陥る臭い。
- [変動性ベース分解](../01-decomposition/volatility-based-decomposition.md) — 変動性を軸にシステム全体を分解する Löwy の方法。PV をアーキテクチャ規模に拡張したものと見なせる。
- [GRASP](../10-governance-and-review/grasp.md) — PV を含む 9 つの責務割り当てパターンの全体像。
- [腐敗防止層（ACL）](../04-domain-modeling/anti-corruption-layer.md) — 外部システムという変動点を守る具体的な機構。

## 参考文献・リンク
- Craig Larman "Protected Variation: The Importance of Being Closed" (IEEE Software 2001, martinfowler.com 掲載 PDF): https://martinfowler.com/ieeeSoftware/protectedVariation.pdf
- IEEE Xplore "Protected variation: the importance of being closed": https://ieeexplore.ieee.org/document/922731/
- ACM Digital Library "Protected Variation: The Importance of Being Closed" (IEEE Software Vol. 18, No. 3): https://dl.acm.org/doi/10.1109/52.922731
- Wikipedia "GRASP (object-oriented design)": https://en.wikipedia.org/wiki/GRASP_(object-oriented_design)
- O'Reilly "Applying UML and Patterns, Third Edition" (書籍情報): https://www.oreilly.com/library/view/applying-uml-and/0131489062/
