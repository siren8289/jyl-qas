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
if __name__=='__main__':
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(RunnerTests)); print(json.dumps({'assertions':result.testsRun,'passed':result.wasSuccessful()})); raise SystemExit(0 if result.wasSuccessful() else 1)
