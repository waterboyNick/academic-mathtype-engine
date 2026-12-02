"""Document-level integration checks for the independently generated OPC graph."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from docx import Document
from lxml import etree as ET

from academic_mathtype import UnsupportedFormula, build_docx, compile_latex, validate_docx
from academic_mathtype.document import _preview
from academic_mathtype.native import read_body
from academic_mathtype.opc import M, O, R, V, W, equation_parts, open_package, tag


CASES = [
    {"id": "D01", "label": "Display fraction", "latex": r"\frac{x_i^2}{y+1}"},
    {"id": "I02", "label": "Inline Greek", "latex": "α+1", "inline": True},
]


class DocumentBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.tmp.name)
        cls.original = cls.directory / "实验结果.docx"
        with patch("academic_mathtype.document.shutil.which", return_value=None):
            build_docx(CASES, cls.original)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def modified(self, mutate):
        path = self.directory / "variant.docx"
        with ZipFile(self.original) as source:
            members = {name: source.read(name) for name in source.namelist()}
        mutate(members)
        with ZipFile(path, "w", ZIP_DEFLATED) as out:
            for name, data in members.items():
                out.writestr(name, data)
        return path

    def test_graph_semantics_and_layout(self):
        self.assertTrue(validate_docx(self.original, 2))
        self.assertGreater(len(Document(self.original).paragraphs), 2)
        with open_package(self.original) as archive:
            parts = list(equation_parts(archive, 2))
            self.assertEqual([read_body(archive.read(ole)) for ole, png in parts],
                             [compile_latex(item["latex"]) for item in CASES])
            main = ET.fromstring(archive.read("word/document.xml"))
            objects = list(main.iter(tag(W, "object")))
            display, inline = [o.getparent().getparent() for o in objects]
            self.assertEqual(display.find(f"./{tag(W,'pPr')}/{tag(W,'jc')}").get(tag(W, "val")), "center")
            self.assertIn("within normal body text", "".join(inline.itertext()))
            for obj in objects:
                shape = obj.find(tag(V, "shape"))
                self.assertIn("pt", shape.get("style"))
                self.assertGreater(int(obj.get(tag(W, "dyaOrig"))), 0)
        with self.assertRaisesRegex(ValueError, "Expected 1"):
            validate_docx(self.original, 1)

    def test_mathtext_uses_the_encoded_symbol_and_fence(self):
        with patch("academic_mathtype.document.shutil.which", return_value=None):
            for left, right in [(r"\left\lVert x\right\rVert", r"\left\|x\right\|"),
                                (r"\tfrac{a}{b}", r"\frac{a}{b}"),
                                ("α≤1", r"\alpha\leq1")]:
                self.assertEqual(compile_latex(left), compile_latex(right))
                self.assertEqual(_preview(left, False), _preview(right, False))
            self.assertGreater(len(_preview(r"a\mod p", False)[0]), 0)
            char, operator = "∑_{i=1}^nx_i", r"\sum_{i=1}^nx_i"
            self.assertNotEqual(compile_latex(char), compile_latex(operator))
            self.assertNotEqual(_preview(char, False), _preview(operator, False))

    def test_reject_damaged_untrusted_parts(self):
        def invalid_target(members):
            name = "word/_rels/document.xml.rels"
            root = ET.fromstring(members[name])
            ole = next(r for r in root if r.get("Type") == R + "/oleObject")
            ole.set("TargetMode", "External")
            members[name] = ET.tostring(root)

        def duplicate_id(members):
            name = "word/document.xml"
            root = ET.fromstring(members[name])
            first, second = root.iter(tag(O, "OLEObject"))
            second.set("ObjectID", first.get("ObjectID"))
            members[name] = ET.tostring(root)

        def insert_omml(members):
            name = "word/document.xml"
            root = ET.fromstring(members[name])
            ET.SubElement(next(root.iter(tag(W, "r"))), tag(M, "oMath"))
            members[name] = ET.tostring(root)

        def add_doctype(members):
            name = "word/document.xml"
            members[name] = b"<!DOCTYPE document>" + ET.tostring(ET.fromstring(members[name]))

        for mutate in [
            invalid_target, duplicate_id, insert_omml, add_doctype,
            lambda parts: parts.update({"../bad": b""}),
            lambda parts: parts.update({"word/media/formula1.png": b"broken"}),
            lambda parts: parts.update({"word/embeddings/formula1.bin": b"invalid"}),
            lambda parts: parts.update({"word/media/FORMULA1.PNG": b"case collision"}),
        ]:
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                validate_docx(self.modified(mutate), 2)

    def test_preview_failure_and_atomic_replace(self):
        path = self.directory / "已有文件.docx"
        path.write_bytes(b"preserve me")
        with patch("academic_mathtype.document.shutil.which", return_value=None):
            matrix = {"id": "M", "label": "matrix", "latex": r"\begin{matrix}1&2\end{matrix}"}
            with self.assertRaisesRegex(UnsupportedFormula, "M: Mathtext"):
                build_docx([matrix], path)
        self.assertEqual(path.read_bytes(), b"preserve me")
        with patch("academic_mathtype.document.validate_docx", side_effect=ValueError("invalid staged output")):
            with self.assertRaisesRegex(ValueError, "staged output"):
                build_docx(CASES[:1], path)
        self.assertEqual(path.read_bytes(), b"preserve me")

    def test_concurrent_builds_share_destination(self):
        target = self.directory / "共享.docx"
        with patch("academic_mathtype.document.shutil.which", return_value=None):
            with ThreadPoolExecutor(max_workers=2) as pool:
                paths = list(pool.map(lambda case: build_docx([case], target), CASES))
        self.assertEqual(paths, [target, target])
        with open_package(target) as archive:
            (embedded, _), = equation_parts(archive, 1)
            self.assertIn(read_body(archive.read(embedded)), [compile_latex(c["latex"]) for c in CASES])

    def test_refuse_duplicate_case_identifiers(self):
        with self.assertRaisesRegex(ValueError, "duplicate id"):
            build_docx(CASES[:1] * 2, self.directory / "duplicate.docx")
