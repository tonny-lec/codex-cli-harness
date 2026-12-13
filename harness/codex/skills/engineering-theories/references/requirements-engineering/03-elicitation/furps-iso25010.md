# FURPS+ と ISO/IEC 25010 品質モデル（FURPS+ / ISO/IEC 25010 Quality Model）

> 非機能要求を「思いついた順」ではなく品質特性の分類体系に沿って網羅的に問うためのチェックリスト。FURPS+ は実務向けの簡潔な分類、ISO/IEC 25010 は国際標準の階層的品質モデル。

## 概要
機能要求は利用者が語りやすい一方、性能・信頼性・保守性といった非機能要求は「言われないと考えない」「言われても曖昧」になりがちである。FURPS+ と ISO/IEC 25010 は、品質特性をあらかじめ分類しておくことで、要求獲得の場で「この観点は聞いたか」を確認するための枠組みを提供する。FURPS+ は Hewlett-Packard の Robert Grady が示した 5 分類に制約系の観点を加えたもので、IBM Rational Unified Process（RUP）に採用されて広まった。ISO/IEC 25010 は ISO/IEC 9126 の後継として 2011 年に制定され、2023 年改訂で 9 つの製品品質特性を定義している。前者は聞き出しの現場で使いやすく、後者は定義の厳密さと網羅性で優れる。

## 提唱者と出典
- Robert B. Grady『Practical Software Metrics for Project Management and Process Improvement』（Prentice Hall, 1992）で FURPS が示された。Grady は HP でソフトウェア品質計測を主導した。
- FURPS+ は RUP（IBM Rational）が「+」の項目（設計制約・実装要求・インタフェース要求・物理要求）を追加した拡張版として普及させた。
- ISO/IEC 25010:2011 "Systems and software Quality Requirements and Evaluation (SQuaRE) — System and software quality models"。2023 年改訂版 ISO/IEC 25010:2023 では製品品質モデルが 9 特性に再編された。

## 中核となる考え方
- **FURPS の 5 分類**: Functionality（機能性）、Usability（使用性）、Reliability（信頼性）、Performance（性能）、Supportability（保守・支援性）。F が機能要求、URPS が非機能要求に対応する。
- **「+」の追加観点**: 設計制約（使用言語・DB 等）、実装要求（標準・規約）、インタフェース要求（外部システム連携）、物理要求（ハードウェア・設置環境）。技術的制約を要求として明示する。
- **ISO/IEC 25010:2023 の 9 特性**: 機能適合性、性能効率性、互換性、使用性（相互作用能力）、信頼性、セキュリティ、保守性、移植性（柔軟性）、安全性（safety）。各特性はさらに副特性に分解される。
- **階層モデルとしての利用**: 特性→副特性→測定可能な品質属性という階層を辿ることで、「速い」を「95 パーセンタイル応答時間 500 ms 以下」のような検証可能な要求へ具体化する。
- **チェックリストとしての価値**: 分類自体が答えを与えるのではなく、「この観点で聞き忘れていないか」を検査する道具である。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求リストが機能一覧に偏り、非機能要求がほとんど書かれていないとき。
- ステークホルダーが「普通に動けばいい」「速くて安全なら」といった漠然とした表現しか出せないとき。
- 契約や調達で品質要求を第三者に伝える必要があり、標準に沿った用語で記述したいとき（ISO/IEC 25010 が有効）。

### 何が得られるか
- 品質特性ごとに整理された非機能要求の一覧と、未検討領域の明示。
- ステークホルダー間で共有できる品質特性の共通語彙。
- 後続の[品質属性シナリオ](../04-analysis/quality-attribute-scenarios.md)や受入基準に落とし込むための出発点。

