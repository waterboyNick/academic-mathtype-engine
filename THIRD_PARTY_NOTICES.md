# Third-party components and historical references

This inventory distinguishes install-time components from repositories consulted during historical development. Exact copyright notices and license texts for material approved for distribution must accompany that distribution as required. [Rights status](LICENSE_STATUS.md) · [Function-level provenance](SOURCE_PROVENANCE.md)

| Component | Use and observed terms |
| --- | --- |
| npofsi/docx-equation | Historical MTEF/OLE investigation. Copyright © 2026 npofsi in the MIT v0.3.0 archives. Later source metadata declares AGPL-3.0-only. The final payload review identified no incorporated upstream implementation. [Version evidence](SOURCE_PROVENANCE.md) |
| loveTimish/latextomathtype | Historical record conventions and diagnostics. No project-wide license file found in inspected reachable history. An earlier README designation was removed. [History and attribution](SOURCE_PROVENANCE.md) |
| MathType / WIRIS and Microsoft Word | Product and format identifiers describe interoperability. Historical shell, XML and benchmark contain material extracted from or generated with proprietary tools. The project is independent of the vendors. [Asset inventory](ASSET_PROVENANCE.md) |
| python-docx 1.2.0 | MIT. The installed dependency supplies the blank DOCX container, including its default document parts. [License](https://github.com/python-openxml/python-docx/blob/v1.2.0/LICENSE) |
| lxml 6.1.1 | BSD-3-Clause according to package metadata. Distributed lxml wheels can carry libxml2, libxslt and additional notices. [Project licensing](https://lxml.de/copyright.html) |
| Pillow 12.3.0 | MIT-CMU metadata. See individual binary distributions for their bundled library notices. [Pillow license](https://pillow.readthedocs.io/en/stable/about.html#license) |
| Matplotlib 3.10.8 | Matplotlib's PSF-style license, with separate notices for bundled software and fonts, including assets usable by the preview renderer. [License and dependencies](https://matplotlib.org/stable/project/license.html) |
| olefile 0.47 | BSD license for independent compound-file inspection. [Project licensing](https://www.decalage.info/olefile) |
| tomli | Conditional test/release tooling for Python versions lacking tomllib. MIT. [License](https://github.com/hukkin/tomli/blob/master/LICENSE) |
| TeX distribution, LaTeX, dvipng and fonts | Optional, installed by the user or test environment. Individual packages and fonts have their own terms. A binary, font program or complete TeX distribution would require a separate redistribution review. [TeX Live licensing](https://tug.org/texlive/copying.html) |

The listed versions identify reviewed installations. Actual dependency versions and bundled native libraries depend on platform and resolver. The wheel and sdist inventory should be checked separately for each approved package release. No upstream implementation archive, WIRIS SDK or proprietary font is authorized by this inventory.

The selected mathematical glyph positions were checked against the Adobe Symbol Encoding to Unicode mapping, copyright © 1991–2011 Unicode, Inc. The table permits use of its information in products supporting Unicode. Neither the mapping file nor the font is bundled. Python’s HTML entity mapping is accessed through the installed standard library. [Unicode mapping and notice](https://www.unicode.org/Public/MAPPINGS/VENDORS/ADOBE/symbol.txt)
