# Importing local MathType settings

The independent generator runs without a profile. A named local profile lets an equation inherit font, size, spacing and style definitions from a sample. It uses the same CFB and OOXML writers as the default backend. Windows Word and MathType desktop editing for both backends is pending.

Choose a locally created sample you have permission to use for this purpose. In a new Word document, insert a single MathType equation such as `x` and save it as a DOCX. Use a minimal document so custom font names or other personal settings are included only when intended. Keep the sample, profile and any output containing its definitions within the permissions applicable to those materials. The applicable terms and redistribution of imported settings require owner review. [WIRIS MathType EULA](https://docs.wiris.com/mathtype-eula/mathtype-for-office-tools-end-user-license-agreement)

```console
academic-mathtype init --sample example.docx --profile office7
academic-mathtype doctor --profile office7
academic-mathtype build examples/quickstart.json output.docx --profile office7
academic-mathtype reset --profile office7
```

Run the build example from the repository checkout, or give the path to your own case list. Set `--config-dir DIRECTORY` on each command to use a specific local directory. The environment variable `ACADEMIC_MATHTYPE_CONFIG_DIR` also accepts an absolute directory. Defaults are `%LOCALAPPDATA%/academic-mathtype` on Windows, `~/Library/Application Support/academic-mathtype` on macOS and `$XDG_CONFIG_HOME/academic-mathtype` or `~/.config/academic-mathtype` on Linux. The profile file is stored in the `profiles` subdirectory. Names use lowercase ASCII letters, digits, underscores and hyphens. Use another name when trying a second MathType version. Each successful initialization atomically replaces the selected profile. A missing or invalid profile produces an error when selected.

## Data retained

Initialization validates the local OPC relationships, embedded class, CFB chains, Equation Native length, MTEF record boundaries and supported expression structure. It retains the MTEF 5 producer header and the bounded initialization records that precede the top-level FULL and LINE. The schema-versioned profile stores a SHA-256 integrity checksum. The generator writes its own producer header, applies the requested inline/display mode, reuses the selected definitions, and serializes each new expression. A profile contains no source path, equation body, preview, Word XML or copied OLE stream. Font and encoding names can still identify local settings. Initialization and generation require no network access.

The reader supports MTEF 5 FONT_DEF, ENCODING_DEF and EQN_PREFS settings with valid encoding and font references. It reads each dimension array and style list by its count. The setup section has an 8 KiB limit. Unsupported headers, setup tags, expression records and complex samples with several embedded objects fail with a diagnostic. When a document uses unsupported records, create a fresh single-letter sample in the intended application. If that minimal sample also fails, record the product version and error text. A checksum failure requires re-initializing the named profile. [MTEF 5 field and record description, Design Science archive](https://rtf2latex2e.sourceforge.net/MTEF5.html)
