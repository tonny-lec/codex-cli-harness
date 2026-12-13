# 要求ボラティリティの計測（Requirements Volatility）

> 要求がどれだけ・いつ・なぜ変わったかを数値化し、「変更が多い」という感覚を比較可能な指標に置き換える。

## 概要
要求ボラティリティ（requirements volatility）は、一定期間に要求集合がどの程度変化したかを表す尺度である。もっとも単純な定義は「変更（追加・削除・修正）された要求数 ÷ 総要求数」であり、これを期間ごとに集計すると変化率の推移が得られる。Costello と Liu は要求工学のメトリクスとして追加・削除・修正件数に基づく指標を整理し、Stark らは保守リリースにおける変更率とコスト・スケジュール超過の関係を回帰モデルで示した。Nurmuliani らは変更要求データに因果分析を適用し、変更の種類・理由・出所の分類（タクソノミー）を作った。Capers Jones は設計〜コーディング期間で要求が平均月 2%（およそ 1〜3%）成長するという経験則を示し、見積りと契約リスクの基準値として広く引用されている。

## 提唱者と出典
- R. J. Costello, D.-B. Liu, "Metrics for requirements engineering", Journal of Systems and Software, vol. 29, 1995, pp. 39–63。要求ボラティリティを追加・削除・修正件数で計測する枠組み。
- G. Stark, P. Oman, A. Skillicorn, R. Ameele, "An examination of the effects of requirements changes on software maintenance releases", Journal of Software Maintenance: Research and Practice, vol. 11, 1999, pp. 293–309。7 製品 44 リリースのデータを分析。
- N. Nurmuliani, D. Zowghi, S. Powell, "Analysis of Requirements Volatility during Software Development Life Cycle", Proc. ASWEC 2004, pp. 28–37。変更のタクソノミーと因果分析。
- Capers Jones の見積り経験則（"Estimating Software Costs" 等）: 要求クリープは平均月 2%、ソフトウェア種別により約 1%（アウトソース）〜3.5%（商用パッケージ）。
- D. Kulk, C. Verhoef, "Quantifying requirements volatility effects", Science of Computer Programming, 2008。Jones の月次複利ボラティリティ率を用いてポートフォリオ横断で比較する手法。

## 中核となる考え方
- **基本式**: 変更率 = 変更された要求数 ÷ 総要求数。追加・削除・修正を分けて数えると、変更の性質（成長か手戻りか）が分かる。
- **時間軸を持たせる**: 全期間の平均だけでは「いつ変わったか」が消える。Jones や Kulk & Verhoef は月次の複利変化率として表し、プロジェクト間で比較できるようにした。
- **フェーズによる差**: 同じ 1 件の変更でも、設計後・テスト後に入るほど手戻りコストは大きい。変更件数だけでなく発生時期を記録する。
- **基準値の存在**: 月 1〜3%（平均 2%）を超える成長は「普通より多い」と判断でき、Jones はアウトソース契約で月 2% 超の未計画変更が訴訟につながる典型的リスクだと指摘する。
- **原因の分類**: Nurmuliani らは変更を「欠陥修正」「機能追加」「明確化」などの種類と、「顧客要望」「市場変化」「理解不足」などの理由・出所で分類し、対策を出所別に打てるようにした。
- **影響との相関**: Stark らはボラティリティと保守リリースのコスト・納期超過の相関を回帰式で示し、顧客との交渉材料として用いた。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 「要求が変わりすぎる」という不満が出ているが、誰も件数を数えていない。
- 見積りに変更バッファを積みたいが、根拠となる過去実績が無い。
- 顧客・経営に「変更が納期に与えた影響」を説明する必要がある。
- 変更管理プロセスの改善効果を測りたい。

### 何が得られるか
- 変更の多さを他プロジェクト・業界基準（月 1〜3%）と比較できる数値。
- 変更が集中する時期・出所の特定による対策の優先づけ。
- 見積りと契約への変更許容量の組み込み（例: 月 2% × 期間の成長を前提にした予備費）。

