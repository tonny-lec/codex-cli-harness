# 進化の理論マップ: いつ、どの理論を使うか

SDLC の進化工程、つまり「動いているシステムを何年も育て、置き換え、廃止する」段階に関わる理論を、4 つの場面に分けて整理したものです。アーキテクチャ集の変更・進化（ストラングラーフィグ、Lehman の法則、技術的負債の四象限、ホットスポット分析、犠牲的アーキテクチャ、Expand-Contract）の上に、判断の枠組み・計測・廃止を加えます。

各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

関連する理論集: [アーキテクチャ・設計](../architecture-design/README.md)、[基本設計](../basic-design/README.md)、[実装](../implementation/README.md)、[運用・保守](../operations-and-maintenance/README.md)。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

## 目次

1. [設計を進化させる方針を決める](#場面-1-設計を進化させる方針を決める)
2. [レガシーを近代化する](#場面-2-レガシーを近代化する)
3. [負債と保守性を経営する](#場面-3-負債と保守性を経営する)
4. [互換性と廃止を管理する](#場面-4-互換性と廃止を管理する)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

## 場面 1: 設計を進化させる方針を決める

**トリガー:** 「最初に全部設計しないと後で困る、と言われる」「触っていないのに動かなくなった」「新しい技術を試したい人と止めたい人で揉める」「技術選定の基準がない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [進化的設計と計画的設計（Fowler）](01-evolutionary-design/evolutionary-vs-planned-design.md) | 事前設計の量で意見が割れるとき | 進化的設計が成立する条件（テスト・CI・リファクタリング） |
| ★ [ソフトウェアの老化（Parnas）](01-evolutionary-design/software-aging.md) | 「触っていないのに劣化した」と感じるとき | 老化の 2 つの原因と予防・治療の手段 |
| ★ [退屈な技術を選ぶ（McKinley）](01-evolutionary-design/choose-boring-technology.md) | 新技術の採用で揉めるとき | イノベーショントークンという予算の考え方 |
| [Technology Radar（Thoughtworks）](01-evolutionary-design/technology-radar.md) | 技術選定の基準をチームで共有したいとき | Adopt / Trial / Assess / Hold の 4 段階で技術を位置付ける |
| [Lehman のソフトウェア進化の法則](../architecture-design/08-change-and-evolution/lehmans-laws.md) | 「一度直せば終わり」の前提で予算が組まれているとき | 使われるシステムは変わり続ける根拠 |
| [犠牲的アーキテクチャ（Fowler）](../architecture-design/08-change-and-evolution/sacrificial-architecture.md) | 「いずれ作り直す」と皆が思いながら誰も言わないとき | 捨てる前提と捨てやすさの設計 |
| [適応度関数（Ford ほか）](../architecture-design/10-governance-and-review/fitness-functions.md) | 守りたい制約を CI で自動検査に変えるとき | 進化を許しつつ壊さない仕組み |

## 場面 2: レガシーを近代化する

**トリガー:** 「全部書き直す以外の選択肢が見えない」「仕様書がなく、コードを読んでも意図が分からない」「使われていない機能を消せない」「共通基盤チームが要るか分からない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [近代化の 7R（Gartner, AWS）](02-legacy-modernization/modernization-7r.md) | 「書き直すか残すか」の二択で止まっているとき | Rehost から Retire までの選択肢と判断軸 |
| ★ [レガシー置換のパターン（Cartwright, Horn, Lewis）](02-legacy-modernization/legacy-displacement-patterns.md) | 段階的に置き換える具体的な手順が欲しいとき | 機能単位の抽出、並行稼働、イベント傍受などのパターン集 |
| [ソフトウェア考古学とアーキテクチャ復元（Hunt & Thomas, Chikofsky）](02-legacy-modernization/software-archaeology.md) | 仕様書がなくコードの意図が分からないとき | 履歴・依存・実行痕跡から設計を復元する手順 |
| [システムの廃止と退役（ISO 12207）](02-legacy-modernization/system-decommissioning.md) | 使われていないシステムを止められないとき | データの保全・利用者の移行・法令の確認を含む退役手順 |
| [内部プラットフォームの進化（Skelton & Pais, Bottcher）](02-legacy-modernization/internal-platform-evolution.md) | 共通基盤を作るべきか迷うとき | 最小限のプラットフォームと製品として扱う運営 |
| [ストラングラーフィグ（Fowler）](../architecture-design/08-change-and-evolution/strangler-fig.md) | 書き直し案が出たとき | 置き換えを機能単位に分割した段階的移行 |
| [ミカド法（Ellnestam & Brolund）](../architecture-design/08-change-and-evolution/mikado-method.md) | 大きな変更を始めたら壊れる箇所が連鎖して止まらないとき | 前提条件のグラフを葉から直す手順 |

## 場面 3: 負債と保守性を経営する

**トリガー:** 「負債があるのは分かるが説明できない」「改善の時間が取れない」「あの人しか触れないコードがある」「変更の影響範囲が読めない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [技術的負債の台帳と計測（Kruchten, Nord, Ozkaya）](03-debt-and-maintainability/technical-debt-ledger.md) | 負債を経営側に説明したいとき | 負債を項目化し、利子と元本で語る方法 |
| [負債の経済的影響の実証（Tornhill & Borg）](03-debt-and-maintainability/code-red-debt-evidence.md) | 「品質は主観」と言われたとき | 低品質コードが欠陥と時間に与える影響のデータ |
| [保守性の計測（SIG モデル, Maintainability Index）](03-debt-and-maintainability/maintainability-measurement.md) | 保守性を数値で追いたいとき | 指標の構成と限界 |
| ★ [知識マップとトラックファクター（Tornhill）](03-debt-and-maintainability/knowledge-maps-and-truck-factor.md) | 特定の人しか触れないコードがあるとき | 履歴から知識の偏りを見つけ、共有を計画する |
| [変更影響分析（Bohner & Arnold）](03-debt-and-maintainability/change-impact-analysis.md) | 変更の影響範囲が読めず障害が出るとき | 依存・履歴・トレーサビリティから影響を予測する手順 |
| ★ [改善時間の確保モデル（Beck, Fowler）](03-debt-and-maintainability/improvement-time-allocation.md) | 改善の時間が取れないとき | 継続的・固定比率・専用期間の 3 モデルと選び方 |
| [技術的負債の四象限（Fowler）](../architecture-design/08-change-and-evolution/technical-debt-quadrant.md) | 見直しの優先順位を付けるとき | 負債の分類 |
| [ホットスポット分析（Tornhill）](../architecture-design/08-change-and-evolution/hotspot-analysis.md) | どこを直すと効果が大きいか示すとき | 変更頻度 × 複雑度 |

## 場面 4: 互換性と廃止を管理する

**トリガー:** 「古い API を消せない」「Java 8 のまま止まっている」「メッセージの形式を変えたら消費者が壊れた」「ドキュメントが実装と違う」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [機能と API の廃止設計（Google, RFC 8594）](04-compatibility-and-deprecation/deprecation-policy.md) | 古い API や機能を消せないとき | 廃止の告知・期限・移行支援・強制の手順 |
| ★ [ランタイムと依存の EOL 管理](04-compatibility-and-deprecation/runtime-and-dependency-eol.md) | Java や フレームワークの更新が止まっているとき | LTS の周期に合わせた更新計画 |
| [スキーマ進化と互換性（Kleppmann）](04-compatibility-and-deprecation/schema-evolution.md) | メッセージや保存形式を変えたいとき | 前方・後方・完全互換の定義と検証 |
| [API バージョニング戦略（Stripe, Zalando）](04-compatibility-and-deprecation/api-versioning-strategies.md) | 非互換な変更をどう出すか決めるとき | URL・ヘッダ・日付ベースの比較と「バージョンを切らない」選択肢 |
| [ドキュメントの腐敗と Docs as Code](04-compatibility-and-deprecation/documentation-rot.md) | ドキュメントが実装と違うとき | コードと同じ場所・同じ流れで文書を保つ仕組み |
| [セマンティックバージョニング](../architecture-design/08-change-and-evolution/semantic-versioning.md) | ライブラリや API の互換性を利用者に約束するとき | 互換性の約束の形式 |
| [API 互換性のルール（Google AIP / Zalando）](../architecture-design/03-interface-design/api-compatibility-rules.md) | この変更は互換か非互換かで判断が割れるとき | 互換・非互換の変更のチェックリスト |

## 場面をまたぐ使い方の目安

- **進化的設計は場面 3 の投資があって成り立つ**: テスト・CI・改善時間がなければ、進化的設計は「設計しない」になる。
- **7R とレガシー置換パターンは階層**: 7R で方針を選び、Refactor / Rearchitect ならレガシー置換パターンで手順を選ぶ。
- **廃止は進化の半分**: 足すだけで消さないシステムは老化する。場面 4 の廃止設計は場面 1 のソフトウェアの老化への処方。
- **最初の 3 ヶ月** なら、退屈な技術、負債の台帳、知識マップ、改善時間の確保モデル、EOL 管理の 5 つで「育てる」議論の土台ができる。

## フォルダ構成

| フォルダ | 主題 |
|---|---|
| `01-evolutionary-design/` | 進化の方針・技術選定 |
| `02-legacy-modernization/` | 近代化・置換・復元・退役・プラットフォーム |
| `03-debt-and-maintainability/` | 負債・保守性・知識・影響・改善時間 |
| `04-compatibility-and-deprecation/` | 廃止・EOL・スキーマ・API・文書 |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／実務での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Adam Tornhill『Your Code as a Crime Scene 第 2 版』『Software Design X-Rays』: 場面 3 の知識マップとホットスポット。
- Philippe Kruchten, Robert Nord, Ipek Ozkaya『Managing Technical Debt』: 場面 3 の負債の台帳。
- Kent Beck『Tidy First?』: 場面 3 の改善時間。
- Titus Winters ほか『Google のソフトウェアエンジニアリング』第 15 章 "Deprecation": 場面 4。
- Martin Kleppmann『データ指向アプリケーションデザイン』第 4 章: 場面 4 のスキーマ進化。
- Joost Visser ほか『Building Maintainable Software』: 場面 3 の保守性の計測。
