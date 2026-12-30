import json
from pathlib import Path
import unittest

from academic_mathtype.formula import UnsupportedFormula, compile_latex


class FormulaTests(unittest.TestCase):
    def test_frozen_body_oracle(self):
        path = Path(__file__).resolve().parents[1] / "regression.json"
        records = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(records), 29)
        for row in records:
            with self.subTest(version=row["version"], case=row["case"]):
                self.assertEqual(compile_latex(row["latex"], profile="legacy").hex(), row["body_hex"])

    def test_math_symbol_and_legacy_glyph_agree(self):
        for command, literal, record in (
                (r"\phi", "ϕ", "020484d5036a"), (r"\varphi", "φ", "020484c60366"),
                (r"\cdot", "⋅", "020486c522d7"), (r"\parallel", "∥", "02008b2522"),
                (r"\|", "‖", "0200861620")):
            with self.subTest(command=command):
                self.assertEqual(compile_latex(command), bytes.fromhex(record))
                self.assertEqual(compile_latex(command), compile_latex(literal))

    def test_input_bounds(self):
        for source in ["{" * 100 + "a" + "}" * 100, "x" * 701, " " * 17000, "x\0y"]:
            with self.subTest(source=source[:15]), self.assertRaises(UnsupportedFormula):
                compile_latex(source)
        self.assertTrue(compile_latex("x" * 700))

    def test_invalid_source(self):
        for source in [r"\input{x}", r"\sqrt[3]{x}", r"x_2_1", r"\sum_i", "x^^41",
                       r"\frac{x}", r"\begin{matrix}x&y\\z\end{matrix}", "x%comment"]:
            with self.subTest(source=source), self.assertRaises(UnsupportedFormula):
                compile_latex(source)
