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

    def test_hyperbolic_functions_are_upright(self):
        for name in ("cosh", "sinh", "tanh", "coth"):
            with self.subTest(function=name):
                self.assertEqual(compile_latex("\\" + name + " x"),
                                 compile_latex(r"\mathrm{" + name + "}x"))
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
