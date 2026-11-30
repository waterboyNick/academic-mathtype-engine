"""Cloud-side deterministic regressions; Windows MathType results must be checked separately."""
import json, unittest
from pathlib import Path
from engine import compile_latex, pack_ole, cfb, PREFIX, UnsupportedFormula, ORIG
HERE=Path(__file__).parent
class EngineTests(unittest.TestCase):
    def test_verified_regressions(self):
        for case in json.loads((HERE/'regression.json').read_text()):
            with self.subTest(version=case['version'],case=case['case']):
                actual=compile_latex(case['latex'])
                self.assertEqual(actual.hex(),case['body_hex'])
    def test_ole_roundtrip(self):
        for case in json.loads((HERE/'cases.json').read_text()):
            with self.subTest(case=case['id']):
                body=compile_latex(case['latex']); ole=pack_ole(body); parsed=cfb(ole)
                self.assertEqual(parsed[0][28:],PREFIX+body+b'\0\0')
                self.assertEqual({k:v for k,v in parsed[-1].items() if k!='Equation Native'},{k:v for k,v in ORIG[-1].items() if k!='Equation Native'})
    def test_reject(self):
        for s in [r'\unknown{x}',r'\sqrt[3]{x}',r'\frac{x}',r'\begin{bmatrix}1&2\\3\end{bmatrix}',r'\input{abc}',r'\mathcal{A}']:
            with self.subTest(s=s):
                with self.assertRaises(UnsupportedFormula):compile_latex(s)
if __name__=='__main__':unittest.main()
