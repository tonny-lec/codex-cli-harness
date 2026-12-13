# ステークホルダー分析: 影響力×関心度マトリクス（Stakeholder Analysis / Power-Interest Grid）

> 関係者を「影響力（Power）」と「関心度（Interest）」の 2 軸で 4 象限に分け、誰に深く聞き、誰に報告だけするかを決める。

## 概要

要求定義の関係者が多くなると、全員に同じ密度でヒアリングし、同じ頻度で合意を取ることは物理的にできない。ステークホルダー分析（影響力×関心度マトリクス）は、各関係者を「プロジェクトの方向や資源を左右できる力（Power）」と「結果にどれだけ関心を持っているか（Interest）」で位置付け、象限ごとに関与の仕方を変えるための道具である。Mendelow のマトリクス、Power/Interest Grid とも呼ばれ、戦略経営の分野で生まれてプロジェクト管理・要求工学に広く転用された。関係者の「洗い出し」の次にくる「優先順位付け」の段階で使う。

## 提唱者と出典

- Aubrey L. Mendelow, "Environmental Scanning: The Impact of the Stakeholder Concept," *Proceedings of the Second International Conference on Information Systems*, Cambridge, MA, 1991（Kent State University 在籍時の研究）。
- 今日よく知られる Power × Interest の 4 象限の形は、Gerry Johnson と Kevan Scholes の教科書 *Exploring Corporate Strategy*（1999 年版など）で Mendelow を基に整理・普及したもの。
- 背景として R. Edward Freeman のステークホルダー理論（1984）があり、「関係者の一覧はあるが優先順位がつけられない」という課題に Mendelow が答えた位置付けになる。

## 中核となる考え方

- **2 軸で評価する**: Power は「戦略・スコープ・資源を変えられる度合い」、Interest は「結果への関心・関与の度合い」。どちらも高低の 2 値で切り、4 象限を作る。
- **象限ごとの関与戦略**: 高 Power×高 Interest は「密に管理する（Manage Closely）」、高 Power×低 Interest は「満足を保つ（Keep Satisfied）」、低 Power×高 Interest は「情報を届ける（Keep Informed）」、低 Power×低 Interest は「監視する（Monitor、最小限の労力）」。
- **位置は動く**: 関心度は時間とともに変わり、個々には弱い集団が結束すると大きな力を持つ（OpenLearn の解説が強調する点）。定期的に見直す前提の道具である。
- **一覧ではなく判断の道具**: 目的は「誰を無視するか」ではなく「限られた時間をどこに投じるか」を明示的に決めること。

## 要求工学での使いどころ

### いつ使うか（トリガー）
- 関係者が 10 名を超え、全員にインタビューする時間がない。
- 「あの部門にも聞くべきだった」と後から合意が覆る経験がある。
- 要求の承認者（決裁者）と要求を出す人が別で、どちらの意見を優先するか迷う。

### 何が得られるか
- 深いヒアリング対象（Manage Closely）と、定期報告だけで足りる対象（Keep Informed / Monitor）の切り分け。
- 「口は出さないが最後にひっくり返せる人」（Keep Satisfied）の早期発見と、その人向けの節目報告の計画。
- 関与計画（誰に・何を・どの頻度で）を文書化し、チーム内で共有できる。

### 使い方の手順
1. 関係者を洗い出す。漏れ防止には [オニオンモデル](onion-model.md) を併用する。
2. 各関係者の Power と Interest を高／低で評価する。評価者が複数いる場合は理由を書き添えて食い違いを議論する。
3. 4 象限に配置し、象限ごとの関与戦略（密に管理／満足を保つ／情報提供／監視）を割り当てる。
4. Manage Closely の対象にはインタビューやワークショップ、Keep Satisfied の対象には節目でのレビュー、Keep Informed には定期共有、と具体的な活動に落とす。
5. 想定と違う反応（無関心だったはずの部門が強く反発する等）が出たら、位置を更新する。
6. 大きなスコープ変更や組織変更のたびに見直す。

## 具体例

社内の経費精算システムを刷新する案件で、関係者を並べると経理部長、情報システム部、各部門の申請者約 800 名、監査法人、経営企画、ベンダーが挙がった。マトリクスに置くと、経理部長と情報システム部は高 Power×高 Interest で「密に管理」（週次で要求レビュー）、監査法人は高 Power×低 Interest で「満足を保つ」（監査証跡の要求をまとめて 1 回確認し、設計完了時に報告）、一般申請者は低 Power×高 Interest で「情報提供」（代表者 6 名へのインタビューとプロトタイプの社内公開）、経営企画は低 Power×低 Interest で「監視」とした。結果として、ヒアリング工数の大半を経理・情シスに集中させつつ、監査要件（承認履歴の改ざん防止）を設計前に取り込めた。

## 注意点と限界

- **評価が主観的**: Power と Interest の判定は評価者によってぶれる。判定理由を書き、複数人で突き合わせる。
- **動機や期待は分からない**: 位置付けは「どれだけ関わるか」を決めるだけで、「何を求めているか」は別途インタビューやゴール分析が必要。
- **低象限を軽視する危険**: 低 Power と判断した集団も、結束したり規制と結び付いたりすれば強い力を持つ。Monitor は「無視」ではない。
- **静的に扱うと失敗する**: プロジェクトの進行で関心度は変わる。作って終わりにせず、更新の時期を決めておく。

## 関連する理論

- [オニオンモデル](onion-model.md) — 洗い出しの網羅性を担保してから本理論で優先順位を付ける。
- [ペルソナ](personas.md) — 「一般利用者」という象限内の多数を代表利用者として固定する。
- [ゴール指向要求分析（KAOS、i*）](../03-elicitation/goal-oriented-requirements.md) — 各関係者が「何を求めているか」を掘り下げる。
- [要求のベースラインと変更管理](../08-management/baseline-and-change-control.md) — 高 Power の関係者による後出しの変更を制御する。

## 参考文献・リンク

- The Open University (OpenLearn), "Successful IT systems: 4.4 Power versus interest" — https://www.open.edu/openlearn/science-maths-technology/computing-ict/successful-it-systems/content-section-4.4
- The Open University (OpenLearn), "3.3 Mapping stakeholders' power and interest" — https://www.open.edu/openlearn/mod/oucontent/view.php?id=126820&section=3.3
- Toolshero, "Mendelow Matrix, a Stakeholder Analysis explained" — https://www.toolshero.com/strategy/mendelow-matrix/
- ICAI, "Extra Reading notes on Mendelow Matrix"（出典と原典情報の整理）— https://live.icai.org/bos/vcc/pdf/Extra_Reading_notes_on_Mendelow_Matrix.pdf
- ResearchGate, "The power-interest matrix (Johnson and Scholes, 1999)" — https://www.researchgate.net/figure/The-power-interest-matrix-Johnson-and-Scholes-1999_fig4_260638592
