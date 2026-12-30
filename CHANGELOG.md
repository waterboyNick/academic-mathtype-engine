# Changelog

## 1.1.1rc3 — centered equation-group layout

- Default independently defined rows to a native centered PILE; preserve explicit relational anchors within contiguous derivation continuations. Mixed groups nest the derivation PILE inside a centered PILE.
- Generate the display preview from the same layout plan; support explicit gathered rows and an opt-in `alignment="relational"` override in Python, JSON and CLI.
- Keep the OE font profile, 1.1.0 legacy bytes, native templates and math semantics unchanged. Add independent decoding and layout mutations plus synthetic preview regression.
- Private manuscript regression: 486/486 semantic checks; 19 layout updates, 467 native objects and previews byte-identical. No private source content is committed. Windows Word/MathType desktop acceptance and registry publication remain pending.

## 1.1.1rc2 — native structural regression candidate

- Correct simultaneous script templates to two slots, lower then upper, with no extra leading null slot; propagate SUB2 and restore the enclosing size in nested scripts.
- Preserve explicit TeX alignment cells as native relational PILE rows with zero-width MTCode EF00 / fnMARKER anchors.
- Use direct native operator signs, separate upper/lower variation flags, and native tmLIM for min/max/lim. Preserve function-start flags.
- Route all standard notation through the corrected canonical writer; historical 1.1.0 bytes remain available explicitly.
- Add independent OLE semantic decoding, synthetic structural/mutation tests and verification of the existing public corpus. New desktop round-trip and PyPI publication remain pending.

## 1.1.1rc1 — integrated native-font candidate

- Make explicit standard MathType 7 font and style assignments the default for the existing Python and CLI interfaces.
- Encode script capitals A–Z with native MTCode and Euclid Math One font positions; define Euclid Math Two only when needed. Add native large union/intersection templates, set-difference and strict subset symbols, ellipsis, script ell, condition bar, and verified explicit spaces.
- Support single-letter accents, prime embellishments, bold digits, binomial coefficients, relation-aligned rows, upright operators, and bounded literal CJK text.
- Preserve the previous dialect and font defaults through the historical `profile="legacy"` / `--legacy` option. Unverified glyph equivalents remain opt-in.
- Extend record validation and independent previews, including XeLaTeX/Poppler for CJK. No private manuscripts, installed font binaries or separate compatibility module are included.
- Source candidate only. Windows Word/MathType open-edit-save-reopen acceptance for the new output and protected package publication remain pending.

## 1.1.0

- Add explicit `\prime` superscripts and `\cosh`, `\sinh`, `\tanh`, `\coth`.
- Support `\varepsilon` using the existing epsilon code and escaped `\%` without permitting TeX comments.
- Correct standalone U+2225 parallel glyph mapping to Extra Math face 11 based on the maintainer-reported native-editor A/C comparison; retain other bars and fences.
- Keep the frozen writer, 1.0.0 tag, and release approval unchanged; require new desktop acceptance before publication.

## 1.0.0

- Ship the independent generator with build, validate and doctor. Keep sample-derived settings outside the release.
- Bind the maintainer’s Windows Word report to the delivered document and compare all its OPC parts with the candidate output.
- Scope owner approval and package inspection to the exact distribution payload.

## 1.0.0.dev1 — independent writer research branch

- Generate the MTEF header, CFB storage and Word object markup from format fields. The installed package excludes the frozen engine, extracted templates and historical regression documents.
- Add explicit local profile import, validation, selection and reset. Preserve the four Python entry points and the build/validate CLI.
- Add independent CFB checks, an original 105-equation desktop packet and bounded validation of incoming DOCX files. Add separate package-content, source-rights and desktop release gates.
- Windows Word/MathType editing of newly generated objects and owner licensing approval remain pending.

## 1.0.0rc1 — maintenance and distribution tooling

- Preserve the original v1.0.0-rc1 tag and all eight frozen source/fixture files.
- Add an installable Python package, command line interface, portable DOCX smoke tests and bilingual documentation.
- Retain the 100-equation desktop-validation artifact and 29 reproducible golden LaTeX/MTEF pairs.
- Add agent workflow instructions; document dependency, source, asset and release constraints.
- Public registry release remains gated by the licensing/provenance audit.

## v1.0.0-rc1 — original frozen baseline

The V11 encoder was frozen after the maintainer reported 100/100 desktop checks passed. See VALIDATION.md.
