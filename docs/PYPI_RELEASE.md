# PyPI release procedure

[Release steps, exact inspection commands and Trusted Publisher parameters](../PYPI_RELEASE_READINESS.md).

## 1.1.0

The version-specific approval record binds the formal source inventory to the candidate and maintainer-reported display evidence. Run `python release/check_release.py rights`, verify the release archives, and run `python release/smoke_install.py --version 1.1.0`. Release CI also reconstructs and checks the 105 legacy and 17 notation documents from the wheel. Dispatch the existing `pypi-release.yml` on `main` with `retry_v1_0_0` false. The protected `pypi` environment requires a real reviewer; no automatic publication or bypass is added. Check PyPI after deployment. The 1.0.0 historical instructions remain in the linked document.
