# 前提と制約の明示（Assumptions and Constraints）

> 「言わなくても分かるだろう」を要求文書の独立セクションに書き出し、暗黙の前提が崩れたときの影響を事前に管理する。

## 概要
要求文書には「システムが何をすべきか」だけでなく、「その要求が成り立つ前提は何か」「解決策に課される制約は何か」を明示するセクションが必要である。前提（Assumption）は真だと信じて計画しているが確認されていない事柄であり、制約（Constraint）は解決策の自由度を外部から限定する条件である。Karl Wiegers の SRS テンプレートは「Assumptions and Dependencies」と「Design and Implementation Constraints」を全体記述の必須項目とし、Robertson 夫妻の Volere テンプレートは「Mandated Constraints」「Relevant Facts and Assumptions」「Off-the-Shelf Solutions」を独立セクションとして置く。どちらも、前提が誤っていた・共有されていなかった・変化したときにプロジェクトが影響を受けることを前提に、それらを可視化して追跡する仕組みである。

## 提唱者と出典
- Karl E. Wiegers, *Software Requirements*, Microsoft Press, 1999（第 3 版 Wiegers & Beatty, 2013）。SRS テンプレート（Section 2.5 Design and Implementation Constraints, 2.7 Assumptions and Dependencies）
- James Robertson & Suzanne Robertson, *Volere Requirements Specification Template*（Atlantic Systems Guild、現在 Edition 20）。Section 3 Mandated Constraints, 5 Relevant Facts and Assumptions, 19 Off-the-Shelf Solutions
- IEEE Std 830-1998 でも「Assumptions and dependencies」は SRS の標準項目

## 中核となる考え方
- **前提は未検証の事実**: 「決済は既存ゲートウェイを使う」「利用者は社内ネットワークからアクセスする」など、確認されないまま設計の根拠になっているものを列挙する。各前提には「誤っていたらどうなるか」を添える。
- **制約は解決策への外部条件**: 技術（言語、プラットフォーム、既存システムとの連携）、環境（稼働場所、端末）、スケジュール・予算、法規制・企業標準など。要求（何をするか）とは区別して書く。
- **依存関係の明示**: 他チームの成果物、外部サービス、購入予定の部品など、自分たちが制御できないものへの依存を書く。
- **既製品（Off-the-Shelf）の検討記録**: Volere は購入・再利用・模倣できる既存解を検討した結果を仕様に残す。「作る」以外の選択肢を検討した証跡になる。
- **暗黙知の顕在化**: 関係者ごとに「当たり前」が異なる。書き出して初めて食い違いが見つかる。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 要求文書の初版を作るとき（テンプレートの必須項目として）
- 関係者間で「そんなことは聞いていない」「当然そうだと思っていた」という齟齬が起きたとき
- 外部サービス、他部門、規制など自分たちの制御外の要因に依存しているとき
- 見積りや実現可能性判断の根拠を残したいとき

### 何が得られるか
- 前提が崩れたときに影響を受ける要求を特定できる（リスク管理の入力）
- 解決策の自由度が明確になり、設計の無駄な議論が減る
- レビューで「この前提は本当か」と問える対象ができる

### 使い方の手順
1. 要求獲得の記録から、「〜のはず」「〜だと思う」「当然〜」と語られた事柄を抜き出し、前提の候補にする。
2. 各前提に、根拠（誰がいつ言ったか）、確認状況（未確認／確認済み）、崩れた場合の影響と対応方針を付ける。
3. 制約を分類（技術、環境、スケジュール、予算、法規制、企業標準、連携先）して列挙し、それぞれの出所を明記する。要求と制約が混ざっていれば分離する。
4. 外部依存（サービス、他チーム、購入部品）を列挙し、責任者と確認期限を付ける。
5. 既製品・再利用可能部品を検討した場合はその結論を記録する。
6. 前提と制約に ID を振り、影響を受ける要求へトレースする。
7. 前提の確認状況を定期的に更新し、未確認のまま設計が進んでいるものを警告する。

## 具体例
社内向け経費精算システムの要求文書における記述例。
```
【前提（Assumptions）】
A-01: 利用者は全員、社内の SSO（SAML）でログインできる。
      根拠: 情報システム部ヒアリング（2026-08-20）　状態: 確認済み
      崩れた場合: 独自認証の実装が必要になり、REQ-AUTH-* が全面改訂
A-02: 領収書の OCR は既存の契約済みクラウド OCR サービスを利用できる。
      根拠: 経理部の想定　状態: 未確認（契約範囲を要確認）
      崩れた場合: OCR 機能（REQ-RCPT-03〜05）を手入力に変更、または新規契約

【制約（Constraints）】
C-01 [技術]: 既存の会計システムとの連携は月次バッチの CSV 取込みに限られる。
C-02 [法規制]: 電子帳簿保存法の要件（タイムスタンプ、検索性）を満たすこと。
C-03 [スケジュール]: 次年度の申請開始（4 月 1 日）までに本番稼働すること。
C-04 [企業標準]: 社内標準に従い、フロントエンドは承認済みコンポーネントライブラリを使用する。

【依存関係（Dependencies）】
D-01: 会計システムの CSV 仕様は財務システムチームが 10 月末までに提供する。

【既製品の検討（Off-the-Shelf）】
市販の経費精算 SaaS 2 製品を評価。C-01 の CSV 連携は可能だが C-02 のタイムスタンプ要件を
標準機能で満たせないため不採用。理由と評価表は付録 B。
```

## 注意点と限界
- 前提を書いても確認しなければリスクは減らない。確認期限と責任者を付け、未確認の前提を追跡する運用が必要。
- 制約を「要求」として書くと、設計の自由度を不当に狭める（例: 「PostgreSQL を使うこと」が本当に制約なのか、単なる好みか）。出所を明記して区別する。
- 前提の列挙が長大化すると読まれない。影響が大きいものを上位に置き、軽微なものは用語集や付録に回す。
- 前提は時間とともに変わる。ベースライン化と変更管理の対象に含めなければ陳腐化する。

## 関連する理論
- [ISO 29148 の要求品質特性](iso-29148-requirements-quality.md) — Feasible / Complete の根拠として前提・制約が必要
- [問題フレーム](../01-problem-framing/problem-frames.md) — ドメインの性質（前提）を明示する考え方
- [ステークホルダー分析](../02-stakeholders/stakeholder-analysis.md) — 前提の出所を特定する
- [不確実性のコーン](../01-problem-framing/cone-of-uncertainty.md)
- [ベースラインと変更管理](../08-management/baseline-and-change-control.md) — 前提の変化を管理
- [要求の変動性](../08-management/requirements-volatility.md)
- [トレーサビリティ](../08-management/traceability.md)

## 参考文献・リンク
- Volere, "Volere Requirements Specification Template": https://www.volere.org/templates/volere-requirements-specification-template/
- Volere Requirements Specification Template Edition 16 (PDF): https://www.cs.uic.edu/~i440/VolereMaterials/templateArchive16/c%20Volere%20template16.pdf
- Modern Analyst, "Karl Wiegers' Software Requirements Specification (SRS) Template": https://www.modernanalyst.com/Resources/Templates/tabid/146/ID/497/Karl-Wiegers-Software-Requirements-Specification-SRS-Template.aspx
- Wiegers SRS Template (PDF, Queen's University 配布版): https://research.cs.queensu.ca/home/emads/teaching/slides/srs_template_sep14.pdf
- ReqView, "Volere Requirements Specification Template": https://www.reqview.com/doc/volere-template/
