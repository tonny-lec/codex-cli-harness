# リアルオプションと最終責任時点（Real Options / Last Responsible Moment）

> 決定は「権利であって義務ではない」。今決められない要求は無理に決めず、選択肢の価値と期限を見極めて、重要な選択肢が失われる直前に決める。

## 概要
リアルオプションは、金融オプション（将来ある価格で買う「権利」）の考え方を意思決定に転用したもので、Chris Matts と Olav Maassen が「オプションには価値がある」「オプションは期限切れになる」「理由がない限り早く決めるな」の 3 原則としてアジャイル実践に結び付けた。最終責任時点（Last Responsible Moment, LRM）は Mary & Tom Poppendieck が『Lean Software Development』で示した原則「決定をできる限り遅らせる（Decide as Late as Possible）」の核心で、「決定しないことで重要な選択肢が失われる瞬間」を指す。両者を合わせると、要求を「今すぐ確定すべきもの」「決定を保留し情報を待つもの」「保留の期限と、期限までに行う情報収集」に分けて扱う枠組みになる。不確実性の高い要求を早期に固定して手戻りを生むのを防ぐ考え方である。

## 提唱者と出典
- Real Options: Chris Matts, Olav Maassen, "'Real Options' Underlie Agile Practices", InfoQ, 2007 年 6 月。後に Chris Geary を加えたグラフィックノベル『Commitment: A Novel About Managing Project Risk』(2013) でまとめられた。
- Last Responsible Moment: Mary Poppendieck, Tom Poppendieck『Lean Software Development: An Agile Toolkit』(Addison-Wesley, 2003)。用語自体は Lean Construction Institute（2000 年頃）に由来し、Matts らは Preston Smith の "Make the commitment at the last responsible moment" も引用している。

## 中核となる考え方
- **オプションには価値がある**: 決めないでおける状態そのものに価値がある。不確実性が高いほど、選択肢を残す価値は大きい。
- **オプションは期限切れになる**: 選択肢は永遠には残らない。決めなければ外部要因（納期、他チームの依存、契約）が代わりに決めてしまう。
- **理由がない限り早く決めない**: 早期確定が正当化されるのは、情報がすでに十分か、待つコストが待つ価値を上回るときだけ。
- **最終責任時点**: 「失敗のリスクなく決定を遅らせられる最後の時点」＝「決めないと重要な代替案が消える瞬間」。ここまでに情報を集め、ここで決める。
- **決定と約束（commitment）を分ける**: 「検討する」と「約束する」は違う。約束すると他の選択肢が閉じる。
- **オプションを作るコスト**: 選択肢を残すには、インターフェースの抽象化、複数案の並行検討、プロトタイプなどの投資が要る。無料ではない。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求の一部が「まだ分からない」のに、計画上今すぐ確定を迫られているとき。
- 法改正、市場調査、他システムの仕様確定など、近い将来に決定的な情報が入ることが分かっているとき。
- 早期に決めた要求が繰り返し変更され、手戻りが続いているとき。

### 何が得られるか
- 「未決」を正当な状態として扱える要求の状態管理（決定済み／保留中／期限）。
- 保留した要求ごとの「決定期限」と「期限までに集める情報」の明示。
- 不確実な要求への過剰な作り込みや早すぎるアーキテクチャ固定の回避。

### 使い方の手順
1. 要求一覧から「今確定できない」「確定しても変わりそう」な要求を洗い出す。
2. それぞれについて、決めないことで残る選択肢（オプション）と、それが失われる時点（依存する設計・契約・リリース）を特定する。
3. 選択肢を残すためのコスト（抽象化、両対応、調査）と、早く決めた場合の手戻りリスクを比較し、保留するかを判断する。
4. 保留する要求には「最終責任時点」を日付または条件として設定し、その時点までに取るべき情報収集（プロトタイプ、ユーザー調査、外部仕様の確認）を計画する。
5. 保留中も、その要求に依存しない部分の設計・実装は進める。依存部分はインターフェースで隔離する。
6. 期限が来たら、集めた情報で決定し、理由とともに記録する（[前提と制約](../05-specification/assumptions-and-constraints.md) に反映）。
7. 期限を過ぎても決められない場合は、決めないことのコストが顕在化しているので、既定案で確定する。

## 具体例
決済サービスの要求定義で、「本人確認方式」を初期に決めるよう求められた。3 か月後に監督官庁のガイドライン改定が公表される見込みで、方式 A（現行）か方式 B（改定後推奨）かで要件が大きく変わる。チームは本人確認方式を「保留」とし、最終責任時点を「認証モジュールの詳細設計着手（改定公表の 2 週間後）」に設定した。並行して、本人確認をプラグイン化するインターフェースを定義し、両方式のプロトタイプで所要工数を見積もった。改定公表後、方式 B が推奨と分かり、既に隔離済みだったため他の要求に影響なく確定できた。最初に方式 A で確定していれば、認証まわりの再設計が必要になっていた。

## 注意点と限界
- 「決めない」が先延ばしの口実になる。最終責任時点と、それまでの情報収集タスクを明示しない保留は単なる遅延である。
- 選択肢を残すには設計上・調査上のコストがかかる。すべての要求をオプション化すると過剰な抽象化になる。
- 最終責任時点は一点ではなく、依存関係ごとに異なる。他チームや契約相手の締切を見落とすと、外部要因に決定を奪われる。
- 人は不確実な状態に耐えにくく、心理的に早期確定を選びがちである。保留を「決定済み」と同格の正式な状態として扱う運用が必要。

## 関連する理論
- [WSJF と遅延コスト](wsjf-cost-of-delay.md) — 決定を遅らせるコストの定量化に。
- [MoSCoW](moscow.md) — 保留中の要求を "Won't have this time" として扱う。
- [不確実性のコーン](../01-problem-framing/cone-of-uncertainty.md) — 時間とともに情報が増える前提の根拠。
- [変更コスト曲線](../06-validation/cost-of-change-curve.md) — 早期確定の手戻りコストと対で考える。
- [前提と制約](../05-specification/assumptions-and-constraints.md) — 保留中の要求を前提として明文化する。
- [プロトタイピング](../06-validation/prototyping.md) — 最終責任時点までに情報を得る手段。
- [Cynefin フレームワーク](../01-problem-framing/cynefin-framework.md) — 領域によって遅延の価値が異なる。

## 参考文献・リンク
- Chris Matts, Olav Maassen, "'Real Options' Underlie Agile Practices", InfoQ, 2007: https://www.infoq.com/articles/real-options-enhance-agility/
- InfoQ, "Real Options Enhance Agility" (news, 2007): https://www.infoq.com/news/2007/06/real-options-enhance-agility/
- InfoQ, "Book Launch of 'Commitment', and an Interview with Olav Maassen, Chris Matts and Chris Geary": https://www.infoq.com/articles/book-launch-commitment/
- Jeff Atwood, "The Last Responsible Moment", Coding Horror: https://blog.codinghorror.com/the-last-responsible-moment/
- InformIT, *Lean Software Development: An Agile Toolkit* (Poppendieck & Poppendieck, 2003): https://www.informit.com/store/lean-software-development-an-agile-toolkit-9780321150783
- Rebecca Wirfs-Brock, "Agile Architecture Myths #2: Architecture Decisions Should Be Made At the Last Responsible Moment": https://wirfs-brock.com/rebecca/blog/2011/01/18/agile-architecture-myths-2-architecture-decisions-should-be-made-at-the-last-responsible-moment/

