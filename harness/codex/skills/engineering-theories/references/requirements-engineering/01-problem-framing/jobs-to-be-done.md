# ジョブ理論（Jobs To Be Done）

> 顧客は製品を「買う」のではなく、ある状況で成し遂げたい「ジョブ（進歩）」のために製品を「雇う」と捉え、要求を製品機能ではなく顧客の目的から導く理論。

## 概要
ジョブ理論（Jobs To Be Done, JTBD）は、顧客が製品やサービスを利用するのは、特定の状況で達成したいタスク・目標（ジョブ）を片付けるためだという前提に立つイノベーション理論である。顧客属性や既存製品の機能から出発するのではなく、「顧客はどんな進歩を遂げようとしているのか」「その達成度をどう測っているのか」を明らかにし、そこから解決策を導く。Tony Ulwick が 1990 年代に定量的手法（Outcome-Driven Innovation）として体系化し、Clayton Christensen が 2003 年以降の著作で「雇う/解雇する」という物語的な視点で広く普及させた。要求工学では、機能要求の背後にある目的を掘り、既存の解決策に縛られない要求を発見する枠組みとして使う。

## 提唱者と出典
- Tony (Anthony) Ulwick（Strategyn 創業者）: 1990 年にジョブの概念を提唱、1999 年に Outcome-Driven Innovation（ODI）と命名。著書 *What Customers Want* (2005)、*Jobs to be Done: Theory to Practice* (2016)。
- Clayton M. Christensen（ハーバード・ビジネススクール）: *The Innovator's Solution* (2003) でジョブ理論を紹介。Christensen, Hall, Dillon & Duncan (2016) *Competing Against Luck* および HBR 論文 "Know Your Customers' Jobs to Be Done" (2016)。
- 背景となる考え方: Theodore Levitt の「顧客はドリルではなく穴が欲しい」

## 中核となる考え方
- **ジョブは製品から独立している**: ジョブ（例:「移動中に退屈せず空腹を満たす」）は技術や製品が変わっても安定しており、製品はジョブを果たす手段として入れ替わる。
- **状況（circumstance）が鍵**: 同じ人でも状況によってジョブは変わる。Christensen のミルクシェイク事例では、早朝の通勤者は「長い運転を退屈せず過ごす」ためにミルクシェイクを雇い、競合はバナナやドーナツだった。
- **機能的・感情的・社会的な次元**: ジョブには達成したいタスク（機能的）、感じたい気持ち（感情的）、他者からどう見られたいか（社会的）の側面がある。
- **望ましい成果（desired outcomes）**: Ulwick の ODI では、顧客がジョブの達成度を測る指標を「〜する時間を最小化する」「〜の可能性を最小化する」といった形で列挙し、重要度と満足度を定量的に調査して未充足のニーズを特定する。
- **雇う/解雇する**: 顧客はより良くジョブを果たす手段が現れれば既存の製品を解雇する。競合は同業他社ではなく、同じジョブを果たす別の手段である。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求が「競合製品の機能一覧」や「既存システムの再現」になっていて、なぜ必要なのか説明できない。
- ユーザーインタビューで「欲しい機能」は聞けるが、その背後の目的が分からない。
- 新規事業やリプレース案件で、既存の解決策に囚われずに要求を見直したい。
- ペルソナ（属性）で分けても要求の違いが説明できず、状況で分けたほうが説明できそうに感じる。

### 何が得られるか
- 「なぜこの機能が必要か」の根拠が、顧客の目的と状況の言葉で得られる。
- 解決策から独立した要求（ジョブと成果指標）が得られ、解決策の選択肢を広げられる。
- 機能的要求だけでなく、感情的・社会的な要求（安心感、体面）が明示的に扱える。
- ODI を使えば、未充足の成果を定量的に順位付けでき、優先順位の根拠になる。

