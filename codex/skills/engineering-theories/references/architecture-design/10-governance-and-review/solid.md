# SOLID（SOLID 原則）

> 変更に強く理解しやすいオブジェクト指向設計のための 5 つの原則（SRP・OCP・LSP・ISP・DIP）を、覚えやすい頭字語にまとめた原則集。

## 概要
SOLID は、Robert C. Martin（Uncle Bob）が 1990 年代から Usenet や C++ Report で論じてきた設計原則を、2000 年の論文 "Design Principles and Design Patterns" で体系化したものである。Martin は、ソフトウェアが変更のたびに劣化していく「腐敗（rot）」の症状を硬さ・脆さ・移植性のなさ・粘り気の 4 つに整理し、その処方箋として依存関係を管理する原則群を示した。後に Michael Feathers が 5 原則の頭文字を並べ替えて SOLID という頭字語を考案し（2004 年頃）、爆発的に普及した。2003 年の *Agile Software Development, Principles, Patterns, and Practices* が書籍としての主要な出典である。

## 提唱者と出典
- Robert C. Martin: "Design Principles and Design Patterns" (2000), objectmentor.com 掲載論文。5 原則を含む設計原則の体系化の初出。
- Robert C. Martin: *Agile Software Development, Principles, Patterns, and Practices* (2003), Prentice Hall。各原則を章立てで詳説した書籍。
- Michael Feathers: 5 原則を SOLID の順に並べる頭字語を考案（2004 年頃）。
- 各原則の源流: OCP は Bertrand Meyer (1988)、LSP は Barbara Liskov (1987) に遡る。
- Robert C. Martin: "Solid Relevance" (2020), Clean Coder Blog。マイクロサービス時代にも SOLID は有効だとする本人の再論。

## 中核となる考え方
5 原則の全リストは以下の通り。共通する狙いは「依存の向きと変更理由の管理」である。

- **S — 単一責任の原則（Single Responsibility Principle）**: クラス（モジュール）は変更の理由をただ 1 つだけ持つべきである。Martin は後に「同じ理由で変わるものを集め、違う理由で変わるものを分ける」「モジュールはただ 1 つのアクターに対して責任を負う」と言い換えた。凝集の原則であり、コード量の話ではない。
- **O — 開放閉鎖の原則（Open–Closed Principle）**: ソフトウェアの構成要素は「拡張に対して開き、修正に対して閉じている」べきである。新しい振る舞いの追加が既存コードの修正でなく新コードの追加で実現できるよう、抽象（インターフェース）を挟む。
- **L — リスコフの置換原則（Liskov Substitution Principle）**: 派生型は基底型と置換可能でなければならない。継承先が基底型の契約（事前条件・事後条件・不変条件）を破ると、基底型を使うコードが型判定だらけになり OCP が崩れる。
- **I — インターフェース分離の原則（Interface Segregation Principle）**: クライアントは自分が使わないメソッドへの依存を強制されるべきではない。太ったインターフェースはクライアントごとの小さなインターフェースに分割する。
- **D — 依存関係逆転の原則（Dependency Inversion Principle）**: 上位モジュールは下位モジュールに依存してはならず、両者とも抽象に依存すべきである。抽象は詳細に依存せず、詳細が抽象に依存する。層構造の依存の向きを制御する原則で、クリーンアーキテクチャの土台。

## 設計での使いどころ
### いつ使うか（トリガー）
- コードレビューの指摘が「なんとなく読みにくい」で止まり、根拠のある設計語彙が欲しいとき。
- 機能追加のたびに同じクラスを修正して既存機能を壊す、仕様追加で switch 文が各所に増える、といった変更コストの症状が出ているとき。
- テストを書こうとすると DB や外部 API に直結していてモックできない、という訴えが出たとき（DIP 違反のシグナル）。
- 新人の設計教育や、チームのレビュー観点チェックリストを整備するとき。

### 何が得られるか
- 設計の問題を名指しできる共通語彙（「これは SRP 違反」「ここに DIP を適用しよう」）。
- 変更理由・依存の向きという、レビューで機械的に確認できる観点。
- ArchUnit などによる自動検査への足がかり（層間依存の向きは DIP/SDP のテストとして書ける）。
- GoF パターン（Strategy, Adapter, Facade など）を「原則を満たすための手段」として選ぶ判断軸。

