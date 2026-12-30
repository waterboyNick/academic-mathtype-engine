# 1.1.1rc1 native defaults

The existing public entry points compile and package fully editable embedded
Equation.DSMT4 objects. No extra module, profile import, binary template, or
private manuscript is needed for the standard defaults.

## Native representation

- The explicit font definitions use Times New Roman (text, variables, numbers,
  functions), Symbol (Greek and symbols), MT Extra (special math), Courier New
  (monospaced text), and SimSun (literal CJK text). Euclid Math One and Two are
  defined on demand for their native glyph records. These are conventional
  MathType font names; the package does not redistribute third-party fonts.
- Script capitals have individual native MTCode and font-position mappings.
  Native templates retain the lower/upper limits of large unions/intersections.
- Spaces supported exactly: escaped space, `\,`, `\quad`, `\qquad`.
  The precise native mappings of `\;`, `\!`, and `\enspace` are unverified;
  the default refuses them rather than discarding the spacing.
- Added restricted support for `\setminus`, `\subsetneq`, `\varnothing`,
  `\ldots`, `\ell`, `\mid`, `\Pr`, single-letter underline and accents,
  prime notation, bold digits, `\binom`, two-column `aligned`,
  `\operatorname{...}` (alphanumeric), and `\text{...}` (bounded
  alphanumeric/CJK without whitespace). The writer remains a bounded
  mathematical dialect, not a general TeX interpreter.
- Exact unsupported glyphs are rejected by default. Only with
  `allow_equivalent=True` are `\mathbb{1}` and `\Longleftrightarrow`
  represented as the standard bold digit one and short double arrow.
- Legacy reproduction retains `profile="legacy"` for compilation/building and
  `oe_profile=False` for OLE packing; CLI `--legacy` selects both. The
  original frozen oracle and approval files are unchanged.

## Validation

`tests/test_native_defaults.py` uses independently stated alphabet code points,
synthetic formulas, exact native streams and the original public regression corpus.
It checks the default APIs, all 26 capitals, the font definitions, explicit space
records, strict glyph rejection, opt-in equivalences, legacy compatibility,
round-trip extraction and DOCX relations. CI also tests CJK/complex previews
with a functioning XeLaTeX installation and a CJK serif font and compares
legacy parts with the official 1.0.0 wheel.

Native records and previews are independently generated; structural validation
does not establish actual desktop editing behavior. A Windows Word/MathType
open, edit, save and reopen test of the new objects is still pending. The source
candidate is not approved for registry publication. Users need a normally
installed compatible MathType desktop editor and its supplied fonts.
