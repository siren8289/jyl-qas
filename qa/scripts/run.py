#!/usr/bin/env python3
# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
"""JYL-QAS deterministic dual-path runner. Python 3.10+, standard library only."""
# JYL-QAS 결정적(deterministic) 이중 검증 실행기입니다.
# 외부 패키지 없이 Python 3.10+ 표준 라이브러리만으로 TC 읽기, A/B 검증 실행, 결과 파일 생성, Excel 결과 칸 갱신, 품질 게이트 판정을 수행합니다.
import argparse, csv, io, json, os, re, subprocess, sys, time, uuid, zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
from xml.etree.ElementTree import ParseError

try:
    from excel_tc import layout, updated_xlsx
except ModuleNotFoundError:
    # Also support loading run.py by file path from a test harness.
    # 단위 테스트 등에서 파일 경로로 run.py를 직접 import할 때도 같은 폴더의 excel_tc를 찾을 수 있게 경로 추가
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from excel_tc import layout, updated_xlsx

# 정책에 정의된 4대 QA 영역 및 결과 TSV/Excel(test_sheet.xlsx) 고정 열 순서
AREAS = ('01_unit_integration','02_web_api','03_security_quality','04_infra_deploy')
FIELDS = 'RUN_ID TC_ID FEATURE_ID REQUIREMENT_ID STARTED_AT FINISHED_AT TOOL_A COMMAND_A STATUS_A TOOL_B COMMAND_B STATUS_B FINAL_STATUS EXPECTED_RESULT ACTUAL_RESULT LOG_PATH SCREENSHOT_PATH TRACE_PATH GIT_SHA CODE_FILE FUNCTION LINE_NUMBER ISSUE_ID RISK_ID'.split()

def now():
    """한국 표준시(Asia/Seoul) ISO-8601 타임스탬프를 반환합니다."""
    return datetime.now(ZoneInfo('Asia/Seoul')).isoformat()

