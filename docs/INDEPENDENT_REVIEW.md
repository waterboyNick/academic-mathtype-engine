# Historical independent review of the development release gates

This record applies to the 1.0.0.dev1 gate. The [1.0.0 procedure](../PYPI_RELEASE_READINESS.md) and schema 3 ledger supersede it.

A separate review agent inspected the research branch's release ledger, archive checker, installation smoke tests, CI and Trusted Publishing workflow. The review began at release-engineering commit `5b93094` and the positive-path build was repeated after `10a17b2` and `0a58fee`. All experiments used local temporary directories. No dispatch, deployment, package registration, rights approval or desktop acceptance was performed.

## Observations

| Check | Evidence |
| --- | --- |
| Pending repository ledger | Running `python release/check_release.py rights` returned status 1 and identified all eight unresolved scopes. The release tests exercised missing scope, pending evidence, changed source, missing desktop acceptance, legacy assets and archive membership. |
| Normal final-version path | A disposable copy used version 1.0.0, an explicit synthetic `LicenseRef-LocalTestFixture`, a matching test-only license file, synthetic review and desktop fields, and hashes of the fixture's files. The rights check, gate tests, isolated PEP 517 build, strict Twine checks and archive verification all returned status 0. The temporary copy and distributions were discarded. The repository ledger was never edited for this exercise. |
| Payload and metadata | Reviewed the mapping from source hashes to wheel and sdist members. The reader checks archive paths, duplicate files, historical template exclusion, module bytes, referenced licensing files, README payload, entry points, dependency metadata and wheel RECORD. The final-version build exercised the additional LICENSE in both archives. |
| Publication authority | The publishing job requests OIDC for the named GitHub environment. Regular CI has read-only repository access and no publish action. The public environment endpoint for `pypi` returned HTTP 404 during review. The owner must configure and verify environment protection and the matching PyPI publisher. [GitHub environment API](https://docs.github.com/en/rest/deployments/environments#get-an-environment) |
| Desktop evidence | The ledger now binds both the runtime fingerprint and input corpus checksum. The desktop operator must identify the input corpus and the exact tested DOCX and completed checklist in the review evidence and attest to the per-equation outcomes. A structural validator cannot observe the Word–MathType edit/save interaction. |

Reviewed fixes require a configured environment reviewer before the regression/build jobs, preserve the digests of both archives through the artifact transfer, and check distribution metadata against the approved project and README. The build job prints both digests in its summary and the OIDC job checks the downloaded files before publishing. Actual approvals, editable-object compatibility, registry ownership and live publication remain outside the scope of the local positive-path simulation.
