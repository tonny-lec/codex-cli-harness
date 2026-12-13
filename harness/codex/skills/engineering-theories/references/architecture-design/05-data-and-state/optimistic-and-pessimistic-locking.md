# 楽観ロックと悲観ロック（Optimistic and Pessimistic Locking）

> 競合が稀なら「先に進んで最後に検証する」楽観ロック、競合が多く失敗のコストが高いなら「先に確保して他を待たせる」悲観ロックを選ぶ、並行更新制御の 2 つの基本戦略。

## 概要
複数のユーザーやプロセスが同じデータを同時に更新すると、後から書いた側が先の更新を無言で上書きする「更新の消失（lost update）」が起きる。これを防ぐ 2 つの戦略が楽観ロックと悲観ロックである。楽観的手法は H. T. Kung と J. T. Robinson が 1981 年の論文 "On Optimistic Methods for Concurrency Control" で提案した、ロックを取らずに読み取り・検証・書き込みの 3 段階で進め、検証で衝突を検出したらトランザクションを巻き戻す方式に由来する。Martin Fowler は *Patterns of Enterprise Application Architecture* (2002) で、複数のシステムトランザクションにまたがる業務トランザクション（画面を開いてから保存するまで）を対象に、Optimistic Offline Lock と Pessimistic Offline Lock として整理した。Java では Jakarta Persistence の `@Version` と `LockModeType` が両方式を標準化している。

## 提唱者と出典
- H. T. Kung, John T. Robinson: "On Optimistic Methods for Concurrency Control", *ACM Transactions on Database Systems* 6(2), pp. 213–226, 1981 年 6 月。ロックを使わない並行制御の 2 つの族を提案し、衝突が少ない場合にロックより効率的であると論じた。
- Martin Fowler: *Patterns of Enterprise Application Architecture* (2002), Addison-Wesley。Optimistic Offline Lock（p. 416）と Pessimistic Offline Lock（p. 426）。
- Jakarta EE: Jakarta Persistence 仕様の `@Version`、`LockModeType`（OPTIMISTIC / OPTIMISTIC_FORCE_INCREMENT / PESSIMISTIC_READ / PESSIMISTIC_WRITE / PESSIMISTIC_FORCE_INCREMENT）、`OptimisticLockException`、`PessimisticLockException`。
- PostgreSQL ドキュメント "Explicit Locking": `SELECT ... FOR UPDATE` などの行ロックモードとデッドロック検出。

## 中核となる考え方
- **楽観ロックは衝突の検出**: データにバージョン番号（または更新時刻）を持たせ、更新時に「読み取ったときのバージョンと同じか」を検証する。異なれば他者が先に更新したと判断して失敗させる。Fowler は「conflict を検出してロールバックする」と定義している。
- **悲観ロックは衝突の回避**: 業務トランザクションの開始時にデータのロックを取得し、完了まで他者を待たせる。衝突そのものを起こさせない代わりに、並行性を下げる。
- **選択基準は衝突頻度と失敗コスト**: 衝突が稀で、失敗しても再入力の負担が小さいなら楽観ロック。衝突が頻繁で、長時間の作業が最後に無駄になることをユーザーが許容できないなら悲観ロック。
- **検証と更新は同一システムトランザクションで**: 楽観ロックの検証（バージョン比較）と更新は 1 つの DB トランザクション内で原子的に行わなければ、検証の直後に他者が更新する隙が生じる。
- **オフラインロックは DB ロックとは別物**: 画面表示から保存までの数分間、DB の行ロックを保持し続けるのは現実的でない。Fowler の Offline Lock は、複数のシステムトランザクションにまたがる業務トランザクションのための、アプリケーション層のロック管理である。
- **悲観ロックにはデッドロックと期限の管理が伴う**: ロックの取得順序を統一する、タイムアウトを設ける、放置されたロックを回収するなど、運用設計が必要になる。

## 設計での使いどころ
### いつ使うか（トリガー）
- 同じレコードを複数の担当者が編集でき、後から保存した内容が先の変更を上書きしている。
- 在庫数や残高のように、同時更新で数値が狂うと業務上の損害が出る項目がある。
- 長時間の編集作業（見積書の作成、申請書の記入）の最後に「他の人が更新しました」と失敗し、入力が無駄になる苦情が出ている。
- バッチ処理とオンライン処理が同じテーブルを同時に更新する。

### 何が得られるか
- 更新の消失を仕組みで防ぎ、「最後に保存した人が勝つ」という暗黙の挙動を排除できる。
- 楽観ロックなら、ロック管理の仕組みなしにスケールしやすい並行制御を得られる。
- 悲観ロックなら、作業開始時点で「今は誰も編集していない」ことを保証し、ユーザー体験を守れる。

