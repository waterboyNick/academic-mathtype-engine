# PyPI release review — 2026-12-02

## Decision

**BLOCKED — no public registry upload authorised by this review.**
This is a preliminary source and distribution audit, not a legal opinion. The
frozen v1.0.0-rc1 tag, engine and existing desktop evidence remain unchanged.
No license is assigned on behalf of the owner or other rightsholders.

## Evidence and open items

| Item | Evidence reviewed | Required closure |
| --- | --- | --- |
| Original implementation | `engine.py`, package adapters, V11 validation and freeze manifest | Confirm ownership and license of every distributed file; secure any contributor permissions |
| docx-equation | [current upstream](https://github.com/npofsi/docx-equation) states AGPL-3.0-only; [PyPI metadata](https://pypi.org/project/docx-equation/) observed 2026-12-02 for release dated June 12, 2026 states MIT | Identify exact revision used and applicable license then; determine any retained protected expression and notices. The difference is not permission to use current AGPL code under MIT |
| latextomathtype | [current repository](https://github.com/loveTimish/latextomathtype) does not display a root license; engine credits MTEF record conventions | Recover the reference revision; compare source-level implementation, distinguish protocol-defined values from expression; obtain written permission or independently replace any uncleared code. Public view/fork rights alone are not a general redistribution license |
| Native OLE | `assets/native_shell.bin` came from a MathType-derived sample; `engine.py` preserves other streams and the sample MTEF prefix | Establish permission for the exact file and derived outputs, not merely possession of a licensed desktop application |
| Word XML | `assets/object.xml` extracted from the sample, includes VML and OLE relationship structure | Establish permission or independently generate a compatible minimal XML object and revalidate |
| Distribution | `pyproject.toml` and `MANIFEST.in` explicitly include both assets; regression document excluded from sdist | Inspect exact wheel and sdist inventories; exclude any unapproved assets, examples, fixtures and unrelated data. Existing public Git history and benchmark downloads warrant separate review |
| Dependencies | python-docx, lxml, Pillow, matplotlib installed as dependencies, TeX separate | Verify licenses of the actual resolved distributions, document notices, avoid vendoring fonts, TeX or proprietary executable code |

WIRIS [official EULA page](https://docs.wiris.com/mathtype-eula/mathtype-for-office-tools-end-user-license-agreement)
links to the 2026 agreement. Sections 1 and 2.3 define and restrict distribution
and reverse engineering of its executable software. They do not by themselves
resolve the specific rights in generated equation document data. Seek written
clarification rather than treating all data as either automatically proprietary
or automatically redistributable. The current [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
also distinguishes public visibility from an open-source license.

Source reading establishes the current Python parser/encoder and CFB template
dependency; the original V1–V9 development records and exact upstream reference
commits were not available for a complete code-origin determination. In
particular a language change alone is not proof of independent implementation.

## Two release paths

1. **Keep the validated implementation.** Obtain the relevant written permissions,
   identify the original source revisions, choose compatible licensing, retain
   notices, and review the exact binary and XML assets. No new encoding behavior.
2. **If the permissions are unavailable**, design an independently implemented
   or user-supplied local template path, with a source-only distribution. This
   requires a separately validated change: the frozen engine eagerly reads the
   shell at import, relies on the 229-byte prefix and specific mini-stream layout,
   and reads object XML during document generation. Simply removing the two files
   from a wheel makes it unusable. Do not publish that broken wheel, ship the old
   files through a different download channel, or claim a clean-room rewrite
   before source and desktop verification. Keep the old baseline private/local as
   appropriate. The current PR does not implement this alternative.

For an open-source license, AGPL-3.0-only is a possible candidate if compatible
AGPL-covered code was used; MIT may be possible only if the relevant code and
all distribution obligations permit it. The owner must make the selection
after the source review. A general license on original code cannot clear
unlicensed third-party material.

## Release engineering

`release/APPROVAL.json` starts with seven PENDING rights categories and no
approved source files. `release/check_release.py rights` fails before building
or uploading a distribution. After real review, record evidence identifiers,
reviewer and date, chosen SPDX expression, exact approved file SHA-256 values,
and update the actual license text and package metadata. Retain sensitive
correspondence privately; reference it rather than publishing it.

The review record is a technical release gate, not a substitute for permission
or independent legal review. Do not flip flags just to make CI green.

Run tests:

```sh
python -m unittest discover -s release -v
python release/check_release.py rights
```

The second command must currently exit nonzero. For local authorised inspection
only, the existing build can be inspected with `python release/check_release.py
inventory --dist dist`. After the rights gate clears, the `verify` command checks
both archives against approved source digests, expected payload and metadata;
it fails on unexpected paths, extra modules, mismatched bytes, or missing
license metadata. If the legitimate packaging tool emits a different generated
metadata layout, review and update the allowlist rather than bypassing it.

## Trusted Publishing (owner account action required)

Follow the [PyPI pending publisher guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
and [official publishing workflow guide](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/).

Once the review is cleared and the PR is merged, create the GitHub environment
`pypi` with main-only deployment and required reviewer approval (disable
self-review if applicable). In the owner's authenticated PyPI account, configure
a pending GitHub Trusted Publisher using:

| Field | Value |
| --- | --- |
| PyPI project | academic-mathtype-engine |
| Owner | waterboyNick |
| Repository | academic-mathtype-engine |
| Workflow | pypi-release.yml |
| Environment | pypi |

Name availability is not verified; a pending publisher does not reserve it.
The workflow is manual and main-only, runs rights, frozen regression and wheel
smoke checks, verifies exact distribution contents, then uses OIDC with a
separate environment approval. No long-lived API token belongs in this repository.
Registering the publisher, approving the environment and actual upload are
separate owner actions. No registry publication is claimed by this PR.

## Suggested clarification requests (not sent)

WIRIS: describe the independently developed interoperability tool and ask whether
a self-created Word equation's native OLE container, MTEF preferences/metadata and
object XML may be redistributed as non-executable template assets in a Python
package and whether a user-supplied-template alternative is permitted. Ask
about licensing and trademark conditions, including downstream distribution.

Upstream maintainers: identify the actual revision first; request the applicable
license for that revision and permission for any identified protected expression,
including distribution of modifications and required attribution.
