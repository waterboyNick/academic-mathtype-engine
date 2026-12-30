"""Notation extension: native records, both preview paths, and rejection boundaries."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from academic_mathtype import UnsupportedFormula, build_docx, compile_latex, pack_ole, validate_docx
from academic_mathtype.document import _preview, _render_source
from academic_mathtype.native import read_body
from academic_mathtype.opc import equation_parts, open_package

CASES = json.loads((Path(__file__).resolve().parents[1] / "validation/v110_notation.json").read_text(encoding="utf-8"))


class NotationTests(unittest.TestCase):
    def test_exact_new_character_records(self):
        # Adobe Symbol's 0xA2 is U+2032. Use the existing symbol face.
        self.assertEqual(compile_latex(r"\prime").hex(), "0204863220a2")
        self.assertEqual(compile_latex("′"), compile_latex(r"\prime"))
        # Percent is upright punctuation (face 2), not a TeX comment.
        self.assertEqual(compile_latex(r"\%").hex(), "0200822500")
        # Compatibility alias: the released epsilon already encoded U+03B5.
        self.assertEqual(compile_latex(r"\varepsilon").hex(), "020484b50365")
        self.assertEqual(compile_latex(r"\varepsilon"), compile_latex(r"\epsilon"))
        self.assertEqual(compile_latex(r"x^{\prime\prime}").hex(),
                         "020083780003001c00000b010101000204863220a20204863220a200000a")

    def test_parallel_desktop_mapping_and_distinct_bars(self):
        # Probe C was reported to display correctly in desktop MathType.
        # A differed only in face 6 (Symbol), and displayed a missing glyph.
        old = bytes.fromhex("0200862522")
        fixed = bytes.fromhex("02008b2522")
        self.assertEqual(compile_latex(r"\parallel"), fixed)
        self.assertEqual(compile_latex("∥"), fixed)
        self.assertEqual(compile_latex(r"a\parallel b").hex(),
                         "020083610002008b25220200836200")
        self.assertEqual(compile_latex(r"a\parallel b\parallel c").count(fixed), 2)
        self.assertNotIn(old, compile_latex(r"a\parallel b"))
        for inline in (False, True):
            body = compile_latex(r"a\parallel b")
            self.assertEqual(read_body(pack_ole(body, inline=inline)), body)
        # Do not generalize the observed fix to distinct Unicode characters,
        # ordinary bars, or the template-specific double-bar fence marks.
        self.assertEqual(compile_latex(r"\|").hex(), "0200861620")
        self.assertEqual(compile_latex("|").hex(), "0200837c00")
        self.assertEqual(compile_latex("||").hex(), "0200837c000200837c00")
        self.assertEqual(compile_latex(r"\left\|x\right\|").hex(),
                         "030005030001000200837800000200961620020096162000")
        for mathtext in (False, True):
            self.assertEqual(_render_source("a∥b", mathtext=mathtext),
                             _render_source(r"a\parallel b", mathtext=mathtext))

    def test_hyperbolic_functions_are_upright(self):
        for name in ("cosh", "sinh", "tanh", "coth"):
            with self.subTest(function=name):
                self.assertEqual(compile_latex("\\" + name + " x",profile="legacy"),
                                 compile_latex(r"\mathrm{" + name + "}x",profile="legacy"))
                self.assertEqual(compile_latex("\\" + name + " x")[:3],bytes((2,2,130)))
                self.assertNotEqual(compile_latex("\\" + name + " x"),
                                    compile_latex(name + "x"))

    def test_rejection_boundaries(self):
        for source in ("x%comment", r"x\\%comment", r"\input{x}", r"\write18{x}",
                       r"\%^^41", r"x^2^3", r"\coshx", r"\sqrt[3]{x}"):
            with self.subTest(source=source), self.assertRaises(UnsupportedFormula):
                compile_latex(source)
        with self.assertRaises(UnsupportedFormula):
            _render_source("x%comment")
        self.assertEqual(_render_source(r"7\%"), r"7\%")
        self.assertEqual(_render_source("ε"), r"\epsilon ")

    def test_native_roundtrip(self):
        for row in CASES:
            with self.subTest(id=row["id"]):
                body = compile_latex(row["latex"])
                self.assertEqual(read_body(pack_ole(body, inline=row["inline"])), body)

    def _document(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "notation.docx"
            build_docx(CASES, path)
            self.assertTrue(validate_docx(path, len(CASES)))
            with open_package(path) as archive:
                parts = list(equation_parts(archive, len(CASES)))
                self.assertEqual([read_body(archive.read(ole)) for ole, _ in parts],
                                 [compile_latex(row["latex"]) for row in CASES])
                for _, preview in parts:
                    self.assertGreater(len(archive.read(preview)), 100)

    def test_mathtext_document(self):
        with patch("academic_mathtype.document.shutil.which", return_value=None):
            self._document()

    @unittest.skipUnless(shutil.which("latex") and shutil.which("dvipng"), "TeX preview tools unavailable")
    def test_tex_document(self):
        self._document()
