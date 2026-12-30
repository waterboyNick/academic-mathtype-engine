"""Compare the new independently numbered inputs against the controlled frozen oracle."""
import json
from pathlib import Path
import unittest

from academic_mathtype import UnsupportedFormula, compile_latex
from engine import compile_latex as frozen_compile

CORPUS = Path(__file__).resolve().parents[1] / "validation" / "independent.json"


# Each exception identifies the exact old and corrected MTEF CHAR records.
# The corpus and the frozen oracle remain unmodified.
VARPHI = (bytes.fromhex("02 04 84 d5 03 6a"), bytes.fromhex("02 04 84 c6 03 66"))
CDOT = (bytes.fromhex("02 04 86 b7 00 d7"), bytes.fromhex("02 04 86 c5 22 d7"))
CORRECTIONS = {"IND-009": VARPHI, "IND-012": CDOT, "IND-059": CDOT}


class IndependentCorpusTests(unittest.TestCase):
    def test_expression_compatibility(self):
        cases = json.loads(CORPUS.read_text(encoding="utf-8"))
        self.assertEqual(len({row["id"] for row in cases}), len(cases))
        self.assertEqual(len({row["latex"] for row in cases}), len(cases))
        positive = [row for row in cases if row["status"] != "reject"]
        self.assertGreaterEqual(len(positive), 100)
        self.assertEqual({row["status"] for row in positive}, {"supported", "boundary", "exploratory"})
        self.assertEqual({row["inline"] for row in positive}, {True, False})
        corrected = set()
        for row in cases:
            with self.subTest(id=row["id"], latex=row["latex"]):
                if row["status"] == "reject":
                    with self.assertRaises(UnsupportedFormula):
                        compile_latex(row["latex"], profile="legacy")
                else:
                    expected = frozen_compile(row["latex"])
                    if row["id"] in CORRECTIONS:
                        old, new = CORRECTIONS[row["id"]]
                        self.assertEqual(expected.count(old), 1)
                        expected = expected.replace(old, new, 1)
                        corrected.add(row["id"])
                    self.assertEqual(compile_latex(row["latex"], profile="legacy"), expected)
        self.assertEqual(corrected, set(CORRECTIONS))


if __name__ == "__main__":
    unittest.main()
