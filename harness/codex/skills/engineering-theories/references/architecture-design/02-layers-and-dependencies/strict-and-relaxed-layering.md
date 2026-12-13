# 厳格な層と緩やかな層（Strict and Relaxed Layering）

> 層状アーキテクチャには「各層は直下の層だけを呼べる（厳格）」と「下位ならどの層でも呼べる（緩和）」の 2 方式があり、変更の閉じ込めと素通しコードの削減はトレードオフである、という層設計の基本論点。

## 概要
層状アーキテクチャ（Layers パターン）は、Buschmann らが 1996 年の *Pattern-Oriented Software Architecture, Vol.1*（POSA1）でパターンとして定式化した、システムを抽象度の異なる層の積み重ねとして構造化する方法である。POSA1 は OSI 7 層モデルなどを例に、変更が波及しないこと・部品が交換可能であることを層の狙いとして挙げた。このとき最初から論点になったのが層のまたぎ方で、直下の層しか使えない厳格（strict）方式と、より下位の任意の層を使える緩和（relaxed / open layers）方式が区別された。Martin Fowler の Presentation–Domain–Data の 3 層整理や、Mark Richards の open/closed layers と Sinkhole アンチパターンの議論に引き継がれている。

## 提唱者と出典
- Frank Buschmann, Regine Meunier, Hans Rohnert, Peter Sommerlad, Michael Stal: *Pattern-Oriented Software Architecture, Volume 1: A System of Patterns* (1996, Wiley)。Layers パターンの原典で、Relaxed Layered System を変種として記載。
- Martin Fowler: *Patterns of Enterprise Application Architecture* (2002, Addison-Wesley) 第 1 章「Layering」および bliki "PresentationDomainDataLayering" (2015)。Presentation / Domain / Data source の 3 層と依存の向きを整理。
- Mark Richards: *Software Architecture Patterns* (2015, O'Reilly レポート)。closed layer / open layer の用語と、Architecture Sinkhole アンチパターン、80-20 の目安を提示。
- 層の考え方自体は OSI 参照モデルや Dijkstra の THE OS（1968）の階層構造まで遡る。

## 中核となる考え方
- **層＝抽象度によるグループ化と単方向依存**: 各層は特定の抽象度の責務（プレゼンテーション、業務ロジック、データアクセスなど）を担い、依存は上から下へ一方向に流れる。下位層は上位層を知らない。コンポーネントが複数の層にまたがってはならない。
- **厳格な層（strict / closed layers）**: 各層は直下の層のインターフェースだけを利用できる。層を飛ばす呼び出しは禁止。変更の影響が隣接層で止まり、層の差し替えが最も安全になるが、単純な処理でも全層を経由するため素通しコードが増える。
- **緩やかな層（relaxed / open layers）**: 上位層は直下に限らず、より下位の任意の層を呼べる。POSA1 が Relaxed Layered System として挙げた変種で、性能と記述量では有利だが、層を飛ばした依存が増えるほど「その層を差し替えられる」という保証が弱まる。
- **open/closed は層ごとに決める**: Richards の整理では、全体を一律に決めるのではなく「この層は closed、この共有サービス層は open」と層単位で宣言する。どの層が open かを文書化しないと、アーキテクチャは口伝の紳士協定に堕ちる。
- **Sinkhole アンチパターンと 80-20 の目安**: リクエストがどの層でも検証も変換もされずただ通過するだけなら、それは Architecture Sinkhole である。Richards は、素通しが約 2 割・実処理ありが約 8 割程度なら健全で、逆転しているなら層を open にするか層構成自体を見直せ、という経験則を示した。
- **層とチームの認知範囲**: Fowler は 3 層分離の最大の利益を「関心ごとに注意の範囲を絞れること」に置き、一方で層ごとにチームを分ける組織設計には明確に反対している（チームはフルスタックであるべき）。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新規サービスのパッケージ構成を決める際、「controller → service → repository」を採用するかどうか、また層を飛ばした呼び出しを許すかを決めるとき。
- コントローラから直接リポジトリを呼ぶコードがレビューで見つかり、許容するか直させるかの基準がなくて議論が紛糾したとき。
- 「service が repository を呼ぶだけの 1 行メソッド」が大量にあり、層の存在意義が疑われ始めたとき。
- 参照系 API の性能改善で、業務ロジック層を飛ばして読み取り専用クエリを発行したいとき。

### 何が得られるか
- 「どの層がどの層を呼んでよいか」という、機械的に検査可能なレビュー基準。
- 厳格・緩和の選択を性能・変更容易性・記述量のトレードオフとして説明できる語彙（closed/open、Sinkhole、80-20）。
- 層を open にする判断を例外として明文化することで、なし崩しの層崩壊を防ぐ統制。

### 使い方の手順
1. 層を定義し、各層の責務と公開インターフェースを 1〜2 行で書く（例: presentation / application / domain / persistence）。
2. 既定は厳格（closed）とし、依存は直下のみ許可というルールを ADR に記録する。
3. 素通しメソッドが目立つ経路を洗い出し、Sinkhole の比率を見積もる。8 割方が素通しなら、その層を open にするか、層を統合する。
4. open にする層は「どの層から、どんな用途で飛ばしてよいか」を限定して明文化する（例: 参照系のみ controller → 読み取り専用 query サービス直呼びを許可）。
5. ArchUnit の `layeredArchitecture()` などで層定義と許可された依存を CI で強制し、例外はテストコード上に理由コメント付きで列挙する。

## 具体例
Java + Spring の販売管理システムを保守する 8 人チームでは、`controller` / `service` / `repository` の 3 層を敷いていたが、ルールが口頭伝承だったため、急ぎの改修でコントローラから `JpaRepository` を直接呼ぶ箇所が 30 か所以上に増えていた。一方で `service` には `return repository.findById(id)` だけのメソッドが並び、新人から「この層は何のためにあるのか」と問われてもテックリード不在で誰も答えられなかった。そこでチームは POSA1 と Richards の整理を参照し、(1) 更新系は厳格な 3 層を必須とする（在庫引当や与信のルールが service 層に集まっているため）、(2) 一覧・検索などの参照系に限り、`query` パッケージの読み取り専用クラスをコントローラから直接呼べる open な経路として公認する、という 2 本立てを ADR に記録した。さらに ArchUnit で `layeredArchitecture().consideringAllDependencies().layer("Controller")...whereLayer("Persistence").mayOnlyBeAccessedByLayers("Service", "Query")` という検査を CI に入れ、既存 30 か所の違反は凍結リストとして順次解消した。以後、レビューでの層またぎ議論は「ADR のどちらの経路か」を確認するだけで済むようになった。

## 注意点と限界
- **厳格一辺倒は素通しコードを量産する**: すべてを closed にすると、委譲するだけのメソッドと層ごとの DTO 詰め替えが増え、Sinkhole だらけになる。層は目的（変更の閉じ込め、責務の分離）のための手段であり、儀式ではない。
- **緩和のなし崩し**: open を「便利だから」で場当たり的に許すと、層を差し替えられるという層状アーキテクチャの中心的利益が静かに失われる。open は層単位・用途単位で宣言し、記録し、自動検査するのが前提である。
- **層は依存の向きしか守らない**: 層を守ってもビジネスロジックが SQL に染み出すことは防げないし、ドメインが DB 層に依存する従来型の向き自体を疑う選択肢（ヘキサゴナル/クリーン系）もある。層状は出発点であって到達点ではない。
- **性能コスト**: 境界をまたぐたびに変換・コピーが発生する。POSA1 も境界通過が性能を損ねうると明記しており、ホットパスでは open 化や層統合を測定に基づいて検討する。
- **層で組織を切らない**: プレゼン層チーム・DB 層チームのような分業は、1 機能の変更が常に全チームをまたぐ構造を生む。Fowler の警告どおり、チームは層をまたいで機能を持つべきである。

## 関連する理論
- [ヘキサゴナルアーキテクチャとクリーンアーキテクチャ](hexagonal-and-clean-architecture.md) — 「上下の層」の非対称を「内と外」に描き直した発展形。
- [依存関係逆転の原則（DIP）](dependency-inversion-principle.md) — 上位層が下位層の実装に依存する流れを逆転させる原則。
- [関心の分離](separation-of-concerns.md) — 層分割の動機となる根本原理。
- [Transaction Script と Domain Model の使い分け](transaction-script-vs-domain-model.md) — ドメイン層の中身をどう書くかの選択。
- [アーキテクチャテスト（ArchUnit）](../10-governance-and-review/archunit.md) — 層ルールを CI で強制する実装手段。
- [コンウェイの法則と逆コンウェイ戦略](../01-decomposition/conways-law.md) — 層とチーム構造の関係。

## 参考文献・リンク
- Mark Richards / O'Reilly "Software Architecture Patterns"（layered architecture、open/closed layers、Sinkhole）: https://www.oreilly.com/content/software-architecture-patterns/
- Martin Fowler "PresentationDomainDataLayering" (2015): https://martinfowler.com/bliki/PresentationDomainDataLayering.html
- POSA1 Layers パターンの解説（POSA1 Study Blog）: http://posa1.blogspot.com/2008/05/layered-architecture-pattern.html
- Buschmann et al. *Pattern-Oriented Software Architecture, Volume 1: A System of Patterns* (Wiley, 1996): https://www.amazon.com/Pattern-Oriented-Software-Architecture-System-Patterns/dp/0471958697
- NDepend Blog "Layered Architecture: Still a Solid Approach": https://blog.ndepend.com/layered-architecture-solid-approach/
