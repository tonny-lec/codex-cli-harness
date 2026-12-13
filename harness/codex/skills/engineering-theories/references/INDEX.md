# 理論リファレンス索引（INDEX）

SDLC 全工程（要求工学・アーキテクチャ・基本設計・詳細設計・実装・テスト・リリース・運用・進化）の理論集の軽量索引。AI エージェントは本文全体ではなく、この索引で場面を特定し、SKILL.md の手順に従い該当理論をすべて列挙して件数に応じて読むこと。

形式: `- 理論名 | いつ使うか | パス`（パスは ~/.codex/skills/engineering-theories/references/ からの相対）。★ は Java・8 人チーム・テックリード機能が空白という前提で先に押さえる価値が高いもの。

生成方法: 両 README の場面表から自動生成する。`python3 ~/.codex/skills/engineering-theories/references/tools/build_index.py` を実行する（README を直したら再実行）。

詳細な場面表は各理論集の README（`requirements-engineering/`、`architecture-design/`、`basic-design/`、`detailed-design/`、`implementation/`、`testing-and-acceptance/`、`release-and-deployment/`、`operations-and-maintenance/`、`evolution/`）にある。


## 要求工学（上流: 何を作るか）


### 場面 1: 問題の性質を見極める（企画・着手前）

- 厄介な問題（Rittel & Webber） | 問題定義自体が合意できないとき | `requirements-engineering/01-problem-framing/wicked-problems.md`
- Cynefin フレームワーク（Snowden） | 手法を選ぶ前に、問題が明確・煩雑・複雑・混沌のどれか判定するとき | `requirements-engineering/01-problem-framing/cynefin-framework.md`
- 問題フレーム（Jackson） | 対象が制御系・情報系・変換系など、どの型かを見定めるとき | `requirements-engineering/01-problem-framing/problem-frames.md`
- 要求の 3 階層（Wiegers） | 「売上を上げたい」と「検索が欲しい」が同じ会議で並ぶとき | `requirements-engineering/01-problem-framing/three-levels-of-requirements.md`
- インパクトマッピング（Adzic） | 目標はあるが、何を作れば達成できるか見えないとき | `requirements-engineering/01-problem-framing/impact-mapping.md`
- ジョブ理論（Jobs To Be Done） | 「〇〇機能が欲しい」という要望が最初から来ているとき | `requirements-engineering/01-problem-framing/jobs-to-be-done.md`
- 不確実性のコーン | 着手前に「いつまでにいくらで」と聞かれたとき | `requirements-engineering/01-problem-framing/cone-of-uncertainty.md`

### 場面 2: 誰に聞くかを決める

- ステークホルダー分析（影響力×関心度） | 関係者が多く、全員には聞けないとき | `requirements-engineering/02-stakeholders/stakeholder-analysis.md`
- オニオンモデル（Alexander） | 直接の利用者以外（運用・監査・規制当局）を見落としがちなとき | `requirements-engineering/02-stakeholders/onion-model.md`
- ペルソナ | 利用者層が広く、「ユーザー」という言葉が指す人がぶれるとき | `requirements-engineering/02-stakeholders/personas.md`

### 場面 3: 要求を引き出す

- 文脈的探究・エスノグラフィ | 利用者が自分の作業を説明できない、現場に暗黙知が多いとき | `requirements-engineering/03-elicitation/contextual-inquiry.md`
- 狩野モデル | 要望リストが「言われたこと」だけで構成されているとき | `requirements-engineering/03-elicitation/kano-model.md`
- FURPS+、ISO/IEC 25010 | 非機能要求を体系的に聞き出すとき | `requirements-engineering/03-elicitation/furps-iso25010.md`
- ゴール指向要求分析（KAOS、i*） | 要求が複数層の目的にまたがり、互いに矛盾するとき | `requirements-engineering/03-elicitation/goal-oriented-requirements.md`
- イベントストーミング | 業務フローが複雑で、部門ごとに理解が違うとき | `requirements-engineering/03-elicitation/event-storming.md`
- ユーザーストーリーマッピング（Patton） | ストーリーが山積みで全体像が見えないとき | `requirements-engineering/03-elicitation/user-story-mapping.md`
- なぜなぜ分析（5 Whys） | 要望が「現行の不便を直して」の形で来るとき | `requirements-engineering/03-elicitation/five-whys.md`

### 場面 4: 要求を構造化・分析する

- ユビキタス言語と用語集（Evans） | 業務側と開発側で用語の意味がずれるとき | `requirements-engineering/04-analysis/ubiquitous-language.md`
- 境界づけられたコンテキスト | 部門ごとに「顧客」「注文」の定義が違うとき | `requirements-engineering/04-analysis/bounded-context.md`
- 品質特性シナリオ（SEI） | 「速くしてほしい」「安全にしてほしい」を測定可能にするとき | `requirements-engineering/04-analysis/quality-attribute-scenarios.md`
- 状態遷移モデル、データフロー図 | 業務対象のライフサイクルや処理の流れが複雑なとき | `requirements-engineering/04-analysis/state-transition-and-dataflow.md`
- ソフトゴールとトレードオフ分析（i*） | セキュリティと使いやすさのように要求が対立するとき | `requirements-engineering/04-analysis/softgoal-tradeoff-analysis.md`

### 場面 5: 要求を書く（仕様化）

- ユースケース（Cockburn） | 相互作用が多く、例外系を網羅したいとき | `requirements-engineering/05-specification/use-cases.md`
- ユーザーストーリーと INVEST | アジャイルで反復ごとに要求を細かく届けるとき | `requirements-engineering/05-specification/user-stories-invest.md`
- EARS 記法 | 自然言語の要求文が曖昧で、レビューで揉めるとき | `requirements-engineering/05-specification/ears-notation.md`
- 実例による仕様（Specification by Example、Gherkin） | 受け入れ基準を業務・開発・テストで合意するとき | `requirements-engineering/05-specification/specification-by-example.md`
- 契約による設計 | API やモジュール間インタフェースを規定するとき | `requirements-engineering/05-specification/design-by-contract.md`
- 形式仕様（Alloy、TLA+、Z） | 安全性・並行性・整合性が致命的で、テストでは足りないとき | `requirements-engineering/05-specification/formal-specification.md`
- 要求の品質特性（ISO/IEC 29148） | 書いた要求文をレビューするとき | `requirements-engineering/05-specification/iso-29148-requirements-quality.md`
- 前提と制約の明示 | 「言わなくても分かるだろう」が事故になるとき | `requirements-engineering/05-specification/assumptions-and-constraints.md`

### 場面 6: 要求を検証し合意する

- 検証と妥当性確認の区別（Boehm） | レビューの目的を設定するとき | `requirements-engineering/06-validation/verification-and-validation.md`
- プロトタイピング（使い捨て型・進化型） | 利用者が文書を読んでも想像できないとき | `requirements-engineering/06-validation/prototyping.md`
- インスペクション（Fagan） | 要求欠陥を組織的に減らしたいとき | `requirements-engineering/06-validation/fagan-inspection.md`
- 観点別リーディング（Perspective-Based Reading） | レビューアが同じ箇所ばかり見て抜けが残るとき | `requirements-engineering/06-validation/perspective-based-reading.md`
- 変更コストの曲線 | レビューやプロトタイプに時間を割く合意を取るとき | `requirements-engineering/06-validation/cost-of-change-curve.md`

### 場面 7: 優先順位とスコープを決める

- MoSCoW | リリース単位で落とせる要求を決めるとき | `requirements-engineering/07-prioritization/moscow.md`
- WSJF と遅延コスト | 順序が収益や機会損失に直結するとき | `requirements-engineering/07-prioritization/wsjf-cost-of-delay.md`
- 狩野モデル（再利用） | 当たり前品質を削ろうとしているとき | `requirements-engineering/03-elicitation/kano-model.md`
- 機能を買う（Buy a Feature） | 関係者が対立して順位が決まらないとき | `requirements-engineering/07-prioritization/buy-a-feature.md`
- リアルオプションと最終責任時点 | 今決められない要求を無理に決めようとしているとき | `requirements-engineering/07-prioritization/real-options-last-responsible-moment.md`

### 場面 8: 要求を管理する

- トレーサビリティ | 変更影響やテスト漏れを追いたいとき | `requirements-engineering/08-management/traceability.md`
- ベースラインと変更管理委員会 | 変更が非公式に入り込むとき | `requirements-engineering/08-management/baseline-and-change-control.md`
- 要求ボラティリティの計測 | 変更の多さを感覚で議論しているとき | `requirements-engineering/08-management/requirements-volatility.md`
- 要求クリープの分析（Wiegers） | 小さな追加が積み重なって納期を圧迫するとき | `requirements-engineering/08-management/requirements-creep.md`

