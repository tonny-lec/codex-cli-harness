[日本語ガイド](README.md) · [リポジトリのトップ](../../README.md)

<a name="chapter"></a>

# 12　設計・開発の理論索引

[スキルの使い方](skills.md#s-engineering-theories) · [元の索引](../../codex/skills/engineering-theories/references/INDEX.md)

[索引の使い方](#index-tools) · [別資料 OKF](#okf)

<a name="library"></a>

## 判断したいことから理論を探す

設計やテストに迷った場面から、本文を読むための索引です。9 工程、58 の場面見出しの下に 374 項目があります。複数の場面で同じ記事を参照するため、本文は 300 本です。

| 工程 | 項目数 | どのような問いか |
| --- | --- | --- |
| [要求工学](#requirements-engineering) · [案内](../../codex/skills/engineering-theories/references/requirements-engineering/README.md) | 47 | 何が問題か、誰の何を満たすか。関係者や優先順位を調べる。 |
| [アーキテクチャ・設計](#architecture-design) · [案内](../../codex/skills/engineering-theories/references/architecture-design/README.md) | 133 | システムの分け方、連携、品質上の制約、変更への備えを考える。 |
| [基本設計](#basic-design) · [案内](../../codex/skills/engineering-theories/references/basic-design/README.md) | 27 | 画面、業務の流れ、データ、外部との取り決めを決める。 |
| [詳細設計](#detailed-design) · [案内](../../codex/skills/engineering-theories/references/detailed-design/README.md) | 29 | クラス、型、状態、エラーの扱いなど内部の設計を選ぶ。 |
| [実装](#implementation) · [案内](../../codex/skills/engineering-theories/references/implementation/README.md) | 26 | コードの書き方、統合、変更の確認と仕事の進め方を選ぶ。 |
| [テスト・受け入れ](#testing-and-acceptance) · [案内](../../codex/skills/engineering-theories/references/testing-and-acceptance/README.md) | 28 | 試験の層、ケース、境界値、非機能要件の見方を選ぶ。 |
| [リリース・デプロイ](#release-and-deployment) · [案内](../../codex/skills/engineering-theories/references/release-and-deployment/README.md) | 26 | 配布の流れ、切り替え、安全な公開と公開後の確認を考える。 |
| [運用・保守](#operations-and-maintenance) · [案内](../../codex/skills/engineering-theories/references/operations-and-maintenance/README.md) | 29 | 信頼性の目標、障害対応、繰り返し作業、容量を考える。 |
| [進化と廃止](#evolution) · [案内](../../codex/skills/engineering-theories/references/evolution/README.md) | 29 | 古い構成の更新、技術的負債、互換性、機能の廃止を考える。 |

工程名を選ぶとその工程の索引へ進みます。`T001` のような番号や理論名でページ内を検索できます。★ は元の資料で Java・8 人・技術責任者不在の条件を想定して優先した項目です。

**原文**　[`INDEX.md`](../../codex/skills/engineering-theories/references/INDEX.md) · [`engineering-theories/SKILL.md`](../../codex/skills/engineering-theories/SKILL.md)

**関連**　[`$engineering-theories`　判断の根拠と反証を選ぶ](skills.md#s-engineering-theories)

<a name="index-tools"></a>

## 記事の読み方と索引の作り方

資料は [engineering-theories の references](../../codex/skills/engineering-theories/references/) にあります。論拠を採用する前に記事の出典と適用条件を確かめてください。

| 項目 | どう読むか |
| --- | --- |
| [`INDEX.md`](../../codex/skills/engineering-theories/references/INDEX.md) | 場面ごとに理論名、使うタイミング、本文への相対パスが並ぶ。分野をまたぐ参照もあり、索引の件数と固有のファイル数は一致しない。 |
| 各 `README.md` | その工程の場面表と、補足の読み方。索引の「いつ使うか」で判断に迷ったときに詳しく読む。 |
| 本文 | 冒頭に続き、提唱者と出典、考え方、使いどころ、限界、関連資料などをたどる。見出し構成は文書により異なる。反対の結論になる条件も一緒に確認する。 |
| `build_index.py` [L16](../../codex/skills/engineering-theories/references/tools/build_index.py#L16) | 9 工程の場面表から指定書式の行を集め、参照先の存在を確認。既存の「追加候補」以降を保持して索引を書き直す。先頭の「両 README」は古い表記。 |
| [`extract_sections.py`](../../codex/skills/engineering-theories/references/tools/extract_sections.py) | 1 件以上の相対パスを指定。冒頭の引用行と中核・使いどころ・注意点と限界に当たる節を表示。`--full` なら本文全体。欠けた先は `not found` と表示して次へ進む。 |
| [`okf/`](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 知識文書の形式を記した別資料。検証スクリプトやフックの規則とは別に読める。 |

索引を作り直すときだけ `build_index.py` を使います。通常の閲覧や検索には必要ありません。

**原文**　[`engineering-theories/SKILL.md`](../../codex/skills/engineering-theories/SKILL.md) · [`INDEX.md`](../../codex/skills/engineering-theories/references/INDEX.md)

<a name="requirements-engineering"></a>

## 要求工学

何が問題か、誰の何を満たすか。関係者や優先順位を調べる。 [工程の案内](../../codex/skills/engineering-theories/references/requirements-engineering/README.md)

### 問題の性質を見極める（企画・着手前）

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T001 | [厄介な問題（Rittel & Webber）](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/wicked-problems.md) | 問題定義自体が合意できないとき |
| T002 | [Cynefin フレームワーク（Snowden）](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/cynefin-framework.md) | 手法を選ぶ前に、問題が明確・煩雑・複雑・混沌のどれか判定するとき |
| T003 | [問題フレーム（Jackson）](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/problem-frames.md) | 対象が制御系・情報系・変換系など、どの型かを見定めるとき |
| T004 | [要求の 3 階層（Wiegers）](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/three-levels-of-requirements.md) | 「売上を上げたい」と「検索が欲しい」が同じ会議で並ぶとき |
| T005 | [インパクトマッピング（Adzic）](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/impact-mapping.md) | 目標はあるが、何を作れば達成できるか見えないとき |
| T006 | [ジョブ理論（Jobs To Be Done）](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/jobs-to-be-done.md) | 「〇〇機能が欲しい」という要望が最初から来ているとき |
| T007 | [不確実性のコーン](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/cone-of-uncertainty.md) | 着手前に「いつまでにいくらで」と聞かれたとき |

### 誰に聞くかを決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T008 | [ステークホルダー分析（影響力×関心度）](../../codex/skills/engineering-theories/references/requirements-engineering/02-stakeholders/stakeholder-analysis.md) | 関係者が多く、全員には聞けないとき |
| T009 | [オニオンモデル（Alexander）](../../codex/skills/engineering-theories/references/requirements-engineering/02-stakeholders/onion-model.md) | 直接の利用者以外（運用・監査・規制当局）を見落としがちなとき |
| T010 | [ペルソナ](../../codex/skills/engineering-theories/references/requirements-engineering/02-stakeholders/personas.md) | 利用者層が広く、「ユーザー」という言葉が指す人がぶれるとき |

### 要求を引き出す

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T011 | [文脈的探究・エスノグラフィ](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/contextual-inquiry.md) | 利用者が自分の作業を説明できない、現場に暗黙知が多いとき |
| T012 | [狩野モデル](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/kano-model.md) | 要望リストが「言われたこと」だけで構成されているとき |
| T013 | [FURPS+、ISO/IEC 25010](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/furps-iso25010.md) | 非機能要求を体系的に聞き出すとき |
| T014 | [ゴール指向要求分析（KAOS、i*）](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/goal-oriented-requirements.md) | 要求が複数層の目的にまたがり、互いに矛盾するとき |
| T015 | [イベントストーミング](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/event-storming.md) | 業務フローが複雑で、部門ごとに理解が違うとき |
| T016 | [ユーザーストーリーマッピング（Patton）](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/user-story-mapping.md) | ストーリーが山積みで全体像が見えないとき |
| T017 | [なぜなぜ分析（5 Whys）](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/five-whys.md) | 要望が「現行の不便を直して」の形で来るとき |

### 要求を構造化・分析する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T018 | [ユビキタス言語と用語集（Evans）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/ubiquitous-language.md) | 業務側と開発側で用語の意味がずれるとき |
| T019 | [境界づけられたコンテキスト](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/bounded-context.md) | 部門ごとに「顧客」「注文」の定義が違うとき |
| T020 | [品質特性シナリオ（SEI）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 「速くしてほしい」「安全にしてほしい」を測定可能にするとき |
| T021 | [状態遷移モデル、データフロー図](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/state-transition-and-dataflow.md) | 業務対象のライフサイクルや処理の流れが複雑なとき |
| T022 | [ソフトゴールとトレードオフ分析（i*）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/softgoal-tradeoff-analysis.md) | セキュリティと使いやすさのように要求が対立するとき |

### 要求を書く（仕様化）

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T023 | [ユースケース（Cockburn）](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/use-cases.md) | 相互作用が多く、例外系を網羅したいとき |
| T024 | [ユーザーストーリーと INVEST](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/user-stories-invest.md) | アジャイルで反復ごとに要求を細かく届けるとき |
| T025 | [EARS 記法](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/ears-notation.md) | 自然言語の要求文が曖昧で、レビューで揉めるとき |
| T026 | [実例による仕様（Specification by Example、Gherkin）](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/specification-by-example.md) | 受け入れ基準を業務・開発・テストで合意するとき |
| T027 | [契約による設計](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/design-by-contract.md) | API やモジュール間インタフェースを規定するとき |
| T028 | [形式仕様（Alloy、TLA+、Z）](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/formal-specification.md) | 安全性・並行性・整合性が致命的で、テストでは足りないとき |
| T029 | [要求の品質特性（ISO/IEC 29148）](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/iso-29148-requirements-quality.md) | 書いた要求文をレビューするとき |
| T030 | [前提と制約の明示](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/assumptions-and-constraints.md) | 「言わなくても分かるだろう」が事故になるとき |

### 要求を検証し合意する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T031 | [検証と妥当性確認の区別（Boehm）](../../codex/skills/engineering-theories/references/requirements-engineering/06-validation/verification-and-validation.md) | レビューの目的を設定するとき |
| T032 | [プロトタイピング（使い捨て型・進化型）](../../codex/skills/engineering-theories/references/requirements-engineering/06-validation/prototyping.md) | 利用者が文書を読んでも想像できないとき |
| T033 | [インスペクション（Fagan）](../../codex/skills/engineering-theories/references/requirements-engineering/06-validation/fagan-inspection.md) | 要求欠陥を組織的に減らしたいとき |
| T034 | [観点別リーディング（Perspective-Based Reading）](../../codex/skills/engineering-theories/references/requirements-engineering/06-validation/perspective-based-reading.md) | レビューアが同じ箇所ばかり見て抜けが残るとき |
| T035 | [変更コストの曲線](../../codex/skills/engineering-theories/references/requirements-engineering/06-validation/cost-of-change-curve.md) | レビューやプロトタイプに時間を割く合意を取るとき |

### 優先順位とスコープを決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T036 | [MoSCoW](../../codex/skills/engineering-theories/references/requirements-engineering/07-prioritization/moscow.md) | リリース単位で落とせる要求を決めるとき |
| T037 | [WSJF と遅延コスト](../../codex/skills/engineering-theories/references/requirements-engineering/07-prioritization/wsjf-cost-of-delay.md) | 順序が収益や機会損失に直結するとき |
| T038 | [狩野モデル（再利用）](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/kano-model.md) | 当たり前品質を削ろうとしているとき |
| T039 | [機能を買う（Buy a Feature）](../../codex/skills/engineering-theories/references/requirements-engineering/07-prioritization/buy-a-feature.md) | 関係者が対立して順位が決まらないとき |
| T040 | [リアルオプションと最終責任時点](../../codex/skills/engineering-theories/references/requirements-engineering/07-prioritization/real-options-last-responsible-moment.md) | 今決められない要求を無理に決めようとしているとき |

### 要求を管理する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T041 | [トレーサビリティ](../../codex/skills/engineering-theories/references/requirements-engineering/08-management/traceability.md) | 変更影響やテスト漏れを追いたいとき |
| T042 | [ベースラインと変更管理委員会](../../codex/skills/engineering-theories/references/requirements-engineering/08-management/baseline-and-change-control.md) | 変更が非公式に入り込むとき |
| T043 | [要求ボラティリティの計測](../../codex/skills/engineering-theories/references/requirements-engineering/08-management/requirements-volatility.md) | 変更の多さを感覚で議論しているとき |
| T044 | [要求クリープの分析（Wiegers）](../../codex/skills/engineering-theories/references/requirements-engineering/08-management/requirements-creep.md) | 小さな追加が積み重なって納期を圧迫するとき |

### 実現し受け入れる

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T045 | [受け入れテスト駆動開発（ATDD、BDD）](../../codex/skills/engineering-theories/references/requirements-engineering/09-acceptance/atdd-bdd.md) | 受け入れ基準を実装前に自動化したいとき |
| T046 | [ユーザー受け入れテスト（妥当性確認）](../../codex/skills/engineering-theories/references/requirements-engineering/09-acceptance/user-acceptance-testing.md) | 利用者が実際の業務で使えるか確認するとき |
| T047 | [仮説検証ループ（Build-Measure-Learn）](../../codex/skills/engineering-theories/references/requirements-engineering/09-acceptance/build-measure-learn.md) | 要求が仮説の域を出ず、市場で試すしかないとき |

[工程の一覧に戻る](#library)

<a name="architecture-design"></a>

## アーキテクチャ・設計

システムの分け方、連携、品質上の制約、変更への備えを考える。 [工程の案内](../../codex/skills/engineering-theories/references/architecture-design/README.md)

### 新規システムの形を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T048 | [★ Monolith First とモジュラーモノリス（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/monolith-first-modular-monolith.md) | 分散にするか迷った時点で |
| T049 | [Gall の法則](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/galls-law.md) | 「新基盤を完成させてから載せ替える」計画が出たとき |
| T050 | [★ アーキテクチャ特性の上位 3 つ（Richards & Ford）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/top-three-architecture-characteristics.md) | 性能・保守性・可用性など全部を満たそうとしているとき |
| T051 | [品質特性シナリオ（SEI）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 選んだ 3 つを「測れる文」に変えるとき |
| T052 | [Twelve-Factor App](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/twelve-factor-app.md) | クラウドやコンテナで動かす前提が決まったとき |
| T053 | [一方通行ドアと二方通行ドア（Bezos）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/one-way-two-way-doors.md) | 言語・DB・公開 API 形式など「戻せない判断」を洗い出すとき |
| T054 | [アーキテクチャスタイルの分類（Richards & Ford）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/architecture-styles.md) | 「モノリスかマイクロサービスか」の二択で議論が止まっているとき |
| T055 | [リスク駆動モデル / Just Enough Architecture（Fairbanks）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/risk-driven-architecture.md) | 事前設計にどれだけ時間をかけるかを決めるとき |
| T056 | [コア・支援・汎用サブドメイン（Evans）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/core-supporting-generic-subdomains.md) | 自作する場所と買う場所を分けるとき |

### 既存システムの改修方針を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T057 | [★ ストラングラーフィグ（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/strangler-fig.md) | 書き直し案が出たとき |
| T058 | [★ 縫い目と特性テスト（Feathers）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/seams-and-characterization-tests.md) | テストのないコードに手を入れる前 |
| T059 | [腐敗防止層（Evans）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/anti-corruption-layer.md) | 旧システムの歪んだモデルが新側に染み出しそうなとき |
| T060 | [技術的負債の比喩と四象限（Cunningham, Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/technical-debt-quadrant.md) | 「負債返済」の優先順位を付けるとき |
| T061 | [Lehman のソフトウェア進化の法則](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/lehmans-laws.md) | 「一度直せば終わり」の前提で予算が組まれているとき |
| T062 | [ホットスポット分析（Tornhill）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/hotspot-analysis.md) | どこから直すか決めるとき |
| T063 | [第二システム効果（Brooks）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/second-system-effect.md) | 書き直し案に「今度こそ全部入れる」機能が並んでいるとき |
| T064 | [Branch by Abstraction（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/branch-by-abstraction.md) | 大きな置き換えを長期ブランチでやろうとしているとき |
| T065 | [ミカド法（Ellnestam & Brolund）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/mikado-method.md) | 大きな変更を始めたら壊れる箇所が連鎖して止まらないとき |

### 分割線を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T066 | [★ 情報隠蔽（Parnas）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/information-hiding.md) | 切る単位を決めるとき |
| T067 | [★ 共通閉鎖の原則（Martin）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/common-closure-principle.md) | 「同じ理由で変わるものが散らばっている」と気付いたとき |
| T068 | [変動性ベース分解（Löwy）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/volatility-based-decomposition.md) | 業務のどの部分が将来変わりやすいかを軸に分解を検討するとき |
| T069 | [★ 境界づけられたコンテキスト（Evans）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/bounded-context.md) | 同じ言葉の意味が部門で違うとき |
| T070 | [イベントストーミング（Brandolini）](../../codex/skills/engineering-theories/references/requirements-engineering/03-elicitation/event-storming.md) | 境界の候補が見えないとき |
| T071 | [深いモジュール（Ousterhout）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/deep-modules.md) | 切った結果、薄いクラスが大量にできてしまったとき |
| T072 | [アーキテクチャ量子と分散モノリス（Ford）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/architecture-quantum.md) | 引いた境界が本当に独立しているか確かめたいとき |
| T073 | [コンテキストマップ（Evans / Vernon）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/context-map.md) | 境界の間をどう繋ぐかを決めるとき |
| T074 | [サービス粒度の分解因子と統合因子（Ford ほか）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/service-granularity.md) | 切りすぎか、くっつけすぎかで揉めているとき |

### チーム構造と設計を揃える

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T075 | [★ コンウェイの法則と逆コンウェイ戦略](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/conways-law.md) | モジュール境界を決めるとき |
| T076 | [Team Topologies（Skelton & Pais）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/team-topologies.md) | 8 人の中で「共通基盤担当」と「機能担当」を分けるか判断するとき |
| T077 | [★ 認知負荷（Sweller / Team Topologies）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/cognitive-load.md) | 一人が抱える文脈が多すぎて品質が落ちているとき |
| T078 | [コードオーナーシップの 3 類型（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/code-ownership.md) | 強い所有・弱い所有・集団所有のどれにするか決めるとき |

### 層と依存の向きを決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T079 | [★ 依存関係逆転の原則（Martin）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/dependency-inversion-principle.md) | 上位方針が下位の実装を import しているとき |
| T080 | [安定依存・安定抽象の原則（Martin）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/stable-dependencies-and-abstractions.md) | パッケージ間の依存の向きを決めるとき |
| T081 | [★ ヘキサゴナル / クリーンアーキテクチャ](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md) | ドメインロジックが厚く、外部との接点が複数あるとき |
| T082 | [厳格な層と緩やかな層（Buschmann, POSA）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/strict-and-relaxed-layering.md) | 「層を飛ばして呼んでよいか」で揉めたとき |
| T083 | [関心の分離（Dijkstra）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/separation-of-concerns.md) | ログ・トランザクション・認可が各所に散っているとき |
| T084 | [Transaction Script と Domain Model（Fowler, PoEAA）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/transaction-script-vs-domain-model.md) | ロジックが薄い部分にまでヘキサゴナルを適用しようとしているとき |
| T085 | [非循環依存の原則と再利用・リリース等価の原則（Martin）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/acyclic-dependencies-and-reuse-release.md) | パッケージ間に循環依存が見つかったとき |
| T086 | [Vertical Slice Architecture（Bogard）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/vertical-slice-architecture.md) | 一つの機能を触るのに全層のファイルを開いているとき |
| T087 | [PoEAA のパターン（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/poeaa-patterns.md) | Spring の @Service・Repository・EntityManager が何の役割かを説明したいとき |
| T088 | [依存性注入と IoC コンテナ（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/dependency-injection.md) | コンストラクタの引数が増え続ける、循環依存の警告が出るとき |

### クラス・メソッドのインターフェースを設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T089 | [★ 結合度と凝集度（Constantine）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/coupling-and-cohesion.md) | レビューで「密結合」と言いたいとき |
| T090 | [★ 深いモジュール（Ousterhout）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/deep-modules.md) | インターフェースが広く実装が薄いクラスを見つけたとき |
| T091 | [Tell, Don't Ask](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/tell-dont-ask.md) | 呼び出し側が状態を取り出して判断しているとき |
| T092 | [デメテルの法則](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/law-of-demeter.md) | `a.getB().getC().doX()` の連鎖があるとき |
| T093 | [コマンド・クエリ分離（Meyer）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/command-query-separation.md) | 値を返すメソッドが副作用も持っているとき |
| T094 | [契約による設計（Meyer）](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/design-by-contract.md) | 事前条件・事後条件が暗黙で、呼び出し側と食い違うバグが出るとき |
| T095 | [インターフェース分離の原則（Martin）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/interface-segregation-principle.md) | 実装クラスが使わないメソッドを強制されているとき |
| T096 | [最小驚きの原則](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/principle-of-least-astonishment.md) | 名前から想像する挙動と実装が違うと指摘されたとき |
| T097 | [Consumer-Driven Contracts（Robinson）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/consumer-driven-contracts.md) | 提供側の変更で利用側が壊れたことに、本番で気付いたとき |
| T098 | [Hyrum の法則](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/hyrums-law.md) | 「仕様外の挙動だから変えてよい」と言われたとき |
| T099 | [例外設計とエラー処理の方針（Bloch）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/exception-design.md) | catch して握りつぶす、何でも RuntimeException、のレビュー指摘が繰り返されるとき |
| T100 | [API 互換性のルール（Google AIP / Zalando）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/api-compatibility-rules.md) | この変更は互換か非互換かで判断が割れるとき |

### ドメインモデルを作る

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T101 | [★ ユビキタス言語（Evans）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/ubiquitous-language.md) | コード上の名前と業務用語がずれているとき |
| T102 | [貧血ドメインモデル（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/anemic-domain-model.md) | エンティティにロジックがなく、サービス層が肥大化しているとき |
| T103 | [エンティティ・値オブジェクト・集約（Evans）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/entity-value-object-aggregate.md) | 同一性で区別すべきものと値で区別すべきものが混ざっているとき |
| T104 | [集約設計の 4 原則（Vernon）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/aggregate-design-rules.md) | 集約が巨大化し、一つの更新で大量の行をロックしているとき |
| T105 | [不変条件と常に正しいドメインモデル](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/invariants-always-valid.md) | オブジェクトが「一時的に不正な状態」を取れてしまうとき |
| T106 | [Parse, don't validate（King）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/parse-dont-validate.md) | 同じ入力検証が複数の層で繰り返されているとき |
| T107 | [ドメインイベント（Evans / Vernon）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/domain-events.md) | 一つの操作で複数の集約を同時に更新しているとき |

### データと状態を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T108 | [単一の真実源（SSOT）](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/single-source-of-truth.md) | 同じ事実が複数箇所に保持され、食い違うとき |
| T109 | [正規化と意図的な非正規化](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/normalization-and-denormalization.md) | 読み取り性能のために重複を持たせるか判断するとき |
| T110 | [楽観ロックと悲観ロック](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md) | 同時更新の競合が発生したとき |
| T111 | [冪等性](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/idempotency.md) | リトライや再送で二重登録が起きるとき |
| T112 | [イベントソーシングと CQRS（Young, Fowler）](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/event-sourcing-and-cqrs.md) | 「なぜこの状態になったか」の履歴が業務要件のとき |
| T113 | [Transactional Outbox（Richardson）](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/outbox-pattern.md) | DB 更新とメッセージ送信を両方確実に行いたいとき |
| T114 | [二時制データモデル（Snodgrass）](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/bitemporal-data-model.md) | 遡及訂正や「あの時点で何が正しかったか」の照会が要件のとき |
| T115 | [配信保証の 3 種と重複排除（Kleppmann）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/delivery-guarantees.md) | 「メッセージを確実に 1 回だけ届けて」と言われたとき |

### 外部連携・分散を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T116 | [★ 分散コンピューティングの 8 つの誤信](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/fallacies-of-distributed-computing.md) | ネットワーク越しの呼び出しを追加する全ての場面で |
| T117 | [★ 安定性パターン（Nygard）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/stability-patterns.md) | 外部呼び出しにタイムアウト・サーキットブレーカー・バルクヘッドを入れるかを決めるとき |
| T118 | [CAP 定理と PACELC](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/cap-and-pacelc.md) | レプリカやキャッシュを入れて「古いデータを読んでよいか」を決めるとき |
| T119 | [同期呼び出しと非同期メッセージング（Hohpe & Woolf）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/sync-vs-async-messaging.md) | 呼び出し側が結果を待つ必要があるか判断するとき |
| T120 | [Saga（Garcia-Molina）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/saga-pattern.md) | 複数サービスにまたがる更新で分散トランザクションを避けたいとき |
| T121 | [結果整合性](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/eventual-consistency.md) | 非同期にした結果、「一瞬合わない」ことを業務側と合意するとき |
| T122 | [Tolerant Reader と Postel の法則](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/tolerant-reader-postel.md) | 相手側の API 変更で自分が壊れないようにするとき |
| T123 | [腐敗防止層（Evans）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/anti-corruption-layer.md) | 外部システムのモデルを自分のドメインに持ち込みたくないとき |
| T124 | [統合の 4 スタイル（Hohpe & Woolf）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/integration-styles.md) | 他システムとの連携方式を初めて決めるとき |
| T125 | [BFF（Newman）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/backend-for-frontend.md) | 画面の種類ごとに API の要求が食い違い始めたとき |
| T126 | [リトライ・バックオフ・ジッター（Brooker）](../../codex/skills/engineering-theories/references/architecture-design/06-distributed-systems/retry-backoff-jitter.md) | 障害時にリトライが下流をさらに倒したとき |

### 非機能を満たす設計

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T127 | [★ 品質特性シナリオ（SEI）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 「速く」を数値と条件に変換するとき |
| T128 | [ATAM（SEI）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/atam.md) | 複数の候補設計を品質特性で比較評価するとき |
| T129 | [リトルの法則と待ち行列理論](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/littles-law-and-queueing.md) | スレッドプール・コネクションプール・キューの大きさを決めるとき |
| T130 | [アムダールの法則](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/amdahls-law.md) | 並列化で高速化を狙うとき |
| T131 | [キャッシュの階層と無効化](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/caching-and-invalidation.md) | 読み取り負荷を下げたいとき |
| T132 | [N+1 問題](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/n-plus-one-problem.md) | ORM 経由で一覧が遅いとき |
| T133 | [冗長性と単一障害点](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/redundancy-and-spof.md) | 可用性目標が決まったとき |
| T134 | [最小権限と多層防御（Saltzer & Schroeder）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/least-privilege-and-defense-in-depth.md) | 認可の設計や外部公開の設計をするとき |
| T135 | [テールレイテンシ（Dean & Barroso）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/tail-latency.md) | 平均応答は速いのに遅い体験の苦情が来るとき |
| T136 | [脅威モデリングと STRIDE（Shostack）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/threat-modeling-stride.md) | 外部公開や認可の設計で「何から守るか」が曖昧なとき |
| T137 | [設計に組み込む可観測性（Majors ほか）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/observability-by-design.md) | 障害の原因が「ログがなくて分からない」で終わるとき |
| T138 | [Universal Scalability Law（Gunther）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/universal-scalability-law.md) | スレッドやインスタンスを増やしたら遅くなったとき |

### 将来の変更に備える

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T139 | [★ YAGNI と投機的汎用性（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/yagni-and-speculative-generality.md) | 「将来使うかも」で抽象化が提案されたとき |
| T140 | [最終責任時点（Poppendieck）](../../codex/skills/engineering-theories/references/requirements-engineering/07-prioritization/real-options-last-responsible-moment.md) | 決めないと損失が出る時点を確認し、それまで選択肢を閉じないとき |
| T141 | [保護された変動性（Larman, GRASP）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/protected-variations.md) | 変わる箇所が分かっているとき |
| T142 | [開放閉鎖の原則（Meyer / Martin）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/open-closed-principle.md) | 拡張のたびに既存コードを書き換えているとき |
| T143 | [Expand-Contract（Parallel Change）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/expand-contract.md) | DB スキーマや API を無停止で変えるとき |
| T144 | [セマンティックバージョニング](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/semantic-versioning.md) | ライブラリや API の互換性を利用者に約束するとき |
| T145 | [フィーチャートグル（Hodgson）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/feature-toggles.md) | 未完成の変更を本番に出したいとき |
| T146 | [三度目の法則（Roberts / Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/rule-of-three.md) | 2 回目の重複で共通化の提案が出たとき |
| T147 | [犠牲的アーキテクチャ（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/sacrificial-architecture.md) | 「いずれ作り直す」と皆が思いながら誰も言わないとき |

### 選択肢を比較して決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T148 | [★ アーキテクチャの定義とトレードオフの法則（Richards & Ford）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/architecture-tradeoff-laws.md) | 「正解」を探す議論を「何を捨てるか」に変えるとき |
| T149 | [★ 品質特性シナリオ（SEI）](../../codex/skills/engineering-theories/references/requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 比較の物差しを決めるとき |
| T150 | [一方通行ドアと二方通行ドア（Bezos）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/one-way-two-way-doors.md) | 戻せる判断なら試して決め、戻せない判断だけ会議で決めるとき |
| T151 | [スパイク（XP）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/spike.md) | 情報不足で決められないとき |
| T152 | [不確実性のコーン](../../codex/skills/engineering-theories/references/requirements-engineering/01-problem-framing/cone-of-uncertainty.md) | 「今決めろ」と言われたが情報が足りないとき |
| T153 | [★ ADR（Nygard）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/adr.md) | 決めた瞬間に |
| T154 | [セットベース設計（Ward / Poppendieck）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/set-based-design.md) | 情報不足なのに 1 案に絞って進めようとしているとき |

### 設計を伝えて合意する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T155 | [★ C4 モデル（Brown）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/c4-model.md) | 図の粒度を揃えるとき |
| T156 | [★ ADR（Nygard）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/adr.md) | 判断の理由を伝えるとき |
| T157 | [デザインドキュメント（Google 式）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/design-docs.md) | コードを書く前に設計を合意したいとき |
| T158 | [RFC プロセス](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/rfc-process.md) | 影響が複数人に及ぶ変更で、非同期にコメントを集めたいとき |
| T159 | [arc42（Starke & Hruschka）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/arc42.md) | システム全体の設計文書の目次に迷ったとき |
| T160 | [第二法則「なぜ が どう より重要」](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/architecture-tradeoff-laws.md) | 文書が実装手順だけで、理由がないとき |

### 設計が守られているか維持する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T161 | [★ 適応度関数と進化的アーキテクチャ（Ford, Parsons, Kua）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/fitness-functions.md) | 守りたい制約を CI で自動検査に変えるとき |
| T162 | [★ アーキテクチャテスト（ArchUnit）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/archunit.md) | Java で依存の向き・循環・命名規則を検査するとき |
| T163 | [割れ窓理論](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/broken-windows.md) | 「ここは元から汚い」が放置の言い訳になっているとき |
| T164 | [ボーイスカウトルール](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/boy-scout-rule.md) | 大規模リファクタの時間が取れないとき |
| T165 | [依存グラフの可視化](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/dependency-graph-visualization.md) | ルール違反がどこから始まったか説明するとき |
| T166 | [アーキテクチャの侵食とドリフト（Perry & Wolf）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/architecture-erosion.md) | 設計意図と実装が離れていく理由を説明するとき |
| T167 | [Chaos Engineering と Game Day（Netflix, Rosenthal & Jones）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/chaos-engineering.md) | 入れた安定性パターンが本当に効くか確かめたいとき |

### 設計をレビューする

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T168 | [★ 結合度と凝集度（Constantine）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/coupling-and-cohesion.md) | 指摘を主観でなく名前で伝えるとき |
| T169 | [★ コードの臭い（Beck, Fowler）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/code-smells.md) | 指摘を主観でなく名前で伝えるとき |
| T170 | [GRASP（Larman）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/grasp.md) | 「この責務はどのクラスが持つべきか」を判断するとき |
| T171 | [SOLID（Martin）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/solid.md) | 指摘の根拠を原則名で示すとき |
| T172 | [実装前レビュー（デザインドキュメント / RFC）](../../codex/skills/engineering-theories/references/architecture-design/09-decision-and-documentation/design-docs.md) | 設計の問題が PR 段階で見つかって手戻りしているとき |
| T173 | [小さな変更（Small CLs）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/small-changes.md) | PR が大きすぎて設計まで目が届かないとき |
| T174 | [シンプルな設計の 4 原則（Beck）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/four-rules-of-simple-design.md) | 「良い設計」の基準を主観でなく示したいとき |
| T175 | [本質的複雑性と偶有的複雑性（Brooks）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/essential-and-accidental-complexity.md) | 「複雑すぎる」という指摘に反論が返ってくるとき |

### 障害や変更コストから設計を見直す

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T176 | [★ 非難なきポストモーテム（Google SRE, Allspaw）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/blameless-postmortem.md) | 障害の再発防止を設計課題に翻訳するとき |
| T177 | [ホットスポット分析（Tornhill）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/hotspot-analysis.md) | どこを直すと効果が大きいか、変更履歴から示すとき |
| T178 | [変更結合（Tornhill）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/temporal-coupling.md) | 別々のはずのファイルが常に同じコミットで変わっているとき |
| T179 | [技術的負債の四象限（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/technical-debt-quadrant.md) | 見直しの優先順位を付けるとき |
| T180 | [Lehman のソフトウェア進化の法則](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/lehmans-laws.md) | 見直しの時間を確保する根拠を経営側に示すとき |

[工程の一覧に戻る](#library)

<a name="basic-design"></a>

## 基本設計

画面、業務の流れ、データ、外部との取り決めを決める。 [工程の案内](../../codex/skills/engineering-theories/references/basic-design/README.md)

### 画面と操作を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T181 | [★ Nielsen の 10 ユーザビリティヒューリスティクス（Nielsen & Molich）](../../codex/skills/engineering-theories/references/basic-design/01-screen-design/nielsen-heuristics.md) | 画面レビューの指摘を主観でなく名前で伝えたいとき |
| T182 | [Norman のデザイン原則（Norman）](../../codex/skills/engineering-theories/references/basic-design/01-screen-design/norman-design-principles.md) | 「確認ダイアログを出せば防げる」という設計が繰り返されるとき |
| T183 | [★ オブジェクト指向 UI（Prater / 上野）](../../codex/skills/engineering-theories/references/basic-design/01-screen-design/object-oriented-ui.md) | メニューが「〇〇登録」「〇〇照会」の機能名で並んでいるとき |
| T184 | [フォーム設計（Wroblewski）](../../codex/skills/engineering-theories/references/basic-design/01-screen-design/form-design.md) | 入力画面の項目の並び・必須表示・エラー表示で揉めるとき |

### テーブルと ID を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T185 | [ER モデリングと 3 層スキーマ（Chen, ANSI/SPARC）](../../codex/skills/engineering-theories/references/basic-design/02-data-design/er-modeling-three-schema.md) | テーブル定義から書き始めて業務の意味が抜けているとき |
| T186 | [★ イミュータブルデータモデル（川島）](../../codex/skills/engineering-theories/references/basic-design/02-data-design/immutable-data-model.md) | 1 つのテーブルに登録・承認・出荷の日時が並んでいるとき |
| T187 | [★ サロゲートキーと ID 設計](../../codex/skills/engineering-theories/references/basic-design/02-data-design/surrogate-keys-and-id-design.md) | 業務コードを主キーにするか、連番か UUID かで迷うとき |
| T188 | [★ CRUD マトリクス（IBM BSP / Martin）](../../codex/skills/engineering-theories/references/basic-design/02-data-design/crud-matrix.md) | 機能一覧とテーブル一覧が揃った時点で |
| T189 | [正規化と意図的な非正規化](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/normalization-and-denormalization.md) | 読み取り性能のために重複を持たせるか判断するとき |

### 削除・履歴・監査を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T190 | [★ 論理削除の是非と削除設計（曽根 ほか）](../../codex/skills/engineering-theories/references/basic-design/02-data-design/soft-delete.md) | 削除フラグを追加しようとしているとき |
| T191 | [履歴と監査証跡の設計（Kimball の SCD、Fowler の Audit Log）](../../codex/skills/engineering-theories/references/basic-design/02-data-design/history-and-audit-trail.md) | 「誰がいつ何を変えたか」と「その時点の値」を両方求められたとき |
| T192 | [二時制データモデル（Snodgrass）](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/bitemporal-data-model.md) | 遡及訂正や将来日付の予約が要件のとき |

### API を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T193 | [Richardson 成熟度モデルとリソース指向設計（Richardson / Fowler）](../../codex/skills/engineering-theories/references/basic-design/03-api-design/richardson-maturity-model.md) | REST をどこまで徹底するかで議論が割れるとき |
| T194 | [API 応答の設計: Problem Details とページネーション（RFC 9457）](../../codex/skills/engineering-theories/references/basic-design/03-api-design/problem-details-and-pagination.md) | エラー形式と一覧取得の形式を決めるとき |
| T195 | [★ 契約ファースト（OpenAPI Design-First）](../../codex/skills/engineering-theories/references/basic-design/03-api-design/contract-first-openapi.md) | フロントとバックエンドが並行開発を始めるとき |
| T196 | [API 互換性のルール（Google AIP / Zalando）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/api-compatibility-rules.md) | この変更は互換か非互換かで判断が割れるとき |

### バッチと整合性を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T197 | [★ バッチ処理の設計パターン（Spring Batch / JSR 352）](../../codex/skills/engineering-theories/references/basic-design/04-batch-and-transaction/batch-processing-patterns.md) | 夜間バッチや大量データ処理を設計するとき |
| T198 | [★ トランザクション分離レベルと異常（Berenson ほか）](../../codex/skills/engineering-theories/references/basic-design/04-batch-and-transaction/transaction-isolation-levels.md) | 「READ COMMITTED で何が起きるか」をチームが言えないとき |
| T199 | [★ 金額と日時の型設計（Fowler の Money、java.time）](../../codex/skills/engineering-theories/references/basic-design/04-batch-and-transaction/money-and-datetime-types.md) | 端数処理・タイムゾーン・月末計算のバグが繰り返されるとき |
| T200 | [楽観ロックと悲観ロック](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md) | 同時更新の競合が発生したとき |

### 業務フローと権限を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T201 | [ワークフローパターン（van der Aalst ほか）](../../codex/skills/engineering-theories/references/basic-design/05-workflow-and-authorization/workflow-patterns.md) | 承認・差し戻し・並列承認・取り消しを設計するとき |
| T202 | [★ 権限モデル RBAC / ABAC / ReBAC（Ferraiolo & Kuhn, NIST, Zanzibar）](../../codex/skills/engineering-theories/references/basic-design/05-workflow-and-authorization/rbac-abac-rebac.md) | ロールで足りるか、属性や所有関係が要るかで迷うとき |
| T203 | [認証・セッション設計と OWASP ASVS](../../codex/skills/engineering-theories/references/basic-design/05-workflow-and-authorization/authentication-session-asvs.md) | 基本設計でセキュリティ項目を決める段階 |
| T204 | [脅威モデリングと STRIDE（Shostack）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/threat-modeling-stride.md) | 「何から守るか」が曖昧なとき |

### 移行を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T205 | [★ データ移行の設計（Morris）](../../codex/skills/engineering-theories/references/basic-design/06-migration/data-migration.md) | 旧システムからデータを持ち込む計画を立てるとき |
| T206 | [ストラングラーフィグ（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/strangler-fig.md) | 書き直し案が出たとき |
| T207 | [Expand-Contract（Parallel Change）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/expand-contract.md) | DB スキーマや API を無停止で変えるとき |

[工程の一覧に戻る](#library)

<a name="detailed-design"></a>

## 詳細設計

クラス、型、状態、エラーの扱いなど内部の設計を選ぶ。 [工程の案内](../../codex/skills/engineering-theories/references/detailed-design/README.md)

### クラスと責務を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T208 | [★ GoF デザインパターンの使いどころと乱用（Gamma ほか, Kerievsky）](../../codex/skills/engineering-theories/references/detailed-design/01-class-and-object/gof-patterns-usage.md) | 「ここは Factory で」とパターン名から設計が始まるとき |
| T209 | [★ 継承より合成（GoF, Bloch）](../../codex/skills/engineering-theories/references/detailed-design/01-class-and-object/composition-over-inheritance.md) | 共通処理のために基底クラスを作ろうとしているとき |
| T210 | [★ 不変オブジェクトと防御的コピー（Bloch, Goetz）](../../codex/skills/engineering-theories/references/detailed-design/01-class-and-object/immutable-objects.md) | setter だらけのクラスの状態がどこで変わったか追えないとき |
| T211 | [オブジェクト生成のパターン（Bloch）](../../codex/skills/engineering-theories/references/detailed-design/01-class-and-object/object-creation-patterns.md) | コンストラクタのオーバーロードが増え続けるとき |
| T212 | [Object Calisthenics（Bay）](../../codex/skills/engineering-theories/references/detailed-design/01-class-and-object/object-calisthenics.md) | 若手にカプセル化の感覚を身に付けさせたいとき |
| T213 | [GRASP（Larman）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/grasp.md) | 「この責務はどのクラスが持つべきか」を判断するとき |
| T214 | [結合度と凝集度（Constantine）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/coupling-and-cohesion.md) | レビューで「密結合」と言いたいとき |

### 型と状態で業務を表す

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T215 | [★ Null の扱い（Hoare, Woolf, Goetz）](../../codex/skills/engineering-theories/references/detailed-design/02-types-and-state/null-handling.md) | NullPointerException が本番で繰り返されるとき |
| T216 | [★ 代数的データ型とデータ指向プログラミング（Goetz, Wlaschin）](../../codex/skills/engineering-theories/references/detailed-design/02-types-and-state/algebraic-data-types.md) | 「取りうる状態」より多くの組合せを型が許しているとき |
| T217 | [状態機械の実装（GoF, Harel）](../../codex/skills/engineering-theories/references/detailed-design/02-types-and-state/state-machine-implementation.md) | ステータス更新の if 文が散らばり、不正遷移が起きるとき |
| T218 | [Specification パターン（Evans & Fowler）](../../codex/skills/engineering-theories/references/detailed-design/02-types-and-state/specification-pattern.md) | 業務ルールの判定が service 層の private メソッドに埋もれているとき |
| T219 | [★ 列挙型とマスタテーブルの使い分け（Bloch）](../../codex/skills/engineering-theories/references/detailed-design/02-types-and-state/enum-vs-master-table.md) | 「区分」を enum にするか DB にするかで毎回迷うとき |
| T220 | [Parse, don't validate（King）](../../codex/skills/engineering-theories/references/architecture-design/04-domain-modeling/parse-dont-validate.md) | 同じ入力検証が複数の層で繰り返されているとき |

### 関数と複雑さを抑える

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T221 | [★ Functional Core, Imperative Shell（Bernhardt）](../../codex/skills/engineering-theories/references/detailed-design/04-functions-and-complexity/functional-core-imperative-shell.md) | 判断ロジックのテストに DB とモックが大量に要るとき |
| T222 | [漏れのある抽象化の法則（Spolsky）](../../codex/skills/engineering-theories/references/detailed-design/04-functions-and-complexity/leaky-abstractions.md) | 「ORM を使えば SQL は不要」という前提で障害が起きたとき |
| T223 | [★ ルーチン設計の指針（McConnell）](../../codex/skills/engineering-theories/references/detailed-design/04-functions-and-complexity/routine-design.md) | メソッドの長さ・引数・分岐をレビューで指摘したいとき |
| T224 | [循環的複雑度と認知的複雑度（McCabe, Campbell）](../../codex/skills/engineering-theories/references/detailed-design/04-functions-and-complexity/complexity-metrics.md) | 「複雑すぎる」を数値で示したいとき |
| T225 | [★ 命名の原則（Beck, Martin, Ousterhout）](../../codex/skills/engineering-theories/references/detailed-design/04-functions-and-complexity/naming.md) | get/find/fetch の使い分けが人によって違うとき |
| T226 | [コードの臭い（Beck, Fowler）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/code-smells.md) | 指摘を主観でなく名前で伝えるとき |

### 並行処理を設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T227 | [★ スレッド安全性の 3 戦略（Goetz）](../../codex/skills/engineering-theories/references/detailed-design/03-concurrency/thread-safety-strategies.md) | 共有可変状態に synchronized を足そうとしているとき |
| T228 | [構造化並行性（Sústrik, Smith, Java 21）](../../codex/skills/engineering-theories/references/detailed-design/03-concurrency/structured-concurrency.md) | スレッドの漏れや例外の消失が起きたとき |
| T229 | [不変オブジェクトと防御的コピー（Bloch, Goetz）](../../codex/skills/engineering-theories/references/detailed-design/01-class-and-object/immutable-objects.md) | 共有されるオブジェクトが可変のとき |
| T230 | [楽観ロックと悲観ロック](../../codex/skills/engineering-theories/references/architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md) | DB 側の同時更新の競合が発生したとき |
| T231 | [トランザクション分離レベルと異常（Berenson ほか）](../../codex/skills/engineering-theories/references/basic-design/04-batch-and-transaction/transaction-isolation-levels.md) | 「READ COMMITTED で何が起きるか」をチームが言えないとき |

### 境界と変換を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T232 | [★ テスト容易性の設計（Feathers, Meszaros, Hevery）](../../codex/skills/engineering-theories/references/detailed-design/05-boundaries/testability-design.md) | テストを書くために本番コードを歪めているとき |
| T233 | [★ DTO と境界での変換（Fowler）](../../codex/skills/engineering-theories/references/detailed-design/05-boundaries/dto-and-boundary-mapping.md) | エンティティのフィールド追加で API の応答が変わったとき |
| T234 | [★ トランザクション境界の設計（Fowler, Spring）](../../codex/skills/engineering-theories/references/detailed-design/05-boundaries/transaction-boundary-design.md) | @Transactional の粒度と伝播で障害が起きたとき |
| T235 | [ヘキサゴナル / クリーンアーキテクチャ](../../codex/skills/engineering-theories/references/architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md) | ドメインロジックが厚く、外部との接点が複数あるとき |
| T236 | [例外設計とエラー処理の方針（Bloch）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/exception-design.md) | catch して握りつぶす指摘が繰り返されるとき |

[工程の一覧に戻る](#library)

<a name="implementation"></a>

## 実装

コードの書き方、統合、変更の確認と仕事の進め方を選ぶ。 [工程の案内](../../codex/skills/engineering-theories/references/implementation/README.md)

### コードを書く

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T237 | [★ テスト駆動開発（Beck）](../../codex/skills/engineering-theories/references/implementation/01-practices/tdd.md) | 「テストは後で」が常態化しているとき |
| T238 | [★ リファクタリングのカタログ（Fowler）](../../codex/skills/engineering-theories/references/implementation/01-practices/refactoring-catalog.md) | 「直したいが壊しそう」で手が止まるとき |
| T239 | [動かす・正しくする・速くする（Beck, Knuth）](../../codex/skills/engineering-theories/references/implementation/01-practices/make-it-work-right-fast.md) | 最初から性能を気にして書き始めているとき |
| T240 | [科学的デバッグ（Zeller）](../../codex/skills/engineering-theories/references/implementation/01-practices/scientific-debugging.md) | 再現しないバグに何日も費やしているとき |
| T241 | [コメントの原則（Ousterhout）](../../codex/skills/engineering-theories/references/implementation/01-practices/comments.md) | コメントが処理の言い換えか、古くて嘘になっているとき |
| T242 | [ペアプログラミングとモブプログラミング（Williams, Zuill）](../../codex/skills/engineering-theories/references/implementation/01-practices/pair-and-mob-programming.md) | 知識が一人に偏り、レビューで手戻りが多いとき |
| T243 | [ボーイスカウトルール](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/boy-scout-rule.md) | 大規模リファクタの時間が取れないとき |

### 統合する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T244 | [★ トランクベース開発（Hammant）](../../codex/skills/engineering-theories/references/implementation/02-integration/trunk-based-development.md) | 長寿ブランチのマージ地獄が繰り返されるとき |
| T245 | [★ 継続的インテグレーションの実践（Fowler）](../../codex/skills/engineering-theories/references/implementation/02-integration/continuous-integration.md) | CI ツールはあるが壊れたビルドが放置されるとき |
| T246 | [コミットの粒度とメッセージ（Conventional Commits）](../../codex/skills/engineering-theories/references/implementation/02-integration/commit-granularity.md) | 「WIP」「修正」だけのコミットが並ぶとき |
| T247 | [再現可能なビルド（Reproducible Builds）](../../codex/skills/engineering-theories/references/implementation/02-integration/reproducible-builds.md) | 「自分の PC では動く」が起きるとき |
| T248 | [★ 依存ライブラリの管理と更新方針（Dependabot, SBOM）](../../codex/skills/engineering-theories/references/implementation/02-integration/dependency-management.md) | 依存が 3 年更新されていない、脆弱性通知が放置されるとき |
| T249 | [DB マイグレーションのバージョン管理（Ambler & Sadalage, Flyway）](../../codex/skills/engineering-theories/references/implementation/02-integration/database-migration-versioning.md) | DB 変更を手で流し、環境ごとにスキーマが違うとき |
| T250 | [フィーチャートグル（Hodgson）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/feature-toggles.md) | 未完成の変更を本番に出したいとき |

### 品質の門を通す

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T251 | [★ コードレビューの手引き（Google）](../../codex/skills/engineering-theories/references/implementation/03-quality-gates/code-review-guide.md) | レビューの基準が人によって違い、待ち時間が長いとき |
| T252 | [★ コーディング規約の自動化（Checkstyle, Spotless）](../../codex/skills/engineering-theories/references/implementation/03-quality-gates/coding-standards-automation.md) | レビューがフォーマット指摘で埋まるとき |
| T253 | [静的解析の段階的導入（SpotBugs, Error Prone, SonarQube）](../../codex/skills/engineering-theories/references/implementation/03-quality-gates/static-analysis.md) | 警告が大量で誰も見ないとき |
| T254 | [完成の定義（Scrum）](../../codex/skills/engineering-theories/references/implementation/03-quality-gates/definition-of-done.md) | 「できました」の意味が人によって違うとき |
| T255 | [小さな変更（Small CLs）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/small-changes.md) | PR が大きすぎて設計まで目が届かないとき |
| T256 | [アーキテクチャテスト（ArchUnit）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/archunit.md) | 依存の向き・循環・命名規則を検査したいとき |

### 流れと人を保つ

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T257 | [★ Brooks の法則](../../codex/skills/engineering-theories/references/implementation/04-flow-and-people/brooks-law.md) | 遅延したプロジェクトに人を足す判断が出たとき |
| T258 | [相対見積もりとプランニングポーカー（Grenning, Cohn）](../../codex/skills/engineering-theories/references/implementation/04-flow-and-people/relative-estimation.md) | 見積もりが毎回外れ、時間単位で約束させられるとき |
| T259 | [★ WIP 制限と流れ効率（Anderson, Kanban）](../../codex/skills/engineering-theories/references/implementation/04-flow-and-people/wip-limits-and-flow.md) | 仕掛かりが多く、何も完成しないとき |
| T260 | [Peopleware: フローと割り込み（DeMarco & Lister）](../../codex/skills/engineering-theories/references/implementation/04-flow-and-people/peopleware-flow.md) | 会議と割り込みで集中時間がないとき |
| T261 | [認知負荷（Sweller / Team Topologies）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/cognitive-load.md) | 一人が抱える文脈が多すぎて品質が落ちているとき |
| T262 | [コードオーナーシップの 3 類型（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/01-decomposition/code-ownership.md) | 誰が直してよいかで揉めるとき |

[工程の一覧に戻る](#library)

<a name="testing-and-acceptance"></a>

## テスト・受け入れ

試験の層、ケース、境界値、非機能要件の見方を選ぶ。 [工程の案内](../../codex/skills/engineering-theories/references/testing-and-acceptance/README.md)

### テスト戦略を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T263 | [★ テストピラミッドと Test Sizes（Cohn, Google）](../../codex/skills/engineering-theories/references/testing-and-acceptance/01-strategy/test-pyramid-and-sizes.md) | 単体・統合・E2E の比率を決めるとき |
| T264 | [★ リスクベーステスト（Bach, Gerrard）](../../codex/skills/engineering-theories/references/testing-and-acceptance/01-strategy/risk-based-testing.md) | 全部はテストできない中で優先順位を付けるとき |
| T265 | [カバレッジの意味と限界（Marick）](../../codex/skills/engineering-theories/references/testing-and-acceptance/01-strategy/coverage-meaning-and-limits.md) | カバレッジ率が目標になっているとき |
| T266 | [ミューテーションテスト（DeMillo, PIT）](../../codex/skills/engineering-theories/references/testing-and-acceptance/01-strategy/mutation-testing.md) | テストは通るのにバグが出るとき |
| T267 | [受け入れテスト駆動開発（ATDD、BDD）](../../codex/skills/engineering-theories/references/requirements-engineering/09-acceptance/atdd-bdd.md) | 受け入れ基準を実装前に自動化したいとき |
| T268 | [Consumer-Driven Contracts（Robinson）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/consumer-driven-contracts.md) | 提供側の変更で利用側が壊れたことに本番で気付いたとき |
| T269 | [適応度関数（Ford ほか）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/fitness-functions.md) | 守りたい制約を CI で自動検査に変えるとき |

### テストケースを設計する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T270 | [★ 同値分割・境界値分析・デシジョンテーブル（Myers）](../../codex/skills/engineering-theories/references/testing-and-acceptance/02-design-techniques/equivalence-partitioning-boundary-values.md) | 入力の組合せからテストケースを導くとき |
| T271 | [組合せテストとペアワイズ（Kuhn, NIST）](../../codex/skills/engineering-theories/references/testing-and-acceptance/02-design-techniques/combinatorial-and-pairwise-testing.md) | パラメータの組合せが数千通りになるとき |
| T272 | [プロパティベーステスト（Claessen & Hughes）](../../codex/skills/engineering-theories/references/testing-and-acceptance/02-design-techniques/property-based-testing.md) | 例示テストでは思いつかない入力で壊れるとき |
| T273 | [テストオラクルとメタモルフィックテスト（Weyuker, Chen）](../../codex/skills/engineering-theories/references/testing-and-acceptance/02-design-techniques/test-oracles-and-metamorphic-testing.md) | 正解が分からない計算（集計、最適化、検索）をテストするとき |
| T274 | [探索的テスト（Kaner, Bach, Hendrickson）](../../codex/skills/engineering-theories/references/testing-and-acceptance/02-design-techniques/exploratory-testing.md) | スクリプト通りのテストでは見つからない欠陥が出るとき |
| T275 | [実例による仕様（Specification by Example）](../../codex/skills/engineering-theories/references/requirements-engineering/05-specification/specification-by-example.md) | 受け入れ基準を業務・開発・テストで合意するとき |

### ユニットテストを書く

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T276 | [★ 良いユニットテストの 4 本柱（Khorikov）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/four-pillars-of-good-tests.md) | テストの良し悪しを判断する基準が欲しいとき |
| T277 | [★ テストダブルの分類（Meszaros）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/test-doubles.md) | 「モック」という言葉が何でも指しているとき |
| T278 | [古典派とモック派（Fowler, Freeman & Pryce）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/classical-vs-mockist.md) | 依存を全部モックにすべきか迷うとき |
| T279 | [Arrange-Act-Assert と命名（Wake, Osherove）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/arrange-act-assert.md) | テストの構造と名前がばらばらのとき |
| T280 | [★ テストデータビルダー（Pryce, Schuh）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/test-data-builders.md) | テストデータの準備が長く、変更で全テストが壊れるとき |
| T281 | [学習用テスト（Beck, Newkirk）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/learning-tests.md) | 初めて使うライブラリの挙動を確かめたいとき |
| T282 | [承認テストとゴールデンマスター（Falco, Feathers）](../../codex/skills/engineering-theories/references/testing-and-acceptance/03-unit-tests/approval-testing.md) | 帳票や大きな出力の期待値を手で書けないとき |
| T283 | [テスト容易性の設計（Feathers, Meszaros）](../../codex/skills/engineering-theories/references/detailed-design/05-boundaries/testability-design.md) | テストを書くために本番コードを歪めているとき |

### 統合・非機能を検証しスイートを保つ

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T284 | [★ 統合テストの実行環境（Testcontainers）](../../codex/skills/engineering-theories/references/testing-and-acceptance/04-integration-and-nonfunctional/integration-test-environments.md) | インメモリ DB と本番 DB の差で障害が出たとき |
| T285 | [★ 性能テストの設計（Molyneaux, Tene）](../../codex/skills/engineering-theories/references/testing-and-acceptance/04-integration-and-nonfunctional/performance-testing.md) | 「速さ」の要件を検証する計画がないとき |
| T286 | [セキュリティテストの層（OWASP）](../../codex/skills/engineering-theories/references/testing-and-acceptance/04-integration-and-nonfunctional/security-testing-layers.md) | 診断を年 1 回の外注に頼っているとき |
| T287 | [★ フレーキーテスト（Micco, Luo）](../../codex/skills/engineering-theories/references/testing-and-acceptance/01-strategy/flaky-tests.md) | 「再実行すれば通る」が常態化しているとき |
| T288 | [ユーザー受け入れテスト（妥当性確認）](../../codex/skills/engineering-theories/references/requirements-engineering/09-acceptance/user-acceptance-testing.md) | 利用者が実際の業務で使えるか確認するとき |
| T289 | [Chaos Engineering と Game Day](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/chaos-engineering.md) | 入れた安定性パターンが本当に効くか確かめたいとき |
| T290 | [テールレイテンシ（Dean & Barroso）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/tail-latency.md) | 平均は速いのに遅い体験の苦情が来るとき |

[工程の一覧に戻る](#library)

<a name="release-and-deployment"></a>

## リリース・デプロイ

配布の流れ、切り替え、安全な公開と公開後の確認を考える。 [工程の案内](../../codex/skills/engineering-theories/references/release-and-deployment/README.md)

### パイプラインを作る

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T291 | [★ 継続的デリバリーとデプロイメントパイプライン（Humble & Farley）](../../codex/skills/engineering-theories/references/release-and-deployment/01-pipeline/continuous-delivery-pipeline.md) | リリースが手作業の儀式になっているとき |
| T292 | [★ DORA の 4 指標（Forsgren, Humble, Kim）](../../codex/skills/engineering-theories/references/release-and-deployment/01-pipeline/dora-metrics.md) | 「速く安全に」をどう測るか決めるとき |
| T293 | [小さなバッチの経済学（Reinertsen）](../../codex/skills/engineering-theories/references/release-and-deployment/01-pipeline/small-batches.md) | 「まとめてリリースした方が効率的」と言われたとき |
| T294 | [★ 成果物の不変性と昇格（Build Once, Deploy Many）](../../codex/skills/engineering-theories/references/release-and-deployment/01-pipeline/artifact-promotion.md) | 環境ごとにビルドし直しているとき |
| T295 | [Infrastructure as Code（Morris）](../../codex/skills/engineering-theories/references/release-and-deployment/01-pipeline/infrastructure-as-code.md) | 環境構築が手順書と手作業のとき |
| T296 | [GitOps（Weaveworks）](../../codex/skills/engineering-theories/references/release-and-deployment/01-pipeline/gitops.md) | 本番の状態が「誰かがいつか変えた」になっているとき |
| T297 | [トランクベース開発（Hammant）](../../codex/skills/engineering-theories/references/implementation/02-integration/trunk-based-development.md) | 長寿ブランチのマージ地獄が繰り返されるとき |

### デプロイの方式を選ぶ

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T298 | [★ デプロイとリリースの分離（Humble, Fowler）](../../codex/skills/engineering-theories/references/release-and-deployment/02-strategies/decouple-deploy-from-release.md) | 「本番に出す = 利用者に見せる」になっているとき |
| T299 | [ブルーグリーンデプロイ（Fowler, Humble）](../../codex/skills/engineering-theories/references/release-and-deployment/02-strategies/blue-green-deployment.md) | 停止なしで切り替え、即座に戻したいとき |
| T300 | [★ カナリアリリースと段階的ロールアウト（Fowler, Google SRE）](../../codex/skills/engineering-theories/references/release-and-deployment/02-strategies/canary-release.md) | 全利用者に一斉に出すのが怖いとき |
| T301 | [N-1 互換性とローリング更新](../../codex/skills/engineering-theories/references/release-and-deployment/02-strategies/n-minus-one-compatibility.md) | 新旧バージョンが同時に動く時間があるとき |
| T302 | [ロールバックとロールフォワード](../../codex/skills/engineering-theories/references/release-and-deployment/02-strategies/rollback-and-roll-forward.md) | 「戻せるから大丈夫」が前提になっているとき |
| T303 | [★ イミュータブルインフラと環境の同一性（Fowler）](../../codex/skills/engineering-theories/references/release-and-deployment/02-strategies/immutable-infrastructure.md) | サーバーに手で入って直しているとき |
| T304 | [フィーチャートグル（Hodgson）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/feature-toggles.md) | 未完成の変更を本番に出したいとき |
| T305 | [Expand-Contract（Parallel Change）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/expand-contract.md) | DB スキーマや API を無停止で変えるとき |

### リリースを統治する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T306 | [★ 変更承認プロセスの設計（ITIL vs Accelerate）](../../codex/skills/engineering-theories/references/release-and-deployment/03-governance/change-approval-process.md) | 外部承認が遅延の主因になっているとき |
| T307 | [本番投入準備レビュー（Google SRE の PRR）](../../codex/skills/engineering-theories/references/release-and-deployment/03-governance/production-readiness-review.md) | 新サービスを初めて本番に出すとき |
| T308 | [リリース頻度とリリーストレイン](../../codex/skills/engineering-theories/references/release-and-deployment/03-governance/release-cadence.md) | リリース日が毎回交渉になるとき |
| T309 | [CHANGELOG とリリースノート（Keep a Changelog）](../../codex/skills/engineering-theories/references/release-and-deployment/03-governance/changelog-and-release-notes.md) | 何が出たかを利用者や運用に伝えられないとき |
| T310 | [計画停止と無停止リリースの判断](../../codex/skills/engineering-theories/references/release-and-deployment/03-governance/planned-downtime.md) | 深夜作業が前提になっているとき |
| T311 | [セマンティックバージョニング](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/semantic-versioning.md) | ライブラリや API の互換性を利用者に約束するとき |

### 検証と保護

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T312 | [★ スモークテストとデプロイ後検証](../../codex/skills/engineering-theories/references/release-and-deployment/04-verification-and-security/post-deployment-verification.md) | デプロイ後の確認が「画面を開いてみる」だけのとき |
| T313 | [★ シークレットと設定の管理（Twelve-Factor, Vault）](../../codex/skills/engineering-theories/references/release-and-deployment/04-verification-and-security/secrets-and-configuration.md) | 秘密情報がリポジトリや設定ファイルにあるとき |
| T314 | [ソフトウェアサプライチェーンの保護（SLSA, SBOM, Sigstore）](../../codex/skills/engineering-theories/references/release-and-deployment/04-verification-and-security/supply-chain-security.md) | 「何が入っているか」を出せないとき |
| T315 | [データ移行の設計（Morris）](../../codex/skills/engineering-theories/references/basic-design/06-migration/data-migration.md) | 旧システムからデータを持ち込む計画を立てるとき |
| T316 | [Twelve-Factor App](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/twelve-factor-app.md) | クラウドやコンテナで動かす前提が決まったとき |

[工程の一覧に戻る](#library)

<a name="operations-and-maintenance"></a>

## 運用・保守

信頼性の目標、障害対応、繰り返し作業、容量を考える。 [工程の案内](../../codex/skills/engineering-theories/references/operations-and-maintenance/README.md)

### 信頼性の目標を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T317 | [★ SLI / SLO とエラーバジェット（Google SRE）](../../codex/skills/engineering-theories/references/operations-and-maintenance/01-reliability-targets/slo-and-error-budget.md) | 可用性目標と機能開発のバランスを決めるとき |
| T318 | [★ 4 つのゴールデンシグナルと RED / USE（SRE, Wilkie, Gregg）](../../codex/skills/engineering-theories/references/operations-and-maintenance/01-reliability-targets/golden-signals-and-red-use.md) | 何を監視すべきか決めるとき |
| T319 | [★ アラート設計の哲学（Ewaschuk）](../../codex/skills/engineering-theories/references/operations-and-maintenance/01-reliability-targets/alerting-philosophy.md) | アラートが多すぎて無視されるとき |
| T320 | [ヘルスチェックと graceful shutdown](../../codex/skills/engineering-theories/references/operations-and-maintenance/01-reliability-targets/health-checks-and-graceful-shutdown.md) | デプロイや再起動のたびにエラーが出るとき |
| T321 | [設計に組み込む可観測性（Majors ほか）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/observability-by-design.md) | 障害の原因が「ログがなくて分からない」で終わるとき |
| T322 | [テールレイテンシ（Dean & Barroso）](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/tail-latency.md) | 平均は速いのに遅い体験の苦情が来るとき |

### インシデントに対応する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T323 | [★ インシデント管理と指揮系統（SRE, ICS）](../../codex/skills/engineering-theories/references/operations-and-maintenance/02-incidents/incident-management.md) | 障害対応が場当たりで、全員が同じ画面を見ているとき |
| T324 | [★ オンコールの設計（SRE）](../../codex/skills/engineering-theories/references/operations-and-maintenance/02-incidents/on-call-design.md) | 深夜対応が特定の人に集中しているとき |
| T325 | [★ 複雑システムはなぜ失敗するか（Cook）と Safety-II（Hollnagel）](../../codex/skills/engineering-theories/references/operations-and-maintenance/02-incidents/how-complex-systems-fail.md) | 原因が「人為ミス」「注意不足」で終わるとき |
| T326 | [変更起因の障害と凍結期間の是非](../../codex/skills/engineering-theories/references/operations-and-maintenance/02-incidents/change-related-outages.md) | 「リリースを減らせば障害が減る」と言われたとき |
| T327 | [非難なきポストモーテム（Google SRE, Allspaw）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/blameless-postmortem.md) | 障害の再発防止を設計課題に翻訳するとき |
| T328 | [Chaos Engineering と Game Day](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/chaos-engineering.md) | 障害対応を訓練したいとき |

### 定常運用を軽くする

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T329 | [★ Toil の削減とランブック（SRE）](../../codex/skills/engineering-theories/references/operations-and-maintenance/03-toil-and-runbooks/toil-and-runbooks.md) | 手作業の繰り返しが運用時間の半分を超えるとき |
| T330 | [運用サポートの階層とエスカレーション（ITIL）](../../codex/skills/engineering-theories/references/operations-and-maintenance/03-toil-and-runbooks/support-tiers-and-escalation.md) | 問い合わせが開発者に直接来るとき |
| T331 | [問題管理と既知エラー（ITIL）](../../codex/skills/engineering-theories/references/operations-and-maintenance/03-toil-and-runbooks/problem-management-known-errors.md) | 同じ障害が繰り返され、毎回調べ直しているとき |
| T332 | [パッチ管理と脆弱性対応（NIST）](../../codex/skills/engineering-theories/references/operations-and-maintenance/03-toil-and-runbooks/patch-management.md) | 脆弱性通知への対応が担当者任せのとき |
| T333 | [バッチ処理の設計パターン（Spring Batch）](../../codex/skills/engineering-theories/references/basic-design/04-batch-and-transaction/batch-processing-patterns.md) | 夜間バッチの再実行が手作業のとき |

### 容量と継続性を確保する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T334 | [★ 容量計画（Allspaw, SRE）](../../codex/skills/engineering-theories/references/operations-and-maintenance/04-capacity-and-continuity/capacity-planning.md) | 繁忙期に毎年落ちるとき |
| T335 | [★ バックアップとリストア、RPO / RTO](../../codex/skills/engineering-theories/references/operations-and-maintenance/04-capacity-and-continuity/backup-and-restore-rpo-rto.md) | バックアップを戻したことがないとき |
| T336 | [ディザスタリカバリと BCP 演習](../../codex/skills/engineering-theories/references/operations-and-maintenance/04-capacity-and-continuity/disaster-recovery.md) | DR が計画書だけで演習していないとき |
| T337 | [データ・ログの保持期間とライフサイクル](../../codex/skills/engineering-theories/references/operations-and-maintenance/04-capacity-and-continuity/data-retention-lifecycle.md) | 保持期間が決まらず容量が増え続けるとき |
| T338 | [クラウドコストの運用（FinOps）](../../codex/skills/engineering-theories/references/operations-and-maintenance/04-capacity-and-continuity/finops.md) | クラウド費用が把握されず増え続けるとき |
| T339 | [冗長性と単一障害点](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/redundancy-and-spof.md) | 可用性目標が決まったとき |
| T340 | [リトルの法則と待ち行列理論](../../codex/skills/engineering-theories/references/architecture-design/07-quality-attributes/littles-law-and-queueing.md) | プールやキューの大きさを決めるとき |

### 保守を経営する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T341 | [★ 保守の 4 分類（Lientz & Swanson, ISO 14764）](../../codex/skills/engineering-theories/references/operations-and-maintenance/05-maintenance/maintenance-taxonomy.md) | 保守の内訳を説明したいとき |
| T342 | [保守の経済学（Glass）](../../codex/skills/engineering-theories/references/operations-and-maintenance/05-maintenance/maintenance-economics.md) | 保守予算を経営側に説明するとき |
| T343 | [★ You build it, you run it（Vogels）](../../codex/skills/engineering-theories/references/operations-and-maintenance/05-maintenance/you-build-it-you-run-it.md) | 開発と運用が分かれて責任が曖昧なとき |
| T344 | [Lehman のソフトウェア進化の法則](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/lehmans-laws.md) | 「一度直せば終わり」の前提で予算が組まれているとき |
| T345 | [技術的負債の四象限（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/technical-debt-quadrant.md) | 見直しの優先順位を付けるとき |

[工程の一覧に戻る](#library)

<a name="evolution"></a>

## 進化と廃止

古い構成の更新、技術的負債、互換性、機能の廃止を考える。 [工程の案内](../../codex/skills/engineering-theories/references/evolution/README.md)

### 設計を進化させる方針を決める

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T346 | [★ 進化的設計と計画的設計（Fowler）](../../codex/skills/engineering-theories/references/evolution/01-evolutionary-design/evolutionary-vs-planned-design.md) | 事前設計の量で意見が割れるとき |
| T347 | [★ ソフトウェアの老化（Parnas）](../../codex/skills/engineering-theories/references/evolution/01-evolutionary-design/software-aging.md) | 「触っていないのに劣化した」と感じるとき |
| T348 | [★ 退屈な技術を選ぶ（McKinley）](../../codex/skills/engineering-theories/references/evolution/01-evolutionary-design/choose-boring-technology.md) | 新技術の採用で揉めるとき |
| T349 | [Technology Radar（Thoughtworks）](../../codex/skills/engineering-theories/references/evolution/01-evolutionary-design/technology-radar.md) | 技術選定の基準をチームで共有したいとき |
| T350 | [Lehman のソフトウェア進化の法則](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/lehmans-laws.md) | 「一度直せば終わり」の前提で予算が組まれているとき |
| T351 | [犠牲的アーキテクチャ（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/sacrificial-architecture.md) | 「いずれ作り直す」と皆が思いながら誰も言わないとき |
| T352 | [適応度関数（Ford ほか）](../../codex/skills/engineering-theories/references/architecture-design/10-governance-and-review/fitness-functions.md) | 守りたい制約を CI で自動検査に変えるとき |

### レガシーを近代化する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T353 | [★ 近代化の 7R（Gartner, AWS）](../../codex/skills/engineering-theories/references/evolution/02-legacy-modernization/modernization-7r.md) | 「書き直すか残すか」の二択で止まっているとき |
| T354 | [★ レガシー置換のパターン（Cartwright, Horn, Lewis）](../../codex/skills/engineering-theories/references/evolution/02-legacy-modernization/legacy-displacement-patterns.md) | 段階的に置き換える具体的な手順が欲しいとき |
| T355 | [ソフトウェア考古学とアーキテクチャ復元（Hunt & Thomas, Chikofsky）](../../codex/skills/engineering-theories/references/evolution/02-legacy-modernization/software-archaeology.md) | 仕様書がなくコードの意図が分からないとき |
| T356 | [システムの廃止と退役（ISO 12207）](../../codex/skills/engineering-theories/references/evolution/02-legacy-modernization/system-decommissioning.md) | 使われていないシステムを止められないとき |
| T357 | [内部プラットフォームの進化（Skelton & Pais, Bottcher）](../../codex/skills/engineering-theories/references/evolution/02-legacy-modernization/internal-platform-evolution.md) | 共通基盤を作るべきか迷うとき |
| T358 | [ストラングラーフィグ（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/strangler-fig.md) | 書き直し案が出たとき |
| T359 | [ミカド法（Ellnestam & Brolund）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/mikado-method.md) | 大きな変更を始めたら壊れる箇所が連鎖して止まらないとき |

### 負債と保守性を経営する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T360 | [★ 技術的負債の台帳と計測（Kruchten, Nord, Ozkaya）](../../codex/skills/engineering-theories/references/evolution/03-debt-and-maintainability/technical-debt-ledger.md) | 負債を経営側に説明したいとき |
| T361 | [負債の経済的影響の実証（Tornhill & Borg）](../../codex/skills/engineering-theories/references/evolution/03-debt-and-maintainability/code-red-debt-evidence.md) | 「品質は主観」と言われたとき |
| T362 | [保守性の計測（SIG モデル, Maintainability Index）](../../codex/skills/engineering-theories/references/evolution/03-debt-and-maintainability/maintainability-measurement.md) | 保守性を数値で追いたいとき |
| T363 | [★ 知識マップとトラックファクター（Tornhill）](../../codex/skills/engineering-theories/references/evolution/03-debt-and-maintainability/knowledge-maps-and-truck-factor.md) | 特定の人しか触れないコードがあるとき |
| T364 | [変更影響分析（Bohner & Arnold）](../../codex/skills/engineering-theories/references/evolution/03-debt-and-maintainability/change-impact-analysis.md) | 変更の影響範囲が読めず障害が出るとき |
| T365 | [★ 改善時間の確保モデル（Beck, Fowler）](../../codex/skills/engineering-theories/references/evolution/03-debt-and-maintainability/improvement-time-allocation.md) | 改善の時間が取れないとき |
| T366 | [技術的負債の四象限（Fowler）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/technical-debt-quadrant.md) | 見直しの優先順位を付けるとき |
| T367 | [ホットスポット分析（Tornhill）](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/hotspot-analysis.md) | どこを直すと効果が大きいか示すとき |

### 互換性と廃止を管理する

| 番号 | 記事 | いつ使うか |
| --- | --- | --- |
| T368 | [★ 機能と API の廃止設計（Google, RFC 8594）](../../codex/skills/engineering-theories/references/evolution/04-compatibility-and-deprecation/deprecation-policy.md) | 古い API や機能を消せないとき |
| T369 | [★ ランタイムと依存の EOL 管理](../../codex/skills/engineering-theories/references/evolution/04-compatibility-and-deprecation/runtime-and-dependency-eol.md) | Java や フレームワークの更新が止まっているとき |
| T370 | [スキーマ進化と互換性（Kleppmann）](../../codex/skills/engineering-theories/references/evolution/04-compatibility-and-deprecation/schema-evolution.md) | メッセージや保存形式を変えたいとき |
| T371 | [API バージョニング戦略（Stripe, Zalando）](../../codex/skills/engineering-theories/references/evolution/04-compatibility-and-deprecation/api-versioning-strategies.md) | 非互換な変更をどう出すか決めるとき |
| T372 | [ドキュメントの腐敗と Docs as Code](../../codex/skills/engineering-theories/references/evolution/04-compatibility-and-deprecation/documentation-rot.md) | ドキュメントが実装と違うとき |
| T373 | [セマンティックバージョニング](../../codex/skills/engineering-theories/references/architecture-design/08-change-and-evolution/semantic-versioning.md) | ライブラリや API の互換性を利用者に約束するとき |
| T374 | [API 互換性のルール（Google AIP / Zalando）](../../codex/skills/engineering-theories/references/architecture-design/03-interface-design/api-compatibility-rules.md) | この変更は互換か非互換かで判断が割れるとき |

[工程の一覧に戻る](#library)

<a name="okf"></a>

## 別資料　知識文書の書式 OKF

同梱の Open Knowledge Format 0.2 が定める文書の構成です。ハーネスがすべての理論記事にこの書式を義務づけているわけではありません。

| 項目 | どう読むか |
| --- | --- |
| [第 1〜3 節](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 人とプログラムが知識を共有できるフォルダーを想定。文書、作成側、読み手の役割と用語を定義する。`index.md` と `log.md` は予約名。 |
| [第 4 節](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 概念文書は UTF-8 の Markdown。冒頭の YAML に空でない `type` が必須。`title`、`description`、`resource`、`tags` は表示名、説明、対象の URI、分類を示す。 |
| [第 5 節　根拠](../../codex/skills/engineering-theories/references/okf/SPEC.md) | `sources` は出所。`author`、`usage_count`、`usage_window`、`last_modified` で著者、利用回数と期間、更新時刻を示す。信用度を単一の点数で断定しない。 |
| [作成と確認](../../codex/skills/engineering-theories/references/okf/SPEC.md) | `generated` は誰がいつ作ったか。`verified` は誰がいつ確認したか。未確認、機械確認、人の確認を区別。信頼の目安でありアクセス許可とは別。 |
| [状態と鮮度](../../codex/skills/engineering-theories/references/okf/SPEC.md) | `status` は下書き、安定、廃止予定を示し、省略時は安定。`stale_after` の指定時刻以降は古い情報として扱う。 |
| [第 6〜9 節](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 文書間リンク、URL・ルート基準・相対パス、作成主体の識別、一覧と更新履歴を定める。`human:` が人、`process:` が自動処理。 |

このガイドの工程別索引はこのハーネスが持つ `INDEX.md` に基づきます。同梱の OKF 仕様で説明される予約名や書式と区別してください。

**原文**　[`SPEC.md`](../../codex/skills/engineering-theories/references/okf/SPEC.md) · [`LICENSE.md`](../../codex/skills/engineering-theories/references/okf/LICENSE.md)

<a name="okf2"></a>

## 別資料　計算結果の確かめ方

OKF の後半は「計算方法の定義が正しいか」と「今回その方式で実行したか」を別々に扱います。

| 項目 | どう読むか |
| --- | --- |
| [第 10 節　計算の定義](../../codex/skills/engineering-theories/references/okf/SPEC.md) | `Attested Computation` は確認可能な計算を一つの概念として記述。`runtime` が実行方法を決め、`parameters` に名前、型、必須かどうかを置く。 |
| [計算と実行役](../../codex/skills/engineering-theories/references/okf/SPEC.md) | `computation` に本体の場所を示すか、本文の専用コード欄を使う。`executor` が実行手順、`receipt` が実行時に返す証拠の項目。 |
| [判定役](../../codex/skills/engineering-theories/references/okf/SPEC.md) | `attester` は証拠から所定の方式で実行されたかを確認する処理。定義そのものの `verified` と、個々の実行に対する判定は別。 |
| [第 11 節　適合](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 予約名以外の文書は読める YAML と型が必要。未知の項目・型、切れたリンク、任意の項目や一覧の欠落だけでは拒まない。 |
| [第 12〜13 節](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 版の付け方と旧版との差。`timestamp` から `generated.at` へ、本文の出典一覧から `sources` へ移行。信頼性、鮮度、計算などの項目を追加。 |
| [付録と利用条件](../../codex/skills/engineering-theories/references/okf/SPEC.md) | 損益計算書の例で旧版と新版の記述を比較。`okf/LICENSE.md` に同梱された Apache License 2.0 の原文も参照できる。 |

この形式は別資料です。たとえば Stop の `verification` はハーネス固有の記録で、OKF の計算証明を自動的に作る機能ではありません。

**原文**　[`SPEC.md`](../../codex/skills/engineering-theories/references/okf/SPEC.md) · [`LICENSE.md`](../../codex/skills/engineering-theories/references/okf/LICENSE.md)

---

[← 関数から実装を探す](implementation.md) · [目次](README.md) · [英日用語集 →](glossary.md)