### 使い方の手順
1. **母数を固定する**: ベースライン時点の要求件数（または機能ポイント）を総要求数とする。
2. **変更を一件ずつ記録する**: 変更要求ごとに種類（追加/削除/修正）、発生日、フェーズ、出所、理由を残す。
3. **期間ごとに集計する**: 月次で「変更件数 ÷ 総要求数」を算出し、追加による成長率と修正による手戻り率を分ける。
4. **基準と比較する**: 月 1〜3% を目安に、過剰かどうかを判断する。成長分は要求クリープとして別途分析する。
5. **出所別に内訳を見る**: 理解不足由来が多ければ獲得・分析工程を、外部要因由来が多ければ契約・計画側を改善する。
6. **影響と結びつける**: 変更率と工数超過・欠陥密度の関係を追い、次回見積りのバッファ根拠にする。

## 具体例
ある業務システム刷新プロジェクトで、ベースライン要求 200 件に対し 6 か月間の変更要求を記録したところ、追加 30 件・修正 24 件・削除 6 件だった。単純な累積変更率は 60 ÷ 200 = 30%、月あたり約 5% で、Jones の月 2% 基準を大きく上回る。月次で見ると変更の 6 割が 4〜5 か月目（設計レビュー後）に集中し、出所別では「業務担当者の理解不足による明確化」が修正の 7 割を占めていた。この数値を根拠に、次フェーズでは設計前に業務担当者を交えたウォークスルーを追加し、翌期の月次変更率は 1.5% まで下がった。

## 注意点と限界
- 要求の粒度が揃っていないと件数は意味を持たない。大きな要求 1 件の変更と小さな要求 1 件の変更を同じに数える危険がある（機能ポイント等で重みづけする方法もある）。
- 数値が低いことは良いことではない場合がある。学習によって要求が改善されているなら、変更は健全である。変更の理由を見ずに率だけを下げようとすると、必要な変更まで抑制する。
- Jones の月 2% は多数プロジェクトの平均であり、業種・契約形態・開発手法で大きく変わる。自組織の実績を蓄積することが最終的な基準になる。
- 計測には変更管理プロセスによる記録が前提となる。非公式な変更が混入していれば数値は過小評価になる。

## 関連する理論
- [要求ベースラインと変更管理委員会](./baseline-and-change-control.md) — 計測の基礎データを生む仕組み。
- [要求クリープの分析](./requirements-creep.md) — 成長分（追加）の出所分析。
- [要求のトレーサビリティ](./traceability.md) — 変更の影響範囲を数える手段。
- [不確実性のコーン](../01-problem-framing/cone-of-uncertainty.md) — 初期見積りの幅とボラティリティの関係。
- [変更コスト曲線](../06-validation/cost-of-change-curve.md) — 変更時期と手戻りコスト。

## 参考文献・リンク
- Stark, Oman, Skillicorn, Ameele (1999), "An examination of the effects of requirements changes on software maintenance releases"（Semantic Scholar）: https://www.semanticscholar.org/paper/An-examination-of-the-effects-of-requirements-on-Stark-Oman/7e187044c4fdaabf95cfea4273534e6dafdaabbe
- Nurmuliani, Zowghi, Powell (2004), "Analysis of requirements volatility during software development life cycle"（ResearchGate）: https://www.researchgate.net/publication/4071292_Analysis_of_requirements_volatility_during_software_development_life_cycle
- 同論文 PDF（SciSpace）: https://scispace.com/pdf/analysis-of-requirements-volatility-during-software-gstle5lnih.pdf
- Kulk & Verhoef, "Quantifying requirements volatility effects", Science of Computer Programming（Jones の月次ボラティリティ率の扱い）: https://www.cs.vu.nl/~x/qrv/qrv.pdf / https://dl.acm.org/doi/abs/10.1016/j.scico.2008.04.003
- Ferreira et al., "Understanding the effects of requirements volatility in software engineering by using analytical modeling and software process simulation"（ScienceDirect、Costello & Liu の指標に言及）: https://www.sciencedirect.com/science/article/abs/pii/S0164121209000557
- Capers Jones の見積り経験則（月 2% の要求クリープ）: https://www.scribd.com/presentation/295738435/Caper-Jones-Rule-of-Thumb
- Capers Jones, "Early Sizing and Early Risk Analysis for Software Projects"（月 2% 超の未計画変更をリスク指標として言及）: https://insights.cermacademy.com/12-early-sizing-and-early-risk-analysis-for-software-projects-c-capers-jones/
- "Requirements Volatility in Software Maintenance"（Springer、Stark らの研究の位置づけ）: https://link.springer.com/chapter/10.1007/978-3-642-27317-9_15
