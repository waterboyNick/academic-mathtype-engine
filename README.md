# Academic MathType Engine

[简体中文](README.zh-CN.md) · [Validation record](VALIDATION.md) · [Agent skills](docs/SKILLS.md) · [Licensing status](LICENSE_STATUS.md)

Generate editable MathType-compatible equations in Microsoft Word directly from a supported LaTeX subset using Python. The generation machine does not need Word or MathType; editing the embedded objects requires a compatible, activated desktop MathType installation.

![Actual formula previews from the V11 benchmark](docs/benchmark-preview.png)

*Actual PNG previews extracted from equations 015, 043 and 083 of the frozen V11 benchmark, scaled for illustration. Each corresponding DOCX equation also contains a native editable OLE payload.*

**Try the actual output:** [Download the 100-equation benchmark](regression_assets/MathType_7_V11_Benchmark_100.docx). Open it in desktop Word with MathType and double-click an equation.

## Quick start

Python 3.10+ is required. A full TeX distribution providing `latex`, `dvipng`, `amsmath`, and `amssymb` is recommended for complex previews. Matplotlib mathtext is a narrower fallback. Build locally from the reviewed repository; no PyPI release is claimed.

```sh
git clone https://github.com/waterboyNick/academic-mathtype-engine.git
cd academic-mathtype-engine
python -m pip install .
academic-mathtype build examples/quickstart.json demo.docx
academic-mathtype validate demo.docx --expected 2
```

Windows users can also invoke `python -m academic_mathtype`. Use a virtual environment if needed.

### Input format

```json
[
  {"id":"eq1","label":"Quadratic fraction","latex":"\\frac{x_i^2+1}{y_0}"},
  {"id":"eq2","label":"Inline variable","latex":"x+1","inline":true}
]
```

Unique IDs identify equations; `inline` defaults to false. The CLI refuses to overwrite an existing output unless `--overwrite` is supplied.

### Python API

```python
from academic_mathtype import build_docx, compile_latex, pack_ole, validate_docx

cases = [{"id": "eq1", "label": "Fraction", "latex": r"\frac{x_i^2+1}{y_0}"}]
build_docx(cases, "equations.docx")
validate_docx("equations.docx", 1)
payload = pack_ole(compile_latex(cases[0]["latex"]))
```

The current high-level builder creates an equation collection. Integrating equations into arbitrary existing manuscripts, paper layout, citation management and automatic equation references are separate layers; this repository does not claim to implement them.

## Architecture

```text
LaTeX subset -> parser/AST -> MTEF 5 -> CFB/OLE -> DOCX
                     + independent PNG preview and XML relationships
```

Unsupported syntax raises an error rather than falling back to OMML or image-only equations. Supported families include selected Greek and mathematical symbols, scripts, fractions, square roots, matrices and cases, fences, sums/products/integrals/limits, functions, bold/upright styles and accents.

Limits: 700 tokens per formula, 12 x 12 matrix dimensions, and an Equation Native stream smaller than 4096 bytes. Indexed roots, arbitrary macros and many TeX environments are unsupported. Explicitly brace complex operator operands. A renderable preview alone does not establish editable-payload correctness.

## Validation

| Test | Evidence |
| --- | --- |
| V10 desktop | 13/13, maintainer-reported |
| V11 desktop | 100/100 (77 display, 23 inline), maintainer-reported |
| Golden LaTeX -> MTEF | 29 exact reproducible input/body pairs |
| V11 frozen artifact | 100 original OLE/Equation Native hashes |
| V12 paper sample | Formula portion accepted by maintainer |

Run the reproducible checks:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_engine test_frozen test_document
python engine.py cases.json full-demo.docx
```

GitHub Actions runs portable regression and generation checks plus a TeX-backed packaging job. No hosted runner is claimed to have licensed desktop MathType. The full original 100-item LaTeX source list is not available in the frozen archive; the 100 original binary fixtures are preserved, and 29 source/body pairs are reproducible.

## Agent integration

- Codex: copy [.agents/skills/academic-mathtype](.agents/skills/academic-mathtype) into your project's or user's skills directory.
- ChatGPT: use [the portable skill](skills/chatgpt/academic-mathtype) in eligible skill-enabled workspaces, or attach its instructions and reviewed source/wheel in a Python-enabled chat.

See [installation and limitations](docs/SKILLS.md).

## Development and distribution

Keep `v1.0.0-rc1` immutable. `FROZEN_SHA256.json` protects the original eight source/fixture files. Extend the engine only on a separate branch with new tests and desktop verification.

```sh
python -m pip install build twine
python -m build
python -m twine check dist/*
```

The Python distribution name is `academic-mathtype-engine` and import name is `academic_mathtype`. Build metadata uses the PEP 440 version `1.0.0rc1`. Building a local distribution does not publish it. See [licensing status](LICENSE_STATUS.md) and [third-party notices](THIRD_PARTY_NOTICES.md): no blanket redistribution license has yet been verified; public PyPI publication remains gated. The original user sample is excluded. MathType and Word are third-party products; this is an independent interoperability project.

See [CHANGELOG.md](CHANGELOG.md) for maintenance history.
