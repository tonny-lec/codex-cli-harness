# 権限モデル RBAC / ABAC / ReBAC（Access Control Models）

> 「誰が何をできるか」を個々のユーザーに直接ひも付けず、ロール（RBAC）、属性と条件式（ABAC）、対象との関係（ReBAC）のいずれかの間接層を通して決めよという、認可設計をロール爆発から守るための型選択の指針。

## 概要
アクセス制御モデルは、業務システムの「誰が何をできるか」を決める仕組みを、ユーザー個人にではなく、なんらかの間接的な概念にひも付けて管理する考え方の総称である。最も古く普及しているのが RBAC（Role-Based Access Control）で、David Ferraiolo と Richard Kuhn が "Role-Based Access Control" (1992) で提案し、Ravi Sandhu らの理論的整理 "Role-Based Access Control Models" (1996) を経て ANSI/INCITS 359-2004 として標準化された。ABAC（Attribute-Based Access Control）は、ロールという固定的な単位ではなく主体・対象・操作・環境の属性を組み合わせた条件式で認可を判断するモデルで、NIST SP 800-162 (2014) が体系的にまとめている。ReBAC（Relationship-Based Access Control）は対象と主体の関係（所有者、共有相手、グループのメンバーなど）を認可の根拠にするモデルで、Google の "Zanzibar" (USENIX ATC 2019) を機に業務システムでも広く参照されるようになった。3 つは排他的ではなく、実務では RBAC を土台に ABAC の条件を組み合わせるハイブリッドがよく使われる。

## 提唱者と出典
- David F. Ferraiolo, D. Richard Kuhn: "Role-Based Access Controls", 15th National Computer Security Conference (1992)。
- Ravi Sandhu, Edward Coyne, Hal Feinstein, Charles Youman: "Role-Based Access Control Models", *IEEE Computer*, 29(2) (1996)。ANSI INCITS 359-2004 として標準化。
- NIST SP 800-162 "Guide to Attribute Based Access Control (ABAC) Definition and Considerations"（Vincent Hu, David Ferraiolo, Richard Kuhn ほか, 2014）。
- Ruoming Pang ほか: "Zanzibar: Google's Consistent, Global Authorization System", USENIX ATC (2019)。ReBAC の実装として広く引用される。

## 中核となる考え方
- **RBAC はユーザー→ロール→権限の間接層**: 権限を個々のユーザーに直接割り当てず、「経理担当」「承認者」といったロールに割り当て、ユーザーにはロールを割り当てる。異動・退職のたびに権限を個別に付け替える必要がなくなり、ロール一覧が「誰が何をできるか」の一次資料になる。
- **ABAC は属性と条件式で判断する**: 「自部門の案件のみ閲覧可」「金額 100 万円以上は部長が承認」のように、ユーザー属性・対象属性・環境属性を組み合わせた条件で認可を決める。ロールの数では表現しきれない、値に依存する条件を扱える。
- **ReBAC はオブジェクトとの関係で判断する**: 「作成者本人」「共有された相手」「同じグループのメンバー」など、主体と対象の間の関係グラフを根拠に認可する。ファイル共有やドキュメント管理のように、権限がリソースごとに動的に変わる場面で自然に表現できる。
- **ロール爆発は RBAC の典型的な機能不全**: 「部門 × 役職 × 案件種別」のように条件を掛け合わせるたびに専用ロールを作ると、ロール数が業務の組み合わせ数に比例して増え、管理不能になる。値に依存する条件が増えたら ABAC 的な属性条件への切り替えを検討する合図である。
- **権限テーブルの形は「ロール・権限・リソース」の組で持つ**: 典型的な RBAC 実装では、ユーザー–ロール、ロール–権限（操作 × リソース種別）の 2 つの多対多関係をテーブルで持つ。ABAC 的な条件を加える場合は権限行に条件式を持たせる。
- **認可の判断点を 1 箇所に集める**: 認可ロジックが画面・API・バッチに個別実装されると抜け漏れと重複が生じる。認可判定を単一のコンポーネントに集約し、呼び出し側はその結果を使うだけにする。

## 設計での使いどころ
### いつ使うか（トリガー）
- 新規業務システムで、画面・API ごとに認可判断をコードに埋め込みかけているとき。
- 既存システムで条件付きの権限要求が増え、if 文や専用ロールの追加で限界が見えているとき。
- 監査・内部統制の観点で権限の一覧を説明する必要が出てきたとき。
- ドキュメント共有・案件へのゲスト招待など、リソースごとに権限が動的に変わる機能を追加するとき。

### 何が得られるか
- 権限をロール・属性・関係のどれで表すべきかを判断する語彙と、ロール爆発を見分ける具体的な兆候。
- 多くの業務システムで再利用できる標準的な権限テーブルの形。
- 認可判断を 1 箇所に集約する設計方針により、セキュリティレビューの対象を絞れる。

