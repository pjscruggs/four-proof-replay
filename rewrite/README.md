# Replaying the abc comparison

The [Apache License 2.0](../LICENSE) covers the original replay code as described in [NOTICE](../NOTICE). See [third-party terms and credits](../THIRD_PARTY_NOTICES.txt) for the proof sources.

Use Python 3.12 with assertions enabled. Run these commands from the parent `four-proof-replay` directory. The default replay needs only the standard library and the bundled tables.

```sh
python -B -m rewrite.replay
python -B -m rewrite.replay --output abc-results
```

The first command regenerates all six result tables in temporary storage and checks every row against the published files. The second keeps a copy in a new directory. [The main verification command](../verify.py) includes the same checks, even with `--tables-only`.

| Question | Recomputed results |
|---|---|
| Which parts of abc also appear in the four releases? | [Coverage](coverage.tsv) from [recorded passages](passages.tsv) and [per-line token counts](abc-lines.tsv.gz) |
| How much of the original GLN overlap survives the exclusions? | [Both exclusions](exclusions.tsv) and [the 14 affected files](affected.tsv) from [the original allocation](placements.tsv.gz) |
| Which names can the two earlier releases suggest without Langlands? | [332 proposed pairs](proposals.tsv) from [all shared statement shapes](statements.tsv.gz), including ambiguous shapes |
| How often does Langlands agree? | [All 24 cases](cases.tsv) and [six comparisons](counts.tsv) |

## Check the public sources

