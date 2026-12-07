# Changelog

## 1.1.0.dev0 — unreleased notation candidate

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
