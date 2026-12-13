# 結合度と凝集度（Coupling and Cohesion）

> モジュール同士の依存の強さ（結合度）は低く、モジュール内部の要素の関連の強さ（凝集度）は高くせよ、という構造化設計に由来するモジュール分割の基本尺度。

## 概要
結合度（coupling）と凝集度（cohesion）は、システムをモジュールに分割したときの「分け方の良さ」を測る 2 つの尺度である。Larry Constantine が 1960 年代半ばに構造化設計（Structured Design）の一部として考案し、1974 年に Wayne Stevens、Glenford Myers との共著論文 "Structured Design"（IBM Systems Journal）で広く公表された。この論文は同誌史上最多の別刷り請求を集めたと記録されており、その後 Yourdon と Constantine の書籍 *Structured Design*（1979 年、Prentice-Hall）で体系化された。結合度は「モジュール間の相互依存の度合い」、凝集度は「モジュール内の要素が単一の目的にどれだけ結び付いているか」を表し、両者は「凝集度を高めれば結合度は下がる」という関係にある。もとは手続き型のモジュール向けだったが、クラス、パッケージ、サービスにもそのまま適用できる。

## 提唱者と出典
- Larry L. Constantine: 1960 年代半ばに概念を考案。1968 年に最初の発表があり、1974 年の論文で再説された（IEEE Computer Society の Computer Pioneers の記述による）。
- W. P. Stevens, G. J. Myers, L. L. Constantine: "Structured Design," *IBM Systems Journal*, Vol. 13, No. 2, pp. 115–139 (1974)。結合度、凝集度、構造図（structure chart）を紹介した原典。
- Edward Yourdon, Larry L. Constantine: *Structured Design: Fundamentals of a Discipline of Computer Program and Systems Design* (Prentice-Hall, 1979)。1975 年の Yourdon Press 版を改訂したもの。7 段階の凝集度を整理している。
- Glenford J. Myers: *Reliable Software Through Composite Design* (1975)。同じ概念を Composite Design の名で解説した。

## 中核となる考え方
- **結合度の段階（強い → 弱い）**: 結合は「他モジュールを変えたとき、自分も変えねばならない確率」と考えると分かりやすい。
  1. 内容結合（content）: 他モジュールの内部コードやローカルデータに直接触れる。情報隠蔽の完全な破壊。
  2. 共通結合（common）: 複数モジュールが同じグローバルデータを読み書きする。
  3. 外部結合（external）: 外部で決められたデータ形式、プロトコル、デバイスインターフェースを共有する。
  4. 制御結合（control）: フラグなどを渡して相手の処理の流れを指示する。
  5. スタンプ結合（stamp）: 複合データ構造を渡すが、相手はその一部しか使わない。
  6. データ結合（data）: 必要な基本データだけを引数で渡す。最も望ましい。
- **凝集度の段階（低い → 高い）**: 凝集は「このモジュールの要素は、なぜ同じ場所にあるのか」への答えの質である。
  1. 偶発的凝集（coincidental）: たまたま同居しているだけ（`Utils` クラス）。
  2. 論理的凝集（logical）: 「入力処理」など種類が似ているだけで、フラグで分岐する。
  3. 時間的凝集（temporal）: 「起動時に実行する」など同じタイミングで動くだけ。
  4. 手続き的凝集（procedural）: 決まった順番で実行されるという理由で並んでいる。
  5. 通信的凝集（communicational）: 同じデータを操作するから集まっている。
  6. 逐次的凝集（sequential）: ある要素の出力が次の要素の入力になる。
  7. 機能的凝集（functional）: すべての要素が単一の明確なタスクに貢献する。最も望ましい。
- **凝集を高めると結合が下がる**: 各モジュールが 1 つの仕事に集中していれば、他モジュールとやり取りすべき情報は自然に減る。両尺度は独立ではなく、同じ分割の良さを内側と外側から見たものである。
- **インターフェースの幅が結合の実体**: 結合度は「どんな形で情報が越境するか」で決まる。引数が広がる、フラグが増える、共有状態に触れる、といった変化はすべて結合度の悪化である。
- **順序尺度であり数値ではない**: 段階は「より良い/より悪い」を比較するための語彙であり、単一の数値に還元できるものではない。後年の研究では両尺度を単独の品質指標として使うことの難しさも指摘されている。

## 設計での使いどころ
### いつ使うか（トリガー）
- 1 つの機能追加のために、いつも同じ 3〜4 クラスをまとめて修正している（結合が強い兆候）。
- `Manager`、`Helper`、`Utils` といった名前のクラスが肥大化し、中身の共通点を一言で言えない（凝集が低い兆候）。
- メソッドの引数に `boolean` フラグや「モード」を渡して内部で分岐させている（制御結合、論理的凝集）。
- 設計レビューで「このクラス分けは妥当か」を議論するのに、共通の語彙がない。

### 何が得られるか
- 「なんとなく密結合」という感覚を、6 段階・7 段階の名前で指し示せる共通言語。
- リファクタリングの方向（どの段階からどの段階へ移すか）を説明する根拠。
- クラス、パッケージ、マイクロサービスといった粒度を問わず使える分割の評価軸。

