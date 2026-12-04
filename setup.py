#!/usr/bin/env python3
# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""Copy JYL-QAS into a target Git project without replacing existing files."""
# JYL-QAS를 대상 Git 프로젝트에 비파괴적으로 설치하거나(기존 파일/라이선스/커스텀 Hook 보존),
# 기존 3.2.0·3.2.1 무수정 설치본을 최신 버전으로 업그레이드하는 설치 스크립트입니다.
import argparse, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
SOURCE=Path(__file__).resolve().parent

# 이전 버전(3.2.0 / 3.2.1)에서 수정되지 않은 관리 파일의 SHA-256 해시 목록
# 대상 파일이 이 해시와 일치할 때만 안전하게 자동 업그레이드하며, 사용자가 직접 수정한 파일이면 충돌로 중단합니다.
LEGACY_SHA256={'qa/scripts/run.py': '4ba6df4a5fb7971cec02e3bb046ea99c28077c88e470941c9df951537090dd07', 'qa/scripts/watch.py': '51f97fe42a573cb6229317062a6269b17160add65146b1ef8bbced53d0cfcf48', 'qa-policy.md': '44af349332fb92748c62c18b8d0977954d3c69ff1345943383ee601c09e2e4d5', 'skills/jyl-qas/SKILL.md': 'c674a21982ecceaaf268d7115b90c2178479c18c4b66359c19526cdf6f5ddc84', '.github/workflows/jyl-qas.yml': '5e25b79877ed3fe6446250f22263e16f7f1ed7b2edebe7031a4249fc0ee77b98'}

UPGRADE_321_SHA256={'qa/scripts/run.py': 'dc97709c5e037c8484193f8931737961ab967515e7af61128fe188019fb9289b', 'qa-policy.md': '0f41502a9616a03fb92688ef18dbf7135b21902774654c97554e27530f2c6fb8'}
# 구버전 AGENTS.md/CLAUDE.md에 들어 있던 TSV 등록 규칙 문구(업그레이드 시 Excel 규칙으로 치환)
OLD_TSV_RULE='2. 검증 실행 전 `qa/input/testcases.tsv`에 신규·변경 원자적 TC를 등록한다. ID와 기존 이력을 보존한다.'

def install(target, hooks=True):
    """대상 프로젝트 경로(target)에 JYL-QAS 파일·지침·스킬·템플릿·.gitignore·Hook을 설치/업그레이드합니다."""
    target=target.resolve(); target.mkdir(parents=True,exist_ok=True)
    if target==SOURCE: raise ValueError('Choose a separate target project; use --self for this repository')
    files=['qa/scripts/run.py','qa/scripts/excel_tc.py','qa/scripts/watch.py','qa-policy.md','LICENSE','skills/jyl-qas/SKILL.md','.github/workflows/jyl-qas.yml']
    # Preflight all conflicts before writing anything. Never replace host license/policy.
    # 1. 파일을 쓰기 전에 모든 대상 파일의 충돌 여부를 먼저 검사(하나라도 커스텀 충돌이 있으면 아예 쓰지 않고 중단)
    updates=set()
    for name in files:
        out=target/name
        if name=='LICENSE' and out.exists(): continue  # 기존 프로젝트의 LICENSE는 절대 덮어쓰지 않음
        if out.exists() and out.read_bytes()!=(SOURCE/name).read_bytes():
            if hashlib.sha256(out.read_bytes()).hexdigest() not in {LEGACY_SHA256.get(name),UPGRADE_321_SHA256.get(name)}:
                raise ValueError('Conflict, merge manually: '+name)
            updates.add(name)

    # 2. 신규 파일 복사 및 무수정 구버전 파일 업그레이드
    for name in files:
        out=target/name
        if not out.exists() or name in updates:
            out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(SOURCE/name,out)

    # 3. AGENTS.md와 CLAUDE.md에 마커(<!-- JYL-QAS -->) 기준으로 정책 추가 또는 구 규칙 마이그레이션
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

    # 4. AI 에이전트 공통 Skill(.agents, .claude) 연결
    for folder in ['.agents/skills/jyl-qas','.claude/skills/jyl-qas']:
        p=target/folder/'SKILL.md'; p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists() and p.read_bytes()!=(SOURCE/'skills/jyl-qas/SKILL.md').read_bytes(): raise ValueError('Skill conflict: '+str(p))
        shutil.copy2(SOURCE/'skills/jyl-qas/SKILL.md',p)

    # 5. 위험 등록부(risks.tsv) 및 명령 매핑(test_map.json) 초기 템플릿은 없을 때만 생성
    for name in ['qa/input/risks.tsv','qa/config/test_map.json']:
        p=target/name
        if not p.exists(): p.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(SOURCE/'templates'/name,p)

    # 6. .gitignore 갱신: 결과 MD/TSV/Excel은 커밋 가능하도록 구 규칙을 제거하고, 원본 로그(evidence/)만 기본 제외
    ignore=target/'.gitignore'; text=ignore.read_text() if ignore.exists() else ''
    # Migrate the exact rules written by V3.2.0; do not remove unrelated project patterns.
    old_generated_rules={'qa/results/','qa/history/','qa/master_test_sheet.xlsx'}
    lines=[line for line in text.splitlines() if line not in old_generated_rules]
    for entry in ['__pycache__/','*.pyc','qa/.run.lock','qa/latest.json','qa/results/**/evidence/']:
        if entry not in lines: lines.append(entry)
    ignore.write_text('\n'.join(lines)+'\n')

    # 7. --no-hooks 옵션이 없으면 로컬 안내용 Git Hook 설치
    if hooks: install_hooks(target)
    print('Installed:',target,'\nNext: place the TC Excel at qa/master_test_sheet.xlsx and configure A/B commands. Unmapped cases block CI completion, not local commits.')

def install_hooks(target):
    """Git 저장소 루트에 pre-commit·pre-push 안내용 Hook을 설치합니다(로컬 실패 커밋·푸시는 차단하지 않음)."""
    r=subprocess.run(['git','rev-parse','--show-toplevel'],cwd=target,capture_output=True,text=True)
    if r.returncode or Path(r.stdout.strip()).resolve()!=target: raise ValueError('Run git init in the target first, or use --no-hooks')
    # core.hooksPath 사용자 설정이 있으면 그 경로를 존중
    r=subprocess.run(['git','config','--get','core.hooksPath'],cwd=target,capture_output=True,text=True)
    hookdir=Path(r.stdout.strip()) if r.stdout.strip() else Path('.git/hooks')
    if not hookdir.is_absolute(): hookdir=target/hookdir
    hookdir.mkdir(parents=True,exist_ok=True)
    marker='# JYL-QAS managed hook'
    # 기존 프로젝트의 커스텀 Hook이 이미 있으면 덮어쓰지 않고 중단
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
