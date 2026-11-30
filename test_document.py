"""Portable generation smoke tests (no desktop MathType required)."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
import engine


class DocumentTests(unittest.TestCase):
    def test_generated_document(self):
        cases = [{"id": "1", "label": "Fraction", "latex": r"\frac{x_i^2+1}{y_0}"},
                 {"id": "2", "label": "Inline", "latex": "x+1", "inline": True}]
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "demo.docx"
            engine.build_docx(cases, out)
            self.assertTrue(engine.validate_docx(out, 2))
            with ZipFile(out) as z:
                root = etree.fromstring(z.read("word/document.xml"))
                rels = {e.get("Id"): e.get("Target") for e in etree.fromstring(z.read("word/_rels/document.xml.rels"))}
                for case, obj in zip(cases, root.xpath('//*[local-name()="OLEObject"]')):
                    self.assertEqual(engine.cfb(z.read("word/" + rels[obj.get(engine.q(engine.R, "id"))]))[0][28:],
                                     engine.PREFIX + engine.compile_latex(case["latex"]) + b"\0\0")

    def test_unsupported_fails_before_writing(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "rejected.docx"
            with self.assertRaises(engine.UnsupportedFormula):
                engine.build_docx([{"id": "1", "label": "Unsupported", "latex": r"\unknown{x}"}], out)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