### 使い方の手順
1. 対象のエンティティごとに、同時更新の頻度と、失敗時にユーザーが失う作業量を見積もる。
2. 既定は楽観ロックとする。エンティティにバージョン列（Jakarta Persistence なら `@Version`）を追加し、更新 SQL の WHERE 句にバージョン条件を含める。
3. 楽観ロック失敗時のユーザー向け挙動を決める。再読み込みして差分を見せる、最新値で再試行させる、など。
4. 衝突頻度が高い、または失敗コストが大きいエンティティには悲観ロックを検討する。短時間の処理なら DB の `SELECT ... FOR UPDATE`（`LockModeType.PESSIMISTIC_WRITE`）、画面をまたぐ長時間の編集ならアプリケーション層のロックテーブル（Pessimistic Offline Lock）を使う。
5. 悲観ロックには必ずタイムアウトまたは有効期限を設け、ロック取得順序を統一してデッドロックを避ける。
6. 並行更新を再現する自動テスト（2 スレッドで同一行を更新）を用意し、想定どおり失敗・待機することを確認する。

## 具体例
8 人のチームが Java（Spring Boot + JPA）で在庫管理システムを開発していたとき、出荷担当 2 人が同じ商品の在庫を同時に引き当てると、片方の引き当てが消えて在庫数が実態と合わなくなる不具合が見つかった。チームは `Inventory` エンティティに `@Version` を付け、JPA の楽観ロックを有効にした。

```java
@Entity
public class Inventory {
    @Id private Long productId;
    private int quantity;
    @Version private long version;

    public void allocate(int amount) {
        if (quantity < amount) throw new InsufficientStockException(productId);
        quantity -= amount;
    }
}
```

これにより 2 件目のコミットは `OptimisticLockException` で失敗し、アプリケーションは最新値を再読み込みして 1 回だけ自動再試行するようにした。一方、月末の棚卸し処理は数百行をまとめて更新し楽観ロックの再試行が頻発したため、棚卸しバッチだけは `entityManager.find(Inventory.class, id, LockModeType.PESSIMISTIC_WRITE)` で行ロックを取る悲観ロックに切り替え、ロック順序を商品 ID 昇順に固定してデッドロックを避けた。

## 注意点と限界
- **楽観ロックは失敗を前提にした UI が必要**: 「保存に失敗しました」だけを表示すると、ユーザーは入力内容を失う。差分表示や再試行の設計まで含めて初めて楽観ロックは成立する。
- **悲観ロックの放置問題**: ユーザーが画面を閉じずに離席すると、他の全員が待たされる。有効期限と管理者による強制解除の仕組みがない悲観ロックは運用で必ず問題になる。
- **DB の行ロックを長時間保持しない**: 画面表示中に `FOR UPDATE` を保持し続けると、コネクションプールの枯渇と大規模な待ちを引き起こす。長時間の悲観ロックはアプリケーション層で実装する。
- **バージョン列の抜け道**: JPQL や SQL で直接 UPDATE すると `@Version` の検証を迂回する。バッチ更新やネイティブクエリの経路にもバージョン条件を含める規約が必要である。
- **分散環境では単一 DB のロックで守れない範囲がある**: 複数サービスにまたがる更新は、ロックではなく Saga や冪等性で整合性を保つ方が適切な場合が多い。

## 関連する理論
- [冪等性](idempotency.md) — 楽観ロック失敗後の再試行を安全にする性質。
- [イベントソーシングと CQRS](event-sourcing-and-cqrs.md) — イベントストアの追記時に期待バージョンを検証する楽観的並行制御。
- [集約設計の 4 原則](../04-domain-modeling/aggregate-design-rules.md) — 1 トランザクションで 1 集約を更新する原則は、ロック範囲を集約に限定する。
- [不変条件と常に正しいドメインモデル](../04-domain-modeling/invariants-always-valid.md) — 並行更新下でも不変条件を守るために、検証と更新を原子的に行う。
- [Saga パターン](../06-distributed-systems/saga-pattern.md) — 複数サービスにまたがる更新をロックなしで整合させる手法。
- [リトルの法則と待ち行列理論](../07-quality-attributes/littles-law-and-queueing.md) — 悲観ロックによる待ち時間がスループットに与える影響の見積もり。

## 参考文献・リンク
- H. T. Kung, J. T. Robinson "On Optimistic Methods for Concurrency Control" (1981, Harvard 掲載 PDF): https://www.eecs.harvard.edu/~htk/publication/1981-tods-kung-robinson.pdf
- dblp: Kung & Robinson, ACM TODS 6(2), 1981: https://dblp.uni-trier.de/rec/journals/tods/KungR81.html
- Martin Fowler "Optimistic Offline Lock"（PoEAA カタログ）: https://www.martinfowler.com/eaaCatalog/optimisticOfflineLock.html
- Martin Fowler "Pessimistic Offline Lock"（PoEAA カタログ）: https://www.martinfowler.com/eaaCatalog/pessimisticOfflineLock.html
- Jakarta EE Tutorial "Controlling Concurrent Access to Entity Data with Locking": https://jakarta.ee/learn/docs/jakartaee-tutorial/current/persist/persistence-locking/persistence-locking.html
- Jakarta EE Platform API "LockModeType": https://jakarta.ee/specifications/platform/10/apidocs/jakarta/persistence/lockmodetype
- PostgreSQL Documentation "Explicit Locking": https://www.postgresql.org/docs/current/explicit-locking.html
