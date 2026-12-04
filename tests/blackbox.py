# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""Independent process-level contract verification, no runner imports."""
# 실행기 코드를 직접 import하지 않고, 별도 프로세스(CLI)로 실행해 전체 계약(게이트·Excel·이력·설치·Git 커밋/푸시)을 검증하는 블랙박스 테스트(B 경로)입니다.
import csv, io, json, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
count=0

def check(ok):
    """단언 횟수를 누적하고 실패 시 AssertionError를 발생시킵니다."""
    global count
    count+=1
    if not ok: raise AssertionError('blackbox assertion '+str(count))

def put_cases(root):
    """호환 모드(레거시 TSV) 테스트용 최소 입력 파일(testcases.tsv, risks.tsv)을 임시 폴더에 생성합니다."""
    cols=['TC_ID','FEATURE_ID','REQUIREMENT_ID','AREA','SECTION','EXPECTED_RESULT','CODE_FILE','FUNCTION']
    row=['BOX-001','BOX','REQ-BOX','01_unit_integration','contract','A/B receipt and history gate','UNKNOWN','UNKNOWN']
    (root/'qa/input').mkdir(parents=True); out=io.StringIO(); w=csv.writer(out,delimiter='\t'); w.writerow(cols); w.writerow(row); (root/'qa/input/testcases.tsv').write_text(out.getvalue()); (root/'qa/input/risks.tsv').write_text('RISK_ID\tSEVERITY\tSTATUS\n'); (root/'qa/config').mkdir()

def put_excel(root):
    """6열 Test_Cases 시트를 가진 최소 유효 .xlsx 파일을 임시 폴더에 생성합니다."""
    path=root/'qa/master_test_sheet.xlsx'
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    def cell(ref,value):
        return f'<c r="{ref}" t="str"><v>{value}</v></c>'
    h=''.join(cell(c+'1',v) for c,v in zip('ABCDEF',('ID','분류','목적','절차','기대 결과','결과')))
    r=cell('A2','BOX-001')+cell('E2','Excel owns this expectation')+cell('F2','NOT_RUN')
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Test_Cases" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="rId1" Target="/xl/worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{ns}"><sheetData><row r="1">{h}</row><row r="2">{r}</row></sheetData></worksheet>')
    return path

def run(root):
    """대상 임시 프로젝트(--root)를 지정해 run.py를 서브프로세스로 실행합니다."""
    return subprocess.run([sys.executable,str(ROOT/'qa/scripts/run.py'),'--root',str(root)],capture_output=True,text=True)

def spec(value,ind):
    """지정된 JSON 영수증(value)을 stdout에 출력하는 테스트용 A/B 명령 정의를 만듭니다."""
    return {'tool':'process-contract','independence':ind,'argv':['{python}','-c','print('+repr(json.dumps(value))+')']}

