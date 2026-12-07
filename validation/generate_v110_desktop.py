"""Generate an explicitly pending desktop acceptance packet for synthetic notation."""
import argparse
import csv
import json
from pathlib import Path

from academic_mathtype import __version__, build_docx
from generate_desktop import verify_document, CHECKS, PENDING

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    assert __version__ in {"1.1.0.dev0", "1.1.0"}
    source = HERE / "v110_notation.json"
    rows = json.loads(source.read_text(encoding="utf-8"))
    docx = args.output / "MathType-v110-notation.docx"
    build_docx(rows, docx, title="MathType 1.1 development: notation acceptance", per_page=4)
    verify_document(docx, rows)
    (args.output / source.name).write_bytes(source.read_bytes())
    with (args.output / "Windows-MathType-checklist.csv").open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(("id", "label", "inline", "latex", *CHECKS, "edit_made", "failure_notes"))
        for row in rows:
            writer.writerow((row["id"], row["label"], row["inline"], row["latex"],
                             *([PENDING] * len(CHECKS)), "", ""))
    (args.output / "README.txt").write_text(
        "Unpublished candidate. Check every equation in real Windows Word and MathType.\n"
        "Record Word/MathType versions, preview, mathematical expression, double-click activation,\n"
        "edit, save to Word and reopen. Confirm prime count, epsilon glyph, upright functions,\n"
        "percent sign, inline baseline and full expressions. No desktop result is pre-filled.\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
