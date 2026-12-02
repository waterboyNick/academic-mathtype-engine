# Independent equation generation

The installable engine lives under `src/academic_mathtype`. The frozen root implementation remains available to the regression suite. Imports and builds of the installed package do not consult the checkout, a MathType installation, the network, or the extracted templates. PNG generation can invoke local TeX executables.

| Stage | Input and output | Contract |
| --- | --- | --- |
| Formula grammar | LaTeX → expression tree | Consume all tokens; bound source length, token count, matrix size and recursion. Preserve the slots for operators, limits and scripts. Unsupported syntax raises `UnsupportedFormula`. |
| Record writer | Expression tree → MTEF body | Encode MTCode and typeface, template selectors, matrices, slot order and size transitions. The 29 golden bodies and differential tests exercise the record choices. |
| Native object | Body → Equation Native → CFB | Build a project-specific MTEF header, equation preferences and outer line, then create all three streams and allocate directory, regular and mini sectors from their actual lengths. Set the inline bit according to the requested placement. |
| Local settings | Explicit single-equation DOCX → named settings | Read bounded XML and a reachable registered equation storage. Parse the definition and preference fields on record boundaries. Apply only validated definitions to a newly built equation. Keep all profile data local. |
| Word collection | Native storage + PNG → DOCX | Create a dedicated OPC part for each object and preview; build VML and OLE elements with related shape and part IDs. Validate the package in a temporary directory, then atomically replace the destination. |

The independent profile uses reader defaults for fonts and spacing. The Windows writer registers the clipboard format name in the generating session; Linux and macOS use a value in the registered range. Cross-session desktop activation, display metrics and selection of fonts remain desktop questions. The optional local backend changes the MTEF definitions, while sharing the same CFB and XML writer. It can test preference-related differences; a failure in the common activation path can affect both backends. [Native fields and evidence](docs/NATIVE_FORMAT.md) · [Local profile schema and lifecycle](docs/LOCAL_PROFILES.md)

## Verification boundaries

The CFB reader checks directory reachability, stream sizes, chains and sector ownership. The generator has a bounded flat v3 storage profile; all FAT IDs fit in the header DIFAT. `olefile` independently reads the outputs. The DOCX reader limits compressed and expanded sizes, central-directory metadata and member counts, rejects traversal/duplicate names and validates internal relationship types. XML parsing disables external entities and networking. Native metadata never causes activation of an embedded object during validation. Successful checks cover this supported document dialect.

PNG rendering receives tokens from the accepted formula grammar. A preview failure aborts the document transaction. Each object keeps a separate editable payload even when two inputs repeat the same expression. Desktop semantic verification is documented with the new acceptance packet. [Validation procedure](validation/README.md)

## Academic Word Engine migration

At the examined Academic Word Engine revision `09b8a3ec6730f7b5f03e4e7fe7ca4cb3dd64d824` (use the linked commit to identify the exact source), `load_engine` verifies the vendored encoder and two asset hashes. The model compiles MTEF, packs OLE and requests PNG pixels. The manuscript builder also has its own object insertion and validation code. Its vendored engine SHA-256 is `03c782800d32d67f9c25eee520b47c01049db1b8fd98bd821385457a2c5abcb7`.

1. Complete independent desktop acceptance and source/asset clearance, then pin an approved distribution and its digest on an integration branch.
2. Implement a manuscript-side adapter with a supported public interface for preview generation and per-document relationships. The four public collection functions alone do not replace all of the old internal calls. Pass the inline flag into both native and preview generation. Allocate IDs alongside existing manuscript objects.
3. Use synthetic manuscript fixtures for equation numbering, cross-references, dimensions and inline placement. Compare expression bodies case by case. Verify every generated relationship, run the Word Engine regressions and repeat Word/MathType editing on a working copy.
4. Keep a selectable frozen path and its hash checks through acceptance. Record the tested package version and approved backend before changing the production default.

[Academic Word Engine source](https://github.com/waterboyNick/academic-word-engine/blob/09b8a3ec6730f7b5f03e4e7fe7ca4cb3dd64d824/word_engine.py)