### 場面 9: 実現し受け入れる

- 受け入れテスト駆動開発（ATDD、BDD） | 受け入れ基準を実装前に自動化したいとき | `requirements-engineering/09-acceptance/atdd-bdd.md`
- ユーザー受け入れテスト（妥当性確認） | 利用者が実際の業務で使えるか確認するとき | `requirements-engineering/09-acceptance/user-acceptance-testing.md`
- 仮説検証ループ（Build-Measure-Learn） | 要求が仮説の域を出ず、市場で試すしかないとき | `requirements-engineering/09-acceptance/build-measure-learn.md`

## アーキテクチャ・設計（中流: どう作るか）


### 場面 1: 新規システムの形を決める

- ★ Monolith First とモジュラーモノリス（Fowler） | 分散にするか迷った時点で | `architecture-design/08-change-and-evolution/monolith-first-modular-monolith.md`
- Gall の法則 | 「新基盤を完成させてから載せ替える」計画が出たとき | `architecture-design/08-change-and-evolution/galls-law.md`
- ★ アーキテクチャ特性の上位 3 つ（Richards & Ford） | 性能・保守性・可用性など全部を満たそうとしているとき | `architecture-design/07-quality-attributes/top-three-architecture-characteristics.md`
- 品質特性シナリオ（SEI） | 選んだ 3 つを「測れる文」に変えるとき | `requirements-engineering/04-analysis/quality-attribute-scenarios.md`
- Twelve-Factor App | クラウドやコンテナで動かす前提が決まったとき | `architecture-design/08-change-and-evolution/twelve-factor-app.md`
- 一方通行ドアと二方通行ドア（Bezos） | 言語・DB・公開 API 形式など「戻せない判断」を洗い出すとき | `architecture-design/09-decision-and-documentation/one-way-two-way-doors.md`
- アーキテクチャスタイルの分類（Richards & Ford） | 「モノリスかマイクロサービスか」の二択で議論が止まっているとき | `architecture-design/01-decomposition/architecture-styles.md`
- リスク駆動モデル / Just Enough Architecture（Fairbanks） | 事前設計にどれだけ時間をかけるかを決めるとき | `architecture-design/09-decision-and-documentation/risk-driven-architecture.md`
- コア・支援・汎用サブドメイン（Evans） | 自作する場所と買う場所を分けるとき | `architecture-design/04-domain-modeling/core-supporting-generic-subdomains.md`

### 場面 2: 既存システムの改修方針を決める

- ★ ストラングラーフィグ（Fowler） | 書き直し案が出たとき | `architecture-design/08-change-and-evolution/strangler-fig.md`
- ★ 縫い目と特性テスト（Feathers） | テストのないコードに手を入れる前 | `architecture-design/08-change-and-evolution/seams-and-characterization-tests.md`
- 腐敗防止層（Evans） | 旧システムの歪んだモデルが新側に染み出しそうなとき | `architecture-design/04-domain-modeling/anti-corruption-layer.md`
- 技術的負債の比喩と四象限（Cunningham, Fowler） | 「負債返済」の優先順位を付けるとき | `architecture-design/08-change-and-evolution/technical-debt-quadrant.md`
- Lehman のソフトウェア進化の法則 | 「一度直せば終わり」の前提で予算が組まれているとき | `architecture-design/08-change-and-evolution/lehmans-laws.md`
- ホットスポット分析（Tornhill） | どこから直すか決めるとき | `architecture-design/08-change-and-evolution/hotspot-analysis.md`
- 第二システム効果（Brooks） | 書き直し案に「今度こそ全部入れる」機能が並んでいるとき | `architecture-design/08-change-and-evolution/second-system-effect.md`
- Branch by Abstraction（Fowler） | 大きな置き換えを長期ブランチでやろうとしているとき | `architecture-design/08-change-and-evolution/branch-by-abstraction.md`
- ミカド法（Ellnestam & Brolund） | 大きな変更を始めたら壊れる箇所が連鎖して止まらないとき | `architecture-design/08-change-and-evolution/mikado-method.md`

### 場面 3: 分割線を決める

- ★ 情報隠蔽（Parnas） | 切る単位を決めるとき | `architecture-design/01-decomposition/information-hiding.md`
- ★ 共通閉鎖の原則（Martin） | 「同じ理由で変わるものが散らばっている」と気付いたとき | `architecture-design/01-decomposition/common-closure-principle.md`
- 変動性ベース分解（Löwy） | 業務のどの部分が将来変わりやすいかを軸に分解を検討するとき | `architecture-design/01-decomposition/volatility-based-decomposition.md`
- ★ 境界づけられたコンテキスト（Evans） | 同じ言葉の意味が部門で違うとき | `requirements-engineering/04-analysis/bounded-context.md`
- イベントストーミング（Brandolini） | 境界の候補が見えないとき | `requirements-engineering/03-elicitation/event-storming.md`
- 深いモジュール（Ousterhout） | 切った結果、薄いクラスが大量にできてしまったとき | `architecture-design/01-decomposition/deep-modules.md`
- アーキテクチャ量子と分散モノリス（Ford） | 引いた境界が本当に独立しているか確かめたいとき | `architecture-design/01-decomposition/architecture-quantum.md`
- コンテキストマップ（Evans / Vernon） | 境界の間をどう繋ぐかを決めるとき | `architecture-design/04-domain-modeling/context-map.md`
- サービス粒度の分解因子と統合因子（Ford ほか） | 切りすぎか、くっつけすぎかで揉めているとき | `architecture-design/01-decomposition/service-granularity.md`

### 場面 4: チーム構造と設計を揃える

- ★ コンウェイの法則と逆コンウェイ戦略 | モジュール境界を決めるとき | `architecture-design/01-decomposition/conways-law.md`
- Team Topologies（Skelton & Pais） | 8 人の中で「共通基盤担当」と「機能担当」を分けるか判断するとき | `architecture-design/01-decomposition/team-topologies.md`
- ★ 認知負荷（Sweller / Team Topologies） | 一人が抱える文脈が多すぎて品質が落ちているとき | `architecture-design/01-decomposition/cognitive-load.md`
- コードオーナーシップの 3 類型（Fowler） | 強い所有・弱い所有・集団所有のどれにするか決めるとき | `architecture-design/01-decomposition/code-ownership.md`

### 場面 5: 層と依存の向きを決める

- ★ 依存関係逆転の原則（Martin） | 上位方針が下位の実装を import しているとき | `architecture-design/02-layers-and-dependencies/dependency-inversion-principle.md`
- 安定依存・安定抽象の原則（Martin） | パッケージ間の依存の向きを決めるとき | `architecture-design/02-layers-and-dependencies/stable-dependencies-and-abstractions.md`
- ★ ヘキサゴナル / クリーンアーキテクチャ | ドメインロジックが厚く、外部との接点が複数あるとき | `architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md`
- 厳格な層と緩やかな層（Buschmann, POSA） | 「層を飛ばして呼んでよいか」で揉めたとき | `architecture-design/02-layers-and-dependencies/strict-and-relaxed-layering.md`
- 関心の分離（Dijkstra） | ログ・トランザクション・認可が各所に散っているとき | `architecture-design/02-layers-and-dependencies/separation-of-concerns.md`
- Transaction Script と Domain Model（Fowler, PoEAA） | ロジックが薄い部分にまでヘキサゴナルを適用しようとしているとき | `architecture-design/02-layers-and-dependencies/transaction-script-vs-domain-model.md`
- 非循環依存の原則と再利用・リリース等価の原則（Martin） | パッケージ間に循環依存が見つかったとき | `architecture-design/02-layers-and-dependencies/acyclic-dependencies-and-reuse-release.md`
- Vertical Slice Architecture（Bogard） | 一つの機能を触るのに全層のファイルを開いているとき | `architecture-design/02-layers-and-dependencies/vertical-slice-architecture.md`
- PoEAA のパターン（Fowler） | Spring の @Service・Repository・EntityManager が何の役割かを説明したいとき | `architecture-design/02-layers-and-dependencies/poeaa-patterns.md`
- 依存性注入と IoC コンテナ（Fowler） | コンストラクタの引数が増え続ける、循環依存の警告が出るとき | `architecture-design/02-layers-and-dependencies/dependency-injection.md`

### 場面 6: クラス・メソッドのインターフェースを設計する

