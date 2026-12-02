"""Compare the new independently numbered inputs against the controlled frozen oracle."""
import json
from pathlib import Path
import unittest

from academic_mathtype import UnsupportedFormula, compile_latex
from engine import compile_latex as frozen_compile

CORPUS = Path(__file__).resolve().parents[1] / "validation" / "independent.json"


class IndependentCorpusTests(unittest.TestCase):
    def test_expression_compatibility(self):
        cases = json.loads(CORPUS.read_text(encoding="utf-8"))
        self.assertEqual(len({row["id"] for row in cases}), len(cases))
        self.assertEqual(len({row["latex"] for row in cases}), len(cases))
        positive = [row for row in cases if row["status"] != "reject"]
        self.assertGreaterEqual(len(positive), 100)
        self.assertEqual({row["status"] for row in positive}, {"supported", "boundary", "exploratory"})
        self.assertEqual({row["inline"] for row in positive}, {True, False})
        for row in cases:
            with self.subTest(id=row["id"], latex=row["latex"]):
                if row["status"] == "reject":
                    with self.assertRaises(UnsupportedFormula):
                        compile_latex(row["latex"])
                else:
                    self.assertEqual(compile_latex(row["latex"]), frozen_compile(row["latex"]))


if __name__ == "__main__":
    unittest.main()
