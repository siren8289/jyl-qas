#!/usr/bin/env python3
# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""Copy JYL-QAS into a target Git project without replacing existing files."""
import argparse, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
SOURCE=Path(__file__).resolve().parent
LEGACY_SHA256={'qa/scripts/run.py': '4ba6df4a5fb7971cec02e3bb046ea99c28077c88e470941c9df951537090dd07', 'qa/scripts/watch.py': '51f97fe42a573cb6229317062a6269b17160add65146b1ef8bbced53d0cfcf48', 'qa-policy.md': '44af349332fb92748c62c18b8d0977954d3c69ff1345943383ee601c09e2e4d5', 'skills/jyl-qas/SKILL.md': 'c674a21982ecceaaf268d7115b90c2178479c18c4b66359c19526cdf6f5ddc84', '.github/workflows/jyl-qas.yml': '5e25b79877ed3fe6446250f22263e16f7f1ed7b2edebe7031a4249fc0ee77b98'}

UPGRADE_321_SHA256={'qa/scripts/run.py': 'dc97709c5e037c8484193f8931737961ab967515e7af61128fe188019fb9289b', 'qa-policy.md': '0f41502a9616a03fb92688ef18dbf7135b21902774654c97554e27530f2c6fb8'}
OLD_TSV_RULE='2. 검증 실행 전 `qa/input/testcases.tsv`에 신규·변경 원자적 TC를 등록한다. ID와 기존 이력을 보존한다.'

def install(target, hooks=True):
    target=target.resolve(); target.mkdir(parents=True,exist_ok=True)
    if target==SOURCE: raise ValueError('Choose a separate target project; use --self for this repository')
    files=['qa/scripts/run.py','qa/scripts/excel_tc.py','qa/scripts/watch.py','qa-policy.md','LICENSE','skills/jyl-qas/SKILL.md','.github/workflows/jyl-qas.yml']
    # Preflight all conflicts before writing anything. Never replace host license/policy.
    updates=set()
    for name in files:
        out=target/name
        if name=='LICENSE' and out.exists(): continue
        if out.exists() and out.read_bytes()!=(SOURCE/name).read_bytes():
            if hashlib.sha256(out.read_bytes()).hexdigest() not in {LEGACY_SHA256.get(name),UPGRADE_321_SHA256.get(name)}:
                raise ValueError('Conflict, merge manually: '+name)
            updates.add(name)
    for name in files:
        out=target/name
        if not out.exists() or name in updates:
            out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(SOURCE/name,out)
    for name in ['AGENTS.md','CLAUDE.md']:
        p=target/name; text=p.read_text() if p.exists() else ''
        marker='<!-- JYL-QAS -->'
        current_rules=(SOURCE/'AGENTS.md').read_text()
        if marker not in text:
            p.write_text(text+'\n'+marker+'\n'+current_rules)
        else:
            before, after=text.split(marker,1)
            new_rule=next(line for line in current_rules.splitlines() if line.startswith('2. '))
            migrated=after.replace(OLD_TSV_RULE,new_rule,1)
            if migrated!=after: p.write_text(before+marker+migrated)
    for folder in ['.agents/skills/jyl-qas','.claude/skills/jyl-qas']:
        p=target/folder/'SKILL.md'; p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists() and p.read_bytes()!=(SOURCE/'skills/jyl-qas/SKILL.md').read_bytes(): raise ValueError('Skill conflict: '+str(p))
        shutil.copy2(SOURCE/'skills/jyl-qas/SKILL.md',p)
    for name in ['qa/input/risks.tsv','qa/config/test_map.json']:
        p=target/name
        if not p.exists(): p.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(SOURCE/'templates'/name,p)
    ignore=target/'.gitignore'; text=ignore.read_text() if ignore.exists() else ''
    # Migrate the exact rules written by V3.2.0; do not remove unrelated project patterns.
    old_generated_rules={'qa/results/','qa/history/','qa/master_test_sheet.xlsx'}
    lines=[line for line in text.splitlines() if line not in old_generated_rules]
    for entry in ['__pycache__/','*.pyc','qa/.run.lock','qa/latest.json','qa/results/**/evidence/']:
        if entry not in lines: lines.append(entry)
    ignore.write_text('\n'.join(lines)+'\n')
    if hooks: install_hooks(target)
    print('Installed:',target,'\nNext: place the TC Excel at qa/master_test_sheet.xlsx and configure A/B commands. Unmapped cases block CI completion, not local commits.')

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
        p.write_text('#!/bin/sh\n'+marker+'\n'
                     'echo "JYL-QAS: Run python3 qa/scripts/run.py before staging evidence. CI is the final gate." >&2\n'
                     'exit 0\n'); p.chmod(0o755)
    print('Hooks active:',hookdir)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--target',type=Path); ap.add_argument('--self',action='store_true'); ap.add_argument('--no-hooks',action='store_true'); a=ap.parse_args()
    try:
        if a.self: install_hooks(SOURCE)
        elif a.target: install(a.target,not a.no_hooks)
        else: ap.error('Use --target /path/to/project or --self')
    except (OSError,ValueError) as e: print('Setup stopped:',e,file=sys.stderr); sys.exit(1)
