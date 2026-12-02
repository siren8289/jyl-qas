#!/usr/bin/env python3
# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""Copy JYL-QAS into a target Git project without replacing existing files."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path
SOURCE=Path(__file__).resolve().parent

def install(target, hooks=True):
    target=target.resolve(); target.mkdir(parents=True,exist_ok=True)
    if target==SOURCE: raise ValueError('Choose a separate target project; use --self for this repository')
    files=['qa/scripts/run.py','qa/scripts/watch.py','qa-policy.md','LICENSE','skills/jyl-qas/SKILL.md','.github/workflows/jyl-qas.yml']
    # Preflight all conflicts before writing anything. Never replace host license/policy.
    for name in files:
        out=target/name
        if name=='LICENSE' and out.exists(): continue
        if out.exists() and out.read_bytes()!=(SOURCE/name).read_bytes(): raise ValueError('Conflict, merge manually: '+name)
    for name in files:
        out=target/name
        if not out.exists(): out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(SOURCE/name,out)
    for name in ['AGENTS.md','CLAUDE.md']:
        p=target/name; text=p.read_text() if p.exists() else ''
        marker='<!-- JYL-QAS -->'
        if marker not in text: p.write_text(text+'\n'+marker+'\n'+(SOURCE/'AGENTS.md').read_text())
    for folder in ['.agents/skills/jyl-qas','.claude/skills/jyl-qas']:
        p=target/folder/'SKILL.md'; p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists() and p.read_bytes()!=(SOURCE/'skills/jyl-qas/SKILL.md').read_bytes(): raise ValueError('Skill conflict: '+str(p))
        shutil.copy2(SOURCE/'skills/jyl-qas/SKILL.md',p)
    for name in ['qa/input/testcases.tsv','qa/input/risks.tsv','qa/config/test_map.json']:
        p=target/name
        if not p.exists(): p.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(SOURCE/'templates'/name,p)
    ignore=target/'.gitignore'; text=ignore.read_text() if ignore.exists() else ''
    for entry in ['__pycache__/','qa/.run.lock','qa/latest.json','qa/results/','qa/history/','qa/master_test_sheet.xlsx']:
        if entry not in text.splitlines(): text+='\n'+entry
    ignore.write_text(text+'\n')
    if hooks: install_hooks(target)
    print('Installed:',target,'\nNext: register project TCs + independent A/B commands. Unmapped cases block completion.')

def install_hooks(target):
    r=subprocess.run(['git','rev-parse','--show-toplevel'],cwd=target,capture_output=True,text=True)
    if r.returncode or Path(r.stdout.strip()).resolve()!=target: raise ValueError('Run git init in the target first, or use --no-hooks')
    r=subprocess.run(['git','config','--get','core.hooksPath'],cwd=target,capture_output=True,text=True)
    hookdir=Path(r.stdout.strip()) if r.stdout.strip() else Path('.git/hooks')
    if not hookdir.is_absolute(): hookdir=target/hookdir
    hookdir.mkdir(parents=True,exist_ok=True)
    marker='# JYL-QAS managed hook'
    for name in ['pre-commit','pre-push']:
        p=hookdir/name
        if p.exists() and marker not in p.read_text(): raise ValueError('Existing hook preserved: '+str(p)+'; chain it manually')
    for name in ['pre-commit','pre-push']:
        p=hookdir/name
        p.write_text('#!/bin/sh\n'+marker+'\nroot="$(git rev-parse --show-toplevel)" || exit 2\ncd "$root" || exit 2\nif command -v python3 >/dev/null 2>&1; then exec python3 qa/scripts/run.py; else exec python qa/scripts/run.py; fi\n'); p.chmod(0o755)
    print('Hooks active:',hookdir)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--target',type=Path); ap.add_argument('--self',action='store_true'); ap.add_argument('--no-hooks',action='store_true'); a=ap.parse_args()
    try:
        if a.self: install_hooks(SOURCE)
        elif a.target: install(a.target,not a.no_hooks)
        else: ap.error('Use --target /path/to/project or --self')
    except (OSError,ValueError) as e: print('Setup stopped:',e,file=sys.stderr); sys.exit(1)
