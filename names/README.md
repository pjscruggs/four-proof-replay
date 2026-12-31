# Which earlier names appear in GLN?

The strongest way to distinguish vocabularies is to find places where two readable versions already disagree. For that comparison I used three earlier trees. A is GRH, B is the embedded copy in the December 6 release and C is its standalone `ResolutionCharZero` tree. “Compact” refers to C’s spellings. Whether they were ever transformed before release remains open.

## GLN keeps C’s final words in the matched Resolution code

I used [the joint four-release allocation](../../Lean-clones/leanclone/multi/FULL.md) to find whole GLN commands with a contiguous alignment to another command. Each command has at least 32 parser leaves and eight distinct identifier tokens. I checked identical nonidentifier atoms, an invertible mapping of identifier tokens within the command and matching command boundaries. The same GLN position counts once per comparison, including repeated copies that have zero additional volume. An ambiguous position has more than one earlier spelling for the same comparison. A heading is the first identifier immediately following a declaration keyword in a command. These are syntax positions, without elaborated name resolution.

Among 4,574 matched Resolution heading positions with A, B and C counterparts, 3,360 distinguish C from a shared A/B alternative by the final word after the last dot. The other 1,214 comprise 1,178 universal agreements, 10 A/B splits and 26 ambiguous earlier readings.

| When A and B agree and C differs | GLN uses C | GLN uses A/B | GLN uses a numbered name | Other |
|---|---:|---:|---:|---:|
| Heading positions | 3,257 | 0 | 103 | 0 |
| All identifier positions, including headings | 43,729 | 0 | 1,920 | 0 |

If the qualifier counts, A/B win 219 positions. All have the same final word as C. For example GLN agrees with `map_mul` over `_root_.map_mul` 16 times. In 35 cases one C heading corresponds to multiple A/B headings. Each has only one GLN spelling in this sample. For instance C’s `aliveDown` corresponds to `strictTransformMapOfLE` and `strictTransformToZero`. GLN has `resolutionDef10` in both places.

[Scores](which.tsv) · [Earlier alternatives](disagreements.tsv) · [Repeated headings](reused-headings.tsv) · [Source offsets](resolution-commands.tsv)

## Across the release

The following [pairwise comparisons](pairwise.tsv) use different command samples. Heading counts use final words. The [compressed ledger](headings.tsv.gz) includes full tokens and paths. Shared short names and standard library calls inflate the agreement rate over all identifiers.

| Earlier source | GLN commands | Heading positions | Same | Different | Ambiguous |
|---|---:|---:|---:|---:|---:|
| GRH | 6,662 | 6,530 | 1,619 | 4,855 | 56 |
| December 6 embedded B | 4,740 | 4,654 | 1,205 | 3,432 | 17 |
| December 6 standalone C | 6,530 | 6,418 | 6,289 | 123 | 6 |
| Rest of December 6 | 423 | 423 | 185 | 228 | 10 |
| Arithmetic | 74,958 | 72,735 | 2,048 | 68,085 | 2,602 |

Of the 68,085 changed Arithmetic headings, 68,075 have a coded final word on the Arithmetic side. In contrast 4,715,046 of 5,637,450 aligned identifier positions have unchanged final words. The [folder breakdown](pairwise.tsv) separates the very large Arithmetic comparisons from shorter and potentially generic matches. This sample filters out edited commands, so it should not be extrapolated to every line of matched code.

## The same substitution reaches unrelated proofs

The [earlier Resolution audit](../../GLN-audit/numbered.tsv) associated 192 numbered GLN spellings with 192 Arithmetic codes. In the [joint ledger](crosswalk.tsv), 190 of those codes have aligned GLN readings. All 3,710 readings at 3,450 GLN parser token positions match the expected numbered spelling, with [no reverse conflicts](reverse.tsv). Three codes appear [outside Resolution](outside.tsv). The 31 readings there represent 27 distinct GLN token positions. Some have multiple Arithmetic placements.

| Readable earlier word | Arithmetic | GLN | Earlier readable readings | GLN readings, all folders | GLN readings outside Resolution |
|---|---|---|---:|---:|---:|
| `hcen` | `w362383` | `descentField1` | 606 | 211 | 7 |
| `hgam` | `w152636` | `descentField2` | 15 | 23 | 18 |
| `hDense` | `w167755` | `hPartsDef4` | 18 | 12 | 6 |

