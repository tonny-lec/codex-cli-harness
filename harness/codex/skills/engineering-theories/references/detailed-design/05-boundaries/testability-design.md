# テスト容易性の設計（Design for Testability）

> テストが書きにくいコードは、たいていテストのやり方ではなく設計のほうに問題がある——時計・乱数・グローバル状態・`new`・static メソッドといった「隠れた依存」を境界として外に出し、差し替え可能にせよという設計規律。

## 概要
テスト容易性の設計は、テストを書きやすくするための後付けの工夫ではなく、依存関係を明示的にし、副作用を境界に押し出すという通常の良い設計そのものである。Michael Feathers は『Working Effectively with Legacy Code』(2004) で、テストを書き加えられる箇所を "seam"（縫い目）と呼び、レガシーコードを安全に変更する第一歩と位置づけた。Gerard Meszaros は『xUnit Test Patterns』(2007) で、フレームワークや UI に直結する部分を薄い "Humble Object" に切り出す型を整理した。Google の Miško Hevery は 2008 年のブログ記事で、static メソッドと `new` によるインスタンス化がテストを妨げる二大要因だと指摘した。いずれも「テストしやすい設計は疎結合な設計と一致する」という同じ結論に達している。

## 提唱者と出典
- Michael Feathers『Working Effectively with Legacy Code』(Prentice Hall, 2004)。seam（縫い目）の概念、"legacy code" を「テストのないコード」と定義したことで知られる。
- Gerard Meszaros『xUnit Test Patterns: Refactoring Test Code』(Addison-Wesley, 2007)。Humble Object パターンを含む xUnit 系テストパターンの体系的カタログ。
- Miško Hevery "Guide: Writing Testable Code" (Google Testing Blog, 2008 年 8 月): https://testing.googleblog.com/2008/08/by-miko-hevery-so-you-decided-to.html
- java.time.Clock の Javadoc: "The primary purpose of this abstraction is to allow alternate clocks to be plugged in as and when required. Applications use an object to obtain the current time rather than a static method. This can simplify testing." と、テスト容易性を明示的な設計目的として述べている。

## 中核となる考え方
- **隠れた依存を可視化する**: `System.currentTimeMillis()`、`new Random()`、環境変数、static なシングルトンへの直接アクセスは、呼び出し側から見えない依存でありテストで差し替えられない。コンストラクタや引数で受け取る形（依存性注入）に変えるだけで、大半のテスト困難は解消する。
- **静的メソッドと `new` は継目を持たない**: Hevery が指摘するように、static メソッド呼び出しとコンストラクタでの直接インスタンス化は実装をコンパイル時に固定し、テストダブルへの差し替えができない。ファクトリやインターフェース越しの呼び出しに置き換える。
- **Humble Object でフレームワーク依存を薄く保つ**: UI、DB アクセス、フレームワークのライフサイクルフックなど単体テストが書きにくい部分は「ほとんど何もしない薄いクラス」に切り出し、判断ロジックは別のテスト可能なクラスに移す。
- **コンストラクタで仕事をしない**: コンストラクタの中で I/O や重い初期化を行うと、オブジェクトを作るだけで副作用が走ってしまう。コンストラクタは依存の受け取りとフィールドの設定に留める。
- **グローバル状態を排除する**: static なミュータブル状態や、テスト間で共有されるシングルトンは、実行順序に結果が依存する「テスト間の隠れた結合」を生む。各テストが独立して実行・再実行できることを確認する。
- **seam を残す**: Feathers の言う seam は、コードを変更せずに振る舞いを差し替えられる場所である。レガシーコードに手を入れる際は、まず seam を見つけ、そこにテストダブルを挿入して characterization test を書いてから変更する。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しいクラスの設計時に、時刻・乱数・外部システム呼び出しへの依存が見えているとき。
- 既存のテストが「1 回目は通るが 2 回目は失敗する」「実行順序によって結果が変わる」といった不安定さを示しているとき。
- レガシーコードに機能追加や修正を行う前に、まずテストを書いて現状の振る舞いを固定したい（characterization test）とき。
- コントローラや `@Component` のライフサイクルに強く依存したロジックを単体テストしようとして、Spring コンテキストの起動が必要になってしまっているとき。

### 何が得られるか
- 「テストが書きにくい」という感覚を、「どの依存が隠れているか」という具体的な設計上の指摘に変換できる。
- テストのための本番コードの歪め（テスト専用の public メソッド追加など）と、正当な設計改善の区別がつく。
- レガシーコードへの変更を、characterization test で振る舞いを固定してから安全に進められる。