- ★ 結合度と凝集度（Constantine） | レビューで「密結合」と言いたいとき | `architecture-design/03-interface-design/coupling-and-cohesion.md`
- ★ 深いモジュール（Ousterhout） | インターフェースが広く実装が薄いクラスを見つけたとき | `architecture-design/01-decomposition/deep-modules.md`
- Tell, Don't Ask | 呼び出し側が状態を取り出して判断しているとき | `architecture-design/03-interface-design/tell-dont-ask.md`
- デメテルの法則 | `a.getB().getC().doX()` の連鎖があるとき | `architecture-design/03-interface-design/law-of-demeter.md`
- コマンド・クエリ分離（Meyer） | 値を返すメソッドが副作用も持っているとき | `architecture-design/03-interface-design/command-query-separation.md`
- 契約による設計（Meyer） | 事前条件・事後条件が暗黙で、呼び出し側と食い違うバグが出るとき | `requirements-engineering/05-specification/design-by-contract.md`
- インターフェース分離の原則（Martin） | 実装クラスが使わないメソッドを強制されているとき | `architecture-design/03-interface-design/interface-segregation-principle.md`
- 最小驚きの原則 | 名前から想像する挙動と実装が違うと指摘されたとき | `architecture-design/03-interface-design/principle-of-least-astonishment.md`
- Consumer-Driven Contracts（Robinson） | 提供側の変更で利用側が壊れたことに、本番で気付いたとき | `architecture-design/03-interface-design/consumer-driven-contracts.md`
- Hyrum の法則 | 「仕様外の挙動だから変えてよい」と言われたとき | `architecture-design/03-interface-design/hyrums-law.md`
- 例外設計とエラー処理の方針（Bloch） | catch して握りつぶす、何でも RuntimeException、のレビュー指摘が繰り返されるとき | `architecture-design/03-interface-design/exception-design.md`
- API 互換性のルール（Google AIP / Zalando） | この変更は互換か非互換かで判断が割れるとき | `architecture-design/03-interface-design/api-compatibility-rules.md`

### 場面 7: ドメインモデルを作る

- ★ ユビキタス言語（Evans） | コード上の名前と業務用語がずれているとき | `requirements-engineering/04-analysis/ubiquitous-language.md`
- 貧血ドメインモデル（Fowler） | エンティティにロジックがなく、サービス層が肥大化しているとき | `architecture-design/04-domain-modeling/anemic-domain-model.md`
- エンティティ・値オブジェクト・集約（Evans） | 同一性で区別すべきものと値で区別すべきものが混ざっているとき | `architecture-design/04-domain-modeling/entity-value-object-aggregate.md`
- 集約設計の 4 原則（Vernon） | 集約が巨大化し、一つの更新で大量の行をロックしているとき | `architecture-design/04-domain-modeling/aggregate-design-rules.md`
- 不変条件と常に正しいドメインモデル | オブジェクトが「一時的に不正な状態」を取れてしまうとき | `architecture-design/04-domain-modeling/invariants-always-valid.md`
- Parse, don't validate（King） | 同じ入力検証が複数の層で繰り返されているとき | `architecture-design/04-domain-modeling/parse-dont-validate.md`
- ドメインイベント（Evans / Vernon） | 一つの操作で複数の集約を同時に更新しているとき | `architecture-design/04-domain-modeling/domain-events.md`

### 場面 8: データと状態を設計する

- 単一の真実源（SSOT） | 同じ事実が複数箇所に保持され、食い違うとき | `architecture-design/05-data-and-state/single-source-of-truth.md`
- 正規化と意図的な非正規化 | 読み取り性能のために重複を持たせるか判断するとき | `architecture-design/05-data-and-state/normalization-and-denormalization.md`
- 楽観ロックと悲観ロック | 同時更新の競合が発生したとき | `architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md`
- 冪等性 | リトライや再送で二重登録が起きるとき | `architecture-design/05-data-and-state/idempotency.md`
- イベントソーシングと CQRS（Young, Fowler） | 「なぜこの状態になったか」の履歴が業務要件のとき | `architecture-design/05-data-and-state/event-sourcing-and-cqrs.md`
- Transactional Outbox（Richardson） | DB 更新とメッセージ送信を両方確実に行いたいとき | `architecture-design/05-data-and-state/outbox-pattern.md`
- 二時制データモデル（Snodgrass） | 遡及訂正や「あの時点で何が正しかったか」の照会が要件のとき | `architecture-design/05-data-and-state/bitemporal-data-model.md`
- 配信保証の 3 種と重複排除（Kleppmann） | 「メッセージを確実に 1 回だけ届けて」と言われたとき | `architecture-design/06-distributed-systems/delivery-guarantees.md`

### 場面 9: 外部連携・分散を設計する

- ★ 分散コンピューティングの 8 つの誤信 | ネットワーク越しの呼び出しを追加する全ての場面で | `architecture-design/06-distributed-systems/fallacies-of-distributed-computing.md`
- ★ 安定性パターン（Nygard） | 外部呼び出しにタイムアウト・サーキットブレーカー・バルクヘッドを入れるかを決めるとき | `architecture-design/06-distributed-systems/stability-patterns.md`
- CAP 定理と PACELC | レプリカやキャッシュを入れて「古いデータを読んでよいか」を決めるとき | `architecture-design/06-distributed-systems/cap-and-pacelc.md`
- 同期呼び出しと非同期メッセージング（Hohpe & Woolf） | 呼び出し側が結果を待つ必要があるか判断するとき | `architecture-design/06-distributed-systems/sync-vs-async-messaging.md`
- Saga（Garcia-Molina） | 複数サービスにまたがる更新で分散トランザクションを避けたいとき | `architecture-design/06-distributed-systems/saga-pattern.md`
- 結果整合性 | 非同期にした結果、「一瞬合わない」ことを業務側と合意するとき | `architecture-design/06-distributed-systems/eventual-consistency.md`
- Tolerant Reader と Postel の法則 | 相手側の API 変更で自分が壊れないようにするとき | `architecture-design/06-distributed-systems/tolerant-reader-postel.md`
- 腐敗防止層（Evans） | 外部システムのモデルを自分のドメインに持ち込みたくないとき | `architecture-design/04-domain-modeling/anti-corruption-layer.md`
- 統合の 4 スタイル（Hohpe & Woolf） | 他システムとの連携方式を初めて決めるとき | `architecture-design/06-distributed-systems/integration-styles.md`
- BFF（Newman） | 画面の種類ごとに API の要求が食い違い始めたとき | `architecture-design/06-distributed-systems/backend-for-frontend.md`
- リトライ・バックオフ・ジッター（Brooker） | 障害時にリトライが下流をさらに倒したとき | `architecture-design/06-distributed-systems/retry-backoff-jitter.md`

### 場面 10: 非機能を満たす設計

- ★ 品質特性シナリオ（SEI） | 「速く」を数値と条件に変換するとき | `requirements-engineering/04-analysis/quality-attribute-scenarios.md`
- ATAM（SEI） | 複数の候補設計を品質特性で比較評価するとき | `architecture-design/07-quality-attributes/atam.md`
- リトルの法則と待ち行列理論 | スレッドプール・コネクションプール・キューの大きさを決めるとき | `architecture-design/07-quality-attributes/littles-law-and-queueing.md`
- アムダールの法則 | 並列化で高速化を狙うとき | `architecture-design/07-quality-attributes/amdahls-law.md`
- キャッシュの階層と無効化 | 読み取り負荷を下げたいとき | `architecture-design/07-quality-attributes/caching-and-invalidation.md`
- N+1 問題 | ORM 経由で一覧が遅いとき | `architecture-design/07-quality-attributes/n-plus-one-problem.md`
- 冗長性と単一障害点 | 可用性目標が決まったとき | `architecture-design/07-quality-attributes/redundancy-and-spof.md`
- 最小権限と多層防御（Saltzer & Schroeder） | 認可の設計や外部公開の設計をするとき | `architecture-design/07-quality-attributes/least-privilege-and-defense-in-depth.md`
- テールレイテンシ（Dean & Barroso） | 平均応答は速いのに遅い体験の苦情が来るとき | `architecture-design/07-quality-attributes/tail-latency.md`
- 脅威モデリングと STRIDE（Shostack） | 外部公開や認可の設計で「何から守るか」が曖昧なとき | `architecture-design/07-quality-attributes/threat-modeling-stride.md`
- 設計に組み込む可観測性（Majors ほか） | 障害の原因が「ログがなくて分からない」で終わるとき | `architecture-design/07-quality-attributes/observability-by-design.md`
- Universal Scalability Law（Gunther） | スレッドやインスタンスを増やしたら遅くなったとき | `architecture-design/07-quality-attributes/universal-scalability-law.md`

### 場面 11: 将来の変更に備える

