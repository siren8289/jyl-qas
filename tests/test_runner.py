# Copyright (c) 2026 Jung Ye Lim. All rights reserved.
import importlib.util, json, tempfile, unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('runner',Path(__file__).resolve().parents[1]/'qa/scripts/run.py'); r=importlib.util.module_from_spec(s); s.loader.exec_module(r)
class RunnerTests(unittest.TestCase):
    def test_failure_over_missing(self): self.assertEqual(r.final('FAIL','NOT_RUN'),'FAIL')
    def test_error_over_pass(self): self.assertEqual(r.final('PASS','ERROR'),'ERROR')
    def test_missing_not_pass(self): self.assertEqual(r.final('PASS','NOT_RUN'),'NOT_RUN')
    def test_two_pass(self): self.assertEqual(r.final('PASS','PASS'),'PASS')
    def test_empty_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); status,_,_=r.execute({'argv':['{python}','-c','print("{}")']},p,p/'e','empty'); self.assertEqual(status,'ERROR')
    def test_zero_assertions(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); status,_,_=r.execute({'argv':['{python}','-c','print(\'{"assertions":0,"passed":true}\')']},p,p/'e','zero'); self.assertEqual(status,'ERROR')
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
                self.assertNotIn(b'<f>',z.read('xl/worksheets/sheet1.xml'))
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
            self.assertIsNone(r.updated_xlsx(p,[{'TC_ID':'CASE-1','FINAL_STATUS':'NOT_RUN'}]))
            data=r.updated_xlsx(p,[{'TC_ID':'CASE-1','FINAL_STATUS':'ERROR'}])
            r.atomic(p,data)
            with zipfile.ZipFile(p) as z:
                for name,value in parts.items():
                    expected=ws.replace('>NOT_RUN<','>ERROR<') if name.endswith('sheet1.xml') else value
                    self.assertEqual(z.read(name).decode(),expected)
            self.assertEqual(r.layout(p)[2]['CASE-1'].status,'ERROR')
if __name__=='__main__':
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(RunnerTests)); print(json.dumps({'assertions':result.testsRun,'passed':result.wasSuccessful()})); raise SystemExit(0 if result.wasSuccessful() else 1)