### 使い方の手順
1. FURPS+ または ISO/IEC 25010 の特性一覧を、対象システムの文脈に合わせた質問集に変換する（例: 信頼性→「1 か月に何時間まで停止を許容できるか」）。
2. 各ステークホルダー（利用者・運用者・保守担当・セキュリティ担当など）に対し、質問集を用いて観点ごとに聞き取りを行う。関心のない観点は「該当なし」として記録し、未検討と区別する。
3. 得られた回答を特性・副特性に分類し、特性ごとの要求候補として一覧化する。
4. 曖昧な表現（「速い」「使いやすい」）を、測定基準・目標値・測定条件を伴う検証可能な文に書き換える。[EARS 記法](../05-specification/ears-notation.md)や品質属性シナリオを使う。
5. 特性間のトレードオフ（性能 vs セキュリティ、使用性 vs 保守性など）を洗い出し、[ソフトゴール分析](../04-analysis/softgoal-tradeoff-analysis.md)や優先順位づけに渡す。
6. 「+」項目（設計制約・インタフェース・物理要求）を要求文書の制約節に記載する。

## 具体例
自治体向けのオンライン申請システムで、当初の要求書は「申請フォーム」「進捗照会」「職員側の審査画面」など機能要求 40 件のみで、非機能要求は「セキュリティに配慮すること」の一文だけだった。分析者が ISO/IEC 25010 の 9 特性を質問集にして運用担当・情報セキュリティ担当・窓口職員に順に聞き取ったところ、性能効率性では「年度末の 3 日間は通常の 20 倍のアクセスが集中する」、信頼性では「申請途中でセッションが切れても入力を復元できないと窓口に苦情が殺到する」、互換性では「既存の住民記録システムと固定長ファイルで連携する必要がある」、安全性では「誤送信を防ぐため送信前確認を必須にする」といった要求が新たに 25 件挙がった。「セキュリティに配慮」は、機密性・完全性・否認防止・真正性の副特性に分けて具体化された。

## 注意点と限界
- 分類は網羅性の確認には有効だが、どの特性がどれほど重要かは教えてくれない。優先順位は[狩野モデル](kano-model.md)や MoSCoW など別の手法で決める。
- ISO/IEC 25010 は用語定義が厳密な反面、副特性まで含めると 30 以上の項目になり、聞き取りの現場で機械的に全項目を問うと形骸化する。FURPS+ 程度の粒度に絞って始める方が実践的。
- 分類体系には版による差異がある（ISO/IEC 9126→25010:2011→25010:2023 で特性名・数が変わっている）。文書内で参照する版を明記する。
- 「使いやすい」「保守しやすい」といった特性は分類しただけでは検証できない。測定基準まで落とす作業を怠ると、要求としての価値がない。

## 関連する理論
- [品質属性シナリオ](../04-analysis/quality-attribute-scenarios.md) — 特性ごとの要求を刺激・環境・応答・応答測定の形で具体化する。
- [ソフトゴールのトレードオフ分析](../04-analysis/softgoal-tradeoff-analysis.md) — 特性間の相反を扱う。
- [EARS 記法](../05-specification/ears-notation.md)、[ISO 29148 要求品質](../05-specification/iso-29148-requirements-quality.md) — 検証可能な要求文として記述する際の指針。
- [前提と制約](../05-specification/assumptions-and-constraints.md) — FURPS+ の「+」項目の記述先。
- [狩野モデル](kano-model.md) — 洗い出した品質特性の優先度を判断する。

## 参考文献・リンク
- ISO/IEC 25010:2023 — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model（ISO 公式ページ） — https://www.iso.org/standard/78176.html
- ISO/IEC 25010:2023 サンプル PDF（iTeh Standards） — https://cdn.standards.iteh.ai/samples/78176/13ff8ea97048443f99318920757df124/ISO-IEC-25010-2023.pdf
- arc42 Quality Model, "Quality Models"（FURPS/FURPS+ と ISO 9126/25010 の比較） — https://quality.arc42.org/articles/quality-models
- arc42 Quality Model, "ISO/IEC 25010 - Systems and Software" — https://quality.arc42.org/standards/iso-25010
- Sonar, "ISO/IEC 25010 Explained: 9 Software Quality Characteristics That Matter" — https://www.sonarsource.com/resources/library/iso-iec-25010-explained/
- "Evolution of Software Quality Models in Context of the Standard ISO 25010"（ResearchGate） — https://www.researchgate.net/publication/278696924_Evolution_of_Software_Quality_Models_in_Context_of_the_Standard_ISO_25010
