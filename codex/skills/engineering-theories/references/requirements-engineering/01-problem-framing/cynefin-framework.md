# Cynefin フレームワーク（Cynefin Framework）

> 問題を「明確・煩雑・複雑・混沌・混乱」の 5 領域に仕分け、領域ごとに適切な意思決定パターンと要求手法を選ぶための感知（sense-making）フレームワーク。

## 概要
Cynefin（ウェールズ語で「居場所・慣れ親しんだ環境」の意）は、Dave Snowden が 1999 年に IBM で考案した意思決定支援フレームワークである。状況を因果関係の性質で分類し、「まず自分がどの種類の状況にいるかを問い、それから行動を決める」ことを求める。要求工学では、要求手法（詳細仕様、専門家分析、実験的探索、緊急対応）を選ぶ前の診断ツールとして機能する。領域は固定的な段階ではなく、同じプロジェクト内でも部分ごとに異なる領域に属し、時間とともに移動する。

## 提唱者と出典
- Dave Snowden（IBM Global Services、後に Cognitive Edge / The Cynefin Company を設立）、1999 年
- Snowden, D. J., & Boone, M. E. (2007). "A Leader's Framework for Decision Making." *Harvard Business Review*, 85(11), 68–76.（Academy of Management の賞を受賞）
- 初期の学術的発表: Kurtz & Snowden (2003) "The new dynamics of strategy: Sense-making in a complex and complicated world." *IBM Systems Journal*

## 中核となる考え方
- **明確（Clear、旧称 Simple/Obvious）**: 因果が誰にでも明らか。「感知→分類→対応」で、ベストプラクティスを適用する。
- **煩雑（Complicated）**: 因果は存在するが専門家の分析が必要。「感知→分析→対応」で、複数の正解（グッドプラクティス）がありうる。
- **複雑（Complex）**: 因果は事後にしか分からず、創発的。「探索→感知→対応」で、安全に失敗できる実験（safe-to-fail probes）を並行して打つ。
- **混沌（Chaotic）**: 因果関係が把握できない危機状態。「行動→感知→対応」で、まず秩序を回復してから複雑領域へ移す。
- **混乱（Confusion、旧称 Disorder）**: どの領域か分からない状態。問題を分解し、部分ごとに領域を割り当てる。
- 明確領域と混沌領域の境界は「崖」であり、成功体験による慢心が突然の崩壊を招く。

## 要求工学での使いどころ
### いつ使うか（トリガー）
- プロジェクト開始時に、詳細な仕様書を書くべきか、プロトタイプで探索すべきか判断がつかない。
- 過去の成功した手法（例: 詳細なユースケース）が、今回のプロジェクトでは空回りしている。
- 「要求が固まらない」のが情報不足（煩雑）なのか、本質的な不確実性（複雑）なのか見分けたい。
- 障害対応や法規制の急変など、通常の要求プロセスが機能しない状況に置かれた。

### 何が得られるか
- 問題の部分ごとに、適切な要求手法の組み合わせが選べる（明確→チェックリスト/標準、煩雑→専門家分析と形式的仕様、複雑→実験と仮説検証、混沌→即応と後からの整理）。
- 「ベストプラクティスを探す」という発想が複雑領域では有害だと認識できる。
- ステークホルダーに対して、なぜ今回は反復的・探索的なやり方をするのかを説明する共通言語が得られる。

### 使い方の手順
1. 対象システムの要求領域をいくつかの部分（機能群、ステークホルダー群、技術要素）に分解する。
2. 各部分について「因果関係はどれだけ既知か」「専門家なら答えられるか」「試してみないと分からないか」を問い、領域を割り当てる。
3. 領域ごとに要求手法を決める。明確: 標準・規約への準拠確認。煩雑: 専門家ヒアリング、モデリング、形式的仕様。複雑: 仮説駆動の実験、プロトタイプ、MVP。混沌: まず安定化し、後で要求化。
4. 複雑領域の部分については、安全に失敗できる実験を複数並行で設計し、成功したものを増幅、失敗したものを減衰させる。
5. 定期的に再診断する。学習が進むと複雑→煩雑→明確へ移動し、手法も切り替える。
6. 明確領域に安住しているものについて、崖（混沌への転落）のリスクを点検する。

## 具体例
決済サービスの刷新プロジェクトで、要求を三つに分けた。(1) カード決済のネットワーク仕様への準拠は「明確〜煩雑」領域であり、規格文書と専門家レビューをもとに EARS 記法で厳密に仕様化した。(2) 新しい後払い機能の利用者行動は「複雑」領域と診断し、要求を確定せずに 3 種類の UI をユーザーの 5% ずつに出して離脱率を観察し、その結果から要求を導いた。(3) 稼働中に発生した不正利用の急増は「混沌」であり、まず取引上限を強制的に設けて安定化し、後から不正検知の要求として整理した。同じプロジェクトでも部分ごとに異なる要求手法を使うことが Cynefin の効果である。

## 注意点と限界
- 領域の判定は主観的であり、判定者の専門性によって「煩雑」と「複雑」の境界が動く。複数人で診断するとよい。
- 2×2 のカテゴリ分類ツールと誤解されやすいが、Snowden 自身は「感知のためのフレームワーク」であり、境界と動的移動が本質だと強調している。
- 領域の名称は改訂を重ねている（Simple→Obvious→Clear、Disorder→Confusion 等）。文献ごとに用語が異なる点に注意。
- 「複雑だから仕様は書かない」という逃げに使われやすい。実験の結果として得られた知見は、煩雑領域として仕様化する必要がある。

## 関連する理論
- [厄介な問題](wicked-problems.md) — 複雑領域に属する問題の典型。
- [不確実性のコーン](cone-of-uncertainty.md) — 領域の移動とともに見積もり幅が狭まる。
- [プロトタイピング](../06-validation/prototyping.md) — 複雑領域での探索手段。
- [構築・計測・学習](../09-acceptance/build-measure-learn.md) — 複雑領域での安全に失敗できる実験の回し方。
- [EARS 記法](../05-specification/ears-notation.md) — 明確・煩雑領域で使う仕様記法。
- [形式仕様](../05-specification/formal-specification.md) — 煩雑領域での専門家分析。

## 参考文献・リンク
- Snowden & Boone (2007) "A Leader's Framework for Decision Making", Harvard Business Review: https://hbr.org/2007/11/a-leaders-framework-for-decision-making
- PubMed 収録情報（同論文）: https://pubmed.ncbi.nlm.nih.gov/18159787/
- Wikipedia: Cynefin framework: https://en.wikipedia.org/wiki/Cynefin_framework
- Complex Systems Frameworks Collection: Cynefin: https://www.complexsystemsframeworks.ca/framework/cynefin/
- Toolshero: Cynefin Framework by Dave Snowden explained: https://www.toolshero.com/decision-making/cynefin-framework/