### 使い方の手順
1. 対象領域の顧客が果たそうとしている中核の機能的ジョブを「動詞＋目的語＋文脈」の形で定義する（例:「出張の経費を、締切までに正確に精算する」）。
2. 顧客インタビューで、最近その製品を「雇った」または「解雇した」場面を時系列で語ってもらい、状況・きっかけ・不安・代替手段を引き出す。
3. ジョブを実行段階（定義・準備・実行・確認・修正など）に分解し、各段階で顧客が達成度を測る指標（望ましい成果）を列挙する。
4. 感情的・社会的ジョブと、関連する副次的ジョブを書き出す。
5. 各成果について重要度と現状の満足度を調査し、重要かつ未充足の成果を特定する。
6. 未充足の成果を満たす解決策を検討し、機能要求とその受け入れ基準（成果指標）へ落とす。
7. リリース後に成果指標の改善を測定し、ジョブの理解を更新する。

## 具体例
社内経費精算システムの刷新で、当初の要求は「レシート撮影」「承認ワークフロー」「会計システム連携」といった現行製品の機能一覧だった。JTBD で見直すと、営業担当者の中核ジョブは「出張後、記憶が薄れる前に、差し戻されない申請を最小の手間で終える」であり、望ましい成果として「入力にかかる時間を最小化する」「差し戻される可能性を最小化する」「立替金の入金時期を予測できる」が挙がった。感情的ジョブとして「経理に細かい人だと思われたくない（社会的）」も見つかった。満足度調査で最も未充足だったのは「差し戻しの可能性」であり、要求は「撮影機能の改善」ではなく「申請前に規定違反を自動検知して修正を促す」機能へ組み替えられた。受け入れ基準は「差し戻し率を 15% から 5% 以下にする」とした。

## 注意点と限界
- ジョブの抽象度の設定が難しい。高すぎると「幸せになる」のような役に立たない記述に、低すぎると既存機能の言い換えになる。
- Christensen 流の物語的アプローチと Ulwick 流の定量的アプローチは用語や手順が異なり、両者を混ぜると混乱する。どちらを採るか明示する。
- B2B や規制業務など、利用者と購入決定者が異なる場合、複数のジョブ実行者を区別する必要がある。
- 顧客が自らのジョブを言語化できるとは限らない。インタビューは「欲しい機能」ではなく「最近の具体的な出来事」を聞く必要があり、技法の習熟が要る。

## 関連する理論
- [インパクトマッピング](impact-mapping.md) — ジョブから導いた行動変化をインパクトとして配置できる。
- [要求の 3 階層](three-levels-of-requirements.md) — ジョブはユーザー要求の背後にある目的に相当する。
- [厄介な問題](wicked-problems.md) — 問題の再定義の手掛かりとしてジョブの視点が役立つ。
- [ペルソナ](../02-stakeholders/personas.md) — 属性による分類との対比。JTBD は状況で分ける。
- [コンテキスト調査](../03-elicitation/contextual-inquiry.md) — 状況を観察する誘導技法。
- [狩野モデル](../03-elicitation/kano-model.md) — 成果の重要度・満足度による分類と組み合わせられる。
- [構築・計測・学習](../09-acceptance/build-measure-learn.md) — 成果指標による検証ループ。

## 参考文献・リンク
- Strategyn: Jobs to Be Done — The Original Framework by Tony Ulwick: https://strategyn.com/jobs-to-be-done/
- Strategyn: The History of Jobs to Be Done: https://strategyn.com/jobs-to-be-done/history-of-jtbd/
- Anthony Ulwick: Jobs-to-be-Done / Outcome-Driven Innovation: https://anthonyulwick.com/jobs-to-be-done/
- Ulwick, T. "Jobs-to-be-Done Is For More Than Just Milkshakes"（Medium）: https://jobs-to-be-done.com/jobs-to-be-done-is-for-more-than-just-milkshakes-fd5737c75cc1
- FullStory: Clay Christensen's Jobs to Be Done framework: https://www.fullstory.com/blog/clayton-christensen-jobs-to-be-done-framework-product-development/
- MYLES: The History of JTBD: From Christensen to Ulwick to Modern Practice: https://myles-innovation.com/blog/jtbd-history-christensen-ulwick/
