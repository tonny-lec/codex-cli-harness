# 正規化と意図的な非正規化（Normalization and Denormalization）

> 更新時の不整合を防ぐために冗長性を排除するのが正規化、読み取り性能のために冗長性を意図的に持ち込むのが非正規化であり、両者は「どこで整合性を守るか」を決めたうえで使い分ける。

## 概要
正規化は、E. F. Codd が 1970 年の論文 "A Relational Model of Data for Large Shared Data Banks" でリレーショナルモデルとともに導入し、1971 年の "Further Normalization of the Data Base Relational Model" で第 2・第 3 正規形へ拡張した設計理論である。1974 年には Codd と Raymond Boyce がより厳しい Boyce-Codd 正規形（BCNF）を定義した。目的は、1 つの事実を 1 か所にだけ格納することで、挿入・更新・削除の際に生じる異常（anomaly）をなくすことにある。一方、正規化されたスキーマは読み取り時に多数の結合を要するため、William Kent が 1983 年に指摘したように「検索を犠牲にする」偏りを持つ。そこで読み取り性能のために冗長なデータを意図的に置くのが非正規化であり、正規化した設計を出発点に、測定に基づいて限定的に適用する。

## 提唱者と出典
- E. F. Codd: "A Relational Model of Data for Large Shared Data Banks", *Communications of the ACM* 13(6), 1970 年 6 月。リレーショナルモデルと第 1 正規形（当時は単に normal form）を導入。
- E. F. Codd: "Further Normalization of the Data Base Relational Model", IBM Research Report RJ909 (1971)。第 2・第 3 正規形を定義。
- E. F. Codd: "Recent Investigations into Relational Data Base Systems", IFIP Congress (1974)。Boyce-Codd 正規形（BCNF）。
- William Kent: "A Simple Guide to Five Normal Forms in Relational Database Theory", *Communications of the ACM* 26(2), 1983 年 2 月。「キーについての事実、キー全体についての事実、キー以外についてではない事実」という有名な要約を含む。

## 中核となる考え方
- **1 つの事実は 1 か所に**: 正規化の狙いは冗長性の排除そのものではなく、同じ事実が複数行に繰り返されることで生じる更新異常（片方だけ更新される）、挿入異常（関連データがないと登録できない）、削除異常（行を消すと無関係な事実まで消える）を防ぐことにある。
- **段階的な正規形**: 第 1 正規形は繰り返し項目を持たないこと、第 2 正規形は非キー属性が複合キーの一部ではなく全体に依存すること、第 3 正規形は非キー属性が他の非キー属性に推移的に依存しないこと。BCNF はすべての非自明な関数従属の決定項が超キーであることを求める。
- **Kent の要約**: 非キー項目は「the key, the whole key, and nothing but the key」についての事実でなければならない。第 2・第 3 正規形をこの一文で覚えられる。
- **正規化は更新に偏る**: Kent は、正規化の指針が「すべての非キー項目が頻繁に更新される」前提に立っており、検索では複数のレコード型へのアクセスを強いると指摘した。
- **非正規化は測定後の最適化**: 冗長な列、集計値の事前計算、マテリアライズドビュー、スター/スノーフレークスキーマなどは、読み取り性能のために意図的に冗長性を導入する手段である。書き込みコストと整合性維持の責任が増えるため、ボトルネックを測定してから限定的に行う。
- **整合性の守り方を決める**: 非正規化した値は誰が、いつ、どうやって正本と同期するかを設計しなければならない。DBMS のマテリアライズドビューやトリガで自動化する方法と、アプリケーションが責任を持つ方法がある。

## 設計での使いどころ
### いつ使うか（トリガー）
- 同じ値（商品名、単価、部署名）が複数のテーブルや行に繰り返され、片方だけ更新される不具合が出ている。
- 新しい種類のデータを追加するたびにテーブル構造を大きく変える必要がある。
- 正規化されたスキーマで一覧画面やレポートが多段結合になり、応答時間が要件を満たさない。
- 集計値（残高、在庫数、注文件数）を毎回計算しており、負荷が高い。

### 何が得られるか
- 業務上の事実とテーブルの対応が明確になり、更新の入口が 1 か所に定まる。
- 非正規化を「例外」として明示的に管理でき、どの列が派生値でどこから計算されるかが文書化される。
- 読み取りと書き込みのトレードオフを、感覚ではなく測定と根拠に基づいて判断できる。