- ★ YAGNI と投機的汎用性（Fowler） | 「将来使うかも」で抽象化が提案されたとき | `architecture-design/08-change-and-evolution/yagni-and-speculative-generality.md`
- 最終責任時点（Poppendieck） | 決めないと損失が出る時点を確認し、それまで選択肢を閉じないとき | `requirements-engineering/07-prioritization/real-options-last-responsible-moment.md`
- 保護された変動性（Larman, GRASP） | 変わる箇所が分かっているとき | `architecture-design/08-change-and-evolution/protected-variations.md`
- 開放閉鎖の原則（Meyer / Martin） | 拡張のたびに既存コードを書き換えているとき | `architecture-design/08-change-and-evolution/open-closed-principle.md`
- Expand-Contract（Parallel Change） | DB スキーマや API を無停止で変えるとき | `architecture-design/08-change-and-evolution/expand-contract.md`
- セマンティックバージョニング | ライブラリや API の互換性を利用者に約束するとき | `architecture-design/08-change-and-evolution/semantic-versioning.md`
- フィーチャートグル（Hodgson） | 未完成の変更を本番に出したいとき | `architecture-design/08-change-and-evolution/feature-toggles.md`
- 三度目の法則（Roberts / Fowler） | 2 回目の重複で共通化の提案が出たとき | `architecture-design/08-change-and-evolution/rule-of-three.md`
- 犠牲的アーキテクチャ（Fowler） | 「いずれ作り直す」と皆が思いながら誰も言わないとき | `architecture-design/08-change-and-evolution/sacrificial-architecture.md`

### 場面 12: 選択肢を比較して決める

- ★ アーキテクチャの定義とトレードオフの法則（Richards & Ford） | 「正解」を探す議論を「何を捨てるか」に変えるとき | `architecture-design/09-decision-and-documentation/architecture-tradeoff-laws.md`
- ★ 品質特性シナリオ（SEI） | 比較の物差しを決めるとき | `requirements-engineering/04-analysis/quality-attribute-scenarios.md`
- 一方通行ドアと二方通行ドア（Bezos） | 戻せる判断なら試して決め、戻せない判断だけ会議で決めるとき | `architecture-design/09-decision-and-documentation/one-way-two-way-doors.md`
- スパイク（XP） | 情報不足で決められないとき | `architecture-design/09-decision-and-documentation/spike.md`
- 不確実性のコーン | 「今決めろ」と言われたが情報が足りないとき | `requirements-engineering/01-problem-framing/cone-of-uncertainty.md`
- ★ ADR（Nygard） | 決めた瞬間に | `architecture-design/09-decision-and-documentation/adr.md`
- セットベース設計（Ward / Poppendieck） | 情報不足なのに 1 案に絞って進めようとしているとき | `architecture-design/09-decision-and-documentation/set-based-design.md`

### 場面 13: 設計を伝えて合意する

- ★ C4 モデル（Brown） | 図の粒度を揃えるとき | `architecture-design/09-decision-and-documentation/c4-model.md`
- ★ ADR（Nygard） | 判断の理由を伝えるとき | `architecture-design/09-decision-and-documentation/adr.md`
- デザインドキュメント（Google 式） | コードを書く前に設計を合意したいとき | `architecture-design/09-decision-and-documentation/design-docs.md`
- RFC プロセス | 影響が複数人に及ぶ変更で、非同期にコメントを集めたいとき | `architecture-design/09-decision-and-documentation/rfc-process.md`
- arc42（Starke & Hruschka） | システム全体の設計文書の目次に迷ったとき | `architecture-design/09-decision-and-documentation/arc42.md`
- 第二法則「なぜ が どう より重要」 | 文書が実装手順だけで、理由がないとき | `architecture-design/09-decision-and-documentation/architecture-tradeoff-laws.md`

### 場面 14: 設計が守られているか維持する

- ★ 適応度関数と進化的アーキテクチャ（Ford, Parsons, Kua） | 守りたい制約を CI で自動検査に変えるとき | `architecture-design/10-governance-and-review/fitness-functions.md`
- ★ アーキテクチャテスト（ArchUnit） | Java で依存の向き・循環・命名規則を検査するとき | `architecture-design/10-governance-and-review/archunit.md`
- 割れ窓理論 | 「ここは元から汚い」が放置の言い訳になっているとき | `architecture-design/10-governance-and-review/broken-windows.md`
- ボーイスカウトルール | 大規模リファクタの時間が取れないとき | `architecture-design/10-governance-and-review/boy-scout-rule.md`
- 依存グラフの可視化 | ルール違反がどこから始まったか説明するとき | `architecture-design/10-governance-and-review/dependency-graph-visualization.md`
- アーキテクチャの侵食とドリフト（Perry & Wolf） | 設計意図と実装が離れていく理由を説明するとき | `architecture-design/10-governance-and-review/architecture-erosion.md`
- Chaos Engineering と Game Day（Netflix, Rosenthal & Jones） | 入れた安定性パターンが本当に効くか確かめたいとき | `architecture-design/10-governance-and-review/chaos-engineering.md`

### 場面 15: 設計をレビューする

- ★ 結合度と凝集度（Constantine） | 指摘を主観でなく名前で伝えるとき | `architecture-design/03-interface-design/coupling-and-cohesion.md`
- ★ コードの臭い（Beck, Fowler） | 指摘を主観でなく名前で伝えるとき | `architecture-design/10-governance-and-review/code-smells.md`
- GRASP（Larman） | 「この責務はどのクラスが持つべきか」を判断するとき | `architecture-design/10-governance-and-review/grasp.md`
- SOLID（Martin） | 指摘の根拠を原則名で示すとき | `architecture-design/10-governance-and-review/solid.md`
- 実装前レビュー（デザインドキュメント / RFC） | 設計の問題が PR 段階で見つかって手戻りしているとき | `architecture-design/09-decision-and-documentation/design-docs.md`
- 小さな変更（Small CLs） | PR が大きすぎて設計まで目が届かないとき | `architecture-design/10-governance-and-review/small-changes.md`
- シンプルな設計の 4 原則（Beck） | 「良い設計」の基準を主観でなく示したいとき | `architecture-design/10-governance-and-review/four-rules-of-simple-design.md`
- 本質的複雑性と偶有的複雑性（Brooks） | 「複雑すぎる」という指摘に反論が返ってくるとき | `architecture-design/10-governance-and-review/essential-and-accidental-complexity.md`

### 場面 16: 障害や変更コストから設計を見直す

- ★ 非難なきポストモーテム（Google SRE, Allspaw） | 障害の再発防止を設計課題に翻訳するとき | `architecture-design/10-governance-and-review/blameless-postmortem.md`
- ホットスポット分析（Tornhill） | どこを直すと効果が大きいか、変更履歴から示すとき | `architecture-design/08-change-and-evolution/hotspot-analysis.md`
- 変更結合（Tornhill） | 別々のはずのファイルが常に同じコミットで変わっているとき | `architecture-design/08-change-and-evolution/temporal-coupling.md`
- 技術的負債の四象限（Fowler） | 見直しの優先順位を付けるとき | `architecture-design/08-change-and-evolution/technical-debt-quadrant.md`
- Lehman のソフトウェア進化の法則 | 見直しの時間を確保する根拠を経営側に示すとき | `architecture-design/08-change-and-evolution/lehmans-laws.md`

## 基本設計（外部設計: 業務システムの形を決める）


### 場面 1: 画面と操作を設計する

- ★ Nielsen の 10 ユーザビリティヒューリスティクス（Nielsen & Molich） | 画面レビューの指摘を主観でなく名前で伝えたいとき | `basic-design/01-screen-design/nielsen-heuristics.md`
- Norman のデザイン原則（Norman） | 「確認ダイアログを出せば防げる」という設計が繰り返されるとき | `basic-design/01-screen-design/norman-design-principles.md`
- ★ オブジェクト指向 UI（Prater / 上野） | メニューが「〇〇登録」「〇〇照会」の機能名で並んでいるとき | `basic-design/01-screen-design/object-oriented-ui.md`
- フォーム設計（Wroblewski） | 入力画面の項目の並び・必須表示・エラー表示で揉めるとき | `basic-design/01-screen-design/form-design.md`

### 場面 2: テーブルと ID を設計する

- ER モデリングと 3 層スキーマ（Chen, ANSI/SPARC） | テーブル定義から書き始めて業務の意味が抜けているとき | `basic-design/02-data-design/er-modeling-three-schema.md`
- ★ イミュータブルデータモデル（川島） | 1 つのテーブルに登録・承認・出荷の日時が並んでいるとき | `basic-design/02-data-design/immutable-data-model.md`
- ★ サロゲートキーと ID 設計 | 業務コードを主キーにするか、連番か UUID かで迷うとき | `basic-design/02-data-design/surrogate-keys-and-id-design.md`
- ★ CRUD マトリクス（IBM BSP / Martin） | 機能一覧とテーブル一覧が揃った時点で | `basic-design/02-data-design/crud-matrix.md`
- 正規化と意図的な非正規化 | 読み取り性能のために重複を持たせるか判断するとき | `architecture-design/05-data-and-state/normalization-and-denormalization.md`