try:
    with tempfile.TemporaryDirectory() as d:
        # 1. 명령 미매핑 시 NOT_RUN 및 게이트 실패(exit=1) 검증
        root=Path(d); put_cases(root); mapping=root/'qa/config/test_map.json'; mapping.write_text('{}'); p=run(root)
        check(p.returncode==1); check(json.loads((root/'qa/latest.json').read_text())['results'][0]['FINAL_STATUS']=='NOT_RUN')

        # 2. 독립 A/B 둘 다 PASS면 게이트 통과(exit=0) 및 append-only 실행 이력 누적(2행) 확인
        a=spec({'assertions':1,'passed':True},'internal'); b=spec({'assertions':2,'passed':True},'external'); mapping.write_text(json.dumps({'BOX-001':{'A':a,'B':b}})); check(run(root).returncode==0)
        hist=root/'qa/history/execution_log.tsv'; first=hist.read_text(); check(len(list(csv.DictReader(io.StringIO(first),delimiter='\t')))==2)

        # 3. 동일 argv/independence 중복 지정 차단 및 기존 이력 보존 확인
        mapping.write_text(json.dumps({'BOX-001':{'A':a,'B':a}})); check(run(root).returncode==1); check(hist.read_text().startswith(first))

        # 4. 미해결 HIGH 위험이 있으면 A/B PASS여도 게이트 실패, FAIL 명령이면 FINAL_STATUS='FAIL' 확인
        mapping.write_text(json.dumps({'BOX-001':{'A':a,'B':b}})); (root/'qa/input/risks.tsv').write_text('RISK_ID\tSEVERITY\tSTATUS\nR-1\tHIGH\tOPEN\n'); check(run(root).returncode==1)
        check(not (root/'qa/master_test_sheet.xlsx').exists())
        (root/'qa/input/risks.tsv').write_text('RISK_ID\tSEVERITY\tSTATUS\n'); fail=spec({'assertions':1,'passed':False},'negative'); mapping.write_text(json.dumps({'BOX-001':{'A':fail}})); check(run(root).returncode==1); check(json.loads((root/'qa/latest.json').read_text())['results'][0]['FINAL_STATUS']=='FAIL')

        # Excel is the only TC input. No TSV dependency, including when an old TSV is present.
        # 5. Excel 단일 입력 검증: TSV를 삭제하거나 깨진 바이너리 TSV가 있어도 Excel만 읽고 결과 셀만 갱신
        sheet=put_excel(root); input_tsv=root/'qa/input/testcases.tsv'; input_tsv.unlink()
        mapping.write_text(json.dumps({'BOX-001':{'A':a,'B':b}}))
        check(run(root).returncode==0)
        check(json.loads((root/'qa/latest.json').read_text())['results'][0]['EXPECTED_RESULT']=='Excel owns this expectation')
        input_tsv.write_bytes(b'\xff\xfe\x00')
        mapping.write_text('{}')
        check(run(root).returncode==1)
        with zipfile.ZipFile(sheet) as z:
            check(b'<v>NOT_RUN</v>' in z.read('xl/worksheets/sheet1.xml'))

        # Installer: preserves host files and does not create false PASS cases.
        # 6. 설치기(setup.py) 비파괴 설치 검증: 기존 LICENSE/AGENTS.md 보존 및 testcases.tsv 미생성 확인
        target=root/'target'; subprocess.run(['git','init','-q',str(target)],check=True); (target/'LICENSE').write_text('HOST LICENSE'); (target/'AGENTS.md').write_text('HOST RULES\n')
        p=subprocess.run([sys.executable,str(ROOT/'setup.py'),'--target',str(target)],capture_output=True,text=True); check(p.returncode==0); check((target/'LICENSE').read_text()=='HOST LICENSE'); check((target/'AGENTS.md').read_text().startswith('HOST RULES'))

        # CI still fails, but local commits and pushes can preserve failing evidence.
        # 7. 실패 결과(NOT_RUN) 상태에서도 결과 MD/TSV/Excel은 커밋·푸시 가능하고, 원본 로그(evidence/)는 gitignore 제외되는지 검증
        check(not (target/'qa/input/testcases.tsv').exists())
        put_excel(target)
        p=subprocess.run([sys.executable,str(target/'qa/scripts/run.py')],cwd=target,capture_output=True)
        check(p.returncode==1)
        report=next((target/'qa/results').rglob('risk.md'))
        for rel in [str(report.relative_to(target)), 'qa/history/execution_log.tsv', 'qa/master_test_sheet.xlsx']:
            check(subprocess.run(['git','check-ignore','-q',rel],cwd=target).returncode==1)
        check(subprocess.run(['git','check-ignore','-q','qa/results/a/b/c/evidence/d/raw.log'],cwd=target).returncode==0)
        bare=root/'remote.git'
        subprocess.run(['git','init','--bare','-q',str(bare)],check=True)
        subprocess.run(['git','remote','add','origin',str(bare)],cwd=target,check=True)
        subprocess.run(['git','add','.'],cwd=target,check=True)
        check(subprocess.run(['git','-c','user.name=QA','-c','user.email=qa@example.test','commit','-qm','retain test evidence'],cwd=target,capture_output=True).returncode==0)
        check(subprocess.run(['git','push','origin','HEAD:refs/heads/evidence'],cwd=target,capture_output=True).returncode==0)
        check((target/'.agents/skills/jyl-qas/SKILL.md').exists())

    # 마지막 stdout 줄에 JSON 단언 영수증 출력
    print(json.dumps({'assertions':count,'passed':True}))
except Exception:
    print(json.dumps({'assertions':max(count,1),'passed':False})); raise
