# Four releases, five copies of the Resolution library

Read [the offline report](index.html) or [the Markdown version](REPORT.md). The HTML includes a directory comparison and all 5,521 matched heading rows for local searching. Source links open pinned public files. Other links open evidence in this workspace. The replay measures shared source and naming patterns. It does not run Lean or verify proofs.

## License

You can run, modify and redistribute the original replay software under the [Apache License 2.0](LICENSE). The [NOTICE](NOTICE) identifies the covered files. Keep the license and applicable notices with copies you distribute and mark files you change.

The software license excludes the writing, evidence tables and proof excerpts. See [third-party terms and credits](THIRD_PARTY_NOTICES.txt) for the source materials. Obtain the proof archives and install dependencies separately. The local research ZIP contains excerpts from the original GRH and Resolution releases for which general redistribution permission was not verified. The reviewed download lists the omissions in `DOWNLOAD.txt`.

## Check the saved results

From this directory, run `python -B verify.py --tables-only` with Python 3.12. It uses the standard library and the included tables. It recomputes coverage, checks name and import counts, and recounts the union of matched token positions. The complete evidence ZIP also includes the sibling studies that the report links to. With those present, install `requirements.txt` and run `python -B verify.py` to check the HTML and local references as well. Keep Python assertions enabled.

## Check Sernau’s abc against the four releases

The standard verification includes the [abc comparison](rewrite/README.md). Run `python -B -m rewrite.replay` to check it separately. The [coverage table](rewrite/coverage.tsv) counts positions on the abc side. The [file exclusions](rewrite/exclusions.tsv) use the original Langlands weights. The [name test](rewrite/counts.tsv) pairs AAC and abc statements before consulting Langlands. The guide also explains how to regenerate the 332 pairings from the two earlier releases and repeat the full abc search from the public sources.

## Check the code

Use Python 3.12 in a virtual environment. From this directory run

```sh
python -m pip install -r requirements-dev.txt
python -B lint.py
python -m ruff format --check .
python -B -m unittest -v
python -B render.py
node --check report/report.js
```

[lint.py](lint.py) runs Ruff and Lizard. Every function must have cyclomatic complexity **10 or lower**. The [Ruff configuration](ruff.toml) sets the limit for both tools. Lizard covers Python, the C++ scanner and lexer, and the JavaScript embedded by the report generator. Ruff also checks Python with C901. Tests and private helpers follow the same rules. Inline suppression comments cannot waive the limit.

Write a descriptive Python docstring for each module, class and function, including nested definitions. Place a string immediately after a constant or field to document it for IDEs. Use Doxygen comments in C++ and JSDoc in JavaScript. Edit the [report script](report/report.js) and rerun `render.py` to update the self-contained HTML.

To exercise the native scanner without downloading any archives, install a C++20 compiler and the libarchive development files, then run

```sh
g++ -std=c++20 -O2 public/scan.cpp -larchive -o public/scan
python -B check_scanner.py public/scan
```

On Windows, use `public/scan.exe` for the executable path in both commands. The integration check creates temporary archives and verifies the token cutoff, renaming constraints and original line numbers.

## What was rerun

