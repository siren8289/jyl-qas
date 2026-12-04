#!/usr/bin/env python3
# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""Foreground watcher; QA runs after a quiet one-second debounce."""
# 포그라운드에서 프로젝트 파일 변경을 감시하다가, 변경이 1초간 멈추면(디바운스) qa/scripts/run.py를 자동 실행하는 스크립트입니다.
import argparse, subprocess, sys, time
from pathlib import Path

# 감시에서 제외할 폴더 목록 (QA 산출물 폴더 results/history를 제외해 무한 재실행 루프를 방지)
EXCLUDE={'.git','.venv','venv','node_modules','__pycache__','results','history','docs'}

def snapshot(root):
    """감시 대상 파일들의 (수정 시각 나노초, 파일 크기) 스냅샷 딕셔너리를 만듭니다."""
    out={}
    for p in root.rglob('*'):
        rel=p.relative_to(root)
        # 제외 폴더나 실행기가 직접 갱신하는 파일(.run.lock, latest.json, master_test_sheet.xlsx)은 감시 제외
        if any(x in EXCLUDE for x in rel.parts) or p.name in {'.run.lock','latest.json','master_test_sheet.xlsx'}: continue
        try:
            if p.is_file(): out[str(rel)]=(p.stat().st_mtime_ns,p.stat().st_size)
        except FileNotFoundError: pass  # 스냅샷 수집 중 삭제된 임시 파일 무시
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]); a=ap.parse_args(); root=a.root.resolve(); previous=snapshot(root); pending=None
    print('Watching',root,'(Ctrl+C to stop)',flush=True)
    try:
        while True:
            time.sleep(.3); current=snapshot(root)
            # 파일 변경이 감지되면 마지막 변경 시각(pending)을 갱신
            if current!=previous: previous=current; pending=time.monotonic()
            # 마지막 변경 후 1초 이상 추가 변경이 없으면 QA 실행기 호출
            if pending and time.monotonic()-pending>=1:
                subprocess.run([sys.executable,str(root/'qa/scripts/run.py'),'--root',str(root)]); pending=None
    except KeyboardInterrupt: pass  # Ctrl+C 입력 시 깔끔하게 종료
