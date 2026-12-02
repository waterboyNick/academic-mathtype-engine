# PyPI release of 1.0.0

On 2026-12-02 the owner confirmed licensing authority for the release scope, approved Apache-2.0 and authorized publication to PyPI. PR #4 integrates the work from PRs #2 and #3. [Decision and approved files](release/APPROVAL.json)

| PyPI field | Exact value |
|---|---|
| Project | academic-mathtype-engine |
| Owner | waterboyNick |
| Repository | academic-mathtype-engine |
| Workflow | pypi-release.yml |
| Environment | pypi |

The owner reported configuring the PyPI Trusted Publisher. The GitHub environment has a main-only branch policy and a required human reviewer, waterboyNick.

## Verify the release

```sh
python -m pip install '.[test]' build twine
python -m unittest -v test_engine test_frozen test_document
python -m unittest discover -s tests -v
python -m unittest discover -s release -v
python -m build
python -m twine check --strict dist/*
python release/check_release.py verify --dist dist
python release/smoke_install.py --dist dist
python release/check_release.py source-digests
python release/check_release.py rights
```

Start each build with an empty dist. Build timestamps can vary across machines; the final workflow verifies member digests, records the two exact archive hashes and compares them again after artifact transfer. The normal PR workflow exercises the six platform configurations, TeX, package inventories and both fresh installations without uploading a distribution.

The publish workflow accepts manual dispatch on main, checks rights and protected reviewers, reruns regression and packaging, then requests OIDC in the pypi environment. Only the approved job can transfer the verified archives to PyPI. No static credential or TestPyPI upload is configured. [Scope and license](LICENSE_AUDIT.md) · [Maintainer evidence](VALIDATION_REPORT.md)