### 使い方の手順
1. 変更コストが高い箇所（頻繁に触るのに壊れやすいクラス）を特定する。
2. そのクラスの「変更理由」を列挙する。2 つ以上あれば SRP に従って分割候補を挙げる。
3. 型判定の分岐や仕様追加時の修正箇所を調べ、OCP/LSP の観点で抽象化ポイント（インターフェース）を設計する。
4. インターフェースの利用者ごとに使うメソッドを調べ、使わないメソッドを強制していれば ISP で分割する。
5. ドメインロジックがインフラ（DB、外部 API、フレームワーク）に直接依存していれば、DIP でインターフェースをドメイン側に置き、実装を外側に出す。
6. 合意した依存の向きは ArchUnit テストやレビュー観点として明文化し、劣化を防ぐ。

## 具体例
Java + Spring の販売管理システムを 8 人で開発しているチームで、`SalesReportService` が「集計ロジック」「CSV/PDF 出力」「メール送信」「JDBC での直接 SQL」を 1 クラスに抱え、経理部の帳票変更と営業部の集計仕様変更のたびに互いの機能を壊していた。レビュー基準がなく指摘が属人的だったため、テックリード役を任された開発者は SOLID をレビュー観点として導入した。まず変更理由（経理・営業・インフラ）ごとに SRP でクラスを分割し、出力形式は `ReportRenderer` インターフェースと `CsvRenderer` / `PdfRenderer` 実装に切り出して OCP を満たした（新形式の追加が既存修正なしになった）。集計ロジックは JDBC 直依存だったが、DIP に従い `SalesRecordRepository` インターフェースをドメイン側に定義して Spring Data JPA 実装を外側に置いた結果、集計ロジックの単体テストがインメモリ実装で書けるようになった。以後、レビューでは「変更理由は 1 つか」「依存は抽象に向いているか」の 2 問が定型チェックになった。

## 注意点と限界
- **SRP の「責任」は誤解されやすい**: 「1 クラス 1 メソッド」や「小さければよい」と解釈すると、断片化したクラスの群れになる。基準はサイズではなく「変更理由（アクター）」であり、Martin 自身が繰り返し訂正している。
- **OCP の事前抽象化は投機になりうる**: すべての変更軸に対して閉じることは不可能で、どこに抽象を置くかは変動予測に依存する。予測が外れれば無駄な間接層が残る。YAGNI と組み合わせ、実際に変更が来た軸から閉じるのが現実的である。
- **原則は定量的でない**: 「どこまで分ければ SRP を満たすか」に客観的な線はなく、チームでの合意と具体例の蓄積が要る。原則名を出すだけの機械的なレビュー指摘はかえって議論を止める。
- **教条化への批判**: Dan North の「単に良いコードを書けばよい」といった批判や、関数型・マイクロサービス時代には古いという意見がある。Martin は 2020 年の "Solid Relevance" で「原則が扱うのは変更と依存の管理であり、パラダイムに依存しない」と反論しているが、原則の適用粒度（クラス、モジュール、サービス）は文脈に応じて読み替えが必要である。
- **LSP/ISP は言語機能に影響される**: 構造的部分型やデフォルト実装を持つ言語では違反の現れ方が異なる。Java の checked exception や継承の制約など、言語ごとの事情を踏まえて適用する。

## 関連する理論
- [GRASP](grasp.md) — 同じ時代に整理された責務割り当ての原則群。Protected Variations が OCP に対応する。
- [依存関係逆転の原則（DIP）](../02-layers-and-dependencies/dependency-inversion-principle.md) — D の単独詳説。
- [開放閉鎖の原則（OCP）](../08-change-and-evolution/open-closed-principle.md) — O の単独詳説。Meyer の原型と Martin の再定義。
- [インターフェース分離の原則（ISP）](../03-interface-design/interface-segregation-principle.md) — I の単独詳説。
- [共通閉鎖の原則（CCP）](../01-decomposition/common-closure-principle.md) — SRP のコンポーネント版と Martin 自身が位置づける原則。
- [アーキテクチャテスト（ArchUnit）](archunit.md) — 依存の向きの合意を自動検査に落とす手段。

## 参考文献・リンク
- Wikipedia "SOLID": https://en.wikipedia.org/wiki/SOLID
- Robert C. Martin "Solid Relevance" (Clean Coder Blog, 2020): https://blog.cleancoder.com/uncle-bob/2020/10/18/Solid-Relevance.html
- DePaul University "Bob Martin's Design Principles Page"（原論文群へのリンク集）: https://condor.depaul.edu/dmumaugh/OOT/Design-Principles/
- freeCodeCamp "SOLID Principles for Better Software Design": https://www.freecodecamp.org/news/solid-principles-for-better-software-design/
