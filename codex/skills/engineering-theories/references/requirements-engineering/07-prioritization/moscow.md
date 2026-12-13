# MoSCoW（MoSCoW Prioritisation）

> 要求を Must / Should / Could / Won't (this time) の 4 段に分け、期限固定のリリースで「何を落とすか」を先に決めておく手法。

## 概要
MoSCoW は要求を「Must have（必須）」「Should have（重要だが必須ではない）」「Could have（あれば望ましい）」「Won't have this time（今回は見送り）」の 4 つに分類する優先順位付け手法である。単なる重要度のラベル付けではなく、タイムボックス（期限固定）の開発において、時間や予算が不足したときにどの要求から落とすかを事前に合意しておくことが本質である。DSDM では Must have を「Minimum Usable SubseT（最小限使えるサブセット）」と定義し、それが揃わなければリリースする意味がない要求だけを Must とする。スコープを変動させることで、期限と品質を守るための道具といえる。

## 提唱者と出典
- Dai Clegg（Oracle）が 1994 年、RAD（Rapid Application Development）向けに考案。Clegg & Barker『Case Method Fast-Track: A RAD Approach』(1994) に登場する。
- その後 DSDM Consortium（現 Agile Business Consortium）に提供され、2002 年頃から DSDM の標準手法として広く普及した。DSDM Project Framework Handbook に公式な定義がある。

## 中核となる考え方
- **Must have**: これがなければ納期に納品する意味がない。法令要件や、回避策の存在しない中核機能。全 Must が揃って初めて「使えるサブセット」になる。
- **Should have**: 重要で、落とすと痛いが、回避策があり解決策自体は成立する。
- **Could have**: あれば嬉しい程度で、影響が小さい。スケジュール逼迫時に最初に落とす「緩衝材」。
- **Won't have this time**: 今回のタイムボックスでは扱わないと明示するもの。「永遠にやらない」ではなく、期待値管理のための境界線。
- **効果配分の目安**: DSDM は Must を全体工数の 60% 以下、Could を 20% 程度確保することを推奨する。件数ではなく見積もり工数で測る点が重要。Must が 60% を超えると納期リスクが急増する。
- 優先度は「重要か」ではなく「今回のリリースから落とせるか」という問いで決める。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 納期や予算が固定され、スコープを可変にするしかないとき（タイムボックス開発、規制対応の期限）。
- 関係者全員が「全部重要」と言い、要求一覧の切り分けができないとき。
- リリース単位で MVP や段階リリースの境界線を引きたいとき。

### 何が得られるか
- 期限直前にスコープ交渉をやり直さずに済む「落とす順序」の事前合意。
- 最小限リリース（Must の集合）の明確化と、Should/Could による調整余地。
- 「Won't」の明文化による期待値管理とスコープクリープの抑止。

### 使い方の手順
1. 対象タイムボックス（リリース、増分）を明確にし、「今回」の範囲を定める。
2. 各要求について「これがなければ納品する意味があるか」「回避策はあるか」を問い、Must / Should / Could / Won't に分類する。
3. 分類ごとに見積もり工数を集計し、Must が 60% を超えていれば Must を再審査して Should へ下げる。
4. Won't に落とした要求は理由とともに記録し、次回以降の候補として保持する。
5. 分類結果をスポンサー・ユーザー代表・開発チームで合意し、ベースライン化する。
6. 進行中に遅延が見えたら、合意済みの順序で Could → Should の順に落とし、Must を守る。
7. タイムボックス終了時に分類を見直し、次回の Must/Should を再定義する。

## 具体例
社内経費精算システムの初回リリース（3 か月固定）を考える。「申請の入力・承認・会計連携」は Must（これがなければ運用に移行できない）。「領収書の OCR 読み取り」は手入力という回避策があるため Should。「承認待ち件数のダッシュボード」は Could。「多通貨対応」は今回海外拠点が対象外なので Won't have this time と明記する。工数を集計すると Must が 70% だったため、「承認ルートの自動判定」を Should に落として 58% に調整した。開発後半で会計連携のテストが遅れた際、事前合意どおりダッシュボードを次回に回し、納期を守った。

## 注意点と限界
- 「全部 Must」になりやすい。Must の基準を「落とすとリリース不可か」に固定し、工数比率で強制的にチェックする必要がある。
- 4 段しかないため、同じ段内での順序は決まらない。Should の中で順番を付けたければ [WSJF](wsjf-cost-of-delay.md) などを併用する。
- 「Won't」が「never」と誤解されると関係者の反発を招く。「this time」を必ず付けて伝える。
- 分類は誰が決めるかで結果が変わる。ステークホルダーの代表性（[ステークホルダー分析](../02-stakeholders/stakeholder-analysis.md)）を確保しないと偏る。

## 関連する理論
- [WSJF と遅延コスト](wsjf-cost-of-delay.md) — 同一段内の順序付けや経済的根拠の補強に。
- [機能を買う（Buy a Feature）](buy-a-feature.md) — Must/Should の線引きで関係者が対立するときの合意形成に。
- [狩野モデル](../03-elicitation/kano-model.md) — 当たり前品質は Must、魅力的品質は Could に対応しやすい。
- [ユーザーストーリーマッピング](../03-elicitation/user-story-mapping.md) — リリース線引きの視覚化と相性がよい。
- [ベースラインと変更管理](../08-management/baseline-and-change-control.md) — 分類結果をベースライン化する。
- [要求クリープ](../08-management/requirements-creep.md) — Won't の明文化はクリープ抑止策になる。

## 参考文献・リンク
- Agile Business Consortium, "MoSCoW Prioritisation" (DSDM Project Framework Handbook): https://www.agilebusiness.org/dsdm-project-framework/moscow-prioritisation.html
- Wikipedia, "MoSCoW method": https://en.wikipedia.org/wiki/MoSCoW_method
- BAwiki, "MoSCoW Prioritization": http://www.bawiki.com/wiki/MoSCoW-Prioritization.html
- University of St Andrews Digital Communications, "MoSCoW prioritisation is on effort": https://digitalcommunications.wp.st-andrews.ac.uk/2016/08/05/moscow-prioritisation-is-on-effort/
