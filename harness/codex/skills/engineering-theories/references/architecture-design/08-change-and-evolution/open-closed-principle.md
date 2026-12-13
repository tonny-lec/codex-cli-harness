# 開放閉鎖の原則（Open-Closed Principle, OCP）

> ソフトウェアの構成要素は、拡張に対して開いていて、修正に対して閉じているべきである。新しい振る舞いは既存コードを書き換えずに、新しいコードを追加することで実現せよ。

## 概要
開放閉鎖の原則（OCP）は Bertrand Meyer が 1988 年の *Object-Oriented Software Construction* で提示した。Meyer は、モジュールが「拡張に使える」という意味で開いていると同時に、「他のモジュールから利用できる（コンパイル済みで安定している）」という意味で閉じている必要があると述べ、その両立手段として継承を挙げた。Robert C. Martin は 1996 年に *The C++ Report* 誌の記事 "The Open-Closed Principle" で、抽象クラスとポリモーフィズムによって OCP を実現する形に再定義し、これが後の SOLID の "O" となった。Martin は 2014 年のブログで、Eclipse や IntelliJ などのプラグインアーキテクチャこそが OCP の実例であり、「OCP は非現実的だ」という批判への反証だと論じている。

## 提唱者と出典
- Bertrand Meyer: *Object-Oriented Software Construction* (初版 1988、第 2 版 1997), Prentice Hall。「open-closed principle」という用語の初出。
- Robert C. Martin: "The Open-Closed Principle", *The C++ Report* (1996 年 1 月)。Engineering Notebook コラムの第 1 回。抽象化とポリモーフィズムによる再定義、「戦略的閉鎖（strategic closure）」の概念。
- Robert C. Martin: "The Open Closed Principle", The Clean Code Blog (2014 年 5 月 12 日)。プラグインアーキテクチャによる OCP の擁護。
- Craig Larman: "Protected Variation: The Importance of Being Closed" (IEEE Software, 2001)。OCP を Protected Variations および Parnas の情報隠蔽と同一の原則として位置づけた。

## 中核となる考え方
- **開いている、かつ閉じている**: 「開いている」とは振る舞いを拡張できること、「閉じている」とは既存のソースを変更せずに済む（利用側が再コンパイル・再テスト・再デプロイを強いられない）ことを指す。一見矛盾する二つを抽象化で両立させる。
- **Meyer の継承から Martin の抽象へ**: Meyer は実装継承で親クラスを変えずに子クラスで拡張する形を想定した。Martin は抽象基底クラス（インターフェース）を固定し、その具象実装を差し替えたり追加したりする形に再定義した。現代の OCP は後者を指すのが普通である。
- **Shape の例**: Martin の記事では、図形種別で分岐する `switch` を持つ描画関数を、`Shape` 抽象クラスと `Circle`/`Square` のポリモーフィズムに置き換える例が示される。新しい図形の追加が既存関数の修正を要しなくなる。
- **戦略的閉鎖**: どんな変更に対しても閉じることは不可能なので、設計者は起こりそうな変更を予測し、その種類の変更に対して閉じるよう抽象を配置する。Martin はこれを strategic closure と呼び、予測の外れは受け入れるべきだとした。
- **依存の向き**: 2014 年のブログでは、プラグインは本体に依存するが本体はプラグインを知らない、という依存の向きが OCP の鍵だとされる。これは依存関係逆転の原則と同じ構造である。
- **設計ヒューリスティクス**: 1996 年の記事は、メンバ変数はすべて private にする、グローバル変数を使わない、実行時型情報（RTTI）による分岐を避ける、といった OCP を支える具体的な指針も挙げている。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新しい種別（決済手段、帳票形式、通知先）を追加するたびに、同じ `switch` や `if` 連鎖を複数箇所で修正している。
- 一つの変更で既存の安定した部分まで再テスト・再デプロイが必要になっている。
- 既知の要求として、複数のバリエーションが並存することが確定している。
- レガシーコードに、変更のたびに壊れる「中心的な巨大クラス」がある。

### 何が得られるか
- 既存コードを触らずに機能を追加できるため、回帰の危険が減り、レビュー範囲も新規コードに限定できる。
- 安定した抽象に対してテストを書けるため、テスト資産が壊れにくい。
- チーム分担がしやすくなる。抽象を共有し、各メンバーが独立に実装を追加できる。
- プラグイン的な拡張構造が、そのままモジュール境界の設計になる。

