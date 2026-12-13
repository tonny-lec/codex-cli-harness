# 依存関係逆転の原則（Dependency Inversion Principle, DIP）

> 上位のポリシーを実装するモジュールが下位の詳細（DB、外部 API、フレームワーク）に依存するのではなく、両者が抽象（インターフェース）に依存するようにして、ソースコード上の依存の向きを制御の流れと逆向きにする原則。

## 概要
依存関係逆転の原則（DIP）は、Robert C. Martin が 1996 年に *C++ Report* 誌の連載「Engineering Notebook」の第 3 回として発表した原則で、後に SOLID の「D」として整理された。Martin は同記事で「悪い設計」を、変更が波及する硬さ（Rigidity）、予期しない箇所が壊れる脆さ（Fragility）、他のアプリケーションへ持ち出せない不動性（Immobility）の 3 つで定義し、その原因が「上位モジュールが下位モジュールに直接依存している」構造にあると論じた。手続き型設計では、上位の手続きが下位の手続きを呼ぶため依存も同じ向きに流れる。DIP はこの向きを反転し、上位のポリシーが自ら必要とする抽象を定義し、下位の詳細がその抽象を実装する形にする。Open-Closed Principle と Liskov Substitution Principle を厳密に適用した結果として現れる構造を、独立した原則として名付けたものである。

## 提唱者と出典
- Robert C. Martin: "The Dependency Inversion Principle", *C++ Report*, 1996 年 5 月号。Engineering Notebook 連載の第 3 回。
- Robert C. Martin: "Design Principles and Design Patterns" (2000)。5 つのクラス設計原則とパッケージ設計原則をまとめた論文で、後に Michael Feathers が SOLID の頭字語を与えた。
- Robert C. Martin: *Agile Software Development, Principles, Patterns, and Practices* (2002), Prentice Hall。第 11 章で DIP を扱う。
- Robert C. Martin: *Clean Architecture* (2017), Prentice Hall。DIP を「依存性のルール」の基礎として位置付けている。
- Brett L. Schuchert: "DIP in the Wild" (martinfowler.com, 2013)。DIP と Dependency Injection、Inversion of Control の違いを整理した記事。

## 中核となる考え方
- **2 つの命題**: 原典の定義は「A. 上位モジュールは下位モジュールに依存してはならない。両者は抽象に依存すべきである」「B. 抽象は詳細に依存してはならない。詳細が抽象に依存すべきである」の 2 文からなる。
- **抽象の所有者は上位側**: インターフェースは「下位モジュールが提供するもの」ではなく「上位のポリシーが必要とするもの」として、上位側のパッケージに置く。原典の Button と Lamp の例では、Button が Lamp に依存するのではなく、Button が `ButtonClient` という抽象を定義し、Lamp がそれを実装する。
- **制御の流れと依存の向きの分離**: 実行時には上位が下位を呼ぶが、ソースコード上の依存は下位から上位の抽象へ向く。この「反転」が名前の由来である。
- **具象クラスへの依存を避ける**: Martin は後の著書 *Agile Software Development* で経験則として「変数の型を具象クラスにしない」「具象クラスから派生しない」「実装済みメソッドを上書きしない」を挙げている。ただし `String` のように安定していて変化しにくいクラスへの依存は問題にならない。
- **DI・IoC との違い**: DIP は「何に依存するか（形）」の原則であり、Dependency Injection は「依存をどう渡すか（配線）」の技法、Inversion of Control は「誰が呼ぶか（向き）」の話である。DI コンテナを使っていても、注入しているのが低レベルの技術詳細なら DIP は満たされていない。

## 設計での使いどころ
### いつ使うか（トリガー）
- 業務ロジックのクラスが JDBC や HTTP クライアント、特定のフレームワークのクラスを直接 import しており、単体テストに DB や外部サービスが必要になっている。
- DB 製品や外部 API の差し替え、モック化が必要になったが、業務ロジック側の変更なしには不可能である。
- 下位ライブラリのバージョンアップやバグ修正のたびに、上位の業務コードの再コンパイル・再テストが必要になる。
- ヘキサゴナル／クリーンアーキテクチャの「内側に向く依存」を実現する手段を探している。

### 何が得られるか
- 業務ロジックが技術詳細から独立し、インメモリ実装やスタブで高速に単体テストできる。
- 下位の実装（永続化、通知、外部連携）を差し替えても上位のコードは変更・再コンパイル不要になる。
- 上位のポリシーが再利用可能になり、別のアプリケーションに持ち出せる。
- 依存の向きが一方向に揃うため、循環依存が起こりにくくなる。

