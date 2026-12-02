# Version 1.0.0 release handoff

The four entry points and the independent default generator are frozen for owner review. The release branch includes the work of PR #2 and PR #3. Review the final PR against main. The earlier PRs can be closed as superseded after integration. The historical rc1 tag, frozen files and downstream production repository retain their original revisions.

## Owner decisions

1. Confirm authority for the identified project code and documentation, including any relevant contributor or institutional rights. Approve Apache-2.0 for the exact distribution scope. Record the attributable decision reference and reviewer in the original_code entry. The private review packet contains the canonical LICENSE and a patch for the proposed licensed package. Apply the approved patch only after this decision. The actual license text, metadata and scope statement must agree.
2. Inspect the file/digest map and authorize this version's upload. Record the distribution decision and reference, reviewer, ISO review date and approved_files from source-digests. Set overall approval to APPROVED only after these decisions. Preserve the three exclusion findings and the technical review evidence. Changes to runtime or corpus invalidate the desktop binding until their effect is reviewed. The maintainer already reported successful Windows Word inspection. Exact desktop product/build details can be added if available.
3. In GitHub configure the pypi deployment environment, main-only deployment, an authorized required reviewer and prevention of self-review. Complete PyPI account setup and create the pending GitHub publisher using the fields below. Verify the final commit and protected environment, merge the approved tree to main and manually dispatch the publishing workflow. The environment reviewer checks the two archive hashes in the job summary before authorizing upload.

| PyPI field | Exact value |
|---|---|
| Project | academic-mathtype-engine |
| Owner | waterboyNick |
| Repository | academic-mathtype-engine |
| Workflow | pypi-release.yml |
| Environment | pypi |

On 2026-12-02 the PyPI JSON and Simple index endpoints returned HTTP 404. No public listing was found; availability is ultimately determined by PyPI. The GitHub environment endpoint also returned 404 for the current connection. Its reviewer protection and the owner's PyPI account configuration have not been verified. [PyPI pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) · [GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)

## Verify the candidate

```sh
python -m pip install '.[test]' build twine
python -m unittest -v test_engine test_frozen test_document
python -m unittest discover -s tests -v
python -m unittest discover -s release -v
python -m build
python -m twine check --strict dist/*
python release/check_release.py inventory --dist dist
python release/smoke_install.py --dist dist
python release/check_release.py source-digests
python release/check_release.py rights
```

Start each build with an empty dist. The public review branch leaves the project license expression unset pending approval. Locally prepared Apache metadata and license bytes are a private approval proposal. The rights check rejects either tree until the owner's attributable decisions are present. After approval, run verify instead of inventory to bind both archives to the approved source map. Build timestamps can vary across machines; the final workflow verifies member digests, records the two exact archive hashes and compares them again after artifact transfer. The normal PR workflow exercises the six platform configurations, TeX, package inventories and both fresh installations without uploading a distribution.

The publish workflow accepts manual dispatch on main, checks rights and protected reviewers, reruns regression and packaging, then requests OIDC in the pypi environment. Only the approved job can transfer the verified archives to PyPI. No static credential or TestPyPI upload is configured. [Scope and license](LICENSE_AUDIT.md) · [Maintainer evidence](VALIDATION_REPORT.md)