For instance [GLN’s LocalCover](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ZilberPink/ModularCurves/Analysis/LocalCover.lean#L207) reads `choose cen descentField1` where Arithmetic’s `project-zilber-pink/src/P/M98662.lean` has `choose w481399 w362383`. In a [ball centered at a point](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ZilberPink/Siegel/AxSchanuel/Lemmas/Subharmonic/LogarithmicGrowth.lean#L50), `descentField1` names a local membership fact. The assignment fits a spelling-based substitution across mathematical contexts. One cannot tell whether it was applied in one pass or through a reused dictionary. [Position ledger](descent.tsv)

Across GLN, parser identifier components ending in `Def`, `Field` or `_lemma` and digits occurred 8,648 times at distinct source spans in 1,393 bodies. They cover 1,171 spellings, including the 192 seen in Resolution. `descentField1` occurs 903 times in 251 bodies and `descentField2` 140 times in 54. The earlier short words `hcen` and `hgam` have no exact component hits in the retained GLN syntax. The suffix rule alone catches ordinary terms such as GRH’s `primitiveRootCyclotomicField21`. Its 90 GRH hits and zero in the other two earlier releases are descriptive. [Folder counts](suffixes.tsv) · [Examples](suffix-examples.tsv) · [Short forms](short.tsv)

## The attribution and the public parallel

The only local comment sits beside [AdelicModel lines 11–20](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean#L10-L20). A [dedicated scan](adelic-check.tsv) over all 253,181 earlier distinct bodies found zero matches for the 110-leaf command, for the 105 leaves starting at `structure` or for the 57 leaves on lines 16–18. Even the pattern of identifier versus other tokens never coincided for these ranges, allowing independent replacement of every name. The shorter ranges in the table also failed when the nonidentifier values were checked. Each self-control succeeds once. This test can miss reformulation and does not search across command boundaries.

The [Sernau comparison](../public/runs.tsv) uses a separate lexer that splits names at dots. It found a [64-token run on lines 15–18](sernau-structure.tsv) with [abc-lean lines 63–72](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Model/Adelic/Defs.lean#L63-L72). Of the 34 aligned identifier positions, 33 agree. Sernau passes `toGaussianModel` to `GlobalLattices` where GLN passes `action`. A different argument can reflect a changed interface. The next field `lattice_step_mem_uIcc` agrees through all 60 lexical tokens, including the local binders. The structure name and parent also agree outside this run. The other fields differ substantially.

For context, 700 public-search runs touch 40,226 distinct GLN identifier positions in 198 files of `GaussianModel/AbcAndZeta`. The 39,049 agreements, 1,163 changes and 14 ambiguous positions count each GLN token once. Among 940 aligned heading candidates, 826 agree, 110 change and four are ambiguous. GLN’s final word is shorter 57 times and longer 48 times, with five ties in length. Examples include Sernau’s `PPFormula` against `PositivePrimitiveFormula` and `depthShift` against `shift`. Position matches are insufficient to establish semantic equivalence. The broader files are context only.

No changed pair reproduces a direct A/B versus C substitution from the [Resolution vocabulary sample](../../GLN-audit/VOCABULARY.md). Neither member of the 249 C-to-GLN changed word pairs appears in this folder. The absence of matching diagnostic names leaves the externalization status of the attributed structure unresolved. This proves neither absence of editing nor who supplied the source.

[Sernau summary](sernau-summary.tsv) · [Lengths](sernau-lengths.tsv) · [Changes](sernau-changes.tsv.gz) · [Word pairs](sernau-pairs.tsv) · [Marker counts](markers.tsv) · [Vocabulary test](transfer.tsv)

## Recheck

Run the five analysis scripts here with Python 3.12, `-B -X utf8`, from the workspace. `compare.py`, `crosswalk.py`, `check_adelic.py` and `suffixes.py` read the immutable full analysis. `crosswalk.py` also reads the previous Resolution audit. `sernau.py` requires the 700 Sernau matches from the public scan, the pinned GLN folder archive, the original Sernau archive, the [shared lexer’s keyword list](../public/lexer.hpp), the credits inventory and the earlier vocabulary ledger. It checks every matched run’s endpoints, identifier counts, token classes and difference count. Its heading candidates are final dotted components following declaration keywords in both sources. Its mention subset covers only the 20 files mentioning `AdelicModel` in `AbcAndZeta`. Nine have aligned identifiers. All line numbers are one-based and token indices are zero-based. These tests use source syntax and lexical comparisons without Lean elaboration.