### 場面 3: 削除・履歴・監査を決める

- ★ 論理削除の是非と削除設計（曽根 ほか） | 削除フラグを追加しようとしているとき | `basic-design/02-data-design/soft-delete.md`
- 履歴と監査証跡の設計（Kimball の SCD、Fowler の Audit Log） | 「誰がいつ何を変えたか」と「その時点の値」を両方求められたとき | `basic-design/02-data-design/history-and-audit-trail.md`
- 二時制データモデル（Snodgrass） | 遡及訂正や将来日付の予約が要件のとき | `architecture-design/05-data-and-state/bitemporal-data-model.md`

### 場面 4: API を設計する

- Richardson 成熟度モデルとリソース指向設計（Richardson / Fowler） | REST をどこまで徹底するかで議論が割れるとき | `basic-design/03-api-design/richardson-maturity-model.md`
- API 応答の設計: Problem Details とページネーション（RFC 9457） | エラー形式と一覧取得の形式を決めるとき | `basic-design/03-api-design/problem-details-and-pagination.md`
- ★ 契約ファースト（OpenAPI Design-First） | フロントとバックエンドが並行開発を始めるとき | `basic-design/03-api-design/contract-first-openapi.md`
- API 互換性のルール（Google AIP / Zalando） | この変更は互換か非互換かで判断が割れるとき | `architecture-design/03-interface-design/api-compatibility-rules.md`

### 場面 5: バッチと整合性を設計する

- ★ バッチ処理の設計パターン（Spring Batch / JSR 352） | 夜間バッチや大量データ処理を設計するとき | `basic-design/04-batch-and-transaction/batch-processing-patterns.md`
- ★ トランザクション分離レベルと異常（Berenson ほか） | 「READ COMMITTED で何が起きるか」をチームが言えないとき | `basic-design/04-batch-and-transaction/transaction-isolation-levels.md`
- ★ 金額と日時の型設計（Fowler の Money、java.time） | 端数処理・タイムゾーン・月末計算のバグが繰り返されるとき | `basic-design/04-batch-and-transaction/money-and-datetime-types.md`
- 楽観ロックと悲観ロック | 同時更新の競合が発生したとき | `architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md`

### 場面 6: 業務フローと権限を設計する

- ワークフローパターン（van der Aalst ほか） | 承認・差し戻し・並列承認・取り消しを設計するとき | `basic-design/05-workflow-and-authorization/workflow-patterns.md`
- ★ 権限モデル RBAC / ABAC / ReBAC（Ferraiolo & Kuhn, NIST, Zanzibar） | ロールで足りるか、属性や所有関係が要るかで迷うとき | `basic-design/05-workflow-and-authorization/rbac-abac-rebac.md`
- 認証・セッション設計と OWASP ASVS | 基本設計でセキュリティ項目を決める段階 | `basic-design/05-workflow-and-authorization/authentication-session-asvs.md`
- 脅威モデリングと STRIDE（Shostack） | 「何から守るか」が曖昧なとき | `architecture-design/07-quality-attributes/threat-modeling-stride.md`

### 場面 7: 移行を設計する

- ★ データ移行の設計（Morris） | 旧システムからデータを持ち込む計画を立てるとき | `basic-design/06-migration/data-migration.md`
- ストラングラーフィグ（Fowler） | 書き直し案が出たとき | `architecture-design/08-change-and-evolution/strangler-fig.md`
- Expand-Contract（Parallel Change） | DB スキーマや API を無停止で変えるとき | `architecture-design/08-change-and-evolution/expand-contract.md`

## 詳細設計（内部設計: コードの形を決める）


### 場面 1: クラスと責務を決める

- ★ GoF デザインパターンの使いどころと乱用（Gamma ほか, Kerievsky） | 「ここは Factory で」とパターン名から設計が始まるとき | `detailed-design/01-class-and-object/gof-patterns-usage.md`
- ★ 継承より合成（GoF, Bloch） | 共通処理のために基底クラスを作ろうとしているとき | `detailed-design/01-class-and-object/composition-over-inheritance.md`
- ★ 不変オブジェクトと防御的コピー（Bloch, Goetz） | setter だらけのクラスの状態がどこで変わったか追えないとき | `detailed-design/01-class-and-object/immutable-objects.md`
- オブジェクト生成のパターン（Bloch） | コンストラクタのオーバーロードが増え続けるとき | `detailed-design/01-class-and-object/object-creation-patterns.md`
- Object Calisthenics（Bay） | 若手にカプセル化の感覚を身に付けさせたいとき | `detailed-design/01-class-and-object/object-calisthenics.md`
- GRASP（Larman） | 「この責務はどのクラスが持つべきか」を判断するとき | `architecture-design/10-governance-and-review/grasp.md`
- 結合度と凝集度（Constantine） | レビューで「密結合」と言いたいとき | `architecture-design/03-interface-design/coupling-and-cohesion.md`

### 場面 2: 型と状態で業務を表す

- ★ Null の扱い（Hoare, Woolf, Goetz） | NullPointerException が本番で繰り返されるとき | `detailed-design/02-types-and-state/null-handling.md`
- ★ 代数的データ型とデータ指向プログラミング（Goetz, Wlaschin） | 「取りうる状態」より多くの組合せを型が許しているとき | `detailed-design/02-types-and-state/algebraic-data-types.md`
- 状態機械の実装（GoF, Harel） | ステータス更新の if 文が散らばり、不正遷移が起きるとき | `detailed-design/02-types-and-state/state-machine-implementation.md`
- Specification パターン（Evans & Fowler） | 業務ルールの判定が service 層の private メソッドに埋もれているとき | `detailed-design/02-types-and-state/specification-pattern.md`
- ★ 列挙型とマスタテーブルの使い分け（Bloch） | 「区分」を enum にするか DB にするかで毎回迷うとき | `detailed-design/02-types-and-state/enum-vs-master-table.md`
- Parse, don't validate（King） | 同じ入力検証が複数の層で繰り返されているとき | `architecture-design/04-domain-modeling/parse-dont-validate.md`

### 場面 3: 関数と複雑さを抑える

- ★ Functional Core, Imperative Shell（Bernhardt） | 判断ロジックのテストに DB とモックが大量に要るとき | `detailed-design/04-functions-and-complexity/functional-core-imperative-shell.md`
- 漏れのある抽象化の法則（Spolsky） | 「ORM を使えば SQL は不要」という前提で障害が起きたとき | `detailed-design/04-functions-and-complexity/leaky-abstractions.md`
- ★ ルーチン設計の指針（McConnell） | メソッドの長さ・引数・分岐をレビューで指摘したいとき | `detailed-design/04-functions-and-complexity/routine-design.md`
- 循環的複雑度と認知的複雑度（McCabe, Campbell） | 「複雑すぎる」を数値で示したいとき | `detailed-design/04-functions-and-complexity/complexity-metrics.md`
- ★ 命名の原則（Beck, Martin, Ousterhout） | get/find/fetch の使い分けが人によって違うとき | `detailed-design/04-functions-and-complexity/naming.md`
- コードの臭い（Beck, Fowler） | 指摘を主観でなく名前で伝えるとき | `architecture-design/10-governance-and-review/code-smells.md`

### 場面 4: 並行処理を設計する

- ★ スレッド安全性の 3 戦略（Goetz） | 共有可変状態に synchronized を足そうとしているとき | `detailed-design/03-concurrency/thread-safety-strategies.md`
- 構造化並行性（Sústrik, Smith, Java 21） | スレッドの漏れや例外の消失が起きたとき | `detailed-design/03-concurrency/structured-concurrency.md`
- 不変オブジェクトと防御的コピー（Bloch, Goetz） | 共有されるオブジェクトが可変のとき | `detailed-design/01-class-and-object/immutable-objects.md`
- 楽観ロックと悲観ロック | DB 側の同時更新の競合が発生したとき | `architecture-design/05-data-and-state/optimistic-and-pessimistic-locking.md`
- トランザクション分離レベルと異常（Berenson ほか） | 「READ COMMITTED で何が起きるか」をチームが言えないとき | `basic-design/04-batch-and-transaction/transaction-isolation-levels.md`

### 場面 5: 境界と変換を決める

