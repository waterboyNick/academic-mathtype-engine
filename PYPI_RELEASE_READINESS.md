# PyPI release readiness

The local candidate uses distribution name `academic-mathtype-engine`, import name `academic_mathtype`, Python ≥3.10 and version `1.0.0.dev1`. Public distribution is blocked. The rights ledger has eight pending entries, the owner has not adopted an SPDX license or approved release files, and the independent runtime requires Windows desktop acceptance. The historical `v1.0.0-rc1` acceptance applies to the frozen engine. See [the ledger](release/APPROVAL.json) and [the license review](LICENSE_AUDIT.md).

## What the packaging checks cover

The wheel contains the ten explicitly identified Python modules under `academic_mathtype/`, generated metadata, licensing status and third-party notices. The sdist adds `pyproject.toml`, `MANIFEST.in`, the bilingual READMEs, changelog and generated packaging metadata. Dependencies are installed from their distributions. Both archives exclude the frozen root engine, binary shell, XML object template, benchmark documents, user profiles and other repository files. A compatible TeX installation with `latex` and `dvipng` is optional for simple formulas and used by the full benchmark preview suite. The `test` extra provides the independent OLE reader and a TOML reader on Python 3.10. The repository's `requirements.txt` retains the frozen baseline's reproduction pins.

Run the following commands in a local clone. Keep the output directory private. `inventory` fails on an unexpected member, hash mismatch, missing payload, changed dependencies, entry point, license metadata, or inconsistent wheel RECORD. It can succeed with pending rights. `verify` additionally requires the completed release ledger. `python -m build` constructs a wheel from the sdist, exercising the sdist build inputs.

```sh
python -m pip install '.[test]' build twine
python -m unittest -v test_engine test_frozen test_document
python -m unittest discover -s tests -v
python -m unittest discover -s release -v
python -m build --outdir dist
python -m twine check --strict dist/*
python release/check_release.py inventory --dist dist > package-inventory.json
python release/smoke_install.py --dist dist
python release/check_release.py source-digests
python release/check_release.py rights
```

The last command currently exits with status 1. The fresh-install tool tests each archive in a separate venv outside the repository, checks dependency consistency, builds and validates a Unicode-named Word document, imports settings from a newly generated single-equation document, builds from the named profile and resets it. It checks the installed module location and absence of a packaged assets directory. Using locally generated sample settings demonstrates that the installation path works. External MathType versions require their own sample and desktop checks. Archive member hashes, build logs and direct desktop observations belong to the specific candidate tested. See [the validation report](VALIDATION_REPORT.md).

## Owner review before enabling publication

1. Resolve each source, asset, local compatibility and distribution question in `release/APPROVAL.json`. Review the treatment of inherited public Git history separately. Reference signed or otherwise attributable evidence by identifier and keep sensitive correspondence private.
2. Select the actual distribution license when the rights evidence allows it. Add its approved text as `LICENSE`, set `[project].license` to the matching SPDX expression, add `LICENSE` to `license-files` in `pyproject.toml` and to `MANIFEST.in`, and retain notices. Update version metadata and bilingual documentation for the intended final version. A development version cannot pass `rights`.
3. Run the new desktop corpus on Windows Word with the intended, activated MathType version. Record version/build details, per-equation edit/save/reopen results and reviewer identity. Enter the evidence identifier, tested software versions and the `runtime_sha256` and `corpus_sha256` values from `source-digests` into `desktop` only after actual acceptance. Record the hashes of the executed Word document and completed checklist with the evidence. Changes to the runtime or corpus invalidate the corresponding fingerprint.
4. Record the exact source file map from `source-digests`, reviewer, review date and approved version, subject to a human comparison against the material actually cleared. Run `rights`, rebuild in an empty directory, run `twine check --strict`, `verify` and `smoke_install.py`, and inspect the reports. The owner must explicitly approve the final release and deployment. CI never edits the approval ledger.

## Registry and GitHub account setup

On 2026-12-02 both PyPI's project JSON endpoint and its Simple index endpoint for the normalized name returned HTTP 404. There was no public listing at the time of the checks. Availability at upload can also depend on PyPI name protection, project history and concurrent registration. A pending publisher does not reserve the name. [Project JSON](https://pypi.org/pypi/academic-mathtype-engine/json) · [Simple index](https://pypi.org/simple/academic-mathtype-engine/) · [Pending publisher guidance](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

After review, the owner configures a pending GitHub publisher in their PyPI account, or adds the publisher to the existing project if one has already been created.

| PyPI configuration field | Value |
| --- | --- |
| Project name | `academic-mathtype-engine` |
| Owner | `waterboyNick` |
| Repository name | `academic-mathtype-engine` |
| Workflow name | `pypi-release.yml` |
| Environment name | `pypi` |

In GitHub settings create the `pypi` environment, restrict deployment to `main`, and require an authorized reviewer. If your project requires separation between dispatcher and reviewer, also enable prevention of self-review. Environment protection and PyPI account configuration require the maintainer's access. The YAML names the environment. The workflow checks the environment through the GitHub API and stops when no required reviewer is configured or the protection rule cannot be read. [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/)

`pypi-release.yml` accepts manual dispatch only. On `main` it checks ledger and source hashes before calling the multiplatform regression workflow for the same revision. It builds the final archives, verifies their contents, and installs each archive outside the checkout. Only this cleared build creates a short-lived transfer artifact for the separately approved publishing job. The build summary identifies the two reviewed archive hashes. After deployment approval the job checks those hashes again and uses the `pypi` environment, a commit-pinned PyPA publish action and GitHub OIDC (`id-token: write`). No PyPI key or TestPyPI job is configured. The regular PR workflow performs temporary builds on the CI runners without uploading candidate archives or benchmark documents.
