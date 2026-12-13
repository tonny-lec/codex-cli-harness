# アーキテクチャ・設計の理論マップ: いつ、どの理論を使うか

SDLC のアーキテクチャ・設計工程に関わる理論を、テックリードが実際に遭遇する 16 の場面に分けて整理したものです。
各場面には「その場面で何が起きたら使うか」というトリガーを付け、理論ごとに個別の解説ドキュメントへリンクしています。

場面は順番に一回ずつ通るものではなく、設計判断のたびに戻ります。同じ理論が複数の場面に現れるのは意図的で、解説ドキュメントは 1 理論 1 ファイルです。

★ は「テックリード機能が空白の 8 人チーム、Java の業務システム」という前提で、先に押さえる価値が高いものです。

要求工学（上流）の理論は [`../requirements-engineering/README.md`](../requirements-engineering/README.md) にあり、両方に関わる理論（境界づけられたコンテキスト、品質特性シナリオなど）はそちらのドキュメントへリンクしています。基本設計（画面・テーブル・API・バッチ・権限・移行）の理論は [`../basic-design/README.md`](../basic-design/README.md) にあり、二時制データモデル、API 互換性のルール、Expand-Contract などは本マップのドキュメントを共有しています。下流の [詳細設計](../detailed-design/README.md)・[実装](../implementation/README.md)・[テスト・受け入れ](../testing-and-acceptance/README.md)・[リリース・デプロイ](../release-and-deployment/README.md)・[運用・保守](../operations-and-maintenance/README.md)・[進化](../evolution/README.md) の理論集も同じ形式で、本マップの変更・進化やガバナンスの理論を共有しています。

## 目次

