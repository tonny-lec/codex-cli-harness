# 文脈的探究・エスノグラフィ（Contextual Inquiry）

> 利用者の作業現場に「弟子」として入り込み、実際の作業を観察しながらその場で問いを重ねることで、本人も言語化できない暗黙の作業構造と要求を引き出す手法。

## 概要
Contextual Inquiry は、Hugh Beyer と Karen Holtzblatt が体系化した Contextual Design プロセスの中核をなす現場調査技法である。利用者は自分の作業手順や判断基準を意識的に把握していないことが多く、会議室でのインタビューやアンケートでは「建前」や「要約された記憶」しか得られない。そこで調査者が利用者の職場に赴き、実際に作業している最中に横で観察し、気づいたことをその場で質問して解釈を確認する。エスノグラフィ（民族誌学）の参与観察を、ソフトウェア設計に使える数時間単位の「圧縮された徒弟修行」として実用化したものと位置づけられる。

## 提唱者と出典
- Hugh Beyer, Karen Holtzblatt『Contextual Design: Defining Customer-Centered Systems』（Morgan Kaufmann, 1997）
- 両者は 1980 年代に Digital Equipment Corporation（DEC）で手法の原型を開発し、後に InContext Design を設立した。
- 改訂版として Holtzblatt & Beyer『Contextual Design: Design for Life』（2nd ed., 2016）がある。

## 中核となる考え方
- **文脈（Context）**: 会議室ではなく実際の作業現場で、進行中の具体的な作業を観察する。「人は自分の作業実践を意識していない」ことが出発点。
- **パートナーシップ（Partnership）**: 「師匠と弟子（master/apprentice）」の関係を取る。調査者は弟子として教わる立場に立ち、質問票を読み上げる面接官にはならない。
- **解釈（Interpretation）**: 観察した事実の意味をその場で言葉にし、利用者に「こういうことですか？」と確認する。誤解はその場で修正される。
- **焦点（Focus）**: 何を知りたいのかという観点を明確に持ちつつ、想定外の発見にも開かれた状態で観察する。
- 個々のインタビュー後にチームで**解釈セッション**を行い、フロー・文化・シーケンス・物理・成果物の 5 種の**作業モデル**と**親和図（affinity diagram）**に統合する。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- 利用者が「普段どうやっているか」を聞かれても説明できない、または説明と実態が食い違う疑いがあるとき。
- 現行業務が紙・電話・表計算・口頭の申し送りなど、システムの外側に広がっているとき。
- 既存システムの置き換えで、「なぜその回避策（workaround）が生まれたか」を知る必要があるとき。

### 何が得られるか
- 本人が言語化していない手順、判断基準、例外処理、回避策。
- 業務の流れ（誰から誰へ何が渡るか）と、そこに潜む断絶や待ち時間。
- 複数の利用者に共通するパターンと、役割ごとの差異。
- 要求の根拠となる「現場の一次データ」。

### 使い方の手順
1. 調査の焦点（知りたい作業領域、対象となる役割）と対象者を決める。役割ごとに数名、合計 10〜20 名程度が目安。
2. 対象者の職場を訪問し、冒頭で目的と「弟子として学ぶ」姿勢を説明する（導入 10〜15 分）。
3. 実際の作業を行ってもらいながら 1〜3 時間観察する。気づいた点はその場で質問し、解釈を述べて確認する。
4. 訪問後 48 時間以内にチームで解釈セッションを開き、発言・観察・解釈をノート化し、作業モデルを描く。
5. 全インタビューのノートを親和図に統合し、共通パターンと問題点を抽出する。
6. 抽出した問題点・機会をユーザーニーズや要求候補に翻訳し、後続の分析・仕様化に渡す。

## 具体例
病院の看護部門向け「投薬記録システム」の刷新で、看護師にインタビューしても「手順書どおりにやっている」としか答えが返ってこなかった。そこで分析者が夜勤帯に同行して観察したところ、手順書にない行動が多数見つかった。看護師はナースコールで作業を中断されるたびに、投薬記録を「手のひらにペンでメモ」し、落ち着いてから端末に転記していた。また、端末が病室から遠く、ログインに 30 秒かかるため、複数患者分をまとめて入力していた。解釈セッションでこれらを「中断されても入力途中の状態を保持できること」「ベッドサイドで 5 秒以内に記録開始できること」という要求に翻訳した。手順書ベースの要求リストには一切現れなかった項目である。

## 注意点と限界
- 調査者の存在自体が行動を変える（ホーソン効果）。観察は複数回・複数人で行い、初期の緊張が解けてからの様子を重視する。
- 時間とコストがかかる。1 人あたり 2〜3 時間の訪問と同程度の解釈時間が必要で、地理的に分散した利用者では実施が難しい。
- 現状の作業に強く引きずられるため、現行業務を前提にしない革新的な要求（「そもそもこの作業をなくす」）は別途検討が必要。
- 観察できるのは「今そこで起きている作業」のみで、年に一度の決算処理や障害時対応など頻度の低い作業は捕捉しにくい。

## 関連する理論
- [ペルソナ](../02-stakeholders/personas.md) — Contextual Inquiry で得た現場データはペルソナの根拠として使われる。
- [ステークホルダー分析](../02-stakeholders/stakeholder-analysis.md) — 誰の現場を観察するかを決める際に用いる。
- [Jobs to be Done](../01-problem-framing/jobs-to-be-done.md) — 利用者が本当に片づけたい「用事」を探る点で補完関係にある。
- [ユビキタス言語](../04-analysis/ubiquitous-language.md) — 現場で使われている語彙を拾う場でもある。
- [プロトタイピング](../06-validation/prototyping.md) — Contextual Design では紙プロトタイプを現場に持ち帰って検証する。

## 参考文献・リンク
- Holtzblatt, K. & Beyer, H., "Contextual Design", The Encyclopedia of Human-Computer Interaction, 2nd Ed. — https://ixdf.org/literature/book/the-encyclopedia-of-human-computer-interaction-2nd-ed/contextual-design
- Beyer, H. & Holtzblatt, K., Contextual Design (Elsevier 書籍ページ) — https://shop.elsevier.com/books/contextual-design/holtzblatt/978-0-08-050304-2
- Holtzblatt, K. & Beyer, H., "Contextual Design Evolved"（PDF） — http://iihm.imag.fr/coutrix/ens/M2-MoSIG-HiL/1stAssignment/ContextualInquiry/holtzblatt.pdf
- Contextual Inquiry — ScienceDirect Topics — https://www.sciencedirect.com/topics/computer-science/contextual-inquiry
- Contextual inquiry — EduTech Wiki — https://edutechwiki.unige.ch/en/Contextual_inquiry
