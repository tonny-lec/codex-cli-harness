# DTO と境界での変換（Data Transfer Object and Boundary Mapping）

> エンティティをそのまま API のレスポンスや画面に返すと、内部のデータ構造がそのまま外部契約になってしまう——境界（API、画面、外部連携）ごとに専用の型を置き、変換を一箇所に集約せよという設計規律。

## 概要
Data Transfer Object（DTO）は、Martin Fowler が『Patterns of Enterprise Application Architecture』(2002) で整理したパターンで、もともとはリモート呼び出しの回数を減らすために、複数のデータをまとめて 1 つのオブジェクトとしてやり取りする目的で生まれた。Java 業務システムでは意味が広がり、エンティティをそのまま JSON にシリアライズして API 応答にしたり、画面表示に直結させたりする代わりに、境界ごとに専用の型を用意して変換する、という使い方が定着している。一方で Fowler 自身は 2004 年の bliki 記事 "LocalDTO" で、リモート呼び出しが絡まないローカルな層の間にまで機械的に DTO を挟むのは過剰であり、まずはローカルに呼び出せる Service Layer を出発点にすべきだと釘を刺している。境界での変換は「常に必要」ではなく「境界の性質に応じて要否を判断する」設計判断である。

## 提唱者と出典
- Martin Fowler『Patterns of Enterprise Application Architecture』(Addison-Wesley, 2002)。Data Transfer Object と Remote Facade のパターンを収録。
- Martin Fowler "Data Transfer Object" (martinfowler.com, EAA Catalog): https://martinfowler.com/eaaCatalog/dataTransferObject.html
- Martin Fowler "LocalDTO" (bliki, 2004): https://martinfowler.com/bliki/LocalDTO.html。ローカルな層間での DTO 濫用への警告と、マルチスレッド・isolate 間通信での正当な用途を述べている。

## 中核となる考え方
- **境界は契約が固定される場所**: API のレスポンス、画面への出力、外部システムとの連携メッセージは、いったん外部に出すと変更コストが跳ね上がる契約になる。ここにエンティティをそのまま晒すと、内部のリファクタリングが外部仕様の変更として跳ね返ってくる（Hyrum の法則）。
- **DTO は境界専用の型として置く**: 境界ごとに専用の DTO を定義し、エンティティとの変換をその境界に近い一箇所（アセンブラ、マッパー、コントローラ層）に集約する。内部のドメインモデルは境界の都合から自由になる。
- **Local DTO は原則不要**: 同一プロセス内、同一層内でのやり取りにまで DTO を挟むと、変換コードが増えるだけで得るものがない。Fowler の言う "coarse-grained API is more difficult to use" のとおり、ローカル呼び出しは素直にドメインオブジェクトやインターフェースで済ませる。
- **リモート呼び出しの粗粒度化という原点を忘れない**: DTO のもともとの動機は、ネットワーク越しの呼び出し回数を減らすために複数の値をまとめることにある。境界での変換という現代的な用法は、この原点から派生した実践である。
- **変換の一元化がテストしやすさにもつながる**: 変換ロジックが複数箇所に散らばると、フィールドの対応漏れや型変換の不整合が起きやすい。マッパーを一箇所にまとめることで、変換だけを単体テストで検証できる。

## 設計での使いどころ
### いつ使うか（トリガー）
- REST API のレスポンス型を、JPA の `@Entity` クラスをそのまま `@RestController` から返す実装で設計しようとしているとき。
- 画面の表示項目とドメインモデルのフィールドが一致しなくなってきた（表示専用の集計値、複数エンティティの合成が必要）とき。
- 外部システムとの連携で、相手の期待するデータ形式が自社のドメインモデルと異なるとき。
- エンティティに `@JsonIgnore` や `@JsonView` を積み重ねて、シリアライズの都合でドメインモデルが汚れ始めているとき。

### 何が得られるか
- 内部のドメインモデルを自由にリファクタリングできる余地。エンティティのフィールド名や関連構造を変えても、境界の DTO さえ変えなければ外部契約は壊れない。
- 遅延ロードされた JPA の関連（`LAZY` フィールド）をそのまま返してシリアライズ時に例外になる、という典型的な事故の回避。
- API のバージョニングや後方互換性の議論を、ドメインモデルではなく DTO の単位で行える。

