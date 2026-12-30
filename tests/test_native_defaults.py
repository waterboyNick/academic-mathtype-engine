"""Regression tests for the integrated native MTEF font and notation defaults."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from academic_mathtype import build_docx, compile_latex, pack_ole, UnsupportedFormula, validate_docx
from academic_mathtype.native import read_body, read_equation
from academic_mathtype.opc import equation_parts, open_package
from academic_mathtype.document import _preview

# Native MTCode values (not the high-plane Unicode Mathematical Alphanumeric Symbols).
SCRIPT_CODES = [0xF100,0x212C,0xF102,0xF103,0x2130,0x2131,0xF106,0x210B,
                0x2110,0xF109,0xF10A,0x2112,0x2133,0xF10D,0xF10E,0xF10F,
                0xF110,0x211B,0xF112,0xF113,0xF114,0xF115,0xF116,0xF117,0xF118,0xF119]
SYNTHETIC = [
    r"\mathcal{A}_i^2+\mathcal Z", r"\bigcap_{i=1}^{n} A_i",
    r"\bigcup_{i=1}^{n} A_i", r"A\setminus B\subsetneq C",
    r"A\cap B=\varnothing", r"a\,b\quad c\qquad d",
    r"x_{1},\ldots,x_\ell", r"\Pr(A\mid B)",
    r"\underline{x}+\widehat{y}", r"\binom{n}{k}",
    r"\operatorname{rank}(A)", r"\begin{aligned}a&=b\\c&=d\end{aligned}",
    r"\text{可行}", r"f'(x)+\mathbf{1}", r"a\Leftrightarrow b",
]

class NativeDefaults(unittest.TestCase):
    def test_alphabet_native_records(self):
        for letter, code in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", SCRIPT_CODES):
            with self.subTest(letter=letter):
                expected = bytes((8,6,0,2,4,127)) + code.to_bytes(2,"little") + letter.encode("ascii")
                self.assertEqual(compile_latex(r"\mathcal{" + letter + "}"), expected)
                ole = pack_ole(expected)
                self.assertEqual(read_body(ole), expected)
                self.assertIn(b"Euclid Math One\0", read_equation(ole))
                self.assertNotIn(b"Euclid Math Two\0", read_equation(ole))

    def test_fonts_and_roundtrip(self):
        for tex in SYNTHETIC:
            with self.subTest(tex=tex):
                body = compile_latex(tex)
                ole = pack_ole(body)
                self.assertEqual(read_body(ole),body)
                for font in (b"Times New Roman",b"Symbol",b"MT Extra",b"Courier New","宋体".encode("gbk")):
                    self.assertIn(font+b"\0", read_equation(ole))
                self.assertNotIn(b"\xfd\xff", body)
        self.assertIn(b"Euclid Math Two\0", read_equation(pack_ole(compile_latex(r"A\subsetneq B"))))
        self.assertNotIn(b"Euclid Math", read_equation(pack_ole(compile_latex("x+y"))))

    def test_equivalence_is_opt_in(self):
        for original, standard in ((r"\mathbb{1}",r"\mathbf{1}"),
                                   (r"\Longleftrightarrow",r"\Leftrightarrow")):
            with self.subTest(original=original):
                with self.assertRaises(UnsupportedFormula):
                    compile_latex(original)
                self.assertEqual(compile_latex(original, allow_equivalent=True),compile_latex(standard))
        for invalid in (r"\mathcal{a}", r"\mathbb{A}", r"\enspace", r"a\!b", "\ufffd", r"\input{x}"):
            with self.subTest(invalid=invalid), self.assertRaises(UnsupportedFormula):
                compile_latex(invalid)

    def test_old_corpus_and_explicit_spacing(self):
        corpus = json.loads((Path(__file__).resolve().parents[1]/"validation"/"independent.json").read_text())
        changes = []
        for row in corpus:
            if row["status"] == "reject":
                continue
            tex = row["latex"]
            old = compile_latex(tex,profile="legacy")
            new = compile_latex(tex)
            if old != new:
                changes.append(row["id"])
                # Only the known explicit spacing records can differ.
                for code in (0xEF04,0xEF05,0xEF06,0xEF07):
                    new = new.replace(bytes((2,0,0x98))+code.to_bytes(2,"little"),b"")
                self.assertEqual(old,new)
        self.assertEqual(len(changes),8)
        for command,code in ((r"\ ",0xEF04),(r"\quad",0xEF05),(r"\qquad",0xEF06),(r"\,",0xEF07)):
            self.assertIn(bytes((2,0,0x98))+code.to_bytes(2,"little"),compile_latex("a"+command+" b"))

    def test_actual_default_docx(self):
        # Force only the built-in portable preview path; no special profile is passed.
        cases=[{"id": str(i),"label":"Synthetic", "latex":t} for i,t in enumerate(SYNTHETIC[:8])]
        with tempfile.TemporaryDirectory() as d, patch("academic_mathtype.document.shutil.which",return_value=None):
            path=Path(d)/"native.docx"
            build_docx(cases,path)
            self.assertTrue(validate_docx(path,len(cases)))
            with open_package(path) as z:
                self.assertEqual([read_body(z.read(ole)) for ole,_ in equation_parts(z,len(cases))],
                                 [compile_latex(c["latex"]) for c in cases])

    @unittest.skipUnless(shutil.which("xelatex") and shutil.which("pdftoppm"),"XeLaTeX and Poppler unavailable")
    def test_xetex_unicode_preview(self):
        # A real CJK serif font and a functioning XeLaTeX installation are required on CI.
        if __import__("os").environ.get("AME_TEST_CJK") != "1":
            self.skipTest("Set AME_TEST_CJK=1 with XeLaTeX and a CJK serif font installed")
        self.assertGreater(len(_preview(r"\text{可行}",False)[0]),100)
        self.assertGreater(len(_preview(r"\begin{aligned}a&=b\\c&=d\end{aligned}",False)[0]),100)

if __name__=="__main__":
    unittest.main()
