# 状態機械の実装（State Machine Implementation）

> 状態遷移表（状態 × イベント → 次状態・アクション）をコードより先に書き、状態数と複雑さに応じて enum + 遷移表・State パターン・sealed 型 + switch のどれで実装するかを選び、不正な遷移はもみ消さずに例外として扱う、という実装規律。

## 概要
状態機械（有限状態機械、Finite State Machine）は、対象が取りうる状態を有限個に区切り、イベントごとの遷移を表として定義するモデルである。GoF は 1994 年の *Design Patterns* で State パターンを示し、状態ごとの振る舞いを別クラスに分離してオブジェクトが「自分の状態に応じて振る舞いを変える」実装方法を体系化した。一方 David Harel は 1987 年の論文 "Statecharts: A Visual Formalism for Complex Systems"（*Science of Computer Programming*, Vol.8, pp.231-274）で、状態のネスト（階層状態）、複数の状態機械の並行実行、直前のサブ状態を覚えておく履歴状態など、素朴な有限状態機械では表現しづらい複雑なシステムのための拡張表記「statechart」を提案した。この考え方は UML のステートマシン図に取り込まれ、Spring エコシステムでは Spring Statemachine としてライブラリ化されていたが、2026 年 7 月にプロジェクトはアーカイブされメンテナンスが終了している。業務システムの多くのワークフロー（承認、注文、配送）は Harel の全機能を必要とせず、遷移表を明示するだけの単純な実装で足りることが多い。

## 提唱者と出典
- GoF（Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides）: *Design Patterns*（1994 年）の State パターン。
- David Harel: "Statecharts: A Visual Formalism for Complex Systems", *Science of Computer Programming*, Vol.8（1987 年）, pp.231-274。
- Spring Statemachine（Spring 公式プロジェクトとして開発されていたフレームワーク。2026 年 7 月にアーカイブされ、新規開発は終了している）。

## 中核となる考え方
- **遷移表を先に書く**: 状態 × イベント → 次状態・アクションの表を実装前に作ることで、不正遷移や遷移の考慮漏れをコードを書く前に洗い出せる。
- **状態数と複雑さで実装方式を選ぶ**: 状態が少なく振る舞いの差が小さいなら enum + 遷移表、状態ごとに振る舞いが大きく異なるなら State パターン（GoF）、Java 17 以降で分岐の網羅性チェックを効かせたいなら sealed + switch を選ぶ。
- **不正遷移は例外にする**: 遷移表にない（現在状態、イベント）の組み合わせが来たら、暗黙に無視せず例外を投げるか、少なくとも監視できる形でログに残す。
- **遷移はイベントとして記録する**: 状態そのものだけでなく「いつ、何が起きて遷移したか」を記録すると、監査や障害調査、後続処理のトリガーに使える。ドメインイベントとの接点でもある。
- **階層状態・履歴状態は必要になってから導入する**: Harel の statechart が提案する状態のネスト・並行・履歴は表現力が高いが、業務システムの多くのワークフローは単純な有限状態機械で十分であり、先取りする理由は薄い。

## 設計での使いどころ
### いつ使うか（トリガー）
- ステータス列を持つエンティティに、遷移ロジックが if 文としてサービスクラスのあちこちに散らばっているとき。
- 「このステータスからこのステータスへの遷移は許可されるか」がコードを読まないと分からないとき。
- 承認・注文・配送などのワークフローの状態遷移を新規設計するとき。
- 状態遷移のテストが、実際に起こりうる状態とイベントの組み合わせを網羅できていないとき。

### 何が得られるか
- エンジニアでない関係者とも共有できる、遷移表という成果物。
- 不正遷移をコンパイル時（sealed + switch の場合）または早期の実行時にはじける設計。
- 状態ごとの振る舞いの差分が一箇所にまとまり、変更箇所が予測しやすくなる。

### 使い方の手順
1. 状態の集合とイベントの集合を業務の言葉で洗い出し、遷移表（状態 × イベント → 次状態）を作る。
2. 遷移表にない組み合わせをすべて「不正遷移」として扱う方針を決め、例外を投げるかログに残すかを決める。
3. 状態数が 5 個程度以下で振る舞いの差が小さいなら、enum と `Map<State, Map<Event, State>>`（または switch）で実装する。
4. 状態ごとに保持するデータや処理が大きく異なるなら、sealed interface + record（Java 17 以降）か GoF の State パターンを検討する。
5. 遷移が起きるたびにドメインイベントとして記録し、監査ログや後続処理（通知、集計）のトリガーにする。
6. 階層状態や並行状態が本当に必要になった段階で、専用ライブラリの導入を検討する。ただし現時点で有力な選択肢だった Spring Statemachine はアーカイブ済みであることに注意する。