### 使い方の手順
1. まず第 3 正規形（または BCNF）を目標にスキーマを設計する。各テーブルについて「キー、キー全体、キー以外ではない」を確認する。
2. 主要な読み取りクエリと想定件数を洗い出し、実データに近い規模で応答時間を測定する。
3. 要件を満たさないクエリについて、インデックス、クエリ書き換え、キャッシュで解決できないかを先に検討する。
4. それでも不足する場合に限り、非正規化の手段（冗長列、集計テーブル、マテリアライズドビュー）を選び、正本と同期方法（トリガ、バッチ、イベント）を決める。
5. 非正規化した列には「派生値であること」「正本の所在」「更新経路」をスキーマ定義書に記録する。
6. 派生値と正本の乖離を検出する整合性チェック（夜間バッチや監視クエリ）を用意する。

## 具体例
8 人のチームで Java と PostgreSQL の受注管理システムを開発していたとき、受注明細テーブルに商品名と単価を直接持たせていたため、商品名を変更すると過去の注文の表示まで変わる一方、単価改定が反映されずに請求金額がずれる事故が起きた。チームはまず第 3 正規形に沿って `product`（正本）と `order_line`（`product_id` 参照）に分けたうえで、単価と商品名は「注文時点の事実」として `order_line` に意図的にスナップショットを残す設計を採用した。これは冗長ではなく、時点の異なる別の事実である。次に、管理画面の「顧客別月次売上一覧」が 5 テーブル結合で 3 秒かかっていたため、`monthly_sales_summary` テーブルを追加し、受注確定イベントで更新するようにした。

```sql
CREATE TABLE monthly_sales_summary (
  customer_id BIGINT NOT NULL,
  year_month  CHAR(7) NOT NULL,
  total_amount NUMERIC(14,2) NOT NULL,
  updated_at  TIMESTAMP NOT NULL,
  PRIMARY KEY (customer_id, year_month)
);
```

集計テーブルは派生値であることをスキーマ定義書に明記し、夜間バッチで正本からの再計算値と突き合わせる整合性チェックを追加した。

## 注意点と限界
- **正規化しすぎの弊害**: 教科書的に第 5 正規形まで分解すると、単純な画面でも多数の結合が必要になり、開発者にも DB にも負担がかかる。業務システムでは第 3 正規形または BCNF を実用的な到達点とすることが多い。
- **非正規化は「早すぎる最適化」になりやすい**: 測定なしに「結合は遅いはず」という思い込みで冗長列を増やすと、更新異常という正規化が解決したはずの問題を再導入する。まず正規化し、測ってから崩す。
- **派生値の同期は必ず壊れる前提で**: トリガやアプリケーションでの同期は、障害やバグで乖離する。乖離を検出し再計算できる仕組み（正本からの再構築）がない非正規化は避ける。
- **時点の違いは冗長ではない**: 注文時の単価と現在の単価のように、時点が異なる値を同じ列に持つのは正規化違反ではなく、異なる事実である。正規化の議論と履歴保持の議論を混同しない。
- **分析系と業務系で最適解が異なる**: データウェアハウスのスター/スノーフレークスキーマは非正規化を前提とした設計であり、業務系の正規化された設計と同じ基準で評価すべきではない。

## 関連する理論
- [単一の真実源](single-source-of-truth.md) — 正規化は「1 つの事実を 1 か所に」を実現する手段。
- [イベントソーシングと CQRS](event-sourcing-and-cqrs.md) — 読み取り専用の非正規化モデル（読み取りモデル）を明示的に分ける構成。
- [N+1 問題](../07-quality-attributes/n-plus-one-problem.md) — 正規化されたスキーマを ORM で扱うときの典型的な性能問題。
- [キャッシュの階層と無効化](../07-quality-attributes/caching-and-invalidation.md) — 非正規化の代替手段としてのキャッシュと、その無効化の難しさ。
- [Expand-Contract](../08-change-and-evolution/expand-contract.md) — スキーマを正規化・非正規化へ移行する際の無停止変更手法。
- [エンティティ・値オブジェクト・集約](../04-domain-modeling/entity-value-object-aggregate.md) — ドメインモデルとテーブル設計の対応。

## 参考文献・リンク
- E. F. Codd "A Relational Model of Data for Large Shared Data Banks" (1970, Grinnell College 掲載 PDF): https://rebelsky.cs.grinnell.edu/Courses/CS302/2007S/Readings/codd-1970.pdf
- Two-Bit History "Important Papers: Codd and the Relational Model": https://twobithistory.org/2017/12/29/codd-relational-model.html
- William Kent "A Simple Guide to Five Normal Forms in Relational Database Theory" (1983, 著者サイト): https://www.bkent.net/Doc/simple5.htm
- ACM Digital Library: Kent, CACM 26(2), 1983: https://dl.acm.org/doi/10.1145/358024.358054
- Wikipedia "Database normalization": https://en.wikipedia.org/wiki/Database_normalization
- Wikipedia "Denormalization": https://en.wikipedia.org/wiki/Denormalization