### 使い方の手順
1. クラスが依存している「見えにくいもの」（時刻、乱数、環境変数、static メソッド、グローバル状態）を洗い出す。
2. それぞれをコンストラクタや引数で注入できる形に変える（`Clock`、`Supplier<Random>`、設定オブジェクトなど）。
3. フレームワーク・UI・I/O に直結する部分を Humble Object として薄く切り出し、判断ロジックを別クラスに移す。
4. コンストラクタが重い処理をしていないか確認し、していれば初期化メソッドやファクトリに分離する。
5. 既存コードに手を入れる場合は、まず seam を探し、そこにテストダブルを挿入して現状の振る舞いをテストで固定してから変更する。
6. 単体テストが Spring コンテキストの起動を必要としていないか確認し、必要なら純粋な Java オブジェクトとしてテストできる形に分解する。

## 具体例
8 人チームの Java 業務システムで、請求書の締め日判定ロジックが `if (LocalDate.now().getDayOfMonth() == 25)` のように `LocalDate.now()` を直接呼んでいた。締め日前後の境界条件をテストしようとした担当者は、テスト実行日によって結果が変わってしまうことに気づき、「25 日と 26 日をどうテストすればいいか」で 2 日間手が止まった。レビューでテックリードが `java.time.Clock` の注入を提案し、次のように書き換えた。

```java
public class InvoiceClosingPolicy {
    private final Clock clock;

    public InvoiceClosingPolicy(Clock clock) {
        this.clock = clock;
    }

    public boolean isClosingDay() {
        return LocalDate.now(clock).getDayOfMonth() == 25;
    }
}
```

本番では `Clock.systemDefaultZone()` を注入し、テストでは `Clock.fixed(Instant.parse("2026-09-25T00:00:00Z"), ZoneOffset.UTC)` のような固定クロックを渡すことで、境界日を含む 6 パターンのテストが数分で書けるようになった。この一件をきっかけに、チームは「`LocalDate.now()` や `new Random()` の直接呼び出しをコードレビューで指摘する」というルールをチェックリストに加え、以後 3 か月で同種の指摘が 11 件のクラスに広がった。

## 注意点と限界
- **テストのための過剰な抽象化**: あらゆる依存を無条件にインターフェース化すると、実装が 1 つしかないインターフェースが量産され、かえって見通しが悪くなる。差し替えが必要な依存（時刻、乱数、外部 I/O）に絞る。
- **本番コードをテストのために歪めない**: テストを通すためだけに public な getter やテスト専用メソッドを追加するのは、テスト容易性の設計とは別物であり、カプセル化を壊す。設計の見直しで解決すべき問題を抜け道で回避しない。
- **Humble Object の切り出しすぎ**: フレームワーク依存部を薄くする意図が行き過ぎると、元のクラスがほぼ空になり、責務の所在が分かりにくくなることがある。
- **8 人チームでの過剰適用**: 変更頻度の低い小さなユーティリティにまで時計や乱数の注入を徹底すると、呼び出し側の配線コードばかり増える。テストで実際に困っている依存から優先して直す。
- **characterization test は仕様書ではない**: レガシーコードの現状の振る舞いを固定するテストは、その振る舞いが正しいことを保証しない。バグを含んだ振る舞いをそのままテストとして固定してしまわないよう、疑わしい挙動は別途確認する。

## 関連する理論
- [seam と特性テスト](../../architecture-design/08-change-and-evolution/seams-and-characterization-tests.md) — Feathers の seam の概念そのものを扱う、レガシーコード改修の実践的な手順。
- [依存性注入](../../architecture-design/02-layers-and-dependencies/dependency-injection.md) — 隠れた依存を外部から差し替え可能にする、テスト容易性の設計を実現する主要技法。
- [Functional Core, Imperative Shell](../04-functions-and-complexity/functional-core-imperative-shell.md) — 副作用を境界（シェル）に押し出し、コアを純粋関数としてテストする、テスト容易性設計のもう一つの型。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](../../architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md) — Humble Object の考え方をアプリケーション全体の層構造に拡張したもの。
- [DTO と境界での変換](dto-and-boundary-mapping.md) — 境界を明示的な型で区切るという、テスト容易性とも通じる境界設計の考え方。

## 参考文献・リンク
- Michael Feathers『Working Effectively with Legacy Code』(Prentice Hall, 2004)
- Gerard Meszaros『xUnit Test Patterns: Refactoring Test Code』(Addison-Wesley, 2007)
- Miško Hevery "Guide: Writing Testable Code" (Google Testing Blog, 2008): https://testing.googleblog.com/2008/08/by-miko-hevery-so-you-decided-to.html
- Oracle Java SE Javadoc "Clock"（テスト容易性への言及）: https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/time/Clock.html
