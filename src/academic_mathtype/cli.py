"""Command-line interface for independent equation generation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from . import __version__
from .document import build_docx, validate_docx
from .formula import compile_latex
from .native import pack_ole, read_body


def _commands():
    parser = argparse.ArgumentParser(prog="academic-mathtype")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Generate an equation collection")
    build.add_argument("input", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--title", default="MathType equation collection")
    build.add_argument("--per-page", type=int, default=5)
    build.add_argument("--overwrite", action="store_true")
    build.add_argument("--allow-equivalent", action="store_true",
                       help="Explicitly allow bold 1 and short double-arrow equivalents")
    build.add_argument("--alignment", choices=("auto","relational"), default="auto",
                       help="Center independent rows; relational retains every explicit anchor")
    build.add_argument("--legacy", action="store_true", help="Reproduce the historical 1.1.0 dialect")

    check = sub.add_parser("validate", help="Validate embedded equation objects and previews")
    check.add_argument("document", type=Path)
    check.add_argument("--expected", type=int, required=True)

    sub.add_parser("doctor", help="Check native records and preview tools")
    return parser


def _build(args):
    if args.output.suffix.lower() != ".docx" or args.per_page < 1:
        raise ValueError("Use a .docx output and a positive --per-page")
    if not args.overwrite and args.output.exists():
        raise FileExistsError(f"Output already exists: {args.output}")
    with args.input.open("rb") as stream:
        data = stream.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        raise ValueError("Equation collection JSON exceeds 2 MiB")
    cases = json.loads(data.decode("utf-8-sig"))
    options = dict(title=args.title, per_page=args.per_page,
                   profile="legacy" if args.legacy else "oe", allow_equivalent=args.allow_equivalent, alignment=args.alignment)
    if args.overwrite:
        build_docx(cases, args.output, **options)
    else:
        # Link a complete file into place. An intervening concurrent creator wins.
        with tempfile.TemporaryDirectory(dir=args.output.resolve().parent) as directory:
            staged = Path(directory) / "equations.docx"
            build_docx(cases, staged, **options)
            os.link(staged, args.output)
    print(f"Built and structurally validated {len(cases)} objects: {args.output}")


def main(argv=None):
    args = _commands().parse_args(argv)
    try:
        if args.command == "build":
            _build(args)
        elif args.command == "validate":
            if args.expected < 1:
                raise ValueError("--expected must be positive")
            validate_docx(args.document, args.expected)
            print(f"Structural validation passed: {args.document}")
        elif args.command == "doctor":
            body = compile_latex(r"\mathcal{K}+\frac{x_i}{2}")
            if read_body(pack_ole(body)) != body:
                raise ValueError("Native equation self-test failed")
            print(json.dumps({
                "version": __version__, "backend": "independent", "font_profile": "standard-MathType-7",
                "native_round_trip": "passed", "latex": shutil.which("latex"),
                "dvipng": shutil.which("dvipng"), "xelatex": shutil.which("xelatex"),
                "pdftoppm": shutil.which("pdftoppm"),
            }, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"Error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
