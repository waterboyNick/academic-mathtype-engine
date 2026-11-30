---
name: academic-mathtype
description: Create Word DOCX equation collections with editable MathType-compatible OLE objects from supported LaTeX, and check generated formula artifacts. Use when a user requests real MathType formulas in a scientific document.
---

# Academic MathType for ChatGPT

Use a Python-enabled execution environment and a reviewed academic-mathtype-engine source ZIP or installed wheel. If the engine or dependencies are missing and network access is unavailable, ask the user to attach them. Do not pretend the skill itself provides execution or connectivity.

Preserve the user's math and notation. Prepare UTF-8 JSON: a nonempty list of objects with unique id, label, latex, and optional inline boolean. Check the repository examples and supported LaTeX dialect. Run academic-mathtype build input.json equations.docx followed by academic-mathtype validate equations.docx --expected N (replace N with the exact count). The source checkout also supports python engine.py input.json equations.docx and engine.validate_docx. Use trusted TeX/dvipng if available; fallback previews have limited coverage.

If a formula fails, identify the equation and explain the unsupported syntax; do not silently fall back to OMML or an image-only equation. Keep the validated encoder and native assets unchanged. For full papers, use the document creation capability for scientific content and layout, and integrate the OLE objects only with a tested document builder. The standalone CLI creates an equation collection, not arbitrary manuscript conversion.

Check the final DOCX object count, OLE streams, preview relationships and zero OMML. Visually review rendered pages when feasible. Return the actual created file. Clearly distinguish cloud structural tests from user-reported Windows MathType open/edit/save tests. New constructs are not certified merely because a preview renders. Editing requires compatible activated desktop MathType. Consult the source repository's LICENSE_STATUS.md for redistribution constraints.
