# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
# qa/scripts/run.py와 excel_tc.py의 핵심 내부 계약을 검증하는 단위 테스트(A 경로: unittest)입니다.
import importlib.util, json, tempfile, unittest
from pathlib import Path

# 패키지 설치 없이 파일 경로로 run.py 모듈을 직접 로드
s=importlib.util.spec_from_file_location('runner',Path(__file__).resolve().parents[1]/'qa/scripts/run.py'); r=importlib.util.module_from_spec(s); s.loader.exec_module(r)

class RunnerTests(unittest.TestCase):
    # final(a, b) 상태 합산 우선순위 검증: FAIL > ERROR > BLOCKED > NOT_RUN, 둘 다 PASS일 때만 PASS
    def test_failure_over_missing(self): self.assertEqual(r.final('FAIL','NOT_RUN'),'FAIL')
    def test_error_over_pass(self): self.assertEqual(r.final('PASS','ERROR'),'ERROR')
    def test_missing_not_pass(self): self.assertEqual(r.final('PASS','NOT_RUN'),'NOT_RUN')
    def test_two_pass(self): self.assertEqual(r.final('PASS','PASS'),'PASS')

    # 단언 영수증(receipt) 누락 또는 assertions=0인 거짓 PASS 시도는 ERROR로 차단
    def test_empty_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); status,_,_=r.execute({'argv':['{python}','-c','print("{}")']},p,p/'e','empty'); self.assertEqual(status,'ERROR')
    def test_zero_assertions(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); status,_,_=r.execute({'argv':['{python}','-c','print(\'{"assertions":0,"passed":true}\')']},p,p/'e','zero'); self.assertEqual(status,'ERROR')

    # 로그 마스킹, 동시 실행 잠금(lock), 결과 워크북 수식 인젝션 방지 검증
    def test_redaction(self): self.assertNotIn('abcdef',r.redact('token=abcdef'))
    def test_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with r.lock(p):
                with self.assertRaises(RuntimeError):
                    with r.lock(p): pass
    def test_xlsx(self):
        import zipfile,xml.etree.ElementTree as ET
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.xlsx'; r.workbook(p,{'All':[['=1+1','한글 & <ok>']]})
            with zipfile.ZipFile(p) as z:
                for name in z.namelist(): ET.fromstring(z.read(name))
                # '=1+1' 같은 문자열이 수식(<f>)이 아닌 일반 텍스트로 저장되는지 확인
                self.assertNotIn(b'<f>',z.read('xl/worksheets/sheet1.xml'))

    # 기존 6열 Excel 양식에서 Test_Cases 결과 셀만 수정되고 Summary 수식·스타일 등 다른 XML은 그대로 보존되는지 검증
    def test_existing_template_only_changes_result_cell(self):
        import zipfile
        from xml.sax.saxutils import escape
        base='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        def c(ref, text):
            return f'<c r="{ref}" s="5" t="inlineStr"><is><t>{escape(text)}</t></is></c>'
        headers=''.join(c(col+'1', label) for col,label in zip('ABCDEF',
                        ['ID','분류','목적','절차','기대 결과','결과']))
        body=c('A2','CASE-1')+c('E2','expected')+c('F2','NOT_RUN')
        ws=f'<worksheet xmlns="{base}"><sheetData><row r="1">{headers}</row><row r="2">{body}</row></sheetData></worksheet>'
        parts={
            'xl/workbook.xml':f'<workbook xmlns="{base}" xmlns:r="{rel}"><sheets><sheet name="Test_Cases" r:id="rId1"/></sheets></workbook>',
            'xl/_rels/workbook.xml.rels':'<Relationships><Relationship Id="rId1" Target="/xl/worksheets/sheet1.xml"/></Relationships>',
            'xl/worksheets/sheet1.xml':ws,
            'xl/worksheets/sheet2.xml':'<f>COUNTIF(Test_Cases!F2:F500,"PASS")</f>',
            'xl/styles.xml':'unchanged',
        }
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'template.xlsx'
            with zipfile.ZipFile(p,'w') as z:
                for name,value in parts.items(): z.writestr(name,value)
            # 상태가 동일하면 None 반환(불필요한 파일 덮어쓰기 없음)
            self.assertIsNone(r.updated_xlsx(p,[{'TC_ID':'CASE-1','FINAL_STATUS':'NOT_RUN'}]))
            # 상태가 바뀌면 sheet1.xml의 결과 값만 변경되고 sheet2.xml(Summary 수식)과 styles.xml은 바이트 동일 유지
            data=r.updated_xlsx(p,[{'TC_ID':'CASE-1','FINAL_STATUS':'ERROR'}])
            r.atomic(p,data)
            with zipfile.ZipFile(p) as z:
                for name,value in parts.items():
                    expected=ws.replace('>NOT_RUN<','>ERROR<') if name.endswith('sheet1.xml') else value
                    self.assertEqual(z.read(name).decode(),expected)
            self.assertEqual(r.layout(p)[2]['CASE-1'].status,'ERROR')

if __name__=='__main__':
    # JYL-QAS 실행기 규약에 맞게 마지막 stdout 줄에 JSON 단언 영수증 출력
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(RunnerTests)); print(json.dumps({'assertions':result.testsRun,'passed':result.wasSuccessful()})); raise SystemExit(0 if result.wasSuccessful() else 1)
