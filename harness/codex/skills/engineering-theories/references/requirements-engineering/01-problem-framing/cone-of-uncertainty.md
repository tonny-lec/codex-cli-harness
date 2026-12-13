# 不確実性のコーン（Cone of Uncertainty）

> プロジェクト初期の見積もりは実績に対して 0.25 倍〜4 倍もぶれうるが、要求定義・設計と意思決定が進むにつれてその幅が漏斗状に狭まる、という見積もり精度の経験則。

## 概要
不確実性のコーン（Cone of Uncertainty）は、ソフトウェアプロジェクトの規模・工数・期間の見積もりが、プロジェクトの進行に伴ってどれだけ精度を増すかを示すモデルである。Barry Boehm が 1981 年の *Software Engineering Economics* で「漏斗曲線（Funnel Curve）」として示し、後に Steve McConnell が「Cone of Uncertainty」と名付けて普及させた。初期コンセプト段階では見積もりは実績の 4 分の 1 から 4 倍の範囲（合計 16 倍の幅）に散らばり、製品定義の承認、要求完了、UI 設計完了、詳細設計完了と進むごとに幅が狭まる。重要なのは、コーンは時間の経過で自動的に狭まるのではなく、変動要因を取り除く意思決定によってのみ狭まるという点である。要求工学では、要求定義の完了が見積もり精度に与える影響を示す根拠として使われる。

## 提唱者と出典
- Barry W. Boehm: *Software Engineering Economics* (1981), Prentice-Hall。TRW のプロジェクトデータに基づき、後に米空軍や NASA Software Engineering Laboratory のデータでも検証された。
- Steve McConnell: *Rapid Development* (1996) および *Software Estimation: Demystifying the Black Art* (2006), Microsoft Press。McConnell が所属する Construx Software が「Cone of Uncertainty」の名称を用いた。
- 類似概念は NASA や化学工業のコスト見積もりでも独立に知られている。

## 中核となる考え方
- **フェーズごとの見積もり誤差**: McConnell の整理では、初期コンセプトで 0.25x〜4x、製品定義承認で 0.5x〜2x、要求完了で 0.67x〜1.5x、UI 設計完了で 0.8x〜1.25x、詳細設計完了で 0.9x〜1.1x へと幅が狭まる。
- **コーンはベストケース**: 示される幅は、変動要因を積極的に潰した場合に達成できる最良の精度であり、放置すればもっと広いままである。
- **意思決定が幅を狭める**: 対象範囲、機能、品質目標、チーム構成などを決めることで変動が減る。決定が後で覆れば、コーンは再び広がる。
- **単一値の見積もりは誤り**: 初期段階では点ではなく範囲で見積もり、精度に見合った約束（コミットメント）をすべきである。
- **要求定義の価値**: 要求完了までに幅が 16 倍から約 2.25 倍へ縮むため、要求活動は見積もりリスク低減への投資と見なせる。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求がまだ曖昧な段階で、経営層から単一の納期・予算のコミットメントを求められている。
- 見積もりが「外れた」と非難されているが、実際は要求が固まる前の見積もりだった。
- 要求定義に時間をかけることの価値を、コストや納期の言葉で説明する必要がある。
- 要求変更が見積もりに与える影響を、ステークホルダーに説明したい。

### 何が得られるか
- 見積もりの精度を要求の成熟度に紐付けて説明できる共通言語。
- 初期段階では範囲で見積もり、要求完了時点で再見積もりするというプロセス上の合意。
- 要求の決定（スコープ確定、仕様承認）が持つリスク低減効果の可視化。
- 「見積もりを狭めるには何を決める必要があるか」という問いへの転換。

