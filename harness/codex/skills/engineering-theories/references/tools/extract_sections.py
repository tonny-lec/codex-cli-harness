#!/usr/bin/env python3
"""理論ファイルから要点の節だけを抜き出して表示する。
使い方: python3 ~/.codex/skills/engineering-theories/references/tools/extract_sections.py <相対パス>... [--full]
既定で「中核となる考え方」「使いどころ」「注意点と限界」の 3 節を出力。--full で全文。
パスは ~/.codex/skills/engineering-theories/references/ からの相対（INDEX.md に書かれている形）。"""
import sys, os, re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # このファイルの親の親（references/）。~/.codex/skills/engineering-theories/references はここへのリンク
KEEP=('中核となる考え方','使いどころ','注意点と限界')
args=[a for a in sys.argv[1:] if not a.startswith('--')]
full='--full' in sys.argv
for rel in args:
    p=os.path.join(ROOT,rel)
    if not os.path.exists(p):
        print(f"### {rel}\n(not found)\n"); continue
    text=open(p,encoding='utf-8').read()
    title=text.splitlines()[0].lstrip('# ').strip()
    print(f"### {title}  ({rel})")
    if full:
        print(text); continue
    # 冒頭の一文要約
    m=re.search(r'^> (.+)$',text,re.M)
    if m: print("> "+m.group(1))
    parts=re.split(r'^## ',text,flags=re.M)
    for part in parts[1:]:
        head=part.split('\n',1)[0].strip()
        if any(k in head for k in KEEP):
            print("## "+part.rstrip()+"\n")
    print()
