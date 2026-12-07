# Notation extension — 1.1.0

This records the 1.1.0 release source and the prior tested development candidate; public installation requires a successful protected PyPI deployment. It addresses common grammar gaps
found in real report integration without changing the published 1.0.0 wheel,
frozen root encoder, native container format or approved release manifest.

| Input | Representation |
| --- | --- |
| `\prime` inside explicit superscripts | U+2032, Symbol glyph 0xA2; repeated primes remain separate CHAR records |
| `\cosh`, `\sinh`, `\tanh`, `\coth` | upright function-name CHARs, identical to the existing explicit upright spelling |
| `\varepsilon` | U+03B5, existing lower-Greek epsilon encoding |
| `\%` | upright U+0025 punctuation CHAR, escaped percent in the preview |

The old epsilon already used U+03B5. The variant is a documented compatibility
alias in the native body, not a claim that both TeX glyph variants have distinct
native codes. Existing literal epsilon preview mapping is preserved; the new
explicit variant is rendered as authored. New native character choices still
need desktop visual and edit validation. The prime glyph mapping is supported
by the [Adobe Symbol encoding table](https://sources.debian.org/src/xfonts-encodings/1%3A1.0.4-2.2/adobe-symbol.enc);
font positions and MTCode are separate fields (see [Wiris font knowledge](https://docs.wiris.com/reference/font-knowledge)).

Raw percent remains rejected, so comments cannot truncate the preview.
Only the explicit escaped percent token is emitted. Unlisted commands,
arbitrary TeX environments, duplicate script slots and unsafe TeX specials
remain rejected. Apostrophe shorthand is outside this narrow extension;
use an explicit superscript. Indexed radicals and other unsupported
constructs are out of scope.

## Native parallel-glyph correction

The maintainer reported that a four-case desktop comparison displayed the
old standalone parallel CHAR (A, hex 02 00 86 25 22) as a missing glyph in
MathType, while the otherwise identical Extra Math CHAR (C, hex
02 00 8B 25 22) displayed correctly and looked the same in the Word
preview. This is direct maintainer-reported display evidence for the
specific face change, not an independently observed edit/save/reopen test.
Two manually inserted samples contained two upright U+007C records rather
than a native single U+2225 record and did not establish a single-character
mapping. No private document or screenshot is included.

The serializer now emits face 11 for standalone U+2225 (both `\parallel` and
literal Unicode), retaining its MTCode and existing preview syntax.
The distinct standalone U+2016 (`\|`), ordinary bars, and template
double-bar fence marks are unchanged; they require separate desktop
evidence before any change. Tests assert exact before/after bytes and
regression invariants for these unaffected representations. The maintainer
selected C for the engine. Frozen 1.0.0 artifacts and approval remain
unchanged; existing Word objects are not updated automatically.

## Verification

- Synthetic corpus: 17 expressions (14 notation cases plus 3 parallel cases), no user manuscripts, no private data.
- Tests pin the new CHAR/upper-slot records, upright operator spelling,
  rejection behavior, CFB/MTEF round trip, TeX and Mathtext document builds.
- Existing frozen eight-file/29-body/100-object and 105-input checks remain.
  CI also regenerates the 105-input acceptance document with the exact official
  PyPI wheel and candidate on the same machine and compares every OPC part.
- CI packages the unpublished wheel and sdist, checks archive contents against
  exact source bytes, and smoke-installs the wheel. The old approval must reject
  changed source hashes. No approval or publication workflow is bypassed.
- The candidate artifact contains a synthetic Word packet and CSV checklist
  for desktop editing. Entries are all pending, not simulated passes.

A 1.0.0 pinned downstream adapter is not upgraded implicitly. Validate the
candidate in an isolated environment with an explicitly selected candidate
version, and keep scientific source inputs unchanged. The source owner must
review the candidate, record desktop acceptance and separately approve the
exact release payload before a public version is released.

## Final source and maintainer evidence

On 2026-12-07 the maintainer reported completing the original 14-case acceptance, selected C because A showed a missing glyph and C displayed normally, and requested the formal updated version. The first 14 OLE/PNG pairs match the subsequent 17-case CI packet byte-for-byte, and the 15th OLE equals the actual C probe. The preceding candidate CI passed all seven jobs and reproduced the 227 historical OPC parts. Exact hashes and scope are retained in `release/APPROVAL_1_1_0.json`. The final runtime differs from the tested candidate only in the version string. Final release CI rebuilds and checks these exact objects from its installed wheel. Individual desktop edit/save/reopen observations and software versions were not separately reported; no checklist entries are fabricated. The PyPI workflow still requires manual dispatch and a protected human deployment review. Existing 1.0.0 approvals remain unchanged.
