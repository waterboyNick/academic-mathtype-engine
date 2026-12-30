# 1.1.1rc3 native defaults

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

## Structural correction in rc2

- A simultaneous subscript/superscript is a tmSUBSUP template (29) with two LINE
  slots, lower then upper. The old extra null slot was invalid. Subsequent
  scripts propagate sub-subscript size and restore the enclosing size.
- Two-cell TeX aligned rows retain their source anchor. Each row uses a native
  relational PILE, with an invisible MTCode EF00 / fnMARKER 23 alignment mark.
  It does not rely on the first relation in the row (which may be a relation in
  a preceding expression or absent from a continuation line).
- Native big-operator templates use a direct CHAR sign with explicit
  lower/upper limits. Native tmLIM (23) stores the base function LINE, then
  the lower/upper limits; function starts carry the CHAR function flag.
- The canonical compiler no longer routes ordinary expressions into the
  historical writer. Explicit legacy reproduction remains unchanged.
- Evidence: WIRIS MTEF 5 record/template reference and independently inspected
  MathType 7 native objects; the alignment marker mapping is independently
  documented in the [transpect MathType decoder](https://github.com/transpect/mathtype-extension/blob/c1f788c7857802193220d370894ae52a2ce40d6c/xsl/transform/char.xsl).
  The private source documents are not committed.

## Equation-group layout (rc3)

The default `alignment="auto"` applies to the existing APIs and CLI. A two-cell
`aligned` row with its own nonempty left-hand side starts an independent
expression; subsequent rows with a visibly empty left cell are continuation
lines of that expression. Each independent row (or continuation group) is
centered as a native horizontal-center PILE. The continuation group retains
its original relational PILE (including explicit zero-width anchor records).
For a mixed group the relational PILE is nested in the centered PILE; all
rows remain in one editable OLE object. Matrix and cases cells are unchanged.
An explicit `gathered` environment is also accepted.

For exceptional author-directed alignment, use
`compile_latex(tex, alignment="relational")` or pass
`alignment="relational"` to `build_docx`, as a per-case JSON field, or
`--alignment relational` in the CLI. This retains all original anchors.
The automatic rule is structural and does not infer equivalence of
different left-hand expressions. Public `layout_tex` generates matching
preview TeX by editing only the parser-identified environment/anchor
delimiters; nested matrices and cases are preserved. It is intended for
preview generation, while compilation receives the original source.

## Validation

`tests/test_native_defaults.py` uses independently stated alphabet code points,
synthetic formulas, exact native streams and the original public regression corpus.
It checks the default APIs, all 26 capitals, the font definitions, explicit space
records, strict glyph rejection, opt-in equivalences, legacy compatibility,
round-trip extraction and DOCX relations. CI also tests CJK/complex previews
with a functioning XeLaTeX installation and a CJK serif font and compares
legacy parts with the official 1.0.0 wheel.

The independent test-side decoder in `validation/semantic_audit.py` cross-reads
OLE using olefile, parses actual MTEF records, and compares their full
semantic tree against the source grammar, including characters/font positions,
script and limit slots, nesting sizes, and the explicit alignment marker in
each relational row, and centered PILE grouping with an independently defined oracle. Mutation tests reject the old extra script slot, wrong limit contents,
lost or moved anchors, incorrect nested sizes and dropped characters. This is
a restricted decoder for the supported grammar, not a general MathType parser.
It runs automatically against synthetic structures and the public regression
corpus; a private 486-equation manuscript was also independently checked,
486/486 objects passing the corrected semantic audit, with 19 layout changes (18 centered, one mixed) and 467 untouched native objects. The associated preview and geometry checks preserved all non-equation document parts. No manuscript content
or proprietary font files are distributed.

Native records and previews are independently generated; structural validation
does not establish actual desktop editing behavior. A Windows Word/MathType
open, edit, save and reopen test of the new objects is still pending. The source
candidate is not approved for registry publication. Users need a normally
installed compatible MathType desktop editor and its supplied fonts.