For a fresh statement comparison, obtain the [December 18 abc archive](https://codeload.github.com/lsernau/abc-lean/tar.gz/6b1a33c1a32933e35fb9584b09ac00f74f4eea16) and all 14 December 12 AAC Arithmetic archives. The [input list](../../three-proof-replay/inputs.json) gives the MIT download URLs and the ordered parts of the November GRH archive. The scripts check the [SHA-256 digests](archives.tsv) before reading each archive. In these examples `arithmetic` is a directory containing the original `Arithmetic_part1of14.tar.gz` through `Arithmetic_part14of14.tar.gz` files.

```sh
python -B -m rewrite.sources abc.tar.gz arithmetic rebuilt
python -B -c "from pathlib import Path; assert Path('rebuilt/proposals.tsv').read_bytes() == Path('rewrite/proposals.tsv').read_bytes()"
```

[This step](sources.py) uses no GLN observations, editorial labels or research database. It writes `abc-lines.tsv.gz`, `statements.tsv.gz` and `proposals.tsv` to the destination. Use a fresh directory. A statement runs from just after the heading to the first top-level `:=` within 700 tokens. The [lexer](../names/sernau.py) skips leading imports, comments and whitespace. The comparison groups lemmas with theorems and abbreviations with definitions. It skips AAC’s separate `src/Statements/` files. It requires at least 12 statement tokens and preserves syntax, numbers, fixed words and the pattern of repeated identifiers. No proof tokens enter the pairing.

There are 798 shared shapes with 5,466 occurrences. [The pairing code](pairing.py) requires a single abc occurrence. It collapses identical AAC file bodies, then permits repeated versions only with the same module path below `src/`, the same heading and at most one occurrence per file. The resulting 332 proposals can still contain competing code-to-name assignments. The `one_to_one` flag checks uniqueness in both directions. All 24 cases that pass the later filters have this flag.

For the second source check, also supply the reassembled November archive and a Git repository containing [the pinned GLN revision](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451). No checkout is needed.

```sh
python -B -m rewrite.audit abc.tar.gz arithmetic november.tar.gz gln
```

[The audit](audit.py) reads both sides of all 2,832 recorded passages. It checks the token offsets, first and last lines, consistent one-to-one renaming, length and number of changed positions. This checks the positive matches. To look for missed matches and check the zero for December 6, run the full search below. None of these checks runs Lean.

## Repeat the full abc search

Supply the same public sources plus the eight December 6 archives in a directory called `resolution`. Keep the filenames from [the archive manifest](archives.tsv). Install Git, a C++20 compiler and the libarchive development files. Allow space for an uncompressed temporary GLN tar. From the replay directory run

```sh
g++ -std=c++20 -O2 public/scan.cpp -larchive -o public/scan
python -B -m rewrite.scan public/scan abc.tar.gz arithmetic november.tar.gz resolution gln
```

[The driver](scan.py) checks all 24 archive digests and exports the pinned GLN commit. It runs the [native scanner](../public/scan.cpp) in `--abc` mode. The scanner builds its index from abc alone, then searches every Lean file in the four releases. Only after this search does the driver read the published passages. It compares both paths, line ranges, token offsets, lengths and changed-token counts, including repeated matches. Add `--output scan-results` to retain the native tables in a new directory.

## What the offline checks measure

**Whole-release coverage (V19).** The [rule](rule.py) accepts maximal runs with consistent one-to-one renaming at 80 tokens or more. For runs of 64 to 79 tokens, at most one token position may differ. Repeated occurrences count separately. The short-run rule was chosen after seeing the field in AdelicModel. It adds 486 GLN passages (269 exact, 217 with one change) and 81 AAC passages. It adds none for GRH or Resolution. The same rule applies to every path. Similar code can arise independently.

[The calculation](coverage.py) unions matched token offsets within each abc file. Token offsets start at zero and source lines at one. A line with three of ten tokens covered contributes 0.3. The denominator includes all 488,736 nonblank lines, even those with no tokens. The union across releases counts each offset once. The earlier [folder search](../public/README.md) measured GLN positions in selected directories. Its 699 matches in `AbcAndZeta` are a different count.

**The 572-file exclusion (V08).** Any passage counted in V19 flags its file. The first test removes direct GLN placements in flagged GLN bodies. The second drops a whole comparison unit if any of its direct members on either side is flagged. Both preserve the original weights. The `mask` value 15 means all four releases are present. The replay checks that every one of those placements survives unchanged.

**Name comparison (V20).** The [readings](readings.tsv.gz) start with 25,835 codes supported by multiple GLN files. The earlier text searches recorded case-sensitive substrings anywhere in the original GRH, Resolution, AAC and four Mathlib versions. For 15,180 codes all four search columns are zero. Of those, 123 proposed spellings occur as substrings in abc, 56 as tokens and 39 as headings. These counts alone say nothing about whether the statements match.

The [broader exclusion](linked.tsv) covers all of `ForMathlib` and `GaussianModel/AbcAndZeta`, GLN files with a run of at least 48 tokens against a Sernau release and files sharing a cluster of at least two declaration names. After excluding those 1,873 files, 15,066 codes retain two or more witnesses. Intersecting those codes with the public pairings leaves 24 pairs in 16 abc files.

* `direct` requires a [GLN heading aligned](sites.tsv.gz) with the same AAC path, line and code. When this is zero, the GLN location in the case table illustrates another occurrence of that code’s reading.
* `outside` requires such a heading outside the excluded GLN files. `linked_files` counts [excluded files containing the spelling](exposure.tsv.gz) anywhere. The first five comparisons narrow the sample in order. The fifth requires 20 statement tokens.
* The last test starts over with all 24 cases. It removes whole abc files with a qualifying GLN match (`abc_match`), regardless of where the heading falls.
* `parallel_statement` records a [literal statement fingerprint](fingerprints.tsv.gz) match under the same heading in the two GLN directories set aside in full. The [199 positive spacing controls](spacing.tsv) include none of these 24 codes. The labels in the `editorial` column are earlier guesses.

One agreement survives the first four comparisons. Compare [abc](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/Lib/Modular/Invariant.lean#L49-L55) and [GLN](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ZilberPink/ModularCurves/Statement.lean#L56-L58) for `jInvariant_mul_discriminant`. [Another GLN file](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Modular/Invariant.lean#L25-L39) contains surrounding code and omits that theorem. GLN was released later. These exclusions cannot recover a version of GLN from before abc appeared or establish the direction of transfer.

## Preparing the offline inputs

The offline check starts from the saved search results, allocation, vocabulary flags and aligned positions. To refresh those projections in the original study workspace, run `python -B -m rewrite.freeze` after rebuilding the two source tables. [The preparation script](freeze.py) reads the joint history database in read-only mode and uses ledgers from the original Sernau, GLN and naming studies. Those dependencies are outside this bundle. It writes the projected inputs under `rewrite`. Run the replay again to check them against the published outputs.