- ★ テスト容易性の設計（Feathers, Meszaros, Hevery） | テストを書くために本番コードを歪めているとき | `detailed-design/05-boundaries/testability-design.md`
- ★ DTO と境界での変換（Fowler） | エンティティのフィールド追加で API の応答が変わったとき | `detailed-design/05-boundaries/dto-and-boundary-mapping.md`
- ★ トランザクション境界の設計（Fowler, Spring） | @Transactional の粒度と伝播で障害が起きたとき | `detailed-design/05-boundaries/transaction-boundary-design.md`
- ヘキサゴナル / クリーンアーキテクチャ | ドメインロジックが厚く、外部との接点が複数あるとき | `architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md`
- 例外設計とエラー処理の方針（Bloch） | catch して握りつぶす指摘が繰り返されるとき | `architecture-design/03-interface-design/exception-design.md`

## 実装（書き方・統合・品質の門・流れと人）


### 場面 1: コードを書く

- ★ テスト駆動開発（Beck） | 「テストは後で」が常態化しているとき | `implementation/01-practices/tdd.md`
- ★ リファクタリングのカタログ（Fowler） | 「直したいが壊しそう」で手が止まるとき | `implementation/01-practices/refactoring-catalog.md`
- 動かす・正しくする・速くする（Beck, Knuth） | 最初から性能を気にして書き始めているとき | `implementation/01-practices/make-it-work-right-fast.md`
- 科学的デバッグ（Zeller） | 再現しないバグに何日も費やしているとき | `implementation/01-practices/scientific-debugging.md`
- コメントの原則（Ousterhout） | コメントが処理の言い換えか、古くて嘘になっているとき | `implementation/01-practices/comments.md`
- ペアプログラミングとモブプログラミング（Williams, Zuill） | 知識が一人に偏り、レビューで手戻りが多いとき | `implementation/01-practices/pair-and-mob-programming.md`
- ボーイスカウトルール | 大規模リファクタの時間が取れないとき | `architecture-design/10-governance-and-review/boy-scout-rule.md`

### 場面 2: 統合する

- ★ トランクベース開発（Hammant） | 長寿ブランチのマージ地獄が繰り返されるとき | `implementation/02-integration/trunk-based-development.md`
- ★ 継続的インテグレーションの実践（Fowler） | CI ツールはあるが壊れたビルドが放置されるとき | `implementation/02-integration/continuous-integration.md`
- コミットの粒度とメッセージ（Conventional Commits） | 「WIP」「修正」だけのコミットが並ぶとき | `implementation/02-integration/commit-granularity.md`
- 再現可能なビルド（Reproducible Builds） | 「自分の PC では動く」が起きるとき | `implementation/02-integration/reproducible-builds.md`
- ★ 依存ライブラリの管理と更新方針（Dependabot, SBOM） | 依存が 3 年更新されていない、脆弱性通知が放置されるとき | `implementation/02-integration/dependency-management.md`
- DB マイグレーションのバージョン管理（Ambler & Sadalage, Flyway） | DB 変更を手で流し、環境ごとにスキーマが違うとき | `implementation/02-integration/database-migration-versioning.md`
- フィーチャートグル（Hodgson） | 未完成の変更を本番に出したいとき | `architecture-design/08-change-and-evolution/feature-toggles.md`

### 場面 3: 品質の門を通す

- ★ コードレビューの手引き（Google） | レビューの基準が人によって違い、待ち時間が長いとき | `implementation/03-quality-gates/code-review-guide.md`
- ★ コーディング規約の自動化（Checkstyle, Spotless） | レビューがフォーマット指摘で埋まるとき | `implementation/03-quality-gates/coding-standards-automation.md`
- 静的解析の段階的導入（SpotBugs, Error Prone, SonarQube） | 警告が大量で誰も見ないとき | `implementation/03-quality-gates/static-analysis.md`
- 完成の定義（Scrum） | 「できました」の意味が人によって違うとき | `implementation/03-quality-gates/definition-of-done.md`
- 小さな変更（Small CLs） | PR が大きすぎて設計まで目が届かないとき | `architecture-design/10-governance-and-review/small-changes.md`
- アーキテクチャテスト（ArchUnit） | 依存の向き・循環・命名規則を検査したいとき | `architecture-design/10-governance-and-review/archunit.md`

### 場面 4: 流れと人を保つ

- ★ Brooks の法則 | 遅延したプロジェクトに人を足す判断が出たとき | `implementation/04-flow-and-people/brooks-law.md`
- 相対見積もりとプランニングポーカー（Grenning, Cohn） | 見積もりが毎回外れ、時間単位で約束させられるとき | `implementation/04-flow-and-people/relative-estimation.md`
- ★ WIP 制限と流れ効率（Anderson, Kanban） | 仕掛かりが多く、何も完成しないとき | `implementation/04-flow-and-people/wip-limits-and-flow.md`
- Peopleware: フローと割り込み（DeMarco & Lister） | 会議と割り込みで集中時間がないとき | `implementation/04-flow-and-people/peopleware-flow.md`
- 認知負荷（Sweller / Team Topologies） | 一人が抱える文脈が多すぎて品質が落ちているとき | `architecture-design/01-decomposition/cognitive-load.md`
- コードオーナーシップの 3 類型（Fowler） | 誰が直してよいかで揉めるとき | `architecture-design/01-decomposition/code-ownership.md`

## テスト・受け入れ（戦略・ケース設計・ユニット・統合と非機能）


### 場面 1: テスト戦略を決める

- ★ テストピラミッドと Test Sizes（Cohn, Google） | 単体・統合・E2E の比率を決めるとき | `testing-and-acceptance/01-strategy/test-pyramid-and-sizes.md`
- ★ リスクベーステスト（Bach, Gerrard） | 全部はテストできない中で優先順位を付けるとき | `testing-and-acceptance/01-strategy/risk-based-testing.md`
- カバレッジの意味と限界（Marick） | カバレッジ率が目標になっているとき | `testing-and-acceptance/01-strategy/coverage-meaning-and-limits.md`
- ミューテーションテスト（DeMillo, PIT） | テストは通るのにバグが出るとき | `testing-and-acceptance/01-strategy/mutation-testing.md`
- 受け入れテスト駆動開発（ATDD、BDD） | 受け入れ基準を実装前に自動化したいとき | `requirements-engineering/09-acceptance/atdd-bdd.md`
- Consumer-Driven Contracts（Robinson） | 提供側の変更で利用側が壊れたことに本番で気付いたとき | `architecture-design/03-interface-design/consumer-driven-contracts.md`
- 適応度関数（Ford ほか） | 守りたい制約を CI で自動検査に変えるとき | `architecture-design/10-governance-and-review/fitness-functions.md`

### 場面 2: テストケースを設計する

- ★ 同値分割・境界値分析・デシジョンテーブル（Myers） | 入力の組合せからテストケースを導くとき | `testing-and-acceptance/02-design-techniques/equivalence-partitioning-boundary-values.md`
- 組合せテストとペアワイズ（Kuhn, NIST） | パラメータの組合せが数千通りになるとき | `testing-and-acceptance/02-design-techniques/combinatorial-and-pairwise-testing.md`
- プロパティベーステスト（Claessen & Hughes） | 例示テストでは思いつかない入力で壊れるとき | `testing-and-acceptance/02-design-techniques/property-based-testing.md`
- テストオラクルとメタモルフィックテスト（Weyuker, Chen） | 正解が分からない計算（集計、最適化、検索）をテストするとき | `testing-and-acceptance/02-design-techniques/test-oracles-and-metamorphic-testing.md`
- 探索的テスト（Kaner, Bach, Hendrickson） | スクリプト通りのテストでは見つからない欠陥が出るとき | `testing-and-acceptance/02-design-techniques/exploratory-testing.md`
- 実例による仕様（Specification by Example） | 受け入れ基準を業務・開発・テストで合意するとき | `requirements-engineering/05-specification/specification-by-example.md`

### 場面 3: ユニットテストを書く

- ★ 良いユニットテストの 4 本柱（Khorikov） | テストの良し悪しを判断する基準が欲しいとき | `testing-and-acceptance/03-unit-tests/four-pillars-of-good-tests.md`
- ★ テストダブルの分類（Meszaros） | 「モック」という言葉が何でも指しているとき | `testing-and-acceptance/03-unit-tests/test-doubles.md`
- 古典派とモック派（Fowler, Freeman & Pryce） | 依存を全部モックにすべきか迷うとき | `testing-and-acceptance/03-unit-tests/classical-vs-mockist.md`
- Arrange-Act-Assert と命名（Wake, Osherove） | テストの構造と名前がばらばらのとき | `testing-and-acceptance/03-unit-tests/arrange-act-assert.md`
- ★ テストデータビルダー（Pryce, Schuh） | テストデータの準備が長く、変更で全テストが壊れるとき | `testing-and-acceptance/03-unit-tests/test-data-builders.md`
- 学習用テスト（Beck, Newkirk） | 初めて使うライブラリの挙動を確かめたいとき | `testing-and-acceptance/03-unit-tests/learning-tests.md`
- 承認テストとゴールデンマスター（Falco, Feathers） | 帳票や大きな出力の期待値を手で書けないとき | `testing-and-acceptance/03-unit-tests/approval-testing.md`
- テスト容易性の設計（Feathers, Meszaros） | テストを書くために本番コードを歪めているとき | `detailed-design/05-boundaries/testability-design.md`