**A. 方針を決めるとき（着手前）**
1. [新規システムの形を決める](#場面-1-新規システムの形を決める)
2. [既存システムの改修方針を決める](#場面-2-既存システムの改修方針を決める)
3. [分割線を決める](#場面-3-分割線を決める)
4. [チーム構造と設計を揃える](#場面-4-チーム構造と設計を揃える)

**B. 設計を具体化するとき**
5. [層と依存の向きを決める](#場面-5-層と依存の向きを決める)
6. [クラス・メソッドのインターフェースを設計する](#場面-6-クラスメソッドのインターフェースを設計する)
7. [ドメインモデルを作る](#場面-7-ドメインモデルを作る)
8. [データと状態を設計する](#場面-8-データと状態を設計する)
9. [外部連携・分散を設計する](#場面-9-外部連携分散を設計する)
10. [非機能を満たす設計](#場面-10-非機能を満たす設計)
11. [将来の変更に備える](#場面-11-将来の変更に備える)

**C. 判断し、伝え、維持するとき**
12. [選択肢を比較して決める](#場面-12-選択肢を比較して決める)
13. [設計を伝えて合意する](#場面-13-設計を伝えて合意する)
14. [設計が守られているか維持する](#場面-14-設計が守られているか維持する)
15. [設計をレビューする](#場面-15-設計をレビューする)
16. [障害や変更コストから設計を見直す](#場面-16-障害や変更コストから設計を見直す)

- [場面をまたぐ使い方の目安](#場面をまたぐ使い方の目安)
- [フォルダ構成](#フォルダ構成)
- [体系的に学ぶための書籍](#体系的に学ぶための書籍)

---

# A. 方針を決めるとき（着手前）

## 場面 1: 新規システムの形を決める

**トリガー:** 「マイクロサービスにすべきか」「レイヤ構成をどうするか」「最初にどこまで作り込むか」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [Monolith First とモジュラーモノリス（Fowler）](08-change-and-evolution/monolith-first-modular-monolith.md) | 分散にするか迷った時点で | 境界が確信できないなら分散しない、という判断基準 |
| [Gall の法則](08-change-and-evolution/galls-law.md) | 「新基盤を完成させてから載せ替える」計画が出たとき | 動く単純なシステムから育てる、への転換 |
| ★ [アーキテクチャ特性の上位 3 つ（Richards & Ford）](07-quality-attributes/top-three-architecture-characteristics.md) | 性能・保守性・可用性など全部を満たそうとしているとき | 上位 3 つに絞った優先順位 |
| [品質特性シナリオ（SEI）](../requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 選んだ 3 つを「測れる文」に変えるとき | 刺激・環境・応答・応答尺度で書かれた検証可能な目標 |
| [Twelve-Factor App](08-change-and-evolution/twelve-factor-app.md) | クラウドやコンテナで動かす前提が決まったとき | 設定・ログ・状態の置き場の標準 |
| [一方通行ドアと二方通行ドア（Bezos）](09-decision-and-documentation/one-way-two-way-doors.md) | 言語・DB・公開 API 形式など「戻せない判断」を洗い出すとき | 慎重に決める判断と速く決める判断の仕分け |
| [アーキテクチャスタイルの分類（Richards & Ford）](01-decomposition/architecture-styles.md) | 「モノリスかマイクロサービスか」の二択で議論が止まっているとき | サービスベースなど中間解を含む、特性で比較した選択肢 |
| [リスク駆動モデル / Just Enough Architecture（Fairbanks）](09-decision-and-documentation/risk-driven-architecture.md) | 事前設計にどれだけ時間をかけるかを決めるとき | 失敗リスクの大きさに比例した設計量 |
| [コア・支援・汎用サブドメイン（Evans）](04-domain-modeling/core-supporting-generic-subdomains.md) | 自作する場所と買う場所を分けるとき | 設計投資を集中させる領域の特定 |

## 場面 2: 既存システムの改修方針を決める

**トリガー:** 「全部書き直したい」「触るのが怖くて誰も手を入れない」「改修のたびに別の場所が壊れる」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [ストラングラーフィグ（Fowler）](08-change-and-evolution/strangler-fig.md) | 書き直し案が出たとき | 置き換えを機能単位に分割した段階的移行 |
| ★ [縫い目と特性テスト（Feathers）](08-change-and-evolution/seams-and-characterization-tests.md) | テストのないコードに手を入れる前 | 今の挙動を先に固定する安全網 |
| [腐敗防止層（Evans）](04-domain-modeling/anti-corruption-layer.md) | 旧システムの歪んだモデルが新側に染み出しそうなとき | 新旧の境界での変換層 |
| [技術的負債の比喩と四象限（Cunningham, Fowler）](08-change-and-evolution/technical-debt-quadrant.md) | 「負債返済」の優先順位を付けるとき | 無謀な負債から返す、という順序の根拠 |
| [Lehman のソフトウェア進化の法則](08-change-and-evolution/lehmans-laws.md) | 「一度直せば終わり」の前提で予算が組まれているとき | 使われるシステムは変わり続ける、という根拠 |
| [ホットスポット分析（Tornhill）](08-change-and-evolution/hotspot-analysis.md) | どこから直すか決めるとき | 変更頻度 × 複雑度で最優先箇所を特定 |
| [第二システム効果（Brooks）](08-change-and-evolution/second-system-effect.md) | 書き直し案に「今度こそ全部入れる」機能が並んでいるとき | 書き直しが肥大化する心理への名前と歯止め |
| [Branch by Abstraction（Fowler）](08-change-and-evolution/branch-by-abstraction.md) | 大きな置き換えを長期ブランチでやろうとしているとき | トランク上で常に動く状態を保つ段階的置換 |
| [ミカド法（Ellnestam & Brolund）](08-change-and-evolution/mikado-method.md) | 大きな変更を始めたら壊れる箇所が連鎖して止まらないとき | 前提条件のグラフを葉から直し、常にビルドが通る改修手順 |

## 場面 3: 分割線を決める

**トリガー:** 「どこで切るか」「パッケージ構成に規則がない」「一つの変更で 10 パッケージ触る」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [情報隠蔽（Parnas）](01-decomposition/information-hiding.md) | 切る単位を決めるとき | 機能ではなく「変わりやすい判断」で切る基準 |
| ★ [共通閉鎖の原則（Martin）](01-decomposition/common-closure-principle.md) | 「同じ理由で変わるものが散らばっている」と気付いたとき | 同じ理由で変わるクラスを同じパッケージに |
| [変動性ベース分解（Löwy）](01-decomposition/volatility-based-decomposition.md) | 業務のどの部分が将来変わりやすいかを軸に分解を検討するとき | 変動性を封じ込めるコンポーネント構成 |
| ★ [境界づけられたコンテキスト（Evans）](../requirements-engineering/04-analysis/bounded-context.md) | 同じ言葉の意味が部門で違うとき | 意味が変わる場所を境界にする |
| [イベントストーミング（Brandolini）](../requirements-engineering/03-elicitation/event-storming.md) | 境界の候補が見えないとき | 業務イベントの流れから集約と境界を発見 |
| [深いモジュール（Ousterhout）](01-decomposition/deep-modules.md) | 切った結果、薄いクラスが大量にできてしまったとき | 小さなインターフェースの奥に大きな機能、という統合基準 |
| [アーキテクチャ量子と分散モノリス（Ford）](01-decomposition/architecture-quantum.md) | 引いた境界が本当に独立しているか確かめたいとき | 「別々にデプロイできるか」で境界を検証する基準 |
| [コンテキストマップ（Evans / Vernon）](04-domain-modeling/context-map.md) | 境界の間をどう繋ぐかを決めるとき | Shared Kernel・Customer-Supplier・Conformist など関係の型 |
| [サービス粒度の分解因子と統合因子（Ford ほか）](01-decomposition/service-granularity.md) | 切りすぎか、くっつけすぎかで揉めているとき | 分割を促す力と統合を促す力の一覧で粒度を決める |

## 場面 4: チーム構造と設計を揃える

**トリガー:** 「設計を決めたのに担当の分け方と食い違う」「誰のコードか分からない」「新人が戦力化しない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [コンウェイの法則と逆コンウェイ戦略](01-decomposition/conways-law.md) | モジュール境界を決めるとき | 境界とオーナーを同時に決める根拠 |
| [Team Topologies（Skelton & Pais）](01-decomposition/team-topologies.md) | 8 人の中で「共通基盤担当」と「機能担当」を分けるか判断するとき | 4 つのチームタイプと 3 つのインタラクションモード |
| ★ [認知負荷（Sweller / Team Topologies）](01-decomposition/cognitive-load.md) | 一人が抱える文脈が多すぎて品質が落ちているとき | 分割の指標としての認知負荷 |
| [コードオーナーシップの 3 類型（Fowler）](01-decomposition/code-ownership.md) | 強い所有・弱い所有・集団所有のどれにするか決めるとき | チーム規模と成熟度に応じた所有形態 |

# B. 設計を具体化するとき

## 場面 5: 層と依存の向きを決める

**トリガー:** 「サービス層から JDBC を直接呼んでいる」「循環依存」「ビジネスロジックが DB なしでテストできない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [依存関係逆転の原則（Martin）](02-layers-and-dependencies/dependency-inversion-principle.md) | 上位方針が下位の実装を import しているとき | 両方が抽象に依存する構造 |
| [安定依存・安定抽象の原則（Martin）](02-layers-and-dependencies/stable-dependencies-and-abstractions.md) | パッケージ間の依存の向きを決めるとき | 変わりにくい方へ依存させる指標（不安定度・抽象度） |
| ★ [ヘキサゴナル / クリーンアーキテクチャ](02-layers-and-dependencies/hexagonal-and-clean-architecture.md) | ドメインロジックが厚く、外部との接点が複数あるとき | ポートとアダプタで外部を差し替え可能に |
| [厳格な層と緩やかな層（Buschmann, POSA）](02-layers-and-dependencies/strict-and-relaxed-layering.md) | 「層を飛ばして呼んでよいか」で揉めたとき | どちらかを明文化した層の規則 |
| [関心の分離（Dijkstra）](02-layers-and-dependencies/separation-of-concerns.md) | ログ・トランザクション・認可が各所に散っているとき | 横断的関心事の分離 |
| [Transaction Script と Domain Model（Fowler, PoEAA）](02-layers-and-dependencies/transaction-script-vs-domain-model.md) | ロジックが薄い部分にまでヘキサゴナルを適用しようとしているとき | 薄いなら手続きでよい、という使い分け |
| [非循環依存の原則と再利用・リリース等価の原則（Martin）](02-layers-and-dependencies/acyclic-dependencies-and-reuse-release.md) | パッケージ間に循環依存が見つかったとき | 循環を切る手順と、ArchUnit で検査する根拠 |
| [Vertical Slice Architecture（Bogard）](02-layers-and-dependencies/vertical-slice-architecture.md) | 一つの機能を触るのに全層のファイルを開いているとき | 層でなく機能で縦に切る選択肢 |
| [PoEAA のパターン（Fowler）](02-layers-and-dependencies/poeaa-patterns.md) | Spring の @Service・Repository・EntityManager が何の役割かを説明したいとき | Service Layer・Repository・Unit of Work・Data Mapper の語彙 |
| [依存性注入と IoC コンテナ（Fowler）](02-layers-and-dependencies/dependency-injection.md) | コンストラクタの引数が増え続ける、循環依存の警告が出るとき | 注入方式の選択と、注入過多を責務過多の兆候と読む基準 |

## 場面 6: クラス・メソッドのインターフェースを設計する

**トリガー:** 「引数が 8 個」「呼び出し側が相手の内部構造を知っている」「getter で取り出して外で判断している」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [結合度と凝集度（Constantine）](03-interface-design/coupling-and-cohesion.md) | レビューで「密結合」と言いたいとき | どの段階の結合かを名指しできる語彙 |
| ★ [深いモジュール（Ousterhout）](01-decomposition/deep-modules.md) | インターフェースが広く実装が薄いクラスを見つけたとき | 統合すべきかの判断基準 |
| [Tell, Don't Ask](03-interface-design/tell-dont-ask.md) | 呼び出し側が状態を取り出して判断しているとき | 判断を持ち主に移す設計 |
| [デメテルの法則](03-interface-design/law-of-demeter.md) | `a.getB().getC().doX()` の連鎖があるとき | 直接の友達とだけ話す構造 |
| [コマンド・クエリ分離（Meyer）](03-interface-design/command-query-separation.md) | 値を返すメソッドが副作用も持っているとき | 問い合わせと命令の分離 |
| [契約による設計（Meyer）](../requirements-engineering/05-specification/design-by-contract.md) | 事前条件・事後条件が暗黙で、呼び出し側と食い違うバグが出るとき | 責任の所在が明確な契約 |
| [インターフェース分離の原則（Martin）](03-interface-design/interface-segregation-principle.md) | 実装クラスが使わないメソッドを強制されているとき | 利用者ごとに分けた小さなインターフェース |
| [最小驚きの原則](03-interface-design/principle-of-least-astonishment.md) | 名前から想像する挙動と実装が違うと指摘されたとき | 命名と挙動の一致 |
| [Consumer-Driven Contracts（Robinson）](03-interface-design/consumer-driven-contracts.md) | 提供側の変更で利用側が壊れたことに、本番で気付いたとき | 利用側の期待を CI で検証する契約 |
| [Hyrum の法則](03-interface-design/hyrums-law.md) | 「仕様外の挙動だから変えてよい」と言われたとき | 観測可能な挙動はすべて依存される、という前提 |
| [例外設計とエラー処理の方針（Bloch）](03-interface-design/exception-design.md) | catch して握りつぶす、何でも RuntimeException、のレビュー指摘が繰り返されるとき | 回復可能性とリトライ可否で分類した例外の方針 |
| [API 互換性のルール（Google AIP / Zalando）](03-interface-design/api-compatibility-rules.md) | この変更は互換か非互換かで判断が割れるとき | 互換・非互換の変更を列挙したチェックリスト |

## 場面 7: ドメインモデルを作る

**トリガー:** 「ビジネスルールがどこにあるか分からない」「エンティティが getter/setter だけ」「不変条件が守られていない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [ユビキタス言語（Evans）](../requirements-engineering/04-analysis/ubiquitous-language.md) | コード上の名前と業務用語がずれているとき | コードと会話で同じ言葉 |
| [貧血ドメインモデル（Fowler）](04-domain-modeling/anemic-domain-model.md) | エンティティにロジックがなく、サービス層が肥大化しているとき | ロジックをモデルに戻す判断 |
| [エンティティ・値オブジェクト・集約（Evans）](04-domain-modeling/entity-value-object-aggregate.md) | 同一性で区別すべきものと値で区別すべきものが混ざっているとき | モデル要素の分類と整合性の単位 |
| [集約設計の 4 原則（Vernon）](04-domain-modeling/aggregate-design-rules.md) | 集約が巨大化し、一つの更新で大量の行をロックしているとき | 1 トランザクション 1 集約、ID 参照、結果整合性 |
| [不変条件と常に正しいドメインモデル](04-domain-modeling/invariants-always-valid.md) | オブジェクトが「一時的に不正な状態」を取れてしまうとき | コンストラクタとファクトリで守る不変条件 |
| [Parse, don't validate（King）](04-domain-modeling/parse-dont-validate.md) | 同じ入力検証が複数の層で繰り返されているとき | 検証済みであることを型で表す値オブジェクト |
| [ドメインイベント（Evans / Vernon）](04-domain-modeling/domain-events.md) | 一つの操作で複数の集約を同時に更新しているとき | 出来事をモデル要素にして集約間の結合を切る |

## 場面 8: データと状態を設計する

**トリガー:** 「どのテーブルが真実か分からない」「同時更新で壊れる」「履歴が必要と後から言われた」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| [単一の真実源（SSOT）](05-data-and-state/single-source-of-truth.md) | 同じ事実が複数箇所に保持され、食い違うとき | 正本と派生の区別 |
| [正規化と意図的な非正規化](05-data-and-state/normalization-and-denormalization.md) | 読み取り性能のために重複を持たせるか判断するとき | 理由を残した非正規化 |
| [楽観ロックと悲観ロック](05-data-and-state/optimistic-and-pessimistic-locking.md) | 同時更新の競合が発生したとき | 競合頻度で選ぶロック方式 |
| [冪等性](05-data-and-state/idempotency.md) | リトライや再送で二重登録が起きるとき | 何度実行しても結果が同じ操作 |
| [イベントソーシングと CQRS（Young, Fowler）](05-data-and-state/event-sourcing-and-cqrs.md) | 「なぜこの状態になったか」の履歴が業務要件のとき | 履歴を正本にする設計と、使わない判断 |
| [Transactional Outbox（Richardson）](05-data-and-state/outbox-pattern.md) | DB 更新とメッセージ送信を両方確実に行いたいとき | 二重書き込み問題の回避 |
| [二時制データモデル（Snodgrass）](05-data-and-state/bitemporal-data-model.md) | 遡及訂正や「あの時点で何が正しかったか」の照会が要件のとき | 有効時間と記録時間を分けたスキーマ |
| [配信保証の 3 種と重複排除（Kleppmann）](06-distributed-systems/delivery-guarantees.md) | 「メッセージを確実に 1 回だけ届けて」と言われたとき | exactly-once は処理側で作る、という前提の共有 |

## 場面 9: 外部連携・分散を設計する

**トリガー:** 「外部 API を呼ぶ」「サービスを分ける」「非同期にしたい」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [分散コンピューティングの 8 つの誤信](06-distributed-systems/fallacies-of-distributed-computing.md) | ネットワーク越しの呼び出しを追加する全ての場面で | 前提の点検リスト |
| ★ [安定性パターン（Nygard）](06-distributed-systems/stability-patterns.md) | 外部呼び出しにタイムアウト・サーキットブレーカー・バルクヘッドを入れるかを決めるとき | カスケード障害への設計時の対策 |
| [CAP 定理と PACELC](06-distributed-systems/cap-and-pacelc.md) | レプリカやキャッシュを入れて「古いデータを読んでよいか」を決めるとき | 一貫性と可用性・遅延のトレードオフ |
| [同期呼び出しと非同期メッセージング（Hohpe & Woolf）](06-distributed-systems/sync-vs-async-messaging.md) | 呼び出し側が結果を待つ必要があるか判断するとき | 時間的結合を切るかの判断 |
| [Saga（Garcia-Molina）](06-distributed-systems/saga-pattern.md) | 複数サービスにまたがる更新で分散トランザクションを避けたいとき | 補償トランザクションによる整合 |
| [結果整合性](06-distributed-systems/eventual-consistency.md) | 非同期にした結果、「一瞬合わない」ことを業務側と合意するとき | 許容できる不整合の窓 |
| [Tolerant Reader と Postel の法則](06-distributed-systems/tolerant-reader-postel.md) | 相手側の API 変更で自分が壊れないようにするとき | 必要な項目だけ読む受信側 |
| [腐敗防止層（Evans）](04-domain-modeling/anti-corruption-layer.md) | 外部システムのモデルを自分のドメインに持ち込みたくないとき | 境界での変換層 |
| [統合の 4 スタイル（Hohpe & Woolf）](06-distributed-systems/integration-styles.md) | 他システムとの連携方式を初めて決めるとき | ファイル・共有 DB・RPC・メッセージングの比較軸 |
| [BFF（Newman）](06-distributed-systems/backend-for-frontend.md) | 画面の種類ごとに API の要求が食い違い始めたとき | フロントごとの集約層と、その所有権 |
| [リトライ・バックオフ・ジッター（Brooker）](06-distributed-systems/retry-backoff-jitter.md) | 障害時にリトライが下流をさらに倒したとき | 再送を分散し上限を持つリトライ方針 |

## 場面 10: 非機能を満たす設計

**トリガー:** 「遅い」「落ちる」「誰でも見えてしまう」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [品質特性シナリオ（SEI）](../requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 「速く」を数値と条件に変換するとき | 検証可能な非機能要求 |
| [ATAM（SEI）](07-quality-attributes/atam.md) | 複数の候補設計を品質特性で比較評価するとき | 感度点・トレードオフ点・リスクの一覧 |
| [リトルの法則と待ち行列理論](07-quality-attributes/littles-law-and-queueing.md) | スレッドプール・コネクションプール・キューの大きさを決めるとき | L = λW による容量の根拠 |
| [アムダールの法則](07-quality-attributes/amdahls-law.md) | 並列化で高速化を狙うとき | 逐次部分が決める高速化の上限 |
| [キャッシュの階層と無効化](07-quality-attributes/caching-and-invalidation.md) | 読み取り負荷を下げたいとき | 無効化方針を先に決めたキャッシュ設計 |
| [N+1 問題](07-quality-attributes/n-plus-one-problem.md) | ORM 経由で一覧が遅いとき | フェッチ戦略の見直し |
| [冗長性と単一障害点](07-quality-attributes/redundancy-and-spof.md) | 可用性目標が決まったとき | 落ちてはいけない箇所の特定と冗長化 |
| [最小権限と多層防御（Saltzer & Schroeder）](07-quality-attributes/least-privilege-and-defense-in-depth.md) | 認可の設計や外部公開の設計をするとき | セキュリティ設計原則 |
| [テールレイテンシ（Dean & Barroso）](07-quality-attributes/tail-latency.md) | 平均応答は速いのに遅い体験の苦情が来るとき | p99 で語る計測と、扇形呼び出しでの悪化の説明 |
| [脅威モデリングと STRIDE（Shostack）](07-quality-attributes/threat-modeling-stride.md) | 外部公開や認可の設計で「何から守るか」が曖昧なとき | 脅威の列挙と対策の対応表 |
| [設計に組み込む可観測性（Majors ほか）](07-quality-attributes/observability-by-design.md) | 障害の原因が「ログがなくて分からない」で終わるとき | 相関 ID・構造化ログ・トレースを境界設計に含める原則 |
| [Universal Scalability Law（Gunther）](07-quality-attributes/universal-scalability-law.md) | スレッドやインスタンスを増やしたら遅くなったとき | コヒーレンスコストを含む性能の予測式 |

## 場面 11: 将来の変更に備える

**トリガー:** 「将来のために汎用化しておきたい」「API 変更で利用者が壊れる」「削除できないフィールドが増える」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [YAGNI と投機的汎用性（Fowler）](08-change-and-evolution/yagni-and-speculative-generality.md) | 「将来使うかも」で抽象化が提案されたとき | 今の要件だけで判断する根拠 |
| [最終責任時点（Poppendieck）](../requirements-engineering/07-prioritization/real-options-last-responsible-moment.md) | 決めないと損失が出る時点を確認し、それまで選択肢を閉じないとき | 決定を遅らせる価値と期限 |
| [保護された変動性（Larman, GRASP）](08-change-and-evolution/protected-variations.md) | 変わる箇所が分かっているとき | そこだけインターフェースで包む設計 |
| [開放閉鎖の原則（Meyer / Martin）](08-change-and-evolution/open-closed-principle.md) | 拡張のたびに既存コードを書き換えているとき | 拡張に開き、修正に閉じた構造 |
| [Expand-Contract（Parallel Change）](08-change-and-evolution/expand-contract.md) | DB スキーマや API を無停止で変えるとき | 追加→移行→削除の手順 |
| [セマンティックバージョニング](08-change-and-evolution/semantic-versioning.md) | ライブラリや API の互換性を利用者に約束するとき | 互換性の約束の形式 |
| [フィーチャートグル（Hodgson）](08-change-and-evolution/feature-toggles.md) | 未完成の変更を本番に出したいとき | トグルの分類と寿命の管理 |
| [三度目の法則（Roberts / Fowler）](08-change-and-evolution/rule-of-three.md) | 2 回目の重複で共通化の提案が出たとき | 3 回目まで待つ、という抽象化の目安 |
| [犠牲的アーキテクチャ（Fowler）](08-change-and-evolution/sacrificial-architecture.md) | 「いずれ作り直す」と皆が思いながら誰も言わないとき | 捨てる前提と捨てやすさの設計 |

# C. 判断し、伝え、維持するとき

## 場面 12: 選択肢を比較して決める

**トリガー:** 「A 案と B 案でどちらか」「議論が好みで平行線」「決めたのに蒸し返される」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [アーキテクチャの定義とトレードオフの法則（Richards & Ford）](09-decision-and-documentation/architecture-tradeoff-laws.md) | 「正解」を探す議論を「何を捨てるか」に変えるとき | 全てはトレードオフ、なぜ が どう より重要 |
| ★ [品質特性シナリオ（SEI）](../requirements-engineering/04-analysis/quality-attribute-scenarios.md) | 比較の物差しを決めるとき | シナリオによる採点 |
| [一方通行ドアと二方通行ドア（Bezos）](09-decision-and-documentation/one-way-two-way-doors.md) | 戻せる判断なら試して決め、戻せない判断だけ会議で決めるとき | 判断の重さの仕分け |
| [スパイク（XP）](09-decision-and-documentation/spike.md) | 情報不足で決められないとき | 時間を区切った試作 |
| [不確実性のコーン](../requirements-engineering/01-problem-framing/cone-of-uncertainty.md) | 「今決めろ」と言われたが情報が足りないとき | 確定時期の交渉材料 |
| ★ [ADR（Nygard）](09-decision-and-documentation/adr.md) | 決めた瞬間に | 蒸し返しへの回答になる決定記録 |
| [セットベース設計（Ward / Poppendieck）](09-decision-and-documentation/set-based-design.md) | 情報不足なのに 1 案に絞って進めようとしているとき | 複数案を並走させ情報が増えるごとに絞る進め方 |

## 場面 13: 設計を伝えて合意する

**トリガー:** 「図が通じない」「文書を読んでもらえない」「レビューで設計の話にならない」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [C4 モデル（Brown）](09-decision-and-documentation/c4-model.md) | 図の粒度を揃えるとき | Context / Container / Component / Code の 4 段 |
| ★ [ADR（Nygard）](09-decision-and-documentation/adr.md) | 判断の理由を伝えるとき | 文脈・決定・結果の 1 ページ |
| [デザインドキュメント（Google 式）](09-decision-and-documentation/design-docs.md) | コードを書く前に設計を合意したいとき | 目標・非目標・代替案・トレードオフの順の文書 |
| [RFC プロセス](09-decision-and-documentation/rfc-process.md) | 影響が複数人に及ぶ変更で、非同期にコメントを集めたいとき | 非同期の合意形成手順 |
| [arc42（Starke & Hruschka）](09-decision-and-documentation/arc42.md) | システム全体の設計文書の目次に迷ったとき | 12 章のテンプレート |
| [第二法則「なぜ が どう より重要」](09-decision-and-documentation/architecture-tradeoff-laws.md) | 文書が実装手順だけで、理由がないとき | 理由を残す文書の書き方 |

## 場面 14: 設計が守られているか維持する

**トリガー:** 「決めたルールが数ヶ月で崩れる」「自分が見ていないと崩れる」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [適応度関数と進化的アーキテクチャ（Ford, Parsons, Kua）](10-governance-and-review/fitness-functions.md) | 守りたい制約を CI で自動検査に変えるとき | 人に依存しない設計の維持 |
| ★ [アーキテクチャテスト（ArchUnit）](10-governance-and-review/archunit.md) | Java で依存の向き・循環・命名規則を検査するとき | 適応度関数の具体的な実装 |
| [割れ窓理論](10-governance-and-review/broken-windows.md) | 「ここは元から汚い」が放置の言い訳になっているとき | 小さな乱れを放置しない根拠 |
| [ボーイスカウトルール](10-governance-and-review/boy-scout-rule.md) | 大規模リファクタの時間が取れないとき | 触った箇所だけ良くする習慣 |
| [依存グラフの可視化](10-governance-and-review/dependency-graph-visualization.md) | ルール違反がどこから始まったか説明するとき | 循環と違反の可視化 |
| [アーキテクチャの侵食とドリフト（Perry & Wolf）](10-governance-and-review/architecture-erosion.md) | 設計意図と実装が離れていく理由を説明するとき | 侵食とドリフトの区別と、原因別の対策 |
| [Chaos Engineering と Game Day（Netflix, Rosenthal & Jones）](10-governance-and-review/chaos-engineering.md) | 入れた安定性パターンが本当に効くか確かめたいとき | 定常状態を定義して障害を注入する検証手順 |

## 場面 15: 設計をレビューする

**トリガー:** 「PR レビューが typo 指摘で終わる」「設計の問題が実装後に見つかる」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [結合度と凝集度（Constantine）](03-interface-design/coupling-and-cohesion.md) | 指摘を主観でなく名前で伝えるとき | 共通語彙 |
| ★ [コードの臭い（Beck, Fowler）](10-governance-and-review/code-smells.md) | 指摘を主観でなく名前で伝えるとき | 臭いと対応するリファクタリングの対応表 |
| [GRASP（Larman）](10-governance-and-review/grasp.md) | 「この責務はどのクラスが持つべきか」を判断するとき | 情報エキスパート・生成者・コントローラなど 9 パターン |
| [SOLID（Martin）](10-governance-and-review/solid.md) | 指摘の根拠を原則名で示すとき | 5 原則の要約 |
| [実装前レビュー（デザインドキュメント / RFC）](09-decision-and-documentation/design-docs.md) | 設計の問題が PR 段階で見つかって手戻りしているとき | レビューの時点を前に動かす |
| [小さな変更（Small CLs）](10-governance-and-review/small-changes.md) | PR が大きすぎて設計まで目が届かないとき | レビュー可能な変更サイズ |
| [シンプルな設計の 4 原則（Beck）](10-governance-and-review/four-rules-of-simple-design.md) | 「良い設計」の基準を主観でなく示したいとき | 優先順の付いた 4 つの基準 |
| [本質的複雑性と偶有的複雑性（Brooks）](10-governance-and-review/essential-and-accidental-complexity.md) | 「複雑すぎる」という指摘に反論が返ってくるとき | 業務由来か作り方由来かを分ける問い |

## 場面 16: 障害や変更コストから設計を見直す

**トリガー:** 「同じ箇所で障害が繰り返す」「変更のたびに同じファイル群を触る」

| 理論 | いつ使うか | 何が得られるか |
|---|---|---|
| ★ [非難なきポストモーテム（Google SRE, Allspaw）](10-governance-and-review/blameless-postmortem.md) | 障害の再発防止を設計課題に翻訳するとき | 仕組みの欠陥に焦点を当てた振り返り |
| [ホットスポット分析（Tornhill）](08-change-and-evolution/hotspot-analysis.md) | どこを直すと効果が大きいか、変更履歴から示すとき | 変更頻度 × 複雑度の優先順位 |
| [変更結合（Tornhill）](08-change-and-evolution/temporal-coupling.md) | 別々のはずのファイルが常に同じコミットで変わっているとき | 境界が間違っている兆候の検出 |
| [技術的負債の四象限（Fowler）](08-change-and-evolution/technical-debt-quadrant.md) | 見直しの優先順位を付けるとき | 負債の分類 |
| [Lehman のソフトウェア進化の法則](08-change-and-evolution/lehmans-laws.md) | 見直しの時間を確保する根拠を経営側に示すとき | 複雑性は放置すると増える、という法則 |

---

## 場面をまたぐ使い方の目安

- **品質特性シナリオ** は場面 1・10・12 に出てきます。設計の議論の物差しが常にそれだからです。
- **ADR と C4** は場面 12〜15 に繰り返し出ます。判断はこの形で残し、この粒度で伝える、が既定になると他の理論はその中に収まります。
- **最初の 3 ヶ月** なら、情報隠蔽・結合度と凝集度・深いモジュールで「良い分割とは何か」の語彙を作り、ADR と C4 でチームに見える形で残し、Monolith First と適応度関数で「今のシステムをどう扱うか」の方針を決める、の 7 つが目安です。
- **分散系（場面 9）** は、外部 API 呼び出しの設計レビューで一度は必ず使うので、そのときに読むと定着します。

## フォルダ構成

ドキュメントは場面ではなく主題で分類しています（同じ理論が複数の場面に現れるため）。

| フォルダ | 主題 |
|---|---|
| `01-decomposition/` | 分割の原理、チームと組織 |
| `02-layers-and-dependencies/` | 層と依存の向き |
| `03-interface-design/` | クラス・メソッドのインターフェース |
| `04-domain-modeling/` | ドメインモデル |
| `05-data-and-state/` | データと状態 |
| `06-distributed-systems/` | 分散・外部連携 |
| `07-quality-attributes/` | 非機能を満たす設計 |
| `08-change-and-evolution/` | 変更・進化・レガシー |
| `09-decision-and-documentation/` | 判断と記録 |
| `10-governance-and-review/` | 維持とレビュー |

各ドキュメントは共通テンプレート（概要／提唱者と出典／中核となる考え方／設計での使いどころ／具体例／注意点と限界／関連する理論／参考文献・リンク）で書かれています。参考 URL は Web 検索で実在を確認したもののみです。

## 体系的に学ぶための書籍

- Mark Richards, Neal Ford『ソフトウェアアーキテクチャの基礎』: 場面 1・10・12 の背景。アーキテクチャ特性とトレードオフの考え方。
- Robert C. Martin『Clean Architecture』: 場面 3・5・11 のコンポーネント原則と依存の向き。
- John Ousterhout『A Philosophy of Software Design』: 場面 3・6 の「深いモジュール」と複雑性の定義。
- Eric Evans『エリック・エヴァンスのドメイン駆動設計』: 場面 7・9 のモデル要素と境界。
- Michael Nygard『Release It! 第 2 版』: 場面 9 の安定性パターン。
- Michael Feathers『レガシーコード改善ガイド』: 場面 2 の縫い目と特性テスト。
- Neal Ford, Rebecca Parsons, Patrick Kua『進化的アーキテクチャ』: 場面 14 の適応度関数。
- Adam Tornhill『Your Code as a Crime Scene 第 2 版』: 場面 2・16 のホットスポット分析。
- George Fairbanks『Just Enough Software Architecture』: 場面 1 のリスク駆動モデル。事前設計の量を決める考え方。
- Martin Kleppmann『データ指向アプリケーションデザイン』: 場面 8・9 の配信保証・整合性の基礎。
- Adam Shostack『Threat Modeling: Designing for Security』: 場面 10 の STRIDE。
- Frederick P. Brooks Jr.『人月の神話』: 場面 2・15 の第二システム効果と本質的複雑性。
- Gregor Hohpe, Bobby Woolf『エンタープライズ統合パターン』: 場面 9 の統合スタイルとメッセージング。
- Martin Fowler『エンタープライズアプリケーションアーキテクチャパターン』: 場面 5 の層パターン。
- Neal Ford ほか『ソフトウェアアーキテクチャ・ハードパーツ』: 場面 3 のサービス粒度、アーキテクチャ量子。
