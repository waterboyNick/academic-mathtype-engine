---
name: academic-mathtype
description: Build and check Word equation collections with embedded MathType-compatible objects from supported LaTeX.
---

In a Python 3.10+ environment, install the release with `python -m pip install academic-mathtype-engine==1.0.0`. Check `academic-mathtype --version` and run `academic-mathtype doctor` before building the document.

Preserve each formula's exact LaTeX, stable ID, label and inline/display placement. Save a UTF-8 JSON array following examples/quickstart.json. Run `academic-mathtype build input.json equations.docx` followed by `academic-mathtype validate equations.docx --expected N` with the exact count. For repeated work in Python, use `build_docx` and `validate_docx` from `academic_mathtype`.

Generation starts directly from the input LaTeX. Use the locally installed TeX tools for matrix and cases previews. Report any failure with its equation ID and preserve the mathematical input.

Return the generated DOCX and its structural verification result. Record real desktop editing only when the six steps in validation/README.md have been performed. The maintainer reported successful Windows Word inspection of the reference document. Cite VALIDATION_REPORT.md for the exact scope. Follow LICENSE_STATUS.md for redistribution. Manuscript feature integration is documented in ARCHITECTURE.md.