### 使い方の手順
1. 業務で登場する操作（作成・参照・更新・削除・承認など）とリソース種別を洗い出し、CRUD マトリクスと合わせて確認する。
2. 誰がどの操作をできるかを、まず役職・部門ベースのロールで分類できないか試す。大部分が説明できるなら RBAC を土台にする。
3. 値に依存して結果が変わる条件が残ったら、ロールに埋め込まず属性条件（ABAC 的なルール）として権限定義に加える。
4. 所有者・共有相手のように動的に変わる関係が中心的な機能があれば、その部分だけ ReBAC 的な関係テーブルを設計する。
5. 認可判定をアプリケーションの 1 箇所に集約し、画面・API・バッチが同じ判定ロジックを呼ぶようにする。
6. ロール・権限の割り当て状況を定期的に棚卸しし、使われていないロールや過剰な権限を洗い出す。

## 具体例
8 人チームが担当する社内の契約管理システムで、当初はロール「一般社員」「承認者」「管理者」の 3 つだけで運用していたが、「自部門の契約だけ承認できる」「100 万円以上は部長承認も必要」「法務部は全部門を参照できる」という要求が積み重なり、部門ごとに「営業部承認者」「経理部承認者」といったロールを増やした結果、半年で 23 個のロールに膨張し、新入社員のロール設定を誰も正確にできなくなっていた。テックリード役が RBAC/ABAC の区別を持ち込み、ロールは「一般社員」「承認者」「部長」「管理者」の 4 つに戻し、「自部門の案件のみ」「金額 100 万円以上は部長」という部分は権限テーブルに条件式（`department = user.department`、`amount >= 1000000`）として持たせる ABAC 的な設計に切り替えた。認可判定は各所に散らばっていたチェックを `ContractAuthorizationPolicy` という 1 つのドメインサービスに集約し、画面・API・夜間バッチが同じクラス経由になった。移行に 3 週間かけ、ロール数は 23 個から 4 個に減り、監査対応の権限一覧提出にも半日で答えられるようになった。

## 注意点と限界
- **ABAC はやり過ぎるとブラックボックスになる**: 属性条件を自由に組み合わせると、なぜ許可・拒否されたのか人間が追えなくなる。8 人チームでは条件式を数個のパターンに制限し、任意の論理式を許す汎用ポリシーエンジンの導入は慎重に検討する。
- **ReBAC は関係グラフの管理コストが伴う**: 関係の追加・失効・伝播を正しく扱うには Zanzibar のような専用の仕組みが前提になっていることが多い。関係が「作成者のみ編集可」程度なら、専用モデルなしアプリケーションコードで十分なことが多い。
- **ロールの粒度は増やしすぎても減らしすぎても事故になる**: 粗すぎれば過剰な権限付与につながり、細かすぎればロール爆発を招く。業務の意思決定単位に沿った粒度を探る。
- **認可ロジックの集約は移行コストが伴う**: 分散したチェックを 1 箇所に集める作業は既存の矛盾を洗い出す過程でもあり、稼働中のシステムでは段階的に移行し、旧チェックと並行稼働させて差分を確認する期間を設けるとよい。
- **モデル選択自体が目的化しないようにする**: 「ReBAC が流行だから」という技術先行の判断は避け、実際の業務要求から逆算してどれを土台にするかを決める。

## 関連する理論
- [最小権限の原則と多層防御](../../architecture-design/07-quality-attributes/least-privilege-and-defense-in-depth.md) — 権限モデルが実現すべき目標そのものを扱う上位の設計原則。
- [認証・セッション設計と OWASP ASVS](authentication-session-asvs.md) — 「誰であるか」を確定する認証と「何ができるか」を決める認可は対になる設計領域。
- [ワークフローパターン](workflow-patterns.md) — 承認フローの各活動に「誰が実行できるか」を割り当てる際、権限モデルと組み合わせて使う。
- [STRIDE による脅威モデリング](../../architecture-design/07-quality-attributes/threat-modeling-stride.md) — 認可の誤りは Elevation of Privilege として脅威モデリングの分析対象になる。
- [オニオンモデル](../../requirements-engineering/02-stakeholders/onion-model.md) — システムに関わる主体をレイヤーで分類する視点で、権限設計対象のアクター洗い出しに使える。

## 参考文献・リンク
- David F. Ferraiolo, D. Richard Kuhn: "Role-Based Access Controls", 15th National Computer Security Conference (1992)。
- Ravi Sandhu, Edward Coyne, Hal Feinstein, Charles Youman: "Role-Based Access Control Models", *IEEE Computer*, 29(2), pp.38–47 (1996)。
- Wikipedia "Role-based access control"（RBAC の歴史と標準化の経緯）: https://en.wikipedia.org/wiki/Role-based_access_control
- NIST SP 800-162 "Guide to Attribute Based Access Control (ABAC) Definition and Considerations": https://csrc.nist.gov/pubs/sp/800/162/final
- Ruoming Pang ほか: "Zanzibar: Google's Consistent, Global Authorization System", USENIX ATC (2019): https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/
