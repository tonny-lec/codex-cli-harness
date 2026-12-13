# ユーザーストーリーと INVEST（User Stories and INVEST）

> 要求を「誰が・何を・なぜ」の短い文で表し、会話と受入条件で補完する。INVEST は良いストーリーの 6 条件。

## 概要
ユーザーストーリーは、XP（エクストリーム・プログラミング）で生まれた軽量な要求表現で、利用者の視点から欲しい機能とその理由を 1〜2 文で書く。Ron Jeffries はストーリーの本質を 3C（Card: カードに書かれた短い記述、Conversation: 詳細を詰める会話、Confirmation: 完了を確認するテスト）として定式化し、ストーリーが「仕様書」ではなく「会話の約束」であることを強調した。Bill Wake は 2003 年に、良いストーリーの性質を INVEST（Independent, Negotiable, Valuable, Estimable, Small, Testable）の頭字語にまとめた。Mike Cohn の *User Stories Applied*（2004）が体系化し、「As a ..., I want ..., so that ...」のテンプレートとともに広く普及した。

## 提唱者と出典
- Ron Jeffries, "Essential XP: Card, Conversation, Confirmation"（2001 年頃、XP コミュニティ）
- Bill Wake, "INVEST in Good Stories, and SMART Tasks", XP123, 2003 年 8 月 17 日
- Mike Cohn, *User Stories Applied: For Agile Software Development*, Addison-Wesley, 2004

## 中核となる考え方
- **3C**: カードは記憶を呼び起こすための「見出し」であり、詳細は会話で決め、受入条件（Confirmation）で合意を固定する。
- **Independent（独立）**: 他のストーリーと概念的に重ならず、任意の順序で計画できる。
- **Negotiable（交渉可能）**: 詳細は契約ではなく、顧客と開発者が開発中に共創する余地を残す。
- **Valuable（価値がある）**: 顧客にとっての価値を持つ。技術レイヤ単位（DB だけ、画面だけ）ではなく、レイヤを貫く縦のスライスにする。
- **Estimable（見積可能）**: 見積もれる程度に理解され、適切な大きさである。
- **Small（小さい）**: 数人週以内。小さいほど見積精度が上がる。
- **Testable（テスト可能）**: 「テストが書ける程度に、自分は欲しいものを理解している」という暗黙の約束を伴う。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 反復開発で要求を小さく分割し、優先順位付けと計画の単位にしたいとき
- 詳細をまだ決められない（決めるべきでない）段階で、要求の「置き場」が必要なとき
- 要求文書が「読まれない仕様書」になっている現場に会話を取り戻したいとき

### 何が得られるか
- 価値単位で並べ替え可能なバックログ
- 「なぜ」が付いた要求（so that 節）。目的が分かれば代替案の議論ができる
- 受入条件を通じてテストと直結した完了定義

### 使い方の手順
1. ユーザーストーリーマッピングやペルソナから、利用者の役割と目標を洗い出す。
2. 「<役割>として、<目標>したい。なぜなら<理由>」の形でカードを書く。理由（so that）を省かない。
3. INVEST の各項目でチェックし、大きすぎるものは縦スライスに分割する（ワークフローの段階、データのバリエーション、ルールの複雑度などで切る）。
4. リファインメントの会話で疑問点を潰し、受入条件（Confirmation）を Given-When-Then 等で書く。
5. 見積り・優先順位付けを行い、イテレーションに投入する。
6. 完了時に受入条件で確認し、学んだことを次のストーリーに反映する。

## 具体例
```
カード:
  会員として、過去の注文から同じ商品を再注文したい。
  なぜなら毎回商品を検索し直す手間を省きたいから。

受入条件（Confirmation）:
  - 注文履歴の各注文に「再注文」ボタンがある
  - 押すと同じ商品・数量がカートに追加され、カート画面に遷移する
  - 販売終了の商品は追加されず、その旨が表示される
  - 在庫が数量に満たない場合は可能な数量だけ追加し、警告を表示する
```
INVEST チェック: 独立（他機能に依存しない）、交渉可能（ボタン位置や文言は会話で決める）、価値あり（会員の手間削減）、見積可能、小さい（1 スプリント内）、テスト可能（上記条件で判定できる）。

## 注意点と限界
- ストーリーは会話の約束であって完全な仕様ではない。会話とConfirmation を省くと「短いだけの曖昧な要求」になる。
- 規制対応や安全性が求められる領域では、ストーリーだけでは監査可能な文書にならない。[EARS](ears-notation.md) や [ISO 29148 の品質特性](iso-29148-requirements-quality.md) で補う。
- 横断的な非機能要求（性能、セキュリティ）は個別ストーリーに乗せにくく、制約や完了の定義（DoD）として別管理が必要。
- Independent を過度に追求すると自然な依存関係を無視した分割になる。Wake 自身も後年、各項目は指針であって絶対条件ではないと述べている。

## 関連する理論
- [ユーザーストーリーマッピング](../03-elicitation/user-story-mapping.md) — ストーリーの全体構造を可視化
- [ペルソナ](../02-stakeholders/personas.md) — 「<役割>として」を具体化
- [実例による仕様](specification-by-example.md) — Confirmation を実例で書く
- [ユースケース](use-cases.md) — 詳細化が必要なときの受け皿
- [ATDD / BDD](../09-acceptance/atdd-bdd.md)
- [MoSCoW](../07-prioritization/moscow.md)

## 参考文献・リンク
- Bill Wake, "INVEST in Good Stories, and SMART Tasks" (XP123, 2003): https://xp123.com/invest-in-good-stories-and-smart-tasks/
- Mike Cohn, *User Stories Applied* (Mountain Goat Software): https://www.mountaingoatsoftware.com/books/user-stories-applied
- Mike Cohn, "Writing Effective User Stories for Agile Requirements" (プレゼン PDF, 2005): https://www.mountaingoatsoftware.com/uploads/presentations/Writing-Effective-User-Stories-Agile-Requirements-Software-Development-Best-Practices-2005.pdf
- Wikipedia, "INVEST (mnemonic)": https://en.wikipedia.org/wiki/INVEST_(mnemonic)
- Maarten Dalmijn, "Revisiting INVEST 20+ Years Later": https://mdalmijn.com/p/revisiting-invest-20-years-later
