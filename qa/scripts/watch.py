#!/usr/bin/env python3
# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""Foreground watcher; QA runs after a quiet one-second debounce."""
import argparse, subprocess, sys, time
from pathlib import Path
EXCLUDE={'.git','.venv','venv','node_modules','__pycache__','results','history','docs'}
def snapshot(root):
    out={}
    for p in root.rglob('*'):
        rel=p.relative_to(root)
        if any(x in EXCLUDE for x in rel.parts) or p.name in {'.run.lock','latest.json','master_test_sheet.xlsx'}: continue
        try:
            if p.is_file(): out[str(rel)]=(p.stat().st_mtime_ns,p.stat().st_size)
        except FileNotFoundError: pass
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]); a=ap.parse_args(); root=a.root.resolve(); previous=snapshot(root); pending=None
    print('Watching',root,'(Ctrl+C to stop)',flush=True)
    try:
        while True:
            time.sleep(.3); current=snapshot(root)
            if current!=previous: previous=current; pending=time.monotonic()
            if pending and time.monotonic()-pending>=1:
                subprocess.run([sys.executable,str(root/'qa/scripts/run.py'),'--root',str(root)]); pending=None
    except KeyboardInterrupt: pass
