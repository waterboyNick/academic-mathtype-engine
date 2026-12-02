# Academic MathType Engine

Generate a Word equation collection from LaTeX on Linux, macOS or Windows. Each equation has its own embedded `Equation.DSMT4` OLE object and associated PNG preview. The independent backend constructs both parts locally. Word and MathType are required on the editing workstation only.

This branch contains the **1.0.0.dev1 research build**. Windows Word/MathType editing of its new objects and public distribution rights are pending. The reported 100/100 desktop result applies to the frozen V11 writer. [中文](README.zh-CN.md) · [Verification](VALIDATION_REPORT.md) · [Licensing](LICENSE_STATUS.md)

## Install and generate

Use Python 3.10 or newer. From this branch in an authorized local checkout, install into a virtual environment. An owner-approved PyPI release would use the distribution name `academic-mathtype-engine`.

```sh
python -m pip install .
academic-mathtype doctor
academic-mathtype build examples/quickstart.json demo.docx
academic-mathtype validate demo.docx --expected 2
```

The equivalent Python program is self-contained.

```python
from academic_mathtype import build_docx, compile_latex, pack_ole, validate_docx

cases = [{"id": "q", "label": "Normalized response", "latex": r"\frac{x_i^2+1}{y_0}"},
         {"id": "r", "label": "Inline residual", "latex": "r=x-y", "inline": True}]
build_docx(cases, "equations.docx")
validate_docx("equations.docx", len(cases))
ole_bytes = pack_ole(compile_latex(cases[0]["latex"]))
```

The CLI accepts a UTF-8 JSON array with these same fields. Escape each LaTeX backslash as `\\` in JSON. IDs must be unique. Use `--title` and `--per-page` to lay out a collection. The CLI requires `--overwrite` to replace a file. The Python API validates the entire document before replacing the destination. Installed commands are also available through `python -m academic_mathtype`.

## Formula and preview support

The grammar covers Latin and selected Greek symbols, functions, scripts, fractions, square roots, accents, vector and font styles, fences, six matrix/cases environments, integrals, sums, products and lower limits. Use paired braces for compound operands, e.g. `\sum_{i=1}^{n}{a_i-b_i}`. Indexed roots, arbitrary macros and arbitrary TeX environments are outside this dialect. Limits include 700 tokens per expression, 12 × 12 per matrix and a bounded native body of 1 MiB.

Install TeX providing `latex`, `amsmath`, `amssymb` and `dvipng` for the full preview set. With these commands missing, Matplotlib mathtext can render simpler previews. An unavailable preview or unsupported expression aborts the build. Read the diagnostic for the equation ID. Run `doctor` to check the native round trip and whether the TeX commands are discoverable on PATH.

## Workstation-specific settings

The default backend runs immediately after installation. To test settings from a specific MathType installation, create a DOCX containing one simple MathType equation such as *x*. Supply a sample whose use is permitted under your applicable terms.

```sh
academic-mathtype init --sample sample.docx --profile office7
academic-mathtype doctor --profile office7
academic-mathtype build examples/quickstart.json local.docx --profile office7
academic-mathtype reset --profile office7
```

Initialization stores validated MTEF setup data in a local user profile. Each command accepts `--config-dir` when it uses profiles. Reinitializing a name replaces its settings. A missing, damaged or unsupported profile raises an error. Keep samples and settings on the authorized device. See [asset provenance](ASSET_PROVENANCE.md).

## Verification and contribution

The frozen tests verify eight files, 29 exact MTEF bodies and 100 historical OLE/native hashes. Use the new independent corpus for desktop acceptance. Its checklist records preview, activation, mathematical content, edit, save and reopen for each equation. A licensed compatible desktop Word and MathType installation is required. Exact versions verified for this branch will be recorded with the returned checklist. [Historical record](VALIDATION.md) · [Acceptance materials](validation/) · [Architecture](ARCHITECTURE.md)

```sh
python -m pip install ".[test]"
python -m unittest -v test_engine test_frozen test_document
python -m unittest discover -s tests -v
python -m unittest discover -s release -v
```

Submit changes on a branch with a minimal LaTeX input, its expected mathematical structure and a regression check. Keep private manuscripts, local profiles and third-party template binaries off the repository. Preserve the frozen manifest and tag. The package declares dependency ranges in `pyproject.toml`; `requirements.txt` records the historical reproduction versions. [Agent workflows](docs/SKILLS.md) · [Source provenance](SOURCE_PROVENANCE.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Publication gates](PYPI_RELEASE_READINESS.md)