### 使い方の手順
1. 評価対象のモジュール（クラス、パッケージ、サービス）の境界を確定する。
2. 各モジュールについて「なぜこれらの要素が同居しているか」を一文で書き、凝集度の段階に当てはめる。一文で書けなければ偶発的か論理的凝集を疑う。
3. モジュール間の各依存について、越境している情報の形（基本データ、構造体、フラグ、共有状態、内部コード）を書き出し、結合度の段階に当てはめる。
4. 制御結合以上に強い結合と、手続き的凝集以下の凝集を優先的に改善候補にする。
5. 改善案（メソッド分割、責務の移動、共有状態の排除）を「段階 X から段階 Y へ」の形で説明し、レビューで合意する。
6. 変更後に「1 つの機能変更で触るモジュール数」が減ったかを確認する。

## 具体例
8 人チームで運用している受発注システムに、`OrderService.process(Order order, boolean isReturn)` というメソッドがあった。`isReturn` フラグで受注処理と返品処理を分岐しており、呼び出し側が処理内容を指示している典型的な制御結合で、メソッド自体も「受注に関する処理」という論理的凝集にとどまっていた。さらに両処理が `OrderContext` という静的な共有オブジェクトに途中結果を書き込んでいたため、共通結合も発生していた。

```java
// before: 制御結合 + 共通結合
public void process(Order order, boolean isReturn) {
    OrderContext.current().setOrder(order);      // 共有状態
    if (isReturn) { restock(); refund(); }
    else          { reserve(); charge(); }
}

// after: 機能的凝集の 2 クラス、データ結合のみ
public final class OrderAcceptance {
    public Receipt accept(Order order) { reserve(order); return charge(order); }
}
public final class OrderReturn {
    public Refund accept(Order order) { restock(order); return refund(order); }
}
```

分割後は、返品ルールの変更が `OrderReturn` に閉じ、受注側のテストを触らずに済むようになった。レビューでは「制御結合をデータ結合へ、論理的凝集を機能的凝集へ」と段階名で説明したことで、8 人の間で判断基準が共有された。

## 注意点と限界
- 段階は定性的な順序尺度であり、著者によって数や名前が異なる（結合を 2 種類とする文献から 12 種類とする文献まである）。数値化して機械的に比較しようとすると誤用になる。Springer の *Software Quality Journal* には、両尺度を品質指標として使う難しさを論じた論文もある。
- 「低結合」を絶対視すると、なんでもインターフェースやイベントで間接化して逆に理解しにくくなる。結合は必要なものであり、問題は「不必要な結合」と「隠れた結合」である。
- 凝集は粒度によって評価が変わる。クラス単位では機能的凝集でも、パッケージ単位では偶発的凝集ということがある。評価する粒度を先に決める必要がある。
- 1974 年当時の「モジュール」は手続きであり、オブジェクト指向での適用には読み替えが要る。データと振る舞いの同居を前提とするクラスでは、通信的凝集がむしろ自然な形になる場合がある。
- 段階の判定は主観を含む。レビューでは「どの段階か」で争うより、「どの情報が越境しているか」という事実の共有を優先したほうが生産的である。

## 関連する理論
- [情報隠蔽](../01-decomposition/information-hiding.md) — 内容結合と共通結合を防ぐ、モジュール分割の根本原理。
- [共通閉鎖の原則（CCP）](../01-decomposition/common-closure-principle.md) — 凝集度をコンポーネント（パッケージ）レベルに拡張した原則。
- [デメテルの法則](law-of-demeter.md) — 結合の範囲を「直接の友人」に限定する具体的なルール。
- [インターフェース分離の原則（ISP）](interface-segregation-principle.md) — 不要なメソッドへの依存を減らし、スタンプ結合的な依存を避ける。
- [GRASP](../10-governance-and-review/grasp.md) — Low Coupling と High Cohesion を責務割り当てのパターンとして再定式化。
- [変更結合](../08-change-and-evolution/temporal-coupling.md) — 変更履歴から「実際に一緒に変わるモジュール」を検出する手法。

## 参考文献・リンク
- Semantic Scholar "Structured design"（Stevens, Myers, Constantine, IBM Systems Journal 1974 の書誌）: https://www.semanticscholar.org/paper/Structured-design-Stevens-Myers/7a5da77e5be0ac7e790936959974e7265df7e51b
- Momus (GitHub Gist) "W. P. Stevens, G. J. Myers, and L. L. Constantine, 'Structured Design,' IBM Systems Journal, Vol. 13, No. 2, 1974"（論文の転載）: https://gist.github.com/Momus/4e42f6e5ca3e4658cb5033145c5a80e1
- IEEE Computer Society "Computer Pioneers - Larry L. Constantine": https://history.computer.org/pioneers/constantine.html
- Wikipedia "Coupling (computer programming)": https://en.wikipedia.org/wiki/Coupling_(computer_programming)
- Wikipedia "Cohesion (computer science)": https://en.wikipedia.org/wiki/Cohesion_(computer_science)
- Mr. Picky "A brief history of coupling and cohesion": https://mrpicky.dev/a-brief-history-of-coupling-and-cohesion/
- Springer, Software Quality Journal "Difficulties using cohesion and coupling as quality indicators": https://link.springer.com/article/10.1007/BF00590439