During the original study, the first article was retrieved from [the public URL](https://pjscruggs.dev/lean-provenance/) on December 30. The decoded HTML had SHA-256 `d43dbe906249a9b70bfd893f53bdf0b183670b6fab71e73bb8945555bbca10d7`. Its embedded JSON article was equal to the local `pjscruggs.dev/draft.json` at review. The checked-out [three-proof-replay](https://github.com/pjscruggs/three-proof-replay/tree/7e6ea0edb33f470ea906a8f4fc2b6542052bd896) commit was clean. I ran its offline verification and the earlier GLN checks in `GLN-audit/verify.py`.

The headline uses the existing [joint-v2 detector and allocation](../Lean-clones/leanclone/multi/FULL.md), opened read-only. I recomputed totals from its units and placements and checked the original source for new comparisons. I did not rerun every original parser and discovery job. The new public search uses a separate lexical detector against the pinned archives. These two measurements have different units, thresholds and denominators.

### Why the numbers differ from earlier reports

- The [published three-release result](../three-proof-replay/FINDINGS.md) uses a reviewed interval selection. Adding a fourth release can split intervals and change which repeated copy receives credit. Use the sum of regions 7 and 15 in [regions.tsv](regions.tsv) to measure how much three-way code has a GLN counterpart under one method. The row with mask 7 alone excludes GLN.
- The [earlier independent pair scans](../GLN-standalone/REPORT.md) gave 965,343 line equivalents of GLN coverage (5.90%), including 959,443 with AAC. Their one-copy AAC estimate was 893,703. The joint scan gives 962,926 (5.88%), 957,461 and 884,964 respectively. The difference reflects candidate selection, screening, consistency between releases and repeat allocation. These are two estimates of related quantities. Never add the estimates.
- On the GLN side, each eligible source position counts once. For the one-copy measure, a passage’s weight is the minimum of the line weights of its placements followed by deductions for established repeated material. Every pair of participating releases needs direct support. A further 1,004 units with gross weight 2,386.27 are held out. The GLN totals include the 26,169 nonblank lines of the challenge, with 76.42 matched line equivalents. Excluding them leaves about 5.89% coverage of the solution.
- The scanner uses Lean 4.33.1 syntax plus extensions. GLN targets 4.34.1. In 1,282 of its 129,485 distinct bodies, 6,730 skipped commands act as barriers. A failed search does not establish independent creation. Conventional proof patterns can survive filters. File layout, code clones, lexical matches, and elaborated proof dependencies are different types of evidence.

## Reading the tables

[Directories](folders.tsv) split off the Resolution subtree from the rest of `AlgebraicGeometry`. [Regions](regions.tsv) use GRH = 1, December 6 = 2, AAC = 4 and GLN = 8. Add bits for a particular set. Regions are disjoint. [Pairs](pairs.tsv) include supersets. In [source witnesses](scope-witnesses.tsv) one unit can have several partners. Use [scope-joint.tsv](scope-joint.tsv) for totals. The separate [credit audit](credits/README.md) includes a comparison with the older pairwise scan. Its tiny differences from the joint data are expected.

[Fixed blocks](fixed-blocks.tsv) use the original article’s block IDs, not the database document IDs. A/B/C/D correspond to N/E/S/D in the replication package. The GLN module is paired via AAC’s R code. The analysis reuses the article’s recognizer, fixed vocabulary, header position and uniqueness test within each file. [Fixed predictions](fixed-predictions.tsv) reuse the article’s cross-file prediction sites. See [the identifier analysis](names/README.md) for the stricter independent parser test. The lexical marker counts in [profiles.tsv](profiles.tsv) are only a string screen. Use [the parser-confirmed counts](names/suffixes.tsv) for actual identifier suffixes. A numeric suffix in isolation can be ordinary notation.

[Import order outside Resolution](order.py) scans all distinct AAC and GLN bodies without using the import list to select the partner. It splits words and punctuation, assigns a local ordinal to each new replaceable word, and indexes whole-body signatures. It requires one GLN path per signature. Different AAC bodies may have the same partner. It resolves each AAC import within its project. Complete lists with at least two internal targets and distinct mapped paths enter the test. The secondary check [connections.py](connections.py) compares the translated lists to the actual GLN imports. [Profiles](profiles.tsv) instead include external imports in the list columns. For example an initial `Mathlib` import sorts after `AlgebraicGeometry` in a full list, even if every internal import is in order.

The [literal check](literal.py) searches 3 consecutive physical source lines with at least 100 nonwhitespace Unicode characters in total, preserving all whitespace except line terminators. It suppresses blank, import and comment lines on the Sernau side and requires a unique Sernau location. It removes exact windows also found in the original three or either joint Mathlib pin. It counts each covered GLN line once in the [summary](sernau-summary.tsv). Unlike the [80-token search](public/README.md), this can retain short literal passages and lose reformatted ones. `AdelicModel mentions` is a subset, not a further folder. No combined score adds these different tests.

## Local replay

Use the original workspace, including the pinned archives, GLN Git objects, prior analysis folders and research SQLite files. Scripts create their own tables under `four-proof-replay`. From the workspace root use Python 3.12. The final rendering also needs Markdown and Beautiful Soup.

```powershell
py -3.12 -B -X utf8 three-proof-replay/verify.py
py -3.12 -B -X utf8 GLN-audit/verify.py
foreach ($file in 'coverage','fixed','order','profile','literal','connections','render','verify') {
    py -3.12 -B -X utf8 "four-proof-replay/$file.py"
    if ($LASTEXITCODE -ne 0) { throw $file }
}
```

The replay uses the supplied [credit ledgers](credits/README.md), [public runs](public/README.md) and [identifier results](names/README.md). To regenerate those inputs, first follow the public search instructions, then the two other notes. The complete raw corpora, software environments and database are large local dependencies. They are excluded from the evidence bundle. The bundle includes the report, analysis scripts, result tables, source manifests and selected prior evidence cited in the text.

## Create a local evidence ZIP

From the original workspace, run `python -B four-proof-replay/bundle.py`. It checks the [file list](bundle-files.txt) and links, creates `four-proof-replay-evidence.zip` beside this directory and verifies the member checksums. It refuses to overwrite an existing archive. Review the file list whenever adding a script, template or ledger.

