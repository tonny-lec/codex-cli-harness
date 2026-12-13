# 観点別リーディング（Perspective-Based Reading, PBR）

> 利用者・設計者・テスターの観点をレビューアで分担し、それぞれの立場で要求文書を「使ってみる」ことで欠陥を見つける。

## 概要
観点別リーディング（PBR）は、要求文書を読む際にレビューアごとに異なる観点（perspective）を割り当て、その立場の人が実際に行う作業を模擬しながら読む手法である。漫然と読むのではなく、「テスターならこの文書からテストケースを書けるか」「設計者なら設計に落とせるか」「利用者なら使い方を記述できるか」という具体的な問いに答える形で読むため、各レビューアが見つける欠陥の種類が偏り、チーム全体では網羅性が高まる。Maryland 大学の Victor Basili らが NASA の Software Engineering Laboratory で実験を行い、有効性を示した。

## 提唱者と出典
- Basili, V. R., Green, S., Laitenberger, O., Lanubile, F., Shull, F., Sørumgård, S., Zelkowitz, M. V., "The Empirical Investigation of Perspective-Based Reading," *Empirical Software Engineering*, Vol. 1, No. 2, pp. 133-164, 1996.
- University of Maryland と NASA/GSFC Software Engineering Laboratory (SEL) の共同研究。実験では専門の開発者が要求文書をレビューした。
- 後続の再現実験（Ciolkowski ら、Regnell ら「Are the Perspectives Really Different?」など）が多数ある。

## 中核となる考え方
- **観点の割り当て**: 代表的な観点は利用者（User）、設計者（Designer）、テスター（Tester）。各レビューアはひとつの観点を担当する。
- **シナリオ（手順書）に沿った能動的な読み**: 各観点には「文書を読みながら何を作るか」と「その過程で何を問うか」を記した手順書がある。テスターはテストケースを、設計者は設計の概略を、利用者は使い方の記述（ユースケース）を実際に作りながら読む。
- **作りながら読むと欠陥が見える**: テストケースを書こうとすると検証不能な記述に気づき、設計しようとすると矛盾や抜けに気づき、使い方を書こうとすると利用者にとって意味の通らない要求に気づく。
- **観点の組み合わせで網羅性を得る**: 同じ人数がいつもの読み方で読むよりも、観点を分けたほうが文書全体の欠陥を広く拾えるという仮説を実験で検証した。
- **チェックリスト法・アドホック法との違い**: チェックリストは「何を探すか」を示すが「どう探すか」は示さない。PBR は具体的な作業手順を与える。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求文書のレビューで、毎回同じ種類の指摘（誤字や書式）ばかり出て本質的な欠陥が拾えていないとき。
- レビューアの経験が浅く、「何を見ればよいか」の指針が必要なとき。
- テスト設計や基本設計に進む直前で、文書がその作業に耐えるかを確かめたいとき。

### 何が得られるか
- 検証不能な要求、設計に落とせない要求、利用者にとって意味の通らない要求が、それぞれ担当の観点から系統的に見つかる。
- レビューの副産物として、テストケースの原案・設計の骨子・ユースケースの草稿が手に入り、次工程の着手が早まる。
- レビューアの観点が明示されているため、指摘の重複が減り、担当範囲の責任が明確になる。

### 使い方の手順
1. 観点を決める。基本は利用者・設計者・テスターの 3 つ。案件によって運用者やセキュリティなどを追加する。
2. 観点ごとに手順書を作る。「何を作るか」（例: テスター→各要求に対する少なくとも 1 つのテストケース）と「作りながら問う質問」（例: 入力値の境界は明確か、期待結果は一意か）を書く。
3. レビューアに観点を割り当てる。可能なら本人の職種に近い観点にするが、あえて異なる観点を割り当てて視野を広げる使い方もある。
4. 各レビューアが個別に、手順書に従って成果物（テストケース、設計概略、ユースケース）を作りながら読み、欠陥を記録する。
5. 集合して欠陥を突き合わせる。Fagan インスペクションの会合と組み合わせてもよい。
6. 欠陥を作成者に戻して修正し、副産物は次工程に引き渡す。

## 具体例
オンライン予約システムの要求文書に「利用者は予約を変更できる。変更は予約日の前日まで可能とする」とあった。テスター観点のレビューアはテストケースを書こうとして「前日の何時までか」「タイムゾーンはどれか」が決まっていないため期待結果が書けないと指摘した。設計者観点のレビューアは変更処理を設計しようとして「変更後の料金差額の扱い」がどこにも書かれていないことに気づいた。利用者観点のレビューアは予約変更のユースケースを書く中で「複数人の予約のうち 1 人だけ変更する場面」が想定されていないことを見つけた。3 人がそれぞれ別の欠陥を拾い、いずれも従来のレビューでは「特に問題なし」とされていた文である。

## 注意点と限界
- 手順書の質に効果が左右される。汎用的すぎる手順書ではチェックリストと変わらない。案件ごとに調整が要る。
- 作りながら読むため、1 人あたりの所要時間はアドホックな読み方より長い。範囲を絞る。
- 再現実験では効果の大きさに差があり、レビューアの経験や文書の性質によって有効性が変わると報告されている。万能ではない。
- 観点の数だけレビューアが必要で、少人数のチームでは 1 人が複数観点を順に担う工夫がいる。

## 関連する理論
- [Fagan インスペクション](fagan-inspection.md) — PBR は準備段階の読み方として組み込める。
- [検証と妥当性確認](verification-and-validation.md) — テスター・設計者観点は検証、利用者観点は妥当性確認に近い。
- [ユースケース](../05-specification/use-cases.md) — 利用者観点で作る副産物。
- [ISO 29148 要求品質](../05-specification/iso-29148-requirements-quality.md) — 手順書の質問を作る際の基礎。
- [ATDD/BDD](../09-acceptance/atdd-bdd.md) — テスター観点の副産物を受け入れテストにつなげる。
- [ペルソナ](../02-stakeholders/personas.md) — 利用者観点を具体化する材料。

## 参考文献・リンク
- Basili et al., "The empirical investigation of Perspective-Based Reading," Empirical Software Engineering, 1996 (Springer): https://link.springer.com/article/10.1007/BF00368702
- 同論文の著者版 PDF（University of Maryland）: https://www.cs.umd.edu/~mvz/handouts/emp_pbr.pdf
- University of Maryland, "Lab Package for the Empirical Investigation of Perspective-Based Reading"（実験教材・手順書）: http://www.cs.umd.edu/projects/SoftEng/ESEG/manual/pbr_package/manual.html
- Regnell et al., "Are the Perspectives Really Different? Further Experimentation on Scenario-Based Reading of Requirements," Empirical Software Engineering: https://link.springer.com/article/10.1023/A:1009848320066
- Ciolkowski et al., "Perspective-Based Reading: A Replicated Experiment Focused on Individual Reviewer Effectiveness": https://link.springer.com/article/10.1007/s10664-006-5967-6
