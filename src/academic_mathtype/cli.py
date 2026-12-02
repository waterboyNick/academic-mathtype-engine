"""Command-line interface for independent generation and named local profiles."""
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
from .profiles import init_profile, load_profile, profile_info, reset_profile


def _options(command, *, default=None, required=False):
    command.add_argument("--profile", default=default, required=required, metavar="NAME")
    command.add_argument("--config-dir", type=Path, help="Override the local profile directory")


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
    _options(build)

    check = sub.add_parser("validate", help="Validate embedded equation objects and previews")
    check.add_argument("document", type=Path)
    check.add_argument("--expected", type=int, required=True)

    init = sub.add_parser("init", help="Import local settings from a single equation DOCX")
    init.add_argument("--sample", required=True, type=Path)
    _options(init, default="default")
    _options(sub.add_parser("doctor", help="Check the selected backend and preview tools"))
    _options(sub.add_parser("reset", help="Remove a named local profile"), required=True)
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
    profile = load_profile(args.profile, config_dir=args.config_dir) if args.profile else None
    options = dict(title=args.title, per_page=args.per_page, profile=profile)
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
            profile = load_profile(args.profile, config_dir=args.config_dir) if args.profile else None
            body = compile_latex(r"\frac{x_i}{2}")
            if read_body(pack_ole(body, profile=profile)) != body:
                raise ValueError("Native equation self-test failed")
            print(json.dumps({
                "version": __version__, "backend": "local-profile" if profile else "independent",
                "profile": profile_info(args.profile, config_dir=args.config_dir) if profile else None,
                "native_round_trip": "passed", "latex": shutil.which("latex"),
                "dvipng": shutil.which("dvipng"), "desktop": "PENDING_DESKTOP_VALIDATION",
            }, ensure_ascii=False, indent=2))
        elif args.command == "init":
            init_profile(args.sample, args.profile, config_dir=args.config_dir)
            print(f"Initialized local profile {args.profile}")
        else:
            reset_profile(args.profile, config_dir=args.config_dir)
            print(f"Removed local profile {args.profile}")
        return 0
    except Exception as exc:
        print(f"Error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