### 使い方の手順
1. 「上位のポリシー」と「下位の詳細」を識別する。業務ルール・ユースケースが上位、DB・外部 API・UI・フレームワークが下位である。
2. 上位が下位に求める操作を、上位の言葉（ドメインの語彙）でインターフェースとして定義し、上位側のパッケージに置く。
3. 下位の実装クラスがそのインターフェースを実装するようにし、下位のパッケージから上位のパッケージへ依存させる。
4. 実装の生成と接続は、両者より外側（Composition Root、DI コンテナ、`main`）で行う。
5. パッケージ間の依存グラフを確認し、上位パッケージから下位の具象パッケージへの import が残っていないかをアーキテクチャテストで検査する。
6. 抽象化が「変わりそうにない詳細」にまで及んでいないか（過剰な間接化）を見直す。

## 具体例
Java で書かれた受発注システムを 8 人のチームで保守しているとする。`OrderService` が `OracleOrderDao` と `SmtpMailSender` を直接 `new` しており、単体テストにはテスト用 Oracle と SMTP サーバーが必要で、CI が 20 分かかっていた。チームは `order` パッケージ内に `OrderRepository` と `OrderNotifier` というインターフェースを、`OrderService` の言葉（`save(Order)`, `notifyAccepted(Order)`）で定義した。`infrastructure` パッケージの `JdbcOrderRepository` と `SmtpOrderNotifier` がこれを実装し、Spring の構成クラスで接続する。

```java
// order パッケージ（上位）: 抽象を所有する
public interface OrderRepository { void save(Order order); }

public class OrderService {
    private final OrderRepository repository;
    public OrderService(OrderRepository repository) { this.repository = repository; }
    public void accept(Order order) { order.accept(); repository.save(order); }
}

// infrastructure パッケージ（下位）: 抽象に依存する
public class JdbcOrderRepository implements OrderRepository { /* JDBC の詳細 */ }
```

依存の向きが `infrastructure -> order` に揃ったことで、`OrderService` のテストはインメモリ実装で数秒に短縮され、後に通知手段をメールから Slack へ変えた際も `order` パッケージには一切手を入れずに済んだ。

## 注意点と限界
- **すべてを抽象化しない**: 標準ライブラリや変化しない具象クラスにまでインターフェースを被せると、間接層だけが増えて読みにくくなる。DIP が狙うのは「変わりやすい、あるいは技術的な詳細」への依存である。
- **インターフェースの置き場所を誤ると効果がない**: インターフェースを下位の実装パッケージに置くと、上位はやはり下位パッケージに依存する。抽象は上位側に置くことが本質である。
- **DI コンテナを使えば DIP が守られるわけではない**: 注入しているものが `DataSource` や HTTP クライアントのような技術詳細なら、上位は依然として低レベルの概念に依存している。
- **1 実装 1 インターフェースへの批判**: 実装が 1 つしかないのに機械的にインターフェースを作る慣習は、DIP の目的（ポリシーの独立）を離れた儀式になりやすい。テストのための差し替えや、境界の明示という目的があるかを問う。
- **「逆転」の対象は制御の流れではない**: 実行時に上位が下位を呼ぶ構造は変わらない。反転するのはソースコードの依存関係であり、これを混同すると設計議論がかみ合わなくなる。

## 関連する理論
- [安定依存の原則と安定抽象の原則](stable-dependencies-and-abstractions.md) — DIP をパッケージ単位に拡張し、安定なものほど抽象であるべきとする。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](hexagonal-and-clean-architecture.md) — DIP を用いて依存を内側に向けるアーキテクチャスタイル。
- [開放閉鎖の原則](../08-change-and-evolution/open-closed-principle.md) — DIP は OCP を構造的に実現する手段である。
- [保護された変動性](../08-change-and-evolution/protected-variations.md) — 変動点を安定したインターフェースで覆うという同じ発想の GRASP 版。
- [SOLID](../10-governance-and-review/solid.md) — DIP は SOLID の D に当たる。
- [アーキテクチャテスト（ArchUnit）](../10-governance-and-review/archunit.md) — 依存の向きを自動検査する手段。

## 参考文献・リンク
- Robert C. Martin "The Dependency Inversion Principle" (C++ Report, 1996, PDF): https://www.cs.utexas.edu/~downing/papers/DIP-1996.pdf
- Robert C. Martin "The Dependency Inversion Principle"（DePaul 大学ミラー PDF）: https://condor.depaul.edu/dmumaugh/OOT/Design-Principles/dip.pdf
- Robert C. Martin "Design Principles and Design Patterns" (2000, PDF): https://staff.cs.utu.fi/~jounsmed/doos_06/material/DesignPrinciplesAndPatterns.pdf
- Brett L. Schuchert "DIP in the Wild" (martinfowler.com, 2013): https://martinfowler.com/articles/dipInTheWild.html
- Robert C. Martin "The Clean Architecture" (Clean Coder Blog, 2012): https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html
- Wikipedia "Dependency inversion principle": https://en.wikipedia.org/wiki/Dependency_inversion_principle