## 具体例
8 人チームが担当する社内購買システムでは、`PurchaseRequest` の承認ロジックが 3 つのサービスクラスにまたがる if 文として書かれており、半年間で「却下済みなのに発送処理が走った」という不具合が 2 件発生していた。テックリード役のメンバーがまず状態とイベントを business アナリストと 1 時間のワークショップで洗い出し、5 状態・5 イベントの遷移表を作った上で、次のように enum と遷移表で実装し直した。

```java
public enum PurchaseStatus { DRAFT, PENDING_APPROVAL, APPROVED, REJECTED, CANCELLED }
public enum PurchaseEvent { SUBMIT, APPROVE, REJECT, CANCEL }

private static final Map<PurchaseStatus, Map<PurchaseEvent, PurchaseStatus>> TRANSITIONS = Map.of(
        DRAFT, Map.of(SUBMIT, PENDING_APPROVAL, CANCEL, CANCELLED),
        PENDING_APPROVAL, Map.of(APPROVE, APPROVED, REJECT, REJECTED, CANCEL, CANCELLED)
);

public PurchaseStatus transition(PurchaseStatus current, PurchaseEvent event) {
    PurchaseStatus next = TRANSITIONS.getOrDefault(current, Map.of()).get(event);
    if (next == null) {
        throw new IllegalStateException(current + " では " + event + " を受け付けない");
    }
    return next;
}
```

遷移表の導入後、既存の 40 件のテストケースのうち 6 件が実は遷移表に存在しない組み合わせを想定していたことが判明し、要件の誤解が明らかになった。実装から 2 か月間、不正な状態遷移に起因する不具合は発生していない。

## 注意点と限界
- **遷移表が正しくても業務ルールが正しいとは限らない**: 状態機械は「許される遷移かどうか」のガードにすぎず、遷移時の業務条件（承認権限の有無など）は別途チェックが必要になる。
- **状態爆発に注意する**: 支払い状態と配送状態のように独立して変化しうる複数の側面を 1 つの状態機械に詰め込むと、組み合わせ数が掛け算で増える。側面ごとに状態機械を分けるべきである。
- **専用フレームワーク導入のコスト**: Spring Statemachine のような専用フレームワークは学習コストと依存関係が大きく、単純な有限状態機械にはオーバースペックになりやすい。しかも 2026 年 7 月にアーカイブされており、新規採用は推奨しづらい。
- **8 人チームでは過剰になる条件**: 状態が 3 つ以下で遷移がほぼ一本道のワークフローに、階層状態や並行状態を含む Harel の statechart の全機能を持ち込むのは過剰である。enum と素直な遷移表で十分なことが多い。
- **遷移の網羅テストがなければ形骸化する**: 状態 × イベントの組み合わせを網羅するテスト文化がないと、遷移表を作っても実装との乖離に気づけないまま放置される。

## 関連する理論
- [状態遷移とデータフロー](../../requirements-engineering/04-analysis/state-transition-and-dataflow.md) — 要件段階で状態遷移を洗い出す手法との接続。
- [ワークフローパターン](../../basic-design/05-workflow-and-authorization/workflow-patterns.md) — 承認フローなど業務ワークフローの型との対応。
- [代数的データ型とデータ指向プログラミング](algebraic-data-types.md) — sealed + switch による状態機械実装の型設計の基盤。
- [GoF デザインパターンの使いどころと乱用](../01-class-and-object/gof-patterns-usage.md) — State パターンをいつ選び、いつ避けるかの判断基準。
- [ドメインイベント](../../architecture-design/04-domain-modeling/domain-events.md) — 状態遷移を記録・伝播する具体的な手段。

## 参考文献・リンク
- GoF *Design Patterns*（1994 年）の State パターン（書名のみ）。
- David Harel "Statecharts: A Visual Formalism for Complex Systems", *Science of Computer Programming*, Vol.8（1987）: https://doi.org/10.1016/0167-6423(87)90035-9
- Spring Statemachine（GitHub, 2026 年 7 月アーカイブ）: https://github.com/spring-projects/spring-statemachine
