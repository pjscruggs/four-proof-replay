# A public match for the field below the credit

**Yes. Three lines match exactly in a public project dated eleven days before GLN.** The [GLN comment and structure](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean#L10-L20) and [Sernau’s definition](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Model/Adelic/Defs.lean#L52-L85) share the heading and the field `lattice_step_mem_uIcc`. Lines 16–18 in GLN equal lines 70–72 in Sernau’s version down to the indentation. That is 60 consecutive lexical tokens. Including the preceding field gives a run of 64 of the 123 lexical tokens on GLN lines 11–20. Of 34 identifier occurrences in that run, 33 are unchanged. GLN has `GlobalLattices action` where Sernau uses `GlobalLattices toGaussianModel`. The surrounding structures differ substantially. GLN has two instance fields and a degree. Sernau supplies density and truncation bounds and a height with laws.

The [eight matching paths in five repositories](field.tsv) represent **one documented source family**. The other seven files credit the same Sernau revision in their headers or notices. Four are vendored copies in separate batches of one repository. The [MIT verification record](https://math.mit.edu/~drew/abc-lean/) dated December 20 identifies Sernau’s December 18 revision. [GLN’s verification record](https://math.mit.edu/~drew/gln/) places the build by December 28, before the [December 29 public source commit](https://github.com/constantterm/gln/commit/2e2c0bfdd88ec0fd0bc137d3b503558aeb2d7474). This pre-release match is supported independently of commit timestamps.

Sernau’s [README](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/README.md#L5-L8) and [attribution](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/ATTRIBUTION.md#L3-L4) describe a Claude-assisted rewrite guided by the public Arithmetic proofs. **No comparable run surfaced in the December 12 archives themselves**, even allowing consistent identifier changes. The code connects GLN to the readable rewrite more directly at this location. The shared ideas could be older. The comment’s November date cannot date these source lines. A common draft and reuse of already published text remain possible.

## How far the correspondence extends

The short search was restricted to GLN lines 11–20, including `variable (K) in`. The wider search uses all 341 files in `GaussianModel/AbcAndZeta` for context. The comment does not credit the full directory. These results use a separate lexical test. They cannot be added to the four-release line counts.

| GLN scope against Sernau’s abc-lean | Minimum tokens | Paths touched | Covered GLN token positions | Share |
|---|---:|---:|---:|---:|
| Structure only | 24 | 1/1 | 64/123 | 52.03% |
| Adelic directory | 80 | 3/14 | 412/27,622 | 1.49% |
| AbcAndZeta | 80 | 197/341 | 98,726/911,335 | 10.83% |
| AbcAndZeta, entirely literal runs only | 80 | 126/341 | 38,034/911,335 | 4.17% |
| AbcAndZeta | 160 | 87/341 | 43,906/911,335 | 4.82% |

The [whole-release comparison](../rewrite/README.md) counts the 64-token field. This separate folder comparison uses a fixed minimum of 80 tokens. The four wider Adelic runs are in `Capacity`, `PencilLaw` and `Reduction`. In the [broader results](sernau.tsv), Foundations shows 34.82% coverage against 2.26% for Zeta. One alignment has just one differing token in 924, between [GLN lines 31–102](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/ModuloPrime/Family/Basic.lean#L31-L102) and [abc-lean lines 58–149](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/ModP/Family/Basic.lean#L58-L149). The [other repositories together](coverage.tsv) add only 27 positions to the Sernau comparison.

## Scope of the public search

The [source ledger](sources.tsv) and [file counts](counts.tsv) cover 92 nonempty public snapshots from 80 repositories with 1,271,918 Lean file entries, plus 23 original archives of the three prior releases with 314,077 entries. The snapshot count includes multiple revisions of some repositories. Repeated and vendored files count in these search volumes. For the GLN coverage measure, each target token counts once.

* The baseline uses the workspace’s earlier [public search sample](../../lean-provenance-20261217/PUBLIC-RECHECK/REPORT.md) through December 5. It includes 78 third-party snapshots and four Anthropic snapshots. This selection leans toward large Lean projects, number theory, algebraic geometry, resolution, and likely upstream libraries. It includes four Mathlib revisions, one of them GLN’s pin.
* The targeted supplement includes both Sernau projects, two readable Arithmetic editions and candidates from GitHub searches for distinctive words including `lattice_step_mem_uIcc`, `toGaussianModel` and `SubspaceHeight GlobalLattices`. For these checks the cutoff is before December 29 UTC. The selected `ultronozm/grh-workbook` archive has no regular `.lean` files, so it remains in the ledger with zero files and contributes to neither the 92 snapshots nor the 80 repositories. GitHub search coverage is incomplete. The sample cannot support a universal negative.
* The ledger records pinned Git commits for the repository snapshots, with their committer dates. The longer, 64-digit revision for `clareLab/math` is the GitHub commit ID returned for that project. The separate SHA-256 column always checks the archive. The original GRH, anonymous resolution and Arithmetic tarballs are recorded by hash and release or receipt date, without invented Git revisions. December 12 is the [receipt date](https://math.mit.edu/~drew/alpoge-anon-claude/release/) for Arithmetic. A dated commit alone cannot prove the exact date of public visibility. A project posted near the cutoff may be later than the GLN build.

## Method and replay

[scan.cpp](scan.cpp) uses the [bundled Lean lexer](lexer.hpp). It skips comments, whitespace and ordinary leading import lines. Qualified names split at dots. A fixed list of Lean syntax and tactics, punctuation and numbers must agree. Identifier tokens must admit a one-to-one map within each contiguous run. The scanner indexes every target start, checks the full tokens after hashing and extends to both ends under that constraint. Matches can overlap or cross declaration boundaries within a file. The [run ledger](runs.tsv) uses zero-based offsets after the leading-import step and one-based inclusive line numbers. The literal subset keeps whole maximal runs with no changes. Ordinary boilerplate can pass this test and substantial rewrites can escape it. The scanner does not elaborate Lean or prove mathematical equivalence.

To reproduce in this workspace, use Python 3.12, Git, GitHub CLI, and a C++20 compiler with libarchive. From this folder run the following in PowerShell.

```powershell
python -B acquire.py
python -B prepare.py
g++ -std=c++20 -O3 scan.cpp -larchive -o cache/scan.exe
.\cache\scan.exe
python -B results.py
python -B extra.py
python -B other-roots/summary.py
```

These commands use the local Git objects and archive paths in the ledger. The acquisition script downloads missing targeted pins into a disposable cache. Archive content is read without running Lean. The summary rechecks all eight matching fragments directly and locates each provenance notice.

## Two separate comparisons outside the comment’s scope

The [additional scan](other-roots/summary.tsv) tested all top-level `ForMathlib` and `Reciprocity` files against both Sernau repositories and [three Mathlib controls](other-roots/sources.tsv), including Sernau’s own Mathlib pin. The 80-token criterion yields 183,805 of 1,581,499 positions in 326/767 `ForMathlib` files with abc-lean. Of these, 89,411 positions in 247 files belong to fully literal runs. For example, 872 tokens are identical between [GLN](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/WittVector/UniversalProperty.lean#L18-L66) and [abc-lean](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/Lib/WittVector/UniversalProperty.lean#L37-L95). Reciprocity has one 99-token hit in 5,016 files, in `DigitPointCongruences.lean` lines 140–148. No matched GLN positions in these two comparisons also matched those controls or Sernau’s grh-lean at this threshold. These searches cannot attribute the two directories to the people named in the comment.
