#!/usr/bin/env python3
"""両 README の場面表から ~/.codex/skills/engineering-theories/references/INDEX.md を再生成する。「追加候補」節は保持する。"""
import re, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # このファイルの親の親（references/）。~/.codex/skills/engineering-theories/references はここへのリンク
idx=os.path.join(ROOT,'INDEX.md')
keep=""
if os.path.exists(idx):
    s=open(idx,encoding='utf-8').read()
    i=s.find("## 追加候補")
    if i>=0: keep=s[i:]
out=["# 理論リファレンス索引（INDEX）\n",
"SDLC 全工程（要求工学・アーキテクチャ・基本設計・詳細設計・実装・テスト・リリース・運用・進化）の理論集の軽量索引。AI エージェントは本文全体ではなく、この索引で場面を特定し、SKILL.md の手順に従い該当理論をすべて列挙して件数に応じて読むこと。\n",
"形式: `- 理論名 | いつ使うか | パス`（パスは ~/.codex/skills/engineering-theories/references/ からの相対）。★ は Java・8 人チーム・テックリード機能が空白という前提で先に押さえる価値が高いもの。\n",
"生成方法: 両 README の場面表から自動生成する。`python3 ~/.codex/skills/engineering-theories/references/tools/build_index.py` を実行する（README を直したら再実行）。\n",
"詳細な場面表は各理論集の README（`requirements-engineering/`、`architecture-design/`、`basic-design/`、`detailed-design/`、`implementation/`、`testing-and-acceptance/`、`release-and-deployment/`、`operations-and-maintenance/`、`evolution/`）にある。\n"]
def parse(base,title):
    out.append(f"\n## {title}\n"); scene=None
    for line in open(os.path.join(ROOT,base,'README.md'),encoding='utf-8'):
        m=re.match(r'^## (場面 \d+: .+)$',line)
        if m: scene=m.group(1); out.append(f"\n### {scene}\n"); continue
        m=re.match(r'^\| (★ )?\[([^\]]+)\]\(([^)]+)\) \| ([^|]+) \|',line)
        if m and scene:
            star,name,path,trig=m.groups()
            p=os.path.normpath(os.path.join(base,path))
            assert os.path.exists(os.path.join(ROOT,p)), p
            out.append(f"- {'★ ' if star else ''}{name} | {trig.strip()} | `{p}`")
parse('requirements-engineering','要求工学（上流: 何を作るか）')
parse('architecture-design','アーキテクチャ・設計（中流: どう作るか）')
parse('basic-design','基本設計（外部設計: 業務システムの形を決める）')
parse('detailed-design','詳細設計（内部設計: コードの形を決める）')
parse('implementation','実装（書き方・統合・品質の門・流れと人）')
parse('testing-and-acceptance','テスト・受け入れ（戦略・ケース設計・ユニット・統合と非機能）')
parse('release-and-deployment','リリース・デプロイ（パイプライン・方式・統治・検証）')
parse('operations-and-maintenance','運用・保守（信頼性・インシデント・Toil・容量・保守）')
parse('evolution','進化（方針・近代化・負債・互換性と廃止）')
body="\n".join(out)+"\n"
if not keep: keep="## 追加候補\n\n（索引に該当理論がなかった場合、エージェントがここに 1 行追記する: `- 理論名 | 提唱者 | 想定する場面`）\n"
open(idx,'w',encoding='utf-8').write(body+"\n"+keep)
print("INDEX.md regenerated:", body.count("\n- "), "entries")
