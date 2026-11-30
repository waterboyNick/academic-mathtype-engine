# Third-party notices and provenance

This file records sources investigated during V1–V11, dependencies and retained binary fixtures. It is not a finding that all redistribution rights have been cleared.

| Source | Role | Known license / status |
| --- | --- | --- |
| [npofsi/docx-equation](https://github.com/npofsi/docx-equation) | Initial MTEF/OLE implementation investigation | [AGPL v3](https://github.com/npofsi/docx-equation/blob/main/LICENSE); audit any reused source, preserve notices and applicable terms |
| [loveTimish/latextomathtype](https://github.com/loveTimish/latextomathtype) | MTEF record conventions and Java reference implementation used in later diagnostics | No root LICENSE found; no redistribution grant assumed |
| MathType / WIRIS | Native OLE sample, MTEF interoperability, desktop test environment | Proprietary product; template redistribution rights not confirmed |
| python-docx 1.2.0 | DOCX construction | MIT |
| lxml 6.1.1 | XML processing | BSD-3-Clause (see distribution notices for bundled components) |
| Pillow 12.3.0 | Preview image processing | MIT-CMU |
| Matplotlib 3.10.8 | Fallback math preview | Matplotlib license (PSF-style) |
| TeX distribution / latex / dvipng | Optional preview renderer | Distribution-specific licenses; installed separately, not bundled |

Dependency license labels above come from installed package metadata; consult the respective distributions for complete license text and bundled components.

The original user sample Word document is excluded. The frozen assets/native_shell.bin and assets/object.xml were extracted from MathType-derived objects. The original benchmark contains generated OLE streams and preview images. These are existing frozen assets, not claimed as newly authored or independently licensed. MathType and Word are third-party products; this is an independent interoperability project and is not affiliated with their vendors.

The frozen Python implementation was extracted from the private V12 bundle after V2–V11 iterative diagnostics. References, known boundaries and desktop validation are documented in VALIDATION.md. See LICENSE_STATUS.md before any redistribution or registry release.