### 場面 4: 統合・非機能を検証しスイートを保つ

- ★ 統合テストの実行環境（Testcontainers） | インメモリ DB と本番 DB の差で障害が出たとき | `testing-and-acceptance/04-integration-and-nonfunctional/integration-test-environments.md`
- ★ 性能テストの設計（Molyneaux, Tene） | 「速さ」の要件を検証する計画がないとき | `testing-and-acceptance/04-integration-and-nonfunctional/performance-testing.md`
- セキュリティテストの層（OWASP） | 診断を年 1 回の外注に頼っているとき | `testing-and-acceptance/04-integration-and-nonfunctional/security-testing-layers.md`
- ★ フレーキーテスト（Micco, Luo） | 「再実行すれば通る」が常態化しているとき | `testing-and-acceptance/01-strategy/flaky-tests.md`
- ユーザー受け入れテスト（妥当性確認） | 利用者が実際の業務で使えるか確認するとき | `requirements-engineering/09-acceptance/user-acceptance-testing.md`
- Chaos Engineering と Game Day | 入れた安定性パターンが本当に効くか確かめたいとき | `architecture-design/10-governance-and-review/chaos-engineering.md`
- テールレイテンシ（Dean & Barroso） | 平均は速いのに遅い体験の苦情が来るとき | `architecture-design/07-quality-attributes/tail-latency.md`

## リリース・デプロイ（パイプライン・方式・統治・検証）


### 場面 1: パイプラインを作る

- ★ 継続的デリバリーとデプロイメントパイプライン（Humble & Farley） | リリースが手作業の儀式になっているとき | `release-and-deployment/01-pipeline/continuous-delivery-pipeline.md`
- ★ DORA の 4 指標（Forsgren, Humble, Kim） | 「速く安全に」をどう測るか決めるとき | `release-and-deployment/01-pipeline/dora-metrics.md`
- 小さなバッチの経済学（Reinertsen） | 「まとめてリリースした方が効率的」と言われたとき | `release-and-deployment/01-pipeline/small-batches.md`
- ★ 成果物の不変性と昇格（Build Once, Deploy Many） | 環境ごとにビルドし直しているとき | `release-and-deployment/01-pipeline/artifact-promotion.md`
- Infrastructure as Code（Morris） | 環境構築が手順書と手作業のとき | `release-and-deployment/01-pipeline/infrastructure-as-code.md`
- GitOps（Weaveworks） | 本番の状態が「誰かがいつか変えた」になっているとき | `release-and-deployment/01-pipeline/gitops.md`
- トランクベース開発（Hammant） | 長寿ブランチのマージ地獄が繰り返されるとき | `implementation/02-integration/trunk-based-development.md`

### 場面 2: デプロイの方式を選ぶ

- ★ デプロイとリリースの分離（Humble, Fowler） | 「本番に出す = 利用者に見せる」になっているとき | `release-and-deployment/02-strategies/decouple-deploy-from-release.md`
- ブルーグリーンデプロイ（Fowler, Humble） | 停止なしで切り替え、即座に戻したいとき | `release-and-deployment/02-strategies/blue-green-deployment.md`
- ★ カナリアリリースと段階的ロールアウト（Fowler, Google SRE） | 全利用者に一斉に出すのが怖いとき | `release-and-deployment/02-strategies/canary-release.md`
- N-1 互換性とローリング更新 | 新旧バージョンが同時に動く時間があるとき | `release-and-deployment/02-strategies/n-minus-one-compatibility.md`
- ロールバックとロールフォワード | 「戻せるから大丈夫」が前提になっているとき | `release-and-deployment/02-strategies/rollback-and-roll-forward.md`
- ★ イミュータブルインフラと環境の同一性（Fowler） | サーバーに手で入って直しているとき | `release-and-deployment/02-strategies/immutable-infrastructure.md`
- フィーチャートグル（Hodgson） | 未完成の変更を本番に出したいとき | `architecture-design/08-change-and-evolution/feature-toggles.md`
- Expand-Contract（Parallel Change） | DB スキーマや API を無停止で変えるとき | `architecture-design/08-change-and-evolution/expand-contract.md`

### 場面 3: リリースを統治する

- ★ 変更承認プロセスの設計（ITIL vs Accelerate） | 外部承認が遅延の主因になっているとき | `release-and-deployment/03-governance/change-approval-process.md`
- 本番投入準備レビュー（Google SRE の PRR） | 新サービスを初めて本番に出すとき | `release-and-deployment/03-governance/production-readiness-review.md`
- リリース頻度とリリーストレイン | リリース日が毎回交渉になるとき | `release-and-deployment/03-governance/release-cadence.md`
- CHANGELOG とリリースノート（Keep a Changelog） | 何が出たかを利用者や運用に伝えられないとき | `release-and-deployment/03-governance/changelog-and-release-notes.md`
- 計画停止と無停止リリースの判断 | 深夜作業が前提になっているとき | `release-and-deployment/03-governance/planned-downtime.md`
- セマンティックバージョニング | ライブラリや API の互換性を利用者に約束するとき | `architecture-design/08-change-and-evolution/semantic-versioning.md`

### 場面 4: 検証と保護

- ★ スモークテストとデプロイ後検証 | デプロイ後の確認が「画面を開いてみる」だけのとき | `release-and-deployment/04-verification-and-security/post-deployment-verification.md`
- ★ シークレットと設定の管理（Twelve-Factor, Vault） | 秘密情報がリポジトリや設定ファイルにあるとき | `release-and-deployment/04-verification-and-security/secrets-and-configuration.md`
- ソフトウェアサプライチェーンの保護（SLSA, SBOM, Sigstore） | 「何が入っているか」を出せないとき | `release-and-deployment/04-verification-and-security/supply-chain-security.md`
- データ移行の設計（Morris） | 旧システムからデータを持ち込む計画を立てるとき | `basic-design/06-migration/data-migration.md`
- Twelve-Factor App | クラウドやコンテナで動かす前提が決まったとき | `architecture-design/08-change-and-evolution/twelve-factor-app.md`

## 運用・保守（信頼性・インシデント・Toil・容量・保守）


### 場面 1: 信頼性の目標を決める

- ★ SLI / SLO とエラーバジェット（Google SRE） | 可用性目標と機能開発のバランスを決めるとき | `operations-and-maintenance/01-reliability-targets/slo-and-error-budget.md`
- ★ 4 つのゴールデンシグナルと RED / USE（SRE, Wilkie, Gregg） | 何を監視すべきか決めるとき | `operations-and-maintenance/01-reliability-targets/golden-signals-and-red-use.md`
- ★ アラート設計の哲学（Ewaschuk） | アラートが多すぎて無視されるとき | `operations-and-maintenance/01-reliability-targets/alerting-philosophy.md`
- ヘルスチェックと graceful shutdown | デプロイや再起動のたびにエラーが出るとき | `operations-and-maintenance/01-reliability-targets/health-checks-and-graceful-shutdown.md`
- 設計に組み込む可観測性（Majors ほか） | 障害の原因が「ログがなくて分からない」で終わるとき | `architecture-design/07-quality-attributes/observability-by-design.md`
- テールレイテンシ（Dean & Barroso） | 平均は速いのに遅い体験の苦情が来るとき | `architecture-design/07-quality-attributes/tail-latency.md`

### 場面 2: インシデントに対応する

- ★ インシデント管理と指揮系統（SRE, ICS） | 障害対応が場当たりで、全員が同じ画面を見ているとき | `operations-and-maintenance/02-incidents/incident-management.md`
- ★ オンコールの設計（SRE） | 深夜対応が特定の人に集中しているとき | `operations-and-maintenance/02-incidents/on-call-design.md`
- ★ 複雑システムはなぜ失敗するか（Cook）と Safety-II（Hollnagel） | 原因が「人為ミス」「注意不足」で終わるとき | `operations-and-maintenance/02-incidents/how-complex-systems-fail.md`
- 変更起因の障害と凍結期間の是非 | 「リリースを減らせば障害が減る」と言われたとき | `operations-and-maintenance/02-incidents/change-related-outages.md`
- 非難なきポストモーテム（Google SRE, Allspaw） | 障害の再発防止を設計課題に翻訳するとき | `architecture-design/10-governance-and-review/blameless-postmortem.md`
- Chaos Engineering と Game Day | 障害対応を訓練したいとき | `architecture-design/10-governance-and-review/chaos-engineering.md`