def atomic(path, data):
    """임시 파일에 먼저 쓴 뒤 os.replace로 원자적 교체를 수행해 쓰기 도중 파일 손상을 방지합니다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temp.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8'))
    os.replace(temp, path)

def read_tsv(path):
    """UTF-8(BOM 포함 가능) TSV 파일을 읽어 딕셔너리 리스트로 반환합니다."""
    with path.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f, delimiter='\t'))

def tsv(rows, fields):
    """딕셔너리 리스트를 지정된 열(fields) 순서의 TSV 문자열로 직렬화합니다."""
    out=io.StringIO(); w=csv.DictWriter(out,fieldnames=fields,delimiter='\t',extrasaction='ignore'); w.writeheader(); w.writerows(rows); return out.getvalue()

@contextmanager
def lock(root):
    """qa/.run.lock 배타적 파일 생성(O_CREAT|O_EXCL)으로 두 실행기가 동시에 파일을 덮어쓰지 못하게 잠급니다."""
    path=root/'qa/.run.lock'; path.parent.mkdir(parents=True,exist_ok=True)
    try: fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise RuntimeError('Another QA run is active; if crashed, inspect and remove qa/.run.lock')
    os.write(fd,str(os.getpid()).encode()); os.close(fd)
    try: yield
    finally: path.unlink()

def redact(text):
    """로그나 결과 요약에 토큰·비밀번호·API 키 등 민감정보가 남지 않도록 [REDACTED]로 마스킹합니다."""
    text=re.sub(r'(?i)((?:password|token|secret|api[_-]?key|authorization)\s*[:=]\s*)([^\s,;]+)',r'\1[REDACTED]',text)
    for k,v in os.environ.items():
        if re.search(r'TOKEN|SECRET|PASSWORD|API_KEY',k) and len(v)>=6: text=text.replace(v,'[REDACTED]')
    return text

def execute(spec, root, evidence, label):
    """단일 검증 경로(A 또는 B)를 shell=False로 실행하고 마지막 stdout JSON 영수증(receipt)을 검증해 상태를 판정합니다."""
    if not spec or not spec.get('argv'): return 'NOT_RUN','No command mapping', 'N/A'
    # '{python}' 플레이스홀더를 현재 실행 중인 Python 인터프리터 경로로 치환
    argv=[sys.executable if v=='{python}' else str(v) for v in spec['argv']]
    status='ERROR'; detail=''; output=''
    try:
        p=subprocess.run(argv,cwd=root,capture_output=True,text=True,timeout=spec.get('timeout',120),errors='replace')
        output=p.stdout+'\n'+p.stderr
        # Explicit assertion receipt; a successful exit alone is insufficient.
        # 단순 종료 코드 0만으로는 PASS로 인정하지 않고, 마지막 stdout 줄의 JSON(assertions > 0, passed=true)을 필수로 확인
        receipt=json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
        if not isinstance(receipt,dict): raise ValueError('receipt must be a JSON object')
        count=receipt.get('assertions',0)
        if type(count) is not int or count<=0 or type(receipt.get('passed')) is not bool:
            detail='Missing positive assertion count / boolean passed receipt'
        elif p.returncode==0 and receipt['passed'] is True: status='PASS'; detail=f'{count} assertions passed'
        else: status='FAIL'; detail=f'Assertion failure; exit={p.returncode}'
    except FileNotFoundError as e: status='BLOCKED'; detail=str(e)         # 실행 파일/명령 부재 시 BLOCKED
    except subprocess.TimeoutExpired: status='ERROR'; detail='Command timeout'
    except (ValueError,IndexError) as e: detail='Invalid assertion receipt: '+str(e)
    # 원본 로그는 민감정보 마스킹 후 evidence 폴더(기본 .gitignore 제외 대상)에 저장
    log=evidence/f'{label}.log'; atomic(log,redact(output+'\n'+detail)); return status,detail,str(log.relative_to(root))

def final(a,b):
    """A/B 두 경로의 상태를 보수적으로 합산합니다. 둘 다 PASS여야만 PASS이며, 심각한 실패(FAIL > ERROR > BLOCKED > NOT_RUN)가 우선합니다."""
    if a == b == 'PASS': return 'PASS'
    for s in ('FAIL','ERROR','BLOCKED','NOT_RUN'):
        if s in (a,b): return s
    return 'ERROR'

def workbook(path, sheets):
    """영역·날짜별 상세 결과 파일(test_sheet.xlsx)을 표준 라이브러리만으로 생성합니다."""
    # Minimal valid OOXML, inline strings prevent spreadsheet formula injection.
    # 모든 값을 inlineStr로 저장해 수식 인젝션(=1+1 등) 실행을 원천 차단합니다.
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        types='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        wb='<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
        rel='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        for i,(name,rows) in enumerate(sheets.items(),1):
            wb+=f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
            rel+=f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            types+=f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            xml='<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            for n,row in enumerate(rows,1):
                xml+=f'<row r="{n}">'+''.join('<c t="inlineStr"><is><t xml:space="preserve">'+escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(v)))+'</t></is></c>' for v in row)+'</row>'
            z.writestr(f'xl/worksheets/sheet{i}.xml',xml+'</sheetData></worksheet>')
        z.writestr('[Content_Types].xml',types+'</Types>'); z.writestr('xl/workbook.xml',wb+'</sheets></workbook>'); z.writestr('xl/_rels/workbook.xml.rels',rel+'</Relationships>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    atomic(path,buf.getvalue())

def report(root, rows, cases):
    """append-only 전체 실행 이력(execution_log.tsv)에 추가한 뒤 영역·섹션·날짜별 결과 5종(results.tsv, pass/fail/risk.md, test_sheet.xlsx)을 갱신합니다."""
    history=root/'qa/history/execution_log.tsv'; history.parent.mkdir(parents=True,exist_ok=True)
    # One process holds the lock throughout execution + append + Excel generation.
    # lock()으로 보호된 상태에서 기존 이력을 지우지 않고 끝에만 추가(append-only) + fsync 보장
    with history.open('a',encoding='utf-8',newline='') as f:
        if f.tell()==0: f.write(tsv(rows,FIELDS))
        else: f.write(tsv(rows,FIELDS).split('\n',1)[1])
        f.flush(); os.fsync(f.fileno())
    all_rows=read_tsv(history); lookup={c['TC_ID']:c for c in cases}
    groups={}
    for r in rows:
        c=lookup[r['TC_ID']]; key=(c['AREA'],c['SECTION'],r['STARTED_AT'][:10]); groups[key]=True
    for area,section,day in groups:
        folder=root/'qa/results'/area/section/day
        selected=[r for r in all_rows if r['STARTED_AT'].startswith(day) and r['TC_ID'] in lookup and lookup[r['TC_ID']]['AREA']==area and lookup[r['TC_ID']]['SECTION']==section]
        atomic(folder/'results.tsv',tsv(selected,FIELDS))
        # pass.md(최종 PASS), fail.md(A/B/최종 중 FAIL·ERROR), risk.md(PASS가 아닌 모든 결과; risks.tsv는 복사하지 않음)
        for name,predicate in [('pass',lambda r:r['FINAL_STATUS']=='PASS'),('fail',lambda r:any(r[k] in ('FAIL','ERROR') for k in ('FINAL_STATUS','STATUS_A','STATUS_B'))),('risk',lambda r:r['FINAL_STATUS']!='PASS')]:
            lines=[f'# {name.upper()}\n\nCopyright (c) 2026 Jung Ye Lim. All rights reserved.\n']
            for r in filter(predicate,selected): lines.append(f"\n## {r['RUN_ID']} / {r['TC_ID']}\n- 상태: {r['FINAL_STATUS']} (A={r['STATUS_A']}, B={r['STATUS_B']})\n- 기대: {r['EXPECTED_RESULT']}\n- 실제: {r['ACTUAL_RESULT']}\n- 증거: {r['LOG_PATH']}\n- 원인: UNKNOWN (원본 로그 확인 후 확정)\n- 재현: 등록된 COMMAND_A / COMMAND_B 실행\n")
            atomic(folder/f'{name}.md','\n'.join(lines))
        workbook(folder/'test_sheet.xlsx',{'Results':[FIELDS]+[[r[k] for k in FIELDS] for r in selected],'Metadata':[['Framework','JYL-QAS 3.2.2'],['Author','Jung Ye Lim'],['Copyright','All Rights Reserved']]})

def run(root):
    """전체 QA 실행 흐름(TC 로드 -> 검증 -> 이중 실행 -> 보고서/Excel 갱신 -> 위험 등록부/품질 게이트 판정)을 수행합니다."""
    with lock(root):
        master=root/'qa/master_test_sheet.xlsx'
        mapping_path=root/'qa/config/test_map.json'
        mapping=json.loads(mapping_path.read_text(encoding='utf-8')) if mapping_path.is_file() else {}
        if not isinstance(mapping,dict): raise ValueError('test_map.json must be an object keyed by TC_ID')

        # 1. TC 입력 로드: qa/master_test_sheet.xlsx가 있으면 Excel만 읽고, 없을 때만 레거시 TSV 호환 모드 사용
        if master.is_file():
            _, _, excel=layout(master)
            cases=[]
            for tc_id, record in excel.items():
                config=mapping.get(tc_id,{})
                if not isinstance(config,dict): raise ValueError('Invalid test map entry: '+tc_id)
                meta=config.get('metadata',{})
                if not isinstance(meta,dict): raise ValueError('Invalid test metadata: '+tc_id)
                cases.append(dict(TC_ID=tc_id, FEATURE_ID=str(meta.get('FEATURE_ID','UNKNOWN')),
                    REQUIREMENT_ID=str(meta.get('REQUIREMENT_ID','UNKNOWN')),
                    AREA=str(meta.get('AREA','unclassified')),
                    SECTION=str(meta.get('SECTION','configuration')),
                    CODE_FILE=str(meta.get('CODE_FILE','UNKNOWN')), FUNCTION=str(meta.get('FUNCTION','UNKNOWN')),
                    SCENARIO=record.purpose, STEPS=record.steps, EXPECTED_RESULT=record.expected))
        else:
            legacy=root/'qa/input/testcases.tsv'
            if not legacy.is_file():
                raise ValueError('Place the six-column Excel template at qa/master_test_sheet.xlsx')
            cases=read_tsv(legacy)  # Excel mode never reads TSV.

        # 2. TC 스키마 및 필수 값 사전 검증
        if not cases: raise ValueError('No test cases: gate blocked')
        ids=[c['TC_ID'] for c in cases]
        if len(set(ids))!=len(ids): raise ValueError('Duplicate TC_ID')
        for c in cases:
            if c['AREA'] not in (*AREAS,'unclassified') or not re.fullmatch(r'[A-Za-z0-9_-]+',c['SECTION']) or not re.fullmatch(r'[A-Za-z0-9_-]+',c['TC_ID']): raise ValueError('Invalid area/section/TC_ID')
            if not c.get('EXPECTED_RESULT') or not c.get('REQUIREMENT_ID'): raise ValueError('Missing expected result / requirement')

        # 3. 실행 메타데이터(RUN_ID, 현재 Git 커밋 SHA) 생성
        run_id=datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:10]
        sha=subprocess.run(['git','rev-parse','HEAD'],cwd=root,capture_output=True,text=True).stdout.strip() or 'UNKNOWN'
        rows=[]

        # 4. 각 TC마다 A/B 두 독립 검증 경로를 실행하고 매 건 즉시 보고서·이력을 저장
        for c in cases:
            started=now(); config=mapping.get(c['TC_ID'],{}); a=config.get('A'); b=config.get('B')
            evidence=root/'qa/results'/c['AREA']/c['SECTION']/started[:10]/'evidence'/run_id
            sa,da,la=execute(a,root,evidence,c['TC_ID']+'-A')
            # A와 B의 실행 명령(argv)이 같거나 독립성 설명(independence)이 누락·동일하면 교차 검증 위반(ERROR) 처리
            if a and b and (a.get('argv')==b.get('argv') or not a.get('independence') or a.get('independence')==b.get('independence')):
                sb,db,lb='ERROR','Independent path descriptions and distinct argv required','N/A'
            else: sb,db,lb=execute(b,root,evidence,c['TC_ID']+'-B')
            row={k:'N/A' for k in FIELDS}; row.update({k:c.get(k,'UNKNOWN') for k in ('TC_ID','FEATURE_ID','REQUIREMENT_ID','EXPECTED_RESULT','CODE_FILE','FUNCTION')})
            row.update(RUN_ID=run_id,STARTED_AT=started,FINISHED_AT=now(),GIT_SHA=sha,STATUS_A=sa,STATUS_B=sb,FINAL_STATUS=final(sa,sb),ACTUAL_RESULT=redact(da+'; '+db),LOG_PATH=la+'; '+lb,LINE_NUMBER='UNKNOWN')
            for key,spec in [('A',a),('B',b)]: row['TOOL_'+key]=(spec or {}).get('tool','UNKNOWN'); row['COMMAND_'+key]=json.dumps((spec or {}).get('argv',[]))
            rows.append(row)
            # Save failures immediately, before proceeding to another TC.
            # 다음 TC로 넘어가기 전에 실패·실행 증거를 즉시 디스크에 기록
            report(root,[row],cases)
            print(c['TC_ID'],row['FINAL_STATUS'],flush=True)

        # 5. 별도 위험 등록부(risks.tsv)의 미해결 HIGH/CRITICAL 항목 조회
        risk_register=root/'qa/input/risks.tsv'
        risks=read_tsv(risk_register) if risk_register.is_file() else []
        high=[r for r in risks if r['SEVERITY'] in ('HIGH','CRITICAL') and r['STATUS']!='RESOLVED']

        # 6. Excel 입력 모드였다면 원본 양식을 유지한 채 Test_Cases 결과 칸(F열)만 원자적으로 갱신
        if master.is_file():
            updated=updated_xlsx(master,rows)
            if updated is not None: atomic(master, updated)

        # 7. 최종 품질 게이트 판정: 모든 TC가 PASS이고 미해결 HIGH/CRITICAL 위험이 0건이어야 PASS(종료 코드 0)
        passed=all(r['FINAL_STATUS']=='PASS' for r in rows) and not high
        atomic(root/'qa/latest.json',json.dumps({'run_id':run_id,'git_sha':sha,'gate':'PASS' if passed else 'FAIL','open_high_critical':len(high),'results':rows},ensure_ascii=False,indent=2))
        print('Quality Gate:', 'PASS' if passed else 'FAIL'); return 0 if passed else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]); args=parser.parse_args()
    try: sys.exit(run(args.root.resolve()))
    except (OSError,ValueError,KeyError,RuntimeError,ParseError,zipfile.BadZipFile) as e:
        # 실행기 자체가 오류로 중단된 경우에도 실패 원인을 fail.md에 남기고 종료 코드 2 반환
        detail=redact(str(e))
        try:
            atomic(args.root/'qa/results'/AREAS[0]/'runner'/now()[:10]/'fail.md',
                   '# FAIL\n\n- 상태: ERROR\n- 실제: '+detail+'\n')
        except OSError:
            pass
        print('Quality Gate: ERROR:',detail,file=sys.stderr); sys.exit(2)
