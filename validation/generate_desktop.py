"""Build a new desktop validation packet from the synthetic IND corpus."""
import argparse
import csv
import io
import json
import shutil
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import olefile

from academic_mathtype import build_docx, compile_latex, validate_docx

CORPUS = Path(__file__).with_name("independent.json")
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
OFFICE = "urn:schemas-microsoft-com:office:office"
PENDING = "PENDING_DESKTOP_VALIDATION"
CHECKS = ("preview", "open_in_mathtype", "expression", "edit", "save_to_word", "reopen")


def verify_document(path, rows):
    """Check that every relationship points to the expected compiled expression in order."""
    validate_docx(path, len(rows))
    with ZipFile(path) as archive:
        document = ET.fromstring(archive.read("word/document.xml"))
        relationships = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
        targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in relationships}
        objects = document.findall(f".//{{{OFFICE}}}OLEObject")
        if len(objects) != len(rows):
            raise ValueError(f"Expected {len(rows)} objects, found {len(objects)}")
        for obj, row in zip(objects, rows):
            target = targets[obj.attrib[f"{{{REL}}}id"]]
            with olefile.OleFileIO(io.BytesIO(archive.read(f"word/{target}")),
                                   raise_defects=olefile.DEFECT_INCORRECT) as ole:
                native = ole.openstream("Equation Native").read()
            if not native.endswith(compile_latex(row["latex"]) + bytes(2)):
                raise ValueError(f"{row['id']}: embedded formula differs from its input")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for a new packet")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    docx = args.output / "Independent-MathType-105.docx"
    sheet = args.output / "Windows-MathType-checklist.csv"
    source = args.output / CORPUS.name
    if any(path.exists() for path in (docx, sheet, source)):
        parser.error("Packet files already exist. Choose a fresh output directory to preserve test results.")
    rows = [row for row in json.loads(CORPUS.read_text(encoding="utf-8"))
            if row["status"] != "reject"]
    build_docx(rows, docx, title="Independent MathType desktop validation", per_page=4)
    verify_document(docx, rows)
    with sheet.open("x", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(("id", "label", "layout", "status", "latex", "inspect",
                         *CHECKS, "edit_made", "failure_notes"))
        for row in rows:
            writer.writerow((row["id"], row["label"], "inline" if row["inline"] else "display",
                             row["status"], row["latex"], row["inspect"],
                             *([PENDING] * len(CHECKS)), "", ""))
    shutil.copyfile(CORPUS, source)
    print(f"{docx}: {len(rows)} native objects and ordered MTEF bodies verified; {PENDING}")


if __name__ == "__main__":
    main()