### 使い方の手順
1. 同じ理由で繰り返し変更されている箇所（分岐の追加、種別の追加）を特定する。
2. その変化の軸に対する抽象（インターフェースまたは抽象クラス）を定義する。抽象は変化しにくい概念で表現する。
3. 呼び出し側を抽象に依存させ、具象は外側から注入する（DI コンテナやファクトリ）。
4. 新しい種別は新しい実装クラスとして追加する。既存の実装や呼び出し側は触らない。
5. 抽象の配置は「起こりそうな変化」に限定し、予測の外れた変更が来たら、その時点でリファクタリングして新たな閉鎖を設ける。
6. ArchUnit などで「呼び出し側は具象に依存しない」という規則を自動検査に落とす。

## 具体例
8 人のチームが保守する Java の請求システムには、請求書の出力形式を PDF・CSV・固定長テキストで切り替える `InvoiceExporter` クラスがあり、形式の追加のたびに 400 行の `switch` 文と、それを呼ぶバッチ・画面・API の 3 か所を修正していた。直近 2 回の追加でどちらも既存形式の回帰バグを出していた。チームは出力形式を「起こりそうな変化」と判断し、`InvoiceFormat` インターフェース（`render(Invoice)` と `contentType()`）を定義して、既存の 3 形式をそれぞれ実装クラスに切り出した。呼び出し側は `Map<String, InvoiceFormat>` から形式名で実装を引くだけにし、Spring の DI で実装クラスを自動登録した。その後に来た Excel 形式の追加は、新規クラス 1 つとテスト 1 つの追加で済み、既存形式のテストは一切変更されなかった。一方で「請求の計算ロジックそのもの」は変化の軸が読めないため、無理に抽象化せずそのまま残した。

## 注意点と限界
- **完全な閉鎖は不可能**: Martin 自身が「戦略的閉鎖」として認めるように、あらゆる変更に閉じることはできない。予測を外した変更は既存コードの修正を要するし、それは失敗ではない。
- **予測が外れると投機的汎用性になる**: 起こらない変化に備えた抽象は、実装 1 つのインターフェースとして残り、コードを読みにくくする。YAGNI との緊張を常に意識する必要がある。
- **Meyer 流の実装継承には弱点がある**: 親クラスの実装に依存する子クラスは、親の変更で壊れやすい（脆弱な基底クラス問題）。現代では抽象＋合成が好まれる。
- **「修正しない」を絶対視すると硬直する**: バグ修正や仕様変更で既存コードを直すのは当然であり、OCP はその否定ではない。OCP が守るべきなのは「拡張のための修正」を減らすことである。
- **抽象の乱立**: 小さな変化にまで抽象を設けると、間接化の層が増えてデバッグや読解のコストが上がる。変化が実際に繰り返された箇所から順に適用するのが安全である。

## 関連する理論
- [保護された変動性](protected-variations.md) — Larman が OCP と本質的に同一と論じた原則。変動点という語彙で OCP を説明し直す。
- [YAGNI と投機的汎用性](yagni-and-speculative-generality.md) — 閉鎖の予測が外れたときの帰結。OCP と YAGNI の綱引き。
- [依存関係逆転の原則（DIP）](../02-layers-and-dependencies/dependency-inversion-principle.md) — 抽象に依存し具象を外側から注入する、OCP の実現手段。
- [情報隠蔽](../01-decomposition/information-hiding.md) — 変わりやすい設計判断をモジュール内に隠すという、OCP の源流。
- [SOLID](../10-governance-and-review/solid.md) — OCP を含む 5 原則の全体像。
- [アーキテクチャテスト（ArchUnit）](../10-governance-and-review/archunit.md) — 「具象に依存しない」規則の自動検査。

## 参考文献・リンク
- Robert C. Martin "The Open-Closed Principle" (C++ Report, 1996; UT Austin 掲載 PDF): https://www.cs.utexas.edu/~downing/papers/OCP-1996.pdf
- Robert C. Martin "The Open Closed Principle" (The Clean Code Blog, 2014): https://blog.cleancoder.com/uncle-bob/2014/05/12/TheOpenClosedPrinciple.html
- Craig Larman "Protected Variation: The Importance of Being Closed" (IEEE Software 2001): https://martinfowler.com/ieeeSoftware/protectedVariation.pdf
- Wikipedia "Open–closed principle": https://en.wikipedia.org/wiki/Open%E2%80%93closed_principle
- Principles.dev "Open–closed principle": https://principles.dev/p/openclosed-principle/
