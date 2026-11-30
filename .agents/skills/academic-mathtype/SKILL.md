---
name: academic-mathtype
description: Generate or validate editable MathType-compatible equation collections in Word DOCX from supported LaTeX, or integrate the frozen OLE equation engine into a scientific document workflow. Use when a user explicitly requires MathType rather than OMML or image-only equations.
---

# Academic MathType equation workflow

1. Locate the reviewed academic-mathtype-engine checkout or installed wheel. Use a pinned reviewed commit; do not alter engine.py, frozen assets or the v1.0.0-rc1 tag. If absent, ask for the repository or local package. Install only in an authorized execution environment.
2. Preserve mathematical content. Extract equations with stable IDs, exact LaTeX and inline/display roles. Keep user notation and definitions consistent. Write UTF-8 JSON with a nonempty array of objects containing id, label, latex and optional inline boolean. See examples/quickstart.json in the repository.
3. Run the installed CLI: academic-mathtype build input.json equations.docx, then academic-mathtype validate equations.docx --expected N. Alternatively use python engine.py input.json equations.docx from the repository and engine.validate_docx. N is the exact equation count. For full preview coverage install trusted latex, dvipng, amsmath and amssymb; the fallback renderer has a narrower dialect.
4. Report unsupported syntax with its equation ID; ask for a semantically equivalent supported expression or extend on a separate branch with tests. Never silently drop symbols, replace formulas with images alone, or substitute OMML.
5. For a complete manuscript, prepare the scientific writing and layout separately. The current CLI generates an equation collection; it does not insert formulas into arbitrary existing documents. Integrators can use compile_latex, pack_ole and the frozen builder as reference. Preserve OLE/PNG relationships and validate the final document.
6. Inspect previews and validate counts, payloads, ProgID, unique object IDs, and zero OMML. Report structural validation separately from desktop MathType editing. A licensed compatible desktop installation is required to edit; for new mathematical combinations ask for actual open/edit/save verification.

For maintenance run python -m unittest -v test_engine test_frozen test_document and preserve the 29 golden inputs and 100 frozen binary objects. Follow licensing and distribution limits in LICENSE_STATUS.md.
