# Independent MathType desktop validation

The IND corpus contains 105 synthetic equations and ten intentionally rejected inputs in
[independent.json](independent.json). Each accepted equation has a stable ID, literal LaTeX,
an inline/display flag and a specific feature to inspect visually. The 35 inline and
70 display cases cover scientific notation, operators, matrices, determinants, piecewise
functions, calculus, constrained optimization and nested expressions. The cases were
authored for this series. The V11 historical document and its incomplete source inventory
have separate identifiers and evidence.

The status field describes test selection. **supported** covers the documented formula
grammar, **boundary** exercises difficult slot or nesting arrangements, and **exploratory**
checks fresh combinations such as a covariance matrix with Greek symbols and scripts.
All three groups must compile. **reject** gives the reason an invalid or unsupported
expression must raise an error. NEG-001 preserves the attempted expression
`\tau=\eta\dot{\gamma}` that failed the single-Latin-letter accent rule. Rejection cases
are exercised by automation and omitted from the Word document.

## Build a fresh packet

From a checkout with the candidate installed, add the independent checker (`pip install olefile`).
For the complete corpus, put `latex` with the amsmath and amssymb packages and `dvipng` on PATH.

```console
python -m unittest discover -s tests -p test_independent_corpus.py
python validation/generate_desktop.py desktop-packet
```

The generator creates the DOCX, the UTF-8 CSV checklist and a copy of the complete JSON.
The repository test compares accepted expression bodies with the controlled frozen encoder.
The packet generator checks relationship order and uses olefile to read each Equation
Native stream. It checks the declared length and inline option, parses the definition
records to locate the outer line, and compares the complete expression to its source.
Desktop editability requires a separate run with Word and MathType.

## Run the Windows edit test

Record the packet DOCX SHA-256, candidate version/commit, Windows edition and build, Word
desktop version/build and bitness, MathType version/build, and test date in a local run note.
Use `Get-FileHash -Algorithm SHA256` in PowerShell to identify the original DOCX. Keep an
unmodified original and use a working copy for edits. Open the original once in Word and
record any repair prompt before starting.

For each numbered row in the checklist, replace each pending value with PASS, FAIL or
BLOCKED. Keep the LaTeX and expected-detail columns alongside Word for reference.

1. Inspect the preview at ordinary document zoom. Check both legibility and placement.
2. Double-click the object in desktop Word and verify that MathType opens.
3. Compare the editable expression against the source and the row-specific inspection point.
4. Make a recognizable edit in the expression, such as changing one index or inserting a
   symbol in one matrix cell. Record the precise change in the edit column.
5. Close the editor, return to Word and save the document. Check that the visible object updates.
6. Close Word, reopen the saved document and open the same object again. Verify that
   MathType shows the recorded change and that the surrounding formula is intact.

If a stage fails, record the ID, the actual result and any error text. Mark stages that
could not be exercised BLOCKED. Record any restart or repair prompt. Reproduce the case
by passing only that JSON row to the build command; keep the original TeX, layout flag,
software versions and renderer. Differences confined to an inline preview should be
recorded separately from errors in the editable math slots. A cropped screenshot of the
synthetic expression and an edited copy can be retained locally for diagnosis.

Every checklist cell starts at `PENDING_DESKTOP_VALIDATION`. A successful generator run
verifies the file structure and embedded expression ordering. The tester supplies all
six desktop observations.
