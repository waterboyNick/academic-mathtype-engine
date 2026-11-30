# Validation record

Baseline frozen on 2026-11-30 from the V12 private export. Desktop results below are user-reported, not a new Windows test conducted during the freeze.

| Version | Desktop results | Milestone |
|---|---|---|
| V2 | 5/7 | Native object compatibility |
| V3 | 8/10 | Basic structures, scripts, fractions, roots |
| V4 | 9/10 | Matrix, cases, sum and integral |
| V5 | 8/10 | No-limit sums and indefinite integral |
| V6 | 5/10; isolated H passed | Upper-only sum, isolated regression |
| V7 | 10/10 | Consecutive known-good object calls |
| V8 | 9/10 | Greek/symbols, vectors, norm, limit, partial |
| V9 | 9/10 | Accent encoding including successful alternative wide hat |
| V10 | 13/13 | Automatic parser, combinations, CFB expansion |
| V11 | 100/100 | 77 display and 23 inline formulas |
| V12 | Formula portion accepted | Paper composition separate |

V11 benchmark SHA-256: `634cd0e028fbd959373f944b8210501f20da76bb96945d176b1879b316c23f5f`.

V10/V11/V12 core engine SHA-256: `03c782800d32d67f9c25eee520b47c01049db1b8fd98bd821385457a2c5abcb7`.

The V11 full source input list is absent from the exported bundle; preserve the binary fixture rather than reconstructing or guessing the original LaTeX. The retained 29 golden input/body pairs are reproducible byte-for-byte.