### 使い方の手順
1. 現在のプロジェクトフェーズ（コンセプト、製品定義、要求、設計）を特定し、対応するコーンの幅を確認する。
2. 見積もりを点ではなく、その幅に応じた範囲（最小〜最大）で提示する。
3. 幅を広げている主要な変動要因（未決定のスコープ、未合意の品質目標、未知の技術）を列挙する。
4. 各変動要因について、決定または調査によって潰す計画を立て、要求活動のマイルストーンに組み込む。
5. 要求完了など主要マイルストーンで再見積もりし、幅の縮小を確認する。縮んでいなければ、決定が本当に行われたかを疑う。
6. 要求変更を受け入れる際は、コーンが再び広がることを説明し、再見積もりを条件にする。

## 具体例
医療機関向け予約システムの開発で、キックオフ時に「6 か月・3,000 万円」という単一の見積もりを求められた。要求アナリストは不確実性のコーンを示し、初期コンセプト段階の見積もりは 0.25x〜4x の幅を持つと説明したうえで、「1.5〜24 か月」という範囲は意思決定に役立たないため、まず 4 週間で製品定義（対象診療科、連携する電子カルテの種類、オンライン決済の有無）を確定することを提案した。製品定義承認後の見積もりは「4〜10 か月」に、ユースケースと画面遷移まで合意した要求完了時点では「5〜7 か月」に縮まり、この時点で初めて予算をコミットした。開発中に「LINE 通知を追加したい」という変更が出た際も、コーンが広がることを示して再見積もりを条件に受け入れた。

## 注意点と限界
- 幅の数値は経験則であり、Boehm の元データは 1970〜80 年代の大規模プロジェクトに基づく。組織やプロジェクト種別によって実際の幅は異なる。
- Todd Little らの実測研究では、実務のプロジェクトはコーンのようには狭まらないという報告があり、コーンは「達成可能な最良の精度」であって「自然に起きる現象」ではないと解釈すべきである。
- アジャイル開発では、コーンの幅を狭めるために要求を先に全部固めるのではなく、スコープを可変にして納期を固定する戦略が取られる。コーンはどちらの戦略にも適用できるが、何を固定するかを明示する必要がある。
- コーンを「要求が完了するまで見積もりを出さない」口実に使ってはならない。範囲付きの見積もりは初期段階でも提示すべきである。

## 関連する理論
- [Cynefin フレームワーク](cynefin-framework.md) — 複雑領域の問題では、要求定義だけではコーンが狭まらない。
- [変更コスト曲線](../06-validation/cost-of-change-curve.md) — 同じ Boehm の系譜にある、後工程ほど変更が高くつくという経験則。
- [リアルオプションと最終責任時点](../07-prioritization/real-options-last-responsible-moment.md) — 決定を遅らせることと、コーンを狭めるための決定のトレードオフ。
- [要求の変動性](../08-management/requirements-volatility.md) — 要求変更がコーンを再び広げる。
- [ベースラインと変更管理](../08-management/baseline-and-change-control.md) — 決定を固定してコーンを維持する仕組み。
- [前提と制約](../05-specification/assumptions-and-constraints.md) — 変動要因を前提として明示する。

## 参考文献・リンク
- Construx Software: The Cone of Uncertainty: https://www.construx.com/books/the-cone-of-uncertainty/
- Construx White Paper "Software Development's Cone of Uncertainty": https://www.construx.com/wp-content/uploads/2019/02/CxWhitePaper_ConeOfUncertainty.pdf
- McConnell, S. "Software Estimation's Cone of Uncertainty"（*Software Estimation* 第 4 章抜粋、CSUS 掲載）: https://athena.ecs.csus.edu/~buckley/CSc231_files/McConell_ConeofUncertainty.pdf
- Wikipedia: Cone of uncertainty: https://en.wikipedia.org/wiki/Cone_of_uncertainty
- Little, T. "Reducing estimation uncertainty with continuous assessment: tracking the 'cone of uncertainty'"（ResearchGate）: https://www.researchgate.net/publication/220883691_Reducing_estimation_uncertainty_with_continuous_assessment_tracking_the_cone_of_uncertainty
- OpenSource Connections "The Cone of Uncertainty vs The Wormhole of Reality": https://opensourceconnections.com/blog/2009/11/04/estimation-the-cone-of-uncertainty-vs-the-wormhole-of-reality/
