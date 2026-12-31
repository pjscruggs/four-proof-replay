# What the fourth Lean release tells us about the first three

**30 December 2026 · Source comparison · Patrick J. Scruggs’s [first article](https://pjscruggs.dev/lean-provenance/) and [replication package](https://github.com/pjscruggs/three-proof-replay/tree/7e6ea0edb33f470ea906a8f4fc2b6542052bd896)**

**5.88% of the anonymous Langlands release (GLN) matches at least one of the first three releases.** The first three share a library for resolving singularities. GLN carries almost all of that shared material, plus a much larger match with the abc and Zilber–Pink proofs.

The strongest new evidence is a choice of words. Where the November GRH proof and the embedded December Resolution library agree on a name and the standalone copy uses a different one, **GLN takes the standalone heading 3,898 times, introduces a numbered name 119 times and takes the GRH heading zero times**. The fourth release gives us a readable relative of the code behind the 41 results, with signs of further editing.

The only credit in GLN points to a different connection. **Three lines beside the credit appear verbatim in Luke Sernau’s December 18 rewrite.** They have no counterpart under the same tests in the original three releases. The part of GLN with that comment and the part with most of the December 12 overlap are different libraries.

The four releases support a shared development history and several ways of preparing proofs for release. The source files leave the identity of the uploader, the number of private repositories, Anthropic’s approval and the authorship of individual proofs unresolved.

## 1. What changed since the first article

The November [GRH proof](https://math.mit.edu/~drew/grh/) is release 1. [Anonymous Resolution](https://www.math.ias.edu/~bhatt/resolutions/) on December 6 is release 2. [The original 41-result collection](https://math.mit.edu/~drew/alpoge-anon-claude/release/) sent to Andrew Sutherland on December 12 is release 3, called **AAC** for Alpöge–Anonymous–Claude. [GLN](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451) is the anonymous December 29 release. The separate December 18 rewrite is a comparison source. It never enters the four-release totals.

One library appears in **five versions**. I use the first article’s letters. A is GRH, B is the embedded `HironakaResolution` in release 2, C is the standalone `ResolutionCharZero` in the same release, and D is AAC’s coded `R`. The fifth version is GLN’s `AlgebraicGeometry/Resolution`. They address the characteristic-zero case. A match here does not imply reuse of the anonymous positive- or mixed-characteristic results.

I checked the live article against the local source and reran the [published calculations](../three-proof-replay/FINDINGS.md). The main findings reproduce. With C’s module names, 281 of 296 eligible GRH import lists sort alphabetically, up from 39. Substituting C’s words into the same GRH spacing takes 5,834 lines over 100 characters down to 119. In the original four-version sample it takes 5,072 down to zero. These observations support an earlier vocabulary like C’s.

**I would narrow two claims in the article.** C is our best witness to much of the earlier vocabulary. Its public files can still contain later changes. And an import list records the order of an earlier set of names, without identifying who chose them. The claims about Claude generating a particular dictionary, a single development environment or an unauthorized release go beyond what those tests identify. The fourth release provides ways to separate those questions.

## 2. How much code GLN shares

Of **16,369,610 nonblank GLN lines**, the earlier three cover about **962,926 line equivalents, or 5.88%**, across 8,273 files. A line contributes the fraction of its token positions matched. A repeated passage can cover several places in GLN. The last column below instead counts a passage once, using the smallest line weight across copies and deducting supported repeats.

| Earlier counterpart | GLN files touched | GLN lines covered | Share of GLN | Shared, one copy |
|---|---:|---:|---:|---:|
| GRH | 1,553 | 125,472 | 0.766% | 122,527 |
| Anonymous Resolution | 852 | 130,884 | 0.800% | 128,593 |
| AAC | 7,263 | 957,461 | 5.849% | 884,964 |
| Any earlier release | 8,273 | 962,926 | 5.882% | 889,289 |
| All three together | 571 | 120,555 | 0.736% | 118,815 |

These rows overlap. **AAC accounts for 99.43% of the coverage.** GRH and December 6 combined add just 5,465 GLN line equivalents beyond AAC. Conversely, AAC publishes 100,481 paths for 39,600 distinct files. Comparing the same code once per project would inflate the apparent amount of distinct work shared. [All six release pairs](pairs.tsv) · [All 11 disjoint regions](regions.tsv) · [Release sizes](totals.tsv)

The original article put 119,146.19 line equivalents in the three-way intersection. The joint detector revisits allocation, exclusions and repeats. Its comparable three-way total is 118,890.26. Of that total, **118,814.55 also appears in GLN**, leaving 75.71 without a GLN counterpart. That is 99.94% within one accounting system. Subtracting the new four-way number directly from the article’s older three-way figure would conflate two changes.

### Where the matches are

| GLN directory | Nonblank lines | Covered by any | Share of directory | Covered by AAC |
|---|---:|---:|---:|---:|
| AbcConjecture | 615,215 | 567,637 | 92.27% | 567,630 |
| ZilberPink | 158,620 | 153,808 | 96.97% | 153,808 |
| AlgebraicGeometry/Resolution | 137,765 | 129,624 | 94.09% | 129,513 |
| AbelianVarieties | 355,115 | 104,248 | 29.36% | 104,151 |
| Reciprocity | 1,509,894 | 909 | 0.060% | 100 |
| GaussianModel/AbcAndZeta | 53,609 | 0 | 0% | 0 |

The top four account for **99.21%** of all covered GLN positions by line weight. Resolution accounts for 95.84% of the GRH coverage, 98.64% of December 6 coverage and 99.75% of GLN coverage with all three counterparts. The large new connection is in abc and Zilber–Pink, together 75.35% of GLN’s AAC coverage. Only about 100 AAC line equivalents are in `Reciprocity` itself. Calling a theorem from a different folder can take a single line, so these measurements do not quantify mathematical dependence or novelty. [All folders](folders.tsv) · [Every matched GLN file](gln-files.tsv) · [Comment scopes](scope-joint.tsv)

GLN has **129,497 Lean paths** and 18,202,147 physical lines including the challenge. Only 20 distinct GLN bodies are byte-identical to earlier files. Long matches emerge after accounting for names. For example, [`liftStripOf`, lines 67–557](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AbcConjecture/NumberFields/RootDiscriminantBound/Lifts/FlagDerivativeRemoval.lean#L67-L557) aligns with AAC `project-13/src/P/M69856.lean` at the same lines. The 6,996 parser positions include `w107365` for the heading and `w354879` for `hBuild`. [Whole-file identities](../GLN-standalone/evidence/exact.tsv) · [Source coordinates](../GLN-standalone/verified-examples.tsv)

## 3. Which names GLN uses

### Repeating the article’s experiment

I kept the published sample fixed. The same 139 GRH internal import lists can be read with all five vocabularies. A single 33-line block in the [Jacobian criterion](unmatched.tsv) fails the old shape test after a proof edit. The other 5,521 blocks, or 72,340 lines, match across all five. Each width below uses the GRH spaces and line breaks. The positions stay fixed as the words change.

| Names used | Lists in order out of 139 | Lines over 100 | Longest line |
|---|---:|---:|---:|
| A · GRH | 36 | 5,072 | 208 |
| B · Embedded December 6 | 36 | 5,107 | 208 |
| C · Standalone December 6 | **138** | **0** | **100** |
| D · AAC | 16 | 147 | 133 |
| GLN | **138** | **64** | **118** |

GLN and C sort the same 138 lists. The same list remains unsorted with both sets of names. In 5,517 blocks the actual GLN spacing also agrees with A’s. **GLN fits the old layout far better than A or B. C fits even better.** The [64 overlong lines](fixed-overruns.tsv) include a local scalar-tower assumption [called `instSplitBaseChangeRefinementWT`](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AlgebraicGeometry/Resolution/Derivations/SmoothDerivBaseChange.lean#L131) in place of C’s `instTowSWT`. The substitution stretches a 94-character line to 115. [Lists](fixed-imports.tsv) · [All aligned blocks](fixed-blocks.tsv)

Among the 5,521 headings, GLN matches C in 5,401. The fairer comparison asks what happens when **A and B agree and C differs**. Among 4,017 such headings, GLN uses C’s final component in **3,898 (97.04%)**, a numbered label in **119 (2.96%)** and A/B in **zero**. Where all three readable sources agree, GLN makes one further heading change, `isDomain` to `isDomain_res`. Eight other headings split A from B.

A separate [parser comparison](../GLN-audit/VOCABULARY.md) uses commands unique by shape across each readable tree. It finds 61,068 informative identifier positions, including local variables and repeated uses. **58,474 use C, 2,593 use GLN numbers, one uses another name and zero use the A/B final component.** A stricter [check requiring the same pattern of identifier reuse](names/which.tsv) gives the same direction. Whole dotted names occasionally favor A/B. In the broader test all 289 such cases keep the final word and differ only in qualification, as with `map_mul` and `_root_.map_mul`.

The article’s original 98 coded-name predictions supply another test. GLN prints the predicted C spelling in **1,380 of 1,393 positions across 94 codes**. All 13 exceptions across the other four codes have numbered labels. For example, [`coSupport_comap`](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AlgebraicGeometry/Resolution/Derivations/OrderComap.lean#L97) agrees with the prediction for `w193103` where A/B have `orderAtLeastLocus_comap`. [Complete predictions](fixed-predictions.tsv)

### What survives outside Resolution

Across [72,735 GLN declaration headings aligned with AAC](names/pairwise.tsv), 68,075 have a different, coded AAC name, 2,048 keep the same final spelling, 10 change another word and 2,602 have competing earlier readings. This is a sample of complete, consistently matched commands. Common local variables and library words often stay the same. They explain why counting all identifier tokens yields much more apparent agreement than counting headings.

Outside Resolution, a [separate dictionary test](../GLN-standalone/names/REPORT.md) found **25,835 previously unresolved AAC codes** with a consistent GLN reading supported by multiple files under two scans. In AAC files held out of that dictionary-building comparison, candidate lengths predicted the exact position and size of 194 of 199 unusual gaps. The earlier editorial aliases got 13 right. There are real exceptions. A [more local test](../GLN-standalone/direct-check/REPORT.md) found four conflicts among 97 informative width bounds. A width can support many words. It cannot authenticate an exact original.

This is good evidence that GLN preserves information about the readable source behind the coded proofs. The word “original” needs care. An unseen ancestor, a sibling copy and a reconstruction from multiple sources could all preserve such information. There is no A/B-versus-C spelling test for most abc or Zilber–Pink declarations, since none of those three readable witnesses has a relevant counterpart there.


## 4. The only credit, and the public match it leads to

The [only Lean comment](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean#L8-L24) in GLN is on line 10 of `GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean`.

> Alpöge–Anonymous–Claude's cheekily-named Nov. 2026 "Number Theory of Everything"

This is joint credit for a named theory. It gives no division of labor between Levent Alpöge, Anonymous and Claude. It does not specify who wrote the comment or the Lean. **The nearest defensible code reference is `AdelicModel`.** Line 11 scopes a parameter. Lines 12–20 define the structure, extending `GaussianModel` with generation and variance assumptions, lattices, an interval condition, a height and an invariance law. Lines 22 and 24 register instances and state a separate theorem. The comment gives no boundaries authorizing attribution of whole files, let alone the project.

| Scope tested, widening from the comment | Files | Nonblank lines | Covered by original three |
|---|---:|---:|---:|
| Nearest declaration, lines 11–20 | 1 | 10 | 0 |
| File containing it | 1 | 18 | 0 |
| Adelic directory | 14 | 1,576 | 0 |
| Model directory | 60 | 7,630 | 0 |
| GaussianModel/AbcAndZeta | 341 | 53,609 | 0 |
| Files explicitly mentioning AdelicModel | 48 | 7,156 | 0 |
| Entire GaussianModel tree | 26,908 | 2,914,986 | 20.38 |

The sets overlap. Eight files account for the 20.38 line equivalents, all outside `AbcAndZeta`. They are short fragments such as two instances of a [98-token pattern](scope-witnesses.tsv) aligned with a single GRH passage. GRH’s apparent name hits are the plural `GlobalTheory.AdelicModels`. There is no reliable basis here for a choice between the A/B and C dictionaries. [Exact scopes](scope-joint.tsv) · [Comment and uses](credits/README.md)

This negative result survives a shorter test. I checked the [structure and individual fragments](names/adelic-check.tsv) against all 253,181 distinct bodies in the first three releases. Neither the 110 parser leaves of lines 11–20 nor the 57 leaves of lines 16–18 have a counterpart even with every identifier independently masked. This rules out this particular form of simple renaming in those sources. Rewritten statements or a different formalization of the same idea could escape the test.

### The December 18 connection

[Luke Sernau’s `abc-lean`](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/README.md#L5-L8) calls itself a simplification of AAC, and [explains](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/ATTRIBUTION.md#L1-L7) that the published proofs served as a guide. The [MIT verification page](https://math.mit.edu/~drew/abc-lean/) dated December 20 pins the December 18 revision. This is independent evidence that the counterpart existed before GLN’s December 28 verification build and December 29 public release.

Compare [GLN lines 12–20](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean#L12-L20) with [Sernau lines 52–85](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Model/Adelic/Defs.lean#L52-L85).

| Feature | Sernau | GLN |
|---|---|---|
| Declaration and parent | `AdelicModel extends GaussianModel K` | Same |
| Early fields | Density and a truncation bound | Generation and normalized variance instances |
| Lattice argument | `GlobalLattices toGaussianModel` | `GlobalLattices action` |
| `lattice_step_mem_uIcc` | Lines 70–72 | **Lines 16–18 identical, including indentation** |
| Degree or height | `η` and laws | `degree` and `deg_action` |

The exact three lines give 60 lexical tokens and all 31 identifier occurrences agree. With the preceding field and comments removed, 63 of 64 tokens and **33 of 34 identifier occurrences** agree. That covers 64 of the 123 lexical tokens in the adjacent declaration. The different lattice argument could reflect a change to the interface. It is unsafe to treat the two expressions as equivalent merely because they align. The 60 lexical tokens and 57 parser leaves above count the same text using different tokenizers. [Every aligned identifier](names/sernau-structure.tsv)

The search covered **92 nonempty public snapshots from 80 repositories**, about 1.27 million Lean file entries, plus the original 23 archives. Eight paths in five repositories have the three identical lines. The seven other paths identify the same Sernau revision in headers or notices. The [dated links and hashes](public/field.tsv) include the four additional repositories. This is one documented family. A commit date alone cannot prove when a file first became public. The Sernau evidence is stronger because of the earlier MIT record.

The nearest text has no match in the original AAC, the two readable AAC editions in the search, or the earlier GRH and December 6 releases at these thresholds. The evidence places this implementation much closer to the December 18 rewrite. Public reuse and a shared earlier draft are both plausible. The November label may date an idea. It does not date the matching lines.

### How far the public correspondence extends

The short test used a 24-token minimum only for the ten adjacent lines. A second search required at least 80 consecutive tokens with consistent one-to-one renaming. It removed comments, leading imports and spacing, retained syntax and numbers, then compared the tokens directly. Percentages in this table count distinct GLN lexical positions. They should be kept separate from the four-release line estimates.

| GLN scope versus abc-lean | Files touched | GLN tokens covered | Share |
|---|---:|---:|---:|
| Adelic | 3 of 14 | 412 / 27,622 | 1.49% |
| Model | 34 of 60 | 15,892 / 135,054 | 11.77% |
| AbcAndZeta | 197 of 341 | 98,726 / 911,335 | 10.83% |
| AbcAndZeta, literal runs only | 126 of 341 | 38,034 / 911,335 | 4.17% |
| AbcAndZeta, at least 160 tokens | 87 of 341 | 43,906 / 911,335 | 4.82% |
| Top-level ForMathlib | 326 of 767 | 183,805 / 1,581,499 | 11.62% |
| Reciprocity | 1 of 5,016 | 99 / 29,842,782 | 0.00033% |

The whole-release comparison below also counts the 64-token field. The longest `AbcAndZeta` run has one difference in **924 tokens** between [GLN](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/ModuloPrime/Family/Basic.lean#L31-L102) and [Sernau](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/ModP/Family/Basic.lean#L58-L149). The other public matches together add only 27 GLN positions beyond Sernau in this folder. An independent [literal search](sernau-summary.tsv) found 3,008 physical lines in 198 files covered by identical three-line windows, including the comment-adjacent field. Its length and whitespace requirements differ from the 80-token test. [Public methods and sources](public/README.md) · [Breakdown by folder](public/sernau.tsv) · [Other roots](public/other-roots/summary.tsv)

**The naming here is mostly shared with Sernau.** Across those 699 longer runs and the one shorter field, [40,226 GLN identifier positions](names/sernau-summary.tsv) align. Of these, 39,049 agree, 1,163 differ and 14 have competing readings. Of 940 heading positions, 826 agree, 110 differ and four are ambiguous. GLN uses a shorter heading 57 times and a longer one 48 times, with five length ties. `PPFormula` corresponds to `PositivePrimitiveFormula`, while `depthShift` corresponds to `shift`.

Neither numbered Resolution labels nor AAC-style codes appear in this folder under the [marker tests](names/markers.tsv). None of the observed changes supplies a direct A/B-versus-C contrast. Only 313 of 52,743 nonblank, non-import lines exceed 100 characters here (0.59%), compared with 35.53% in the rest of `GaussianModel`. The evidence fits a compact, readable source with some local changes. It cannot classify this definition as an unedited private original or identify a specific Anthropic process.

### What that code does in the fourth proof

The field belongs to a model [constructed in `AdelicModel.nonempty`](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/Model/Adelic/Main.lean#L26-L46). I found [99 explicit uses or declarations](credits/mentions.tsv) in 48 files. Twenty are under `AbcAndZeta`, 24 under `Reciprocity/FontaineMazur` and four under `AutomorphicForms/EigenvalueOneQuarter`. Four modules import the definition directly, and 2,279 depend on it transitively excluding the file itself. These are different measures of reach.

A particularly clear example links [the zeta argument](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AbcAndZeta/Zeta/CastelnuovoSeveri.lean#L80-L135) and [Fontaine–Mazur](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Reciprocity/FontaineMazur/Primes/CastelnuovoSeveri.lean#L9-L65). Both call the construction. **52 of 54 proof lines are identical**, including indentation. One version asks for a prime above zero and discards the bound. The other asks for a prime above an arbitrary input and retains the bound. An [eigenvalue argument](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AutomorphicForms/EigenvalueOneQuarter/Model/InvariantHeightModelPrice.lean#L5-L14) uses the interval condition at every natural index instead of just 1. The [28 explicit-mention files outside the folder plus one variant](credits/outside-targets.tsv) had no 80-token matches in the comparison corpus. GLN develops uses beyond the public text we located.


### How much of Sernau’s abc matches the four releases?

I compared all 2,515 files of Sernau’s abc with each release. I compared maximal runs of consecutive lexical tokens, allowing consistent renaming. Within a passage, each identifier must correspond to the same identifier throughout, in both directions. I counted runs of 80 tokens or more. For runs of 64 to 79 tokens, I required all but at most one token to match exactly. Changing the same name twice counts as two differences. Here I count positions on the **abc side**. Each matched token contributes one divided by the number of tokens on its line. Overlapping passages count each position once. The denominator is 488,736 nonblank abc lines.

| Release | Matching passages | abc line equivalents |
|---|---:|---:|
| GLN | 2,405 | 18,186.57 |
| AAC | 424 | 604.19 |
| GRH | 3 | 13.66 |
| December 6 Resolution | 0 | 0 |
| Any of the four | 2,832 | 18,718.31 |

[GLN accounts for 3.72% of abc](rewrite/coverage.tsv). Across all four releases the share is 3.83%. The GLN matches span 554 abc files and 572 GLN files. Only [14 of those GLN files](rewrite/affected.tsv) contributed to the earlier four-release comparison. [Setting all 572 aside](rewrite/exclusions.tsv) leaves **99.891%** of GLN’s overlap with at least one earlier release and **all** of its overlap with all three. If I also discard matches involving files on the earlier side that share a qualifying passage with abc, 99.850% of the original 962,926.22 line equivalents remain.

### Did Sernau reproduce the names behind the AAC codes?

I used just the December 12 arithmetic proofs and December 18 abc to [pair 332 declarations](rewrite/proposals.tsv) by the structure of their statements. Then I consulted the GLN readings of the codes. I required the proposed spelling to be absent even as a substring in the earlier three releases and four Mathlib versions. At least two GLN files still had to support it after I set aside [1,873 files](rewrite/linked.tsv) with possible connections to Sernau.

Of [24 qualifying pairs](rewrite/cases.tsv), **five names agreed and 19 differed**. Four of the agreements also have Sernau’s exact statement in one of the two GLN directories set aside in full. [Requiring an aligned declaration outside the excluded files and a spelling absent from all of them](rewrite/counts.tsv) leaves one agreement in 11 pairs, `jInvariant_mul_discriminant`. Starting again with all 24 and removing every abc file with a qualifying GLN match leaves five pairs and no agreements.

GLN appeared eleven days after Sernau’s abc. The two earlier public releases suffice to propose all five matching names, so GLN could have acquired those spellings from abc. The test cannot establish which way the names travelled or whether Sernau saw an unobfuscated copy. [Methods, inputs and replay instructions](rewrite/README.md)

## 5. What the development process left behind

### A module graph can survive a change of vocabulary

Pair the only root of AAC’s `R` with GLN’s Resolution root. Pair their first imports, then their second imports, continuing recursively and rejecting inconsistent revisits. This [recovers all 498 modules](../GLN-audit/by-imports.tsv) and all **5,541 internal imports in order** without looking at a proof, filename mapping or dictionary. A body-based comparison gives the same pairing. Counting only lists of at least two imports within the library, 19 of 440 AAC lists sort by their codes and all 440 sort by GLN paths. Including external imports would test a different convention.

Among 8,795 declaration-bearing commands, 8,785 preserve both the nonidentifier tokens and the pattern of identifier reuse. Five more preserve the former. Only [five](../GLN-audit/changes.tsv) change the other tokens, including three cases in which a different tensor-product induction principle makes a zero case unnecessary. At file level 493 of 498 agree after masking names. The graph says more about correspondence than the coverage threshold. The joint line detector credits 497 files, holding out one short match in `BlowupIsoOffCenter` without full pairwise support.

The [earlier reconstruction](../GLN-audit/hKs.tsv) predicted a combination of the C variable `hKs` and a final method call written with dot notation as in the expanded versions. [GLN lines 68–75](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AlgebraicGeometry/Resolution/Principalization/DivisorReduction/GoingUpBasics.lean#L68-L75) agree with the eight reconstructed lines character for character. The statement uses a different predicate. This is why calling GLN simply a renamed copy of C loses information. In implementation it is especially close to D. In vocabulary it is especially close to C.

### Many other import lists survive unsorted

I tested the generality of the first article’s order argument. I matched AAC file bodies to a unique GLN body by preserving punctuation, numbers, selected keywords and the pattern of repeated words after removing initial imports. The lexical test requires at least 96 tokens and eight different replaceable words. I then substituted GLN paths into AAC lists of two or more internal targets, requiring every target to match. Each distinct caller body and resolved target sequence counts once.

For the much larger AAC `P` tree, only **643 of 1,691** such lists sort under GLN names, versus 575 under the codes. Some 311 actually lose sorted order. Restrict to the 1,220 cases where the caller also has a body match. **1,214 reproduce the actual GLN internal imports exactly, including 775 unsorted lists.** Six differ in membership. The [published list in Parallelism](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AbcConjecture/NumberFields/ThetaHeights/ThetaFamily/Parallelism.lean#L1-L4) is one example. In the smaller `R` sample eligible under this stricter body test, all 41 lists sort under GLN names.

This contrast gives two checks on the same hypothesis. Ordered imports can reveal a vocabulary in the Resolution component. Elsewhere an unusual order preserved through a rename also identifies a common source. A single repository-wide alphabetization rule would predict a very different result. [Selection](order-summary.tsv) · [Translated lists](order-outside.tsv) · [Actual GLN comparison](published-summary.tsv) · [Every caller](order-published.tsv)

### The new names give away the order of older names

Within GLN Resolution, 192 words have numbered endings such as `Def11`, `Field2` or `_lemma4`. Take every comparable pair with the same case-sensitive prefix and ask whether the smaller number belonged to the alphabetically earlier C name. **All 1,379 comparisons do.** On the common set where the earlier readings are unambiguous, C gets 916 of 916, A and B each get 791, and AAC’s literal codes get 455. An [independent alignment](../GLN-audit/independent.tsv) without the reconstructed dictionary recovers 191 labels and 1,378 of 1,378 ordered pairs. The pairs reuse names and are statistically dependent.

A particularly revealing [example](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AlgebraicGeometry/Resolution/Resolution/Extract.lean#L62-L74) is `resolutionDef11` before `resolutionDef17`. C’s `aliveIdeal` precedes `aliveScheme`, whereas A/B’s `strictTransformIdeal` follows `strictTransform`. GLN even leaves `aliveIdeal_zero` and `aliveIdeal_succ` beside the replacement. The numbering preserves information about a C-like vocabulary that is missing from the literal AAC codes. The numbering could come from such a source or from a table retaining that order. [Ordering test](../GLN-audit/order.tsv) · [All readings](../GLN-audit/numbered.tsv)

### A renaming choice travels between mathematical subjects

For 190 of the 192 numbered labels the joint ledger contains aligned AAC codes. All 3,710 candidate readings agree with the mapping. **Three of those mappings also occur outside Resolution.** All 31 outside readings, representing 27 distinct GLN positions, preserve it.

| Earlier readable word | AAC | GLN | Aligned GLN readings outside Resolution |
|---|---|---|---:|
| `hcen` | `w362383` | `descentField1` | 7 |
| `hgam` | `w152636` | `descentField2` | 18 |
| `hDense` | `w167755` | `hPartsDef4` | 6 |

In [a Zilber–Pink proof](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ZilberPink/ModularCurves/Analysis/LocalCover.lean#L207), GLN chooses a center and calls the accompanying local hypothesis `descentField1`. In a [second proof](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ZilberPink/Siegel/AxSchanuel/Lemmas/Subharmonic/LogarithmicGrowth.lean#L50) it names a ball-membership fact. Every one of the 606 earlier readable alignments with `w362383` has `hcen`. These are spelling associations, not claims that all 606 uses refer to the same Lean object. [Name mapping](names/crosswalk.tsv) · [Outside witnesses](names/outside.tsv)

The same effect can make names longer. An ideal sheaf called `Aid` in all three earlier readable trees becomes [`AsaiFrobeniusLemmas`](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AlgebraicGeometry/Resolution/Principalization/MarkedOrderReduction/OrderRedStepBaseChange.lean#L232-L236), a name that makes sense [as a namespace in automorphic forms](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AutomorphicForms/GeneralLinear/NumberFields/AutomorphicForms/AsaiLifts/SatakeLemmas.lean#L14). In the other direction, a local GRH assumption called `t2Space_cuspAdeles` becomes `instT2` in GLN. These mismatches are consistent with replacement by spelling across scopes, possibly using different dictionaries at different times.

### GLN appears to integrate components with different histories

A second connection to the December 18 rewrite is visible in `ForMathlib`. In **265 of 326** files with an 80-token Sernau match, a matching file also has the same path after replacing `ForMathlib/` with `src/Lib/`. An [872-token stretch in GLN](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/WittVector/UniversalProperty.lean#L18-L66) agrees literally with [Sernau](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/Lib/WittVector/UniversalProperty.lean#L37-L95). The three tested Mathlib revisions and Sernau’s GRH rewrite supply no overlapping 80-token matches at those same positions. This leaves open shorter upstream passages and other revisions.

GLN and AAC target Lean 4.34.1. Sernau’s rewrite targets 4.36.0. GLN’s [`later_mathlib` macro](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Compatibility02/ScopedAutomation.lean#L77-L81) changes simplification and instance-search settings. In `ForMathlib`, 148 of 190 files invoking it match Sernau, versus 178 of 577 others. That association is specific to the folder. Inside `AbcAndZeta` the corresponding proportions are 108 of 211 versus 89 of 130. Compatibility work is a plausible part of the integration story. The macro cannot date a transfer. [Controls](path-controls.tsv) · [Separate study of ForMathlib](../GLN-ForMathlib/REPORT.md)

## 6. What the fourth proof actually presents

GLN packages a family of claims about general linear groups over number fields, including both directions of reciprocity, analytic properties of L-functions, Ramanujan–Selberg, and results about motives. There are **29 explicitly named `Results.*` targets** among 3,858 comparator entries. Several bundle other statements. The count of names cannot be read as a count of independent mathematical breakthroughs. [Target list and statement locations](credits/targets.tsv) · [Author’s description](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/README.md) · [Comparator](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/comparator.json#L1-L34)

The solution entry point `Results.All` reaches all 129,496 solution files through source imports. The separate `Challenge.lean` contains all 516 textual `sorry` markers. The 29 named challenge statements match their solution statement prefixes even in spacing. A source scan found no standalone `sorry`, `admit`, `sorryAx` or `axiom` in the solution. The import graph shows that GLN actually [uses the Resolution result](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Results/Clauses/EtaleCohomology/SmoothProper/Resolution.lean#L21-L31), while leaving the necessity of each individual dependency open.

One packaging detail is unusually specific. The [challenge](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Challenge.lean#L7185-L7250) uses a custom `new_file` command 643 times. Only two calls supply a module name. One switches to the solution module ending in `DedekindDomain.CompletionBaseChange`. It includes five of [six consecutive private instances](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AlgebraicGeometry/CurvesAndAbelianSchemes/Definitions/DedekindDomain/CompletionBaseChange.lean#L505-L514), opens those names and switches back to `Challenge`. This is [direct evidence](credits/assembly.tsv) of selective assembly with attention to Lean’s naming context.

I did not build the 18-million-line library or verify the mathematical formulations. At **15:04 UTC on December 30**, [Sutherland’s independent report](https://math.mit.edu/~drew/gln/) recorded six checks passed, two without a verdict because of export size, and no rejection. The comparator pass used a changed allocator setting. The [source commit](https://github.com/constantterm/gln/commit/2e2c0bfdd88ec0fd0bc137d3b503558aeb2d7474) checked there differs from [our pin](https://github.com/constantterm/gln/commit/9924a353b78b2920c20fdf585ae0e302d6206451) only by the addition of a README. Whether the challenge accurately captures the advertised mathematics remains a separate question.

## 7. What we can infer about externalization

| Observation | Best-supported interpretation | What it cannot settle |
|---|---|---|
| A and B use expanded names, but C restores import order and short lines | A and B preserve formatting from a more compact vocabulary | Whether the names were chosen by Claude, another program or an editor |
| The December 6 project ships both B and C | Components with different editing histories can coexist inside one release | Whether C itself is untouched, who sent it, or why |
| D codes headings while leaving informative gaps and local names | Programmatic renaming preserved recoverable information about earlier spellings | The complete dictionary or every step of its creation |
| GLN pairs C-like vocabulary with D-like structure and fresh cross-folder substitutions | The public GLN text has itself undergone selective transformations | Which organization operated them or whether they were required |
| Sernau and GLN share the comment-adjacent field and stretches of library code | There was already a readable public counterpart for this part of GLN | Whether GLN used that public copy, a common draft or both |

The direct testimony has narrower scope than the speculation. In [his December 14 account](https://x.com/__alpoge__/status/2132615618272886987) and [December 18 explanation](https://x.com/__alpoge__/status/2134034224642773475), Alpöge describes difficulties cleaning up GRH and a programmatic approach to making the 41-result release shareable quickly. [Quanta’s account](https://www.quantamagazine.org/updates/transformation/among-a-new-set-of-huge-ai-generated-proofs-evidence-of-intentional-obfuscation/) reports Sutherland’s understanding of the motivation. Those statements support different preparation histories for the two attributed releases. They supply no official word list or policy for the anonymous ones.

Across 382,666 distinct source bodies, the first three have no literal Lean comment openers and GLN has one. That is consistent with comment stripping or source generation from text already lacking comments. The Sernau counterpart has extensive prose surrounding identical code. We cannot distinguish an exception in a filter from a comment added after processing.

**The most economical reading is a set of related working libraries, reused at different revisions, with name changes, compatibility edits and challenge assembly occurring as separate operations.** This accounts for the mixture of compact and expanded names, the near identity of the AAC and GLN graphs, and the public Sernau connection. A literal copy of the coded release alone would not explain the recovered words or their order. Public releases plus reconstruction or a shared draft remain viable alternatives to a single private checkout.

The first article’s question about identity remains open. The evidence is much stronger for a common source history than for any specific story about an employee, authorization, a corporate publicity plan, a particular model, or intent to conceal reuse. **A release can have been edited for publication and still preserve enough detail to reveal its relationship to other releases.** That is the clearest finding about externalization.

---

[Reproduction and limitations](README.md) · [Identifier study](names/README.md) · [Comment and proof audit](credits/README.md) · [Public repository search](public/README.md) · [Four-release method](../Lean-clones/leanclone/multi/FULL.md)

