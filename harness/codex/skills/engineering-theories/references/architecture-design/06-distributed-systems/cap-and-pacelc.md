# CAP 定理と PACELC（CAP Theorem and PACELC）

> ネットワーク分断が起きたとき、分散システムは一貫性（C）と可用性（A）を同時には保証できない。さらに PACELC は、分断がない平常時にもレイテンシ（L）と一貫性（C）のトレードオフが常に存在すると指摘する。

## 概要
CAP 定理は、Eric Brewer が 2000 年の ACM PODC（分散コンピューティング原理シンポジウム）の基調講演で提示した予想で、分散システムは一貫性（Consistency）・可用性（Availability）・分断耐性（Partition tolerance）の 3 つを同時に満たせないと述べた。2002 年に Seth Gilbert と Nancy Lynch がこれを形式的に証明し、定理となった。NoSQL 隆盛期に「3 つのうち 2 つを選べ」という標語で広まったが、この単純化は多くの誤解を生み、Brewer 自身が 2012 年の "CAP Twelve Years Later" で訂正した。同年 Daniel Abadi は、分断時以外のトレードオフも含めて整理した PACELC を提案し、データストア選定の実用的な枠組みとして使われている。

## 提唱者と出典
- Eric Brewer: "Towards Robust Distributed Systems"（2000 年 PODC 基調講演）。CAP 予想の初出。
- Seth Gilbert & Nancy Lynch: "Brewer's Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services", *ACM SIGACT News* (2002)。非同期ネットワークモデルでの形式的証明。
- Eric Brewer: "CAP Twelve Years Later: How the 'Rules' Have Changed", *IEEE Computer* (2012)。「2 of 3」の標語が誤解を招いたと認め、分断時の運用と回復に焦点を移した。
- Daniel Abadi: "Consistency Tradeoffs in Modern Distributed Database System Design", *IEEE Computer* (2012)。PACELC の定式化（初出はブログ 2010 年）。
- Seth Gilbert & Nancy Lynch: "Perspectives on the CAP Theorem" (2012)。証明者自身による振り返り。

## 中核となる考え方
- **CAP の 3 要素**: 定理における C は線形化可能性（linearizability、全ノードが単一コピーのように見えること）、A は「故障していないすべてのノードが応答を返すこと」、P は「ノード間のメッセージが失われうる（分断が起きうる）こと」。いずれも日常語よりずっと狭い、厳密な定義である。
- **選べるのは分断時の C か A だけ**: ネットワーク分断は選択の対象ではなく、起きるかどうかを設計者が制御できない現実である。したがって実際の選択は「分断が起きたときに、一貫性を守って応答を拒むか（C 優先）、応答を続けて不整合を許すか（A 優先）」の二択になる。
- **PACELC**: Abadi の定式化。「if Partition then Availability or Consistency, Else Latency or Consistency」。分断時（P）には A か C を選び、分断がない平常時（E: Else）にもレイテンシ（L）か一貫性（C）を選んでいる。同期レプリケーションは一貫性と引き換えに書き込み遅延を増やし、非同期レプリケーションは速い代わりに古い読み取りを許す。この平常時のトレードオフは CAP には現れない。
- **システムの分類例**: PACELC では、たとえば DynamoDB や Cassandra の既定設定は PA/EL（分断時は可用性、平常時は低レイテンシ優先）、強い一貫性を守る系（Spanner, HBase など）は PC/EC と整理される。ただし多くのデータストアは設定（クォーラム、整合性レベル）でこの位置を動かせる。
- **性質は連続的で粒度も細かい**: Brewer (2012) は、C も A も 0/1 ではなく程度の問題であり、同じシステム内でもデータや操作ごとに異なる選択ができると強調した。分断への対処は「検知 → 分断モードで操作を制限 → 回復時に両側を突き合わせて補償」という運用設計の問題である。

## 設計での使いどころ
### いつ使うか（トリガー）
- データストアやレプリケーション構成（同期/非同期、クォーラム設定、マルチリージョン）を選定するとき。
- 「絶対に最新の値が読めて、かつ絶対に止まらないシステム」といった、両立不能な要求が仕様に紛れ込んでいるとき。
- マイクロサービス間でデータを複製・キャッシュする際に、どこまでの不整合を許容するかを決めるとき。
- 障害時の縮退仕様（分断中に書き込みを止めるか、受け付けて後で調停するか)を業務側と合意するとき。

### 何が得られるか
- 「一貫性と可用性・レイテンシはトレードオフであり、両方最大は選べない」ことを関係者に説明する理論的裏付け。
- PACELC による、平常時の性能特性まで含めたデータストア比較の軸。
- 分断時に何を守り何を諦めるかを、データ・操作の種類ごとに決めるという設計課題の明確化。

