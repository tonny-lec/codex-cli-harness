# 境界づけられたコンテキスト（Bounded Context）

> 用語やモデルが有効な範囲に明示的な境界を引き、境界間の関係をコンテキストマップで表す。無理な統一より、境界と対応関係の明示を選ぶ。

## 概要
境界づけられたコンテキスト（Bounded Context）は、Eric Evans が DDD の「戦略的設計」の中心に据えたパターンである。大規模なシステムや組織では、「顧客」「注文」「商品」といった語が部門ごとに異なる意味を持つのが普通であり、それらを一つの統一モデルにまとめようとすると、モデルは肥大化し、どの部門にとっても使いにくいものになる。Bounded Context は、モデルとユビキタス言語が一貫して適用される範囲を明示し、その範囲の外では別のモデルが存在してよいと認める。さらに、複数のコンテキスト間の関係（どちらが上流か、どう変換するか）をコンテキストマップ（Context Map）として文書化し、要求分析の段階でシステムの分割と連携の方針を可視化する。

## 提唱者と出典
- Eric Evans, *Domain-Driven Design: Tackling Complexity in the Heart of Software*, Addison-Wesley, 2003。第 IV 部「戦略的設計」で Bounded Context と Context Map を提示。
- Eric Evans, *Domain-Driven Design Reference*（2015、Creative Commons）にパターンの要約がある。
- Martin Fowler, bliki "BoundedContext"（2014）が代表的な解説。

## 中核となる考え方
- **一つの大きなモデルは実現不可能**: 組織全体でモデルを完全に統一することはコストに見合わない。複数のモデルが共存することを前提にする。
- **境界の明示**: 各モデルが適用される範囲（チーム、アプリケーション、コードベース、データベーススキーマなど）を明確に定義し、境界内では用語とモデルの一貫性を厳格に保つ。
- **コンテキスト内の言語の一意性**: 同じ語でも別のコンテキストでは別の概念を指してよい。混同を避けるため、文脈を必ず添えて語る。
- **コンテキストマップ**: コンテキスト同士の関係を図示する。代表的な関係パターンに、共有カーネル（Shared Kernel）、顧客／供給者（Customer/Supplier）、順応者（Conformist）、腐敗防止層（Anticorruption Layer）、公開ホストサービス（Open Host Service）、公表された言語（Published Language）、別々の道（Separate Ways）がある。
- **変換の責任を明確化**: 境界を越えてデータや概念が流れるときは、どちらがどう変換するかを決める。変換は設計ではなく要求のレベルで合意すべき事項である。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 用語集を作ろうとしても、部門ごとに「顧客」「注文」の定義が対立して一つに決められないとき。
- 複数の既存システムや外部サービスを連携する要求があり、それぞれが独自のデータモデルを持つとき。
- 複数チームが同時に開発し、モデル変更の影響範囲を把握したいとき。

### 何が得られるか
- 無理な語彙統一による摩擦を避けつつ、曖昧さのない要求記述が可能になる。
- システム分割（サービス境界、チーム境界）の根拠が要求段階で明示される。
- 連携部分の変換要求（マッピング表、ID 対応、責任分担）が要求として洗い出される。

### 使い方の手順
1. 要求ヒアリングで、同じ語が異なる意味で使われる場面や、対立する定義を記録する。
2. 意味の違いが業務上正当かどうかを確認し、正当なら別コンテキストとして扱う候補にする。
3. 各コンテキストに名前を付け、対象業務・担当チーム・主要な用語と定義（ユビキタス言語）を記述する。
4. コンテキスト間でやり取りされる概念を列挙し、上流／下流、変換方法、責任者を決めてコンテキストマップに描く。
5. 境界を越える要求（例: 「営業の顧客 ID と請求の顧客 ID を突合できること」）を明示的な要求項目として追加する。
6. 組織変更やシステム統合のたびにコンテキストマップを見直す。

## 具体例
保険会社の顧客管理刷新プロジェクトで、営業部門は「顧客」を「見込み客を含む接触相手」、契約管理部門は「契約者本人」、請求部門は「保険料の支払い責任者」と定義していた。統一定義を試みたが決着せず、要求分析で三つのコンテキスト「営業（Sales）」「契約（Policy）」「請求（Billing）」を定義した。コンテキストマップでは、契約コンテキストを上流とし、請求は契約の「契約者」を「支払責任者」に変換する腐敗防止層を持つこと、営業の「見込み客」は契約成立時に「契約者」へ対応付ける ID マッピングを要求として定義した。これにより「顧客一覧画面」という曖昧な要求は、「営業向け接触相手一覧」と「契約者一覧」に分割された。

## 注意点と限界
- 境界を細かく切りすぎると、コンテキスト間の変換と連携がコストの中心になる。業務上の意味の違いが本当にあるかを確認してから分ける。
- コンテキストマップは組織の力学（どのチームが上流か）を反映するため、技術的な理由だけで描くと現実と乖離する。
- 既存システムの制約で境界がねじれている場合、理想の境界と現状の境界を区別して記述する必要がある。
- Bounded Context はモデルの分割であり、必ずしもサービスやチームの分割と一致しない。

## 関連する理論
- [ユビキタス言語と用語集](ubiquitous-language.md) — 各コンテキスト内で維持する共通言語。
- [イベントストーミング](../03-elicitation/event-storming.md) — コンテキスト境界の候補を発見する手法。
- [ステークホルダー分析](../02-stakeholders/stakeholder-analysis.md) — コンテキストの担当部門と力関係の把握。
- [問題フレーム](../01-problem-framing/problem-frames.md) — 問題領域を分割して捉える考え方。
- [前提と制約](../05-specification/assumptions-and-constraints.md) — 境界間の変換責任を制約として記述する。

## 参考文献・リンク
- Eric Evans, *Domain-Driven Design Reference* (PDF): https://www.domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf
- Martin Fowler, "BoundedContext": https://martinfowler.com/bliki/BoundedContext.html
- DevIQ, "Bounded Context": https://deviq.com/domain-driven-design/bounded-context/
- Design Practice Repository, "Strategic Domain-Driven Design": https://socadk.github.io/design-practice-repository/activities/DPR-StrategicDDD.html
- InfoQ Japan, "Bounded Context — Eric Evans": https://www.infoq.com/jp/news/2019/09/bounded-context-eric-evans