### 使い方の手順
1. 境界（外部 API のレスポンス、リクエスト、画面表示、外部連携メッセージ)を洗い出す。
2. 境界ごとに専用の DTO（レコード型が適する）を定義し、必要なフィールドだけを持たせる。
3. エンティティから DTO への変換、DTO からエンティティへの変換を行う場所を、境界に近い層（コントローラ、アセンブラ、アプリケーションサービスの出口）に一箇所だけ用意する。
4. 変換を手書きするか MapStruct のようなコード生成マッパーに任せるかを、フィールド数と変換ロジックの複雑さで判断する。単純な 1 対 1 の詰め替えはマッパーに、業務ロジックを含む変換は手書きに向く。
5. 同一プロセス内・同一層内の呼び出しに DTO を挟もうとしていないか点検し、挟む必要がなければ素直にドメインオブジェクトを使う。
6. 境界の DTO に変更が入るときは、それが内部モデルの変更と独立に行えているかを確認する。

## 具体例
8 人チームの Java 業務システムで、`Customer` エンティティを `@RestController` からそのまま返す API を提供していた。ある日、内部設計の都合で `Customer` に `List<Order> orders`（`LAZY` フェッチ）フィールドを追加したところ、API 呼び出し時に `LazyInitializationException` が本番で発生し、顧客一覧画面が丸ごと 500 エラーになる障害が起きた。障害対応のあと、テックリードは境界での DTO 変換を導入する方針を決め、`CustomerResponse` という record を定義した。

```java
public record CustomerResponse(
        String customerId,
        String name,
        String email
) {
    public static CustomerResponse from(Customer customer) {
        return new CustomerResponse(
                customer.getId().value(),
                customer.getName(),
                customer.getEmail()
        );
    }
}
```

コントローラは `Customer` ではなく `CustomerResponse` を返すように 12 個のエンドポイントを 3 週間かけて置き換えた。この変更により、以後 `Customer` エンティティに新しい関連やフィールドを追加しても API の応答形式は変わらなくなり、内部モデルのリファクタリングを API 利用者への影響を気にせず行えるようになった。一方で、同じチームが社内バッチ処理の内部でエンティティを一時的に別クラスへ詰め替える「Local DTO」を書いていたことも見つかり、これはリモート呼び出しでも境界でもないため、レビューで元のエンティティをそのまま使う実装に差し戻した。

## 注意点と限界
- **Local DTO は過剰設計になりやすい**: 同一プロセス・同一層の呼び出しにまで DTO を挟むと、変換コードの保守コストだけが増え、Fowler の言う「粗粒度 API は使いにくい」という害が生じる。境界がどこにあるかを見極めてから DTO を導入する。
- **変換ロジックの分散**: マッパーの置き場所を決めずに開発を進めると、同じ変換が複数箇所に重複して書かれ、片方だけ修正されて不整合が生じる。変換は一箇所に集約する規律が要る。
- **マッパーライブラリへの過度な依存**: MapStruct のようなコード生成マッパーは単純な詰め替えには有効だが、条件分岐や業務ルールを含む変換を無理に押し込むと、生成コードの可読性が落ち、デバッグしづらくなる。
- **DTO の肥大化**: 「あらゆる画面で使えるように」と DTO に項目を足し続けると、結局エンティティと同じ形になり、DTO を分けた意味が薄れる。画面や API ごとに必要最小限の DTO を用意する判断が要る。
- **8 人チームでの過剰適用**: 内部連携用のバッチ処理や、社内限定の小さな管理画面にまで API 用と同水準の DTO 変換を義務化すると、変換コードの量が実質的な価値を上回ることがある。境界の重要度（外部公開か、変更頻度は高いか）に応じて濃淡をつける。

## 関連する理論
- [Hyrum の法則](../../architecture-design/03-interface-design/hyrums-law.md) — 内部構造をそのまま公開すると、利用者がその構造に依存し始めて契約化してしまうという、DTO 導入の直接の動機。
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](../../architecture-design/02-layers-and-dependencies/hexagonal-and-clean-architecture.md) — 境界の内と外を分けるという、DTO と同じ方向のアーキテクチャ上の規律。
- [腐敗防止層](../../architecture-design/04-domain-modeling/anti-corruption-layer.md) — 外部システムとの境界で変換を行うという点で DTO と重なる、より強い分離のパターン。
- [契約ファーストと OpenAPI](../../basic-design/03-api-design/contract-first-openapi.md) — 境界の契約を先に定義するという、DTO 設計の前提となる基本設計側の実践。
- [テスト容易性の設計](testability-design.md) — 変換ロジックを一箇所に集約することが、単体テストのしやすさにも直結するという関係。

## 参考文献・リンク
- Martin Fowler『Patterns of Enterprise Application Architecture』(Addison-Wesley, 2002)
- Martin Fowler "Data Transfer Object": https://martinfowler.com/eaaCatalog/dataTransferObject.html
- Martin Fowler "LocalDTO" (2004): https://martinfowler.com/bliki/LocalDTO.html
- MapStruct 公式サイト: https://mapstruct.org/