### 使い方の手順
1. 対象データを業務ごとに分類し、それぞれについて「古い値を読んでよいか」「分断中に書き込みを止めてよいか」を業務側に確認する。
2. 各データについて分断時の優先（C か A か）と平常時の優先（L か C か）を決め、PACELC の形で記録する。
3. その選択を実現するデータストアと設定（レプリケーション方式、整合性レベル、タイムアウト）を選ぶ。
4. A を優先した箇所には、分断回復後の調停手段（最終書き込み優先、CRDT、補償トランザクション）を設計する。
5. C を優先した箇所には、分断中に応答できないことを前提とした縮退仕様とエラー表示を設計する。
6. 決定と根拠を ADR に残す。「なぜこの整合性レベルなのか」は後から必ず問われる。

## 具体例
Java の受注システムを運用する 8 人チームが、多拠点展開のために在庫数の表示を各リージョンの読み取りレプリカから返す構成を検討した。あるメンバーは「在庫は常に正確でなければならないから同期レプリケーションで」と主張し、別のメンバーは「画面が遅くなるのは論外」と反対して議論が平行線になった。テックリード役が PACELC を持ち出し、データと操作を分けて整理した。「在庫の表示は多少古くてもよい（EL: 非同期レプリカから低レイテンシで読む）」「在庫の引当という書き込みだけは主系で強一貫に行う（EC）」「リージョン間分断時、表示は続けるが引当は主系に到達できなければエラーにする（引当は PC、表示は PA）」。この整理を ADR に記録したことで、「どの操作がどの整合性を要するか」という粒度で議論できるようになり、全体を一律に強一貫にする案も一律に結果整合にする案も退けられた。

## 注意点と限界
- **「2 of 3」は誤解である**: 「CA を選ぶ」という選択肢は分散システムには存在しない。分断は起きるかどうかを選べないため、実際の選択は分断時の C/A だけである。Brewer 自身がこの標語は誤解を招いたと認めている。
- **CP/AP のラベル分けへの批判**: Martin Kleppmann は "Please stop calling databases CP or AP" (2015) で、定理の C（線形化可能性）と A（全ノード応答）の定義は非常に狭く、MongoDB や Cassandra など実際のデータストアの多くは定理の意味では CP でも AP でもないと批判した。定理の用語を緩めて使った瞬間に定理は適用できなくなるため、CP/AP の 2 分類でデータストアを語るのはやめ、具体的な整合性モデルと故障時挙動で議論すべきだとする。
- **CAP はレイテンシを扱わない**: CAP には平常時の性能が現れないため、CAP だけでデータストアを選ぶと日常運用で支配的なレイテンシと一貫性のトレードオフを見落とす。これを補うのが PACELC である。
- **粗すぎる粒度で適用しない**: 「うちのシステムは AP」のようにシステム全体へ単一のラベルを貼るのは誤用である。トレードオフはデータ・操作・サブシステムごとに選ぶものであり、同一システム内で複数の選択が併存するのが普通である。
- **定理は設計を免除しない**: CAP は不可能の境界を示すだけで、分断の検知・分断中の操作制限・回復時の調停という実際の設計作業は残る。定理を引用して「不整合は仕方ない」で済ませるのは思考停止である。

## 関連する理論
- [結果整合性](eventual-consistency.md) — A/L を優先した場合に採用する整合性モデル。
- [分散コンピューティングの 8 つの誤信](fallacies-of-distributed-computing.md) — 「ネットワークは信頼できる」の否定が CAP の前提 P に対応する。
- [Saga パターン](saga-pattern.md) — 分散トランザクションを諦めた後の整合性確保の手段。
- [楽観ロックと悲観ロック](../05-data-and-state/optimistic-and-pessimistic-locking.md) — 単一 DB 内での一貫性と並行性のトレードオフ。
- [アーキテクチャの定義とトレードオフの第一・第二法則](../09-decision-and-documentation/architecture-tradeoff-laws.md) — 「すべてはトレードオフ」の代表例としての CAP。
- [ADR（Architecture Decision Records）](../09-decision-and-documentation/adr.md) — 整合性レベルの選択と根拠を残す器。

## 参考文献・リンク
- Eric Brewer "CAP Twelve Years Later: How the 'Rules' Have Changed"（InfoQ 掲載版, 2012）: https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/
- Gilbert & Lynch "Perspectives on the CAP Theorem"（MIT CSAIL）: https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf
- Martin Kleppmann "Please stop calling databases CP or AP" (2015): https://martin.kleppmann.com/2015/05/11/please-stop-calling-databases-cp-or-ap.html
- Devopedia "CAP Theorem"（歴史と誤解の整理）: https://devopedia.org/cap-theorem
- Wojciech Golab "Proving PACELC"（PACELC の形式的検討, ACM SIGACT News 2018）: https://dl.acm.org/doi/10.1145/3197406.3197420
