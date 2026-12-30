"""Regression for native PILE alignment and identically grouped display previews."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from academic_mathtype import build_docx, compile_latex, layout_tex, pack_ole
from academic_mathtype.document import _preview
from academic_mathtype.native import read_body
from validation.semantic_audit import audit_body, audit_ole
from PIL import Image, ImageChops
from io import BytesIO

INDEPENDENT=r"\begin{aligned}A_i^2&=b+c\\f_j&=d\\q&=e+f+g+h\end{aligned}"
DERIVATION=r"\begin{aligned}f(x)&=a+b\\&=c\\&+d\end{aligned}"
MIXED=r"\begin{aligned}f(x)={}&a+b\\&+c\\g(y)&=d\end{aligned}"
NESTED=r"\begin{aligned}x&=\begin{cases}a,&x>0\\b,&x\le0\end{cases}\\y&=\binom{n}{k}\end{aligned}"
CENTER=bytes((4,0,2,1))
REL=bytes((4,0,4,1))
MARK=bytes.fromhex("02009700ef")

class RessAlignmentTests(unittest.TestCase):
    def test_independent_native_and_preview(self):
        b=compile_latex(INDEPENDENT)
        self.assertEqual(b[:4],CENTER)
        self.assertNotIn(MARK,b)
        self.assertEqual(layout_tex(INDEPENDENT),r"\begin{gathered}A_i^2 =b+c\\f_j =d\\q =e+f+g+h\end{gathered}")
        audit_ole(INDEPENDENT,pack_ole(b),False)
        with self.assertRaises(ValueError):
            audit_body(INDEPENDENT,compile_latex(INDEPENDENT,alignment="relational"))
    def test_derivation_preserved(self):
        b=compile_latex(DERIVATION)
        self.assertEqual(b[:4],REL)
        self.assertEqual(b.count(MARK),3)
        self.assertEqual(layout_tex(DERIVATION),DERIVATION)
        audit_body(DERIVATION,b)
    def test_mixed_nested_and_single_row(self):
        b=compile_latex(MIXED)
        self.assertEqual(b[:4],CENTER)
        self.assertEqual(b.count(REL),1)
        self.assertEqual(b.count(MARK),2)
        self.assertEqual(layout_tex(MIXED),r"\begin{gathered}\begin{aligned}f(x)={}&a+b\\&+c\end{aligned}\\g(y) =d\end{gathered}")
        for t in [MIXED,NESTED,r"\begin{aligned}a&=b\end{aligned}",
                  r"\begin{aligned}a&=b\\{}&+c\\z&=d\end{aligned}",
                  r"\begin{gathered}a=b\\c=d\end{gathered}"]:
            with self.subTest(t=t):
                b=compile_latex(t)
                self.assertEqual(read_body(pack_ole(b)),b)
                audit_body(t,b)
        self.assertIn(r"\begin{cases}a,&x>0\\b,&x\le0\end{cases}",layout_tex(NESTED))
    @unittest.skipUnless(os.environ.get("AME_TEST_CJK")=="1" and shutil.which("xelatex") and shutil.which("pdftoppm"),"Real TeX preview opt-in")
    def test_real_centered_preview(self):
        # Independent ink geometry test: this synthetic three-row group has
        # intentionally very different widths and no tall glyphs.
        tex=r"\begin{aligned}abcdefgh&=m+n\\q&=z\\rst&=a+b+c+d\end{aligned}"
        blob,_=_preview(layout_tex(tex),False)
        image=Image.open(BytesIO(blob)).convert("L")
        ink=ImageChops.invert(image).point(lambda p:255 if p>90 else 0)
        active=[y for y in range(ink.height) if ink.crop((0,y,ink.width,y+1)).getbbox()]
        runs=[]
        for y in active:
            if not runs or y-runs[-1][-1]>8:
                runs.append([y])
            else:
                runs[-1].append(y)
        self.assertEqual(len(runs),3)
        centers=[]
        for run in runs:
            a,_,b,_=ink.crop((0,run[0],ink.width,run[-1]+1)).getbbox()
            centers.append((a+b)/2)
        self.assertLess(max(centers)-min(centers),12)
    def test_explicit_override_and_public_builder(self):
        b=compile_latex(INDEPENDENT,alignment="relational")
        self.assertEqual(b[:4],REL)
        self.assertEqual(b.count(MARK),3)
        self.assertEqual(layout_tex(INDEPENDENT,alignment="relational"),INDEPENDENT)
        audit_body(INDEPENDENT,b,alignment="relational")
        seen=[]
        def preview(tex,inline):
            seen.append(tex)
            im=Image.new("RGB",(40,20),"white")
            im.putpixel((10,10),(0,0,0))
            data=BytesIO();im.save(data,format="PNG")
            return data.getvalue(),im.size
        with tempfile.TemporaryDirectory() as d:
            build_docx([{"id":"1","label":"independent","latex":INDEPENDENT},
                        {"id":"2","label":"anchored","latex":INDEPENDENT,"alignment":"relational"}],
                       Path(d)/"test.docx",preview_renderer=preview)
        self.assertEqual(seen,[layout_tex(INDEPENDENT),INDEPENDENT])

if __name__=="__main__":
    unittest.main()