### 場面 3: 定常運用を軽くする

- ★ Toil の削減とランブック（SRE） | 手作業の繰り返しが運用時間の半分を超えるとき | `operations-and-maintenance/03-toil-and-runbooks/toil-and-runbooks.md`
- 運用サポートの階層とエスカレーション（ITIL） | 問い合わせが開発者に直接来るとき | `operations-and-maintenance/03-toil-and-runbooks/support-tiers-and-escalation.md`
- 問題管理と既知エラー（ITIL） | 同じ障害が繰り返され、毎回調べ直しているとき | `operations-and-maintenance/03-toil-and-runbooks/problem-management-known-errors.md`
- パッチ管理と脆弱性対応（NIST） | 脆弱性通知への対応が担当者任せのとき | `operations-and-maintenance/03-toil-and-runbooks/patch-management.md`
- バッチ処理の設計パターン（Spring Batch） | 夜間バッチの再実行が手作業のとき | `basic-design/04-batch-and-transaction/batch-processing-patterns.md`

### 場面 4: 容量と継続性を確保する

- ★ 容量計画（Allspaw, SRE） | 繁忙期に毎年落ちるとき | `operations-and-maintenance/04-capacity-and-continuity/capacity-planning.md`
- ★ バックアップとリストア、RPO / RTO | バックアップを戻したことがないとき | `operations-and-maintenance/04-capacity-and-continuity/backup-and-restore-rpo-rto.md`
- ディザスタリカバリと BCP 演習 | DR が計画書だけで演習していないとき | `operations-and-maintenance/04-capacity-and-continuity/disaster-recovery.md`
- データ・ログの保持期間とライフサイクル | 保持期間が決まらず容量が増え続けるとき | `operations-and-maintenance/04-capacity-and-continuity/data-retention-lifecycle.md`
- クラウドコストの運用（FinOps） | クラウド費用が把握されず増え続けるとき | `operations-and-maintenance/04-capacity-and-continuity/finops.md`
- 冗長性と単一障害点 | 可用性目標が決まったとき | `architecture-design/07-quality-attributes/redundancy-and-spof.md`
- リトルの法則と待ち行列理論 | プールやキューの大きさを決めるとき | `architecture-design/07-quality-attributes/littles-law-and-queueing.md`

### 場面 5: 保守を経営する

- ★ 保守の 4 分類（Lientz & Swanson, ISO 14764） | 保守の内訳を説明したいとき | `operations-and-maintenance/05-maintenance/maintenance-taxonomy.md`
- 保守の経済学（Glass） | 保守予算を経営側に説明するとき | `operations-and-maintenance/05-maintenance/maintenance-economics.md`
- ★ You build it, you run it（Vogels） | 開発と運用が分かれて責任が曖昧なとき | `operations-and-maintenance/05-maintenance/you-build-it-you-run-it.md`
- Lehman のソフトウェア進化の法則 | 「一度直せば終わり」の前提で予算が組まれているとき | `architecture-design/08-change-and-evolution/lehmans-laws.md`
- 技術的負債の四象限（Fowler） | 見直しの優先順位を付けるとき | `architecture-design/08-change-and-evolution/technical-debt-quadrant.md`

## 進化（方針・近代化・負債・互換性と廃止）


### 場面 1: 設計を進化させる方針を決める

- ★ 進化的設計と計画的設計（Fowler） | 事前設計の量で意見が割れるとき | `evolution/01-evolutionary-design/evolutionary-vs-planned-design.md`
- ★ ソフトウェアの老化（Parnas） | 「触っていないのに劣化した」と感じるとき | `evolution/01-evolutionary-design/software-aging.md`
- ★ 退屈な技術を選ぶ（McKinley） | 新技術の採用で揉めるとき | `evolution/01-evolutionary-design/choose-boring-technology.md`
- Technology Radar（Thoughtworks） | 技術選定の基準をチームで共有したいとき | `evolution/01-evolutionary-design/technology-radar.md`
- Lehman のソフトウェア進化の法則 | 「一度直せば終わり」の前提で予算が組まれているとき | `architecture-design/08-change-and-evolution/lehmans-laws.md`
- 犠牲的アーキテクチャ（Fowler） | 「いずれ作り直す」と皆が思いながら誰も言わないとき | `architecture-design/08-change-and-evolution/sacrificial-architecture.md`
- 適応度関数（Ford ほか） | 守りたい制約を CI で自動検査に変えるとき | `architecture-design/10-governance-and-review/fitness-functions.md`

### 場面 2: レガシーを近代化する

- ★ 近代化の 7R（Gartner, AWS） | 「書き直すか残すか」の二択で止まっているとき | `evolution/02-legacy-modernization/modernization-7r.md`
- ★ レガシー置換のパターン（Cartwright, Horn, Lewis） | 段階的に置き換える具体的な手順が欲しいとき | `evolution/02-legacy-modernization/legacy-displacement-patterns.md`
- ソフトウェア考古学とアーキテクチャ復元（Hunt & Thomas, Chikofsky） | 仕様書がなくコードの意図が分からないとき | `evolution/02-legacy-modernization/software-archaeology.md`
- システムの廃止と退役（ISO 12207） | 使われていないシステムを止められないとき | `evolution/02-legacy-modernization/system-decommissioning.md`
- 内部プラットフォームの進化（Skelton & Pais, Bottcher） | 共通基盤を作るべきか迷うとき | `evolution/02-legacy-modernization/internal-platform-evolution.md`
- ストラングラーフィグ（Fowler） | 書き直し案が出たとき | `architecture-design/08-change-and-evolution/strangler-fig.md`
- ミカド法（Ellnestam & Brolund） | 大きな変更を始めたら壊れる箇所が連鎖して止まらないとき | `architecture-design/08-change-and-evolution/mikado-method.md`

### 場面 3: 負債と保守性を経営する

- ★ 技術的負債の台帳と計測（Kruchten, Nord, Ozkaya） | 負債を経営側に説明したいとき | `evolution/03-debt-and-maintainability/technical-debt-ledger.md`
- 負債の経済的影響の実証（Tornhill & Borg） | 「品質は主観」と言われたとき | `evolution/03-debt-and-maintainability/code-red-debt-evidence.md`
- 保守性の計測（SIG モデル, Maintainability Index） | 保守性を数値で追いたいとき | `evolution/03-debt-and-maintainability/maintainability-measurement.md`
- ★ 知識マップとトラックファクター（Tornhill） | 特定の人しか触れないコードがあるとき | `evolution/03-debt-and-maintainability/knowledge-maps-and-truck-factor.md`
- 変更影響分析（Bohner & Arnold） | 変更の影響範囲が読めず障害が出るとき | `evolution/03-debt-and-maintainability/change-impact-analysis.md`
- ★ 改善時間の確保モデル（Beck, Fowler） | 改善の時間が取れないとき | `evolution/03-debt-and-maintainability/improvement-time-allocation.md`
- 技術的負債の四象限（Fowler） | 見直しの優先順位を付けるとき | `architecture-design/08-change-and-evolution/technical-debt-quadrant.md`
- ホットスポット分析（Tornhill） | どこを直すと効果が大きいか示すとき | `architecture-design/08-change-and-evolution/hotspot-analysis.md`

### 場面 4: 互換性と廃止を管理する

- ★ 機能と API の廃止設計（Google, RFC 8594） | 古い API や機能を消せないとき | `evolution/04-compatibility-and-deprecation/deprecation-policy.md`
- ★ ランタイムと依存の EOL 管理 | Java や フレームワークの更新が止まっているとき | `evolution/04-compatibility-and-deprecation/runtime-and-dependency-eol.md`
- スキーマ進化と互換性（Kleppmann） | メッセージや保存形式を変えたいとき | `evolution/04-compatibility-and-deprecation/schema-evolution.md`
- API バージョニング戦略（Stripe, Zalando） | 非互換な変更をどう出すか決めるとき | `evolution/04-compatibility-and-deprecation/api-versioning-strategies.md`
- ドキュメントの腐敗と Docs as Code | ドキュメントが実装と違うとき | `evolution/04-compatibility-and-deprecation/documentation-rot.md`
- セマンティックバージョニング | ライブラリや API の互換性を利用者に約束するとき | `architecture-design/08-change-and-evolution/semantic-versioning.md`
- API 互換性のルール（Google AIP / Zalando） | この変更は互換か非互換かで判断が割れるとき | `architecture-design/03-interface-design/api-compatibility-rules.md`

## 追加候補

（索引に該当理論がなかった場合、エージェントがここに 1 行追記する: `- 理論名 | 提唱者 | 想定する場面`）
