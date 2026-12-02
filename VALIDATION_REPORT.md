# 1.0.0 desktop acceptance and equivalence

The maintainer reported inspecting the previously delivered independent-engine document on Windows Word and stated **“我已经完成检查了，Word 没问题。”** The referenced delivery contained the wheel-generated Independent-MathType-105.docx identified below. Its digest was recomputed locally against the delivery manifest. The owner did not separately supply a hash from the Windows workstation. The report records acceptance of the Word document at the level observed. Word and MathType build numbers and individual activation/edit/save/reopen results were not reported. The original 630 checklist entries have not been filled in on the maintainer's behalf.

| Binding | Evidence |
|---|---|
| Accepted delivery | 1.0.0.dev1, runtime commit ed2049b7b1609727b9d74a56f33273cf06cee2f5, delivery commit 3dba734d684b0be90707ecadb8a9f91a7ecb4d68 |
| Delivered DOCX SHA-256 | bec9b50ad1aea5a47e3f7f7e120654d9b98d0117003a456085c84b9800ef9d3b |
| LaTeX corpus SHA-256 | 4c6f98138729ee79134eea53e48f0ad12ec879c0deeb59a73dec64fabbcd06fc |
| Development runtime fingerprint | af1c281c81a060fe93a9afd6e94d35ff9b54ed319fec9e458fc7eb78cba266a9 |
| 1.0.0 runtime fingerprint | d9a07ee4ac8ca0a14f07c9c2551fd798a24f514e686ab46607318f84f7f7786c |
| Rebuilt 1.0.0 DOCX SHA-256, source run | 8dcc116144ce35e7e75b6f51b0bb07e3f8acaa83bfdb56f2ac6e0266f693bfcf |
| Identical sorted OPC part fingerprint | e85cc8f60ccfebf943f10f90f4782908d4067a36eeae33efb2b22eb23f042d26 |

The parser, expression serializer, CFB allocator, XML creation and preview algorithm retain the accepted default behavior. Removing the alternate profile argument, commands and import path changes the runtime source digest. On Linux with the same TeX/dvipng and pinned regression dependencies, all 227 uncompressed document parts matched byte for byte: 105 complete OLE storages, 105 PNGs and all 17 remaining parts, including Word XML, relationships, content types and document properties. ZIP container timestamps can differ. Run `python release/compare_desktop.py ACCEPTED.docx REBUILT.docx` on both local files to reproduce the comparison. The returned result binds the maintainer's report to the default output tested in 1.0.0.

The current suite preserves all eight frozen-file hashes, 29 golden bodies, the 100 historical objects, 105 positive and ten rejected independent inputs. The profile lifecycle test and profile-only assertions were retired with that feature. Read-only prefix validation, Windows atomic replacement, independent olefile checks, the 1 MiB boundary and the document safety tests continue to run. The isolated installation check uses two formulas from each distribution outside the checkout. The previously published research report and historical V11 desktop record remain available. [Previous validation report](https://github.com/waterboyNick/academic-mathtype-engine/blob/3dba734d684b0be90707ecadb8a9f91a7ecb4d68/VALIDATION_REPORT.md) · [Frozen record](VALIDATION.md)
