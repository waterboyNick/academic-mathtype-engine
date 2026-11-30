"""Validated command-line adapter; the frozen encoder is unchanged."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from . import __version__, build_docx, validate_docx


def load_cases(path):
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("Input must be a nonempty JSON array of equation objects")
    ids = set()
    for i, case in enumerate(cases, 1):
        if not isinstance(case, dict) or any(not isinstance(case.get(k), str) or not case[k].strip() for k in ("id", "label", "latex")):
            raise ValueError(f"Case {i}: id, label and latex must be nonempty strings")
        if case["id"] in ids:
            raise ValueError(f"Case {i}: duplicate id {case['id']}")
        ids.add(case["id"])
        if "inline" in case and not isinstance(case["inline"], bool):
            raise ValueError(f"Case {i}: inline must be a boolean")
    return cases


def main(argv=None):
    parser = argparse.ArgumentParser(prog="academic-mathtype")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="Build a MathType equation collection DOCX")
    build.add_argument("input", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--title", default="MathType equation collection")
    build.add_argument("--per-page", type=int, default=5)
    build.add_argument("--overwrite", action="store_true")
    check = sub.add_parser("validate", help="Check embedded objects and previews")
    check.add_argument("document", type=Path)
    check.add_argument("--expected", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            cases = load_cases(args.input)
            if args.per_page < 1 or args.output.suffix.lower() != ".docx":
                raise ValueError("Use a .docx output and a positive --per-page")
            if args.output.exists() and not args.overwrite:
                raise FileExistsError(f"Output already exists: {args.output}")
            with tempfile.TemporaryDirectory(dir=args.output.resolve().parent) as td:
                staged = Path(td) / "staged.docx"
                build_docx(cases, staged, title=args.title, per_page=args.per_page)
                validate_docx(staged, len(cases))
                staged.replace(args.output)
            print(f"Built and structurally validated {len(cases)} objects: {args.output}")
        else:
            if args.expected < 1:
                raise ValueError("--expected must be positive")
            validate_docx(args.document, args.expected)
            print(f"Structural validation passed: {args.document}")
        return 0
    except Exception as exc:
        print(f"Error: {type(exc).__name__}: {exc or 'validation failed'}", file=sys.stderr)
        return 1
