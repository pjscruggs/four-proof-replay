"""Compare identifier spellings in maximal GLN and Sernau lexical matches."""

import re
import tarfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field

if __package__:
    from .name_data import CODE, NUMBERED, OUT, ROOT, read, tab
else:
    from name_data import CODE, NUMBERED, OUT, ROOT, read, tab

PUBLIC = OUT.parent / "public"
"""Public lexical scanner directory containing the run ledger and target archive."""

SERNAU = ROOT / "lean-provenance-20261217/SERNAU-ABC/abc.tar.gz"
"""Pinned Sernau abc-lean archive used by the public scan."""

ADELIC = "GaussianModel/AbcAndZeta/Model/Adelic/"
"""GLN directory containing the definition covered by the attribution comment."""

WORD = r"[0-9A-Za-z_'\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u1fff\u2070-\u209f\u2100-\u214f\u2c00-\U0010ffff]+"
"""Word characters accepted by the public scanner, including its Unicode ranges."""

TOKEN = re.compile(r'/-|--[^\n]*|«[^»]*»|"(?:\\.|[^"\\])*"|' + WORD + r"|\S")
"""Ordered lexical alternatives for comments, quoted identifiers, strings, words and punctuation."""

MARK = re.compile(r"/-|-/")
"""Opening and closing delimiters for nested Lean block comments."""

DECLARATIONS = {
    "theorem",
    "lemma",
    "instance",
    "structure",
    "class",
    "inductive",
    "abbrev",
    "axiom",
    "def",
}
"""Declaration keywords used for the lexical heading comparison."""


def keywords() -> set[str]:
    """Read the nonrenameable words registered by add calls in the C++ lexer."""
    lexer = (PUBLIC / "lexer.hpp").read_text(encoding="utf8")
    groups = re.findall(r'add\("([^"]+)"', lexer)
    words = set(" ".join(groups).split())
    assert DECLARATIONS <= words
    return words


def comment_end(data: str, offset: int) -> int:
    """Return the first offset after a balanced block comment, given its opening delimiter's end."""
    depth = 1
    while depth:
        marker = MARK.search(data, offset)
        assert marker is not None, "Unterminated Lean block comment"
        depth += 1 if marker[0] == "/-" else -1
        offset = marker.end()
    return offset


def is_identifier(word: str, fixed: set[str]) -> bool:
    """Apply the scanner's renameability rule to a single token, including quoted names."""
    if word in fixed:
        return False
    return word.startswith("«") or (
        not ("0" <= word[0] <= "9") and re.fullmatch(WORD, word) is not None
    )


def tokens(data: str, fixed: set[str]):
    """Return token text, one-based line and renameability after skipping imports and comments."""
    line = 1
    offset = 0
    import_line = 0
    result = []
    while match := TOKEN.search(data, offset):
        line += data.count("\n", offset, match.start())
        offset = match.end()
        word = match[0]
        if word == "/-":
            offset = comment_end(data, offset)
        elif not result and word == "import":
            import_line = line
        elif line != import_line and not word.startswith("--"):
            result.append((word, line, is_identifier(word, fixed)))
        line += data.count("\n", match.start(), offset)
    return result


def packed(path, fixed, wanted=None):
    """Tokenize all Lean members of an archive or just the requested member paths."""
    data = {}
    with tarfile.open(path, "r|gz", bufsize=1048576) as archive:
        for member in archive:
            if member.name.endswith(".lean") and (wanted is None or member.name in wanted):
                data[member.name] = tokens(archive.extractfile(member).read().decode(), fixed)
    return data


def scopes(path, line, mentions):
    """Yield all overlapping folder, file and attribution scopes for a GLN token."""
    yield "AbcAndZeta"
    if path in mentions:
        yield "AbcAndZeta_mentions"
    if path.startswith(ADELIC):
        yield "Adelic"
        if path == ADELIC + "Defs.lean":
            yield "definition_file"
            if 11 <= line <= 20:
                yield "commented_structure"


def vocabulary():
    """Map compact spellings to GLN and index directed name changes observed in Resolution."""
    versions = defaultdict(set)
    vocab = defaultdict(set)
    for row in read(ROOT / "GLN-audit/vocabulary-sites.tsv"):
        gln, compact, grh, embedded = [row[k] for k in ("GLN", "compact", "GRH", "embedded")]
        if compact != gln:
            vocab[compact].add(gln)
            versions[compact, gln].add("compact_to_GLN")
        if grh == embedded != compact:
            versions[compact, grh].add("compact_to_expanded")
            versions[grh, compact].add("expanded_to_compact")
            if grh != gln:
                versions[grh, gln].add("expanded_to_GLN")
    return vocab, versions


def direct_heading(stream, index):
    """Test whether a token ends a qualified name directly following a declaration keyword."""
    start = index - 1
    while start > 0 and stream[start][0] == "." and stream[start - 1][2]:
        start -= 2
    if start < 0 or stream[start][0] not in DECLARATIONS:
        return False
    return not (index + 2 < len(stream) and stream[index + 1][0] == "." and stream[index + 2][2])


@dataclass
class Inventory:
    """Count GLN identifiers across all scopes, including positions absent from alignments."""

    words: Counter = field(default_factory=Counter)
    """Identifier occurrences per scope."""

    unique: dict = field(default_factory=lambda: defaultdict(set))
    """Distinct identifier spellings per scope."""

    markers: Counter = field(default_factory=Counter)
    """Numbered and coded identifier occurrences by scope."""

    tracked: Counter = field(default_factory=Counter)
    """Occurrences of each name in the compact and GLN vocabularies."""

    first: dict = field(default_factory=dict)
    """Earliest path and line in archive order for each tracked word."""

    def collect(self, gln, mentions, reserved):
        """Record every renameable GLN token once per applicable scope."""
        for path, stream in gln.items():
            for word, line, ident in stream:
                if not ident:
                    continue
                if word in reserved:
                    self.first.setdefault(word, (path, line))
                for area in scopes(path, line, mentions):
                    self.words[area] += 1
                    self.unique[area].add(word)
                    if NUMBERED.fullmatch(word):
                        self.markers[area, "numbered"] += 1
                    if CODE.search(word):
                        self.markers[area, "codes"] += 1
                    if word in reserved:
                        self.tracked[area, word] += 1

    def save(self, vocab, targets):
        """Write vocabulary transfers and lexical markers with scope-specific denominators."""
        tab(
            "transfer.tsv",
            "compact GLN compact_in_AbcAndZeta GLN_in_AbcAndZeta GLN_in_mentions "
            "GLN_in_Adelic GLN_in_structure first_GLN_path line",
            (
                (
                    a,
                    b,
                    self.tracked["AbcAndZeta", a],
                    self.tracked["AbcAndZeta", b],
                    self.tracked["AbcAndZeta_mentions", b],
                    self.tracked["Adelic", b],
                    self.tracked["commented_structure", b],
                    *self.first.get(b, ("", "")),
                )
                for a in sorted(vocab)
                for b in sorted(vocab[a])
            ),
        )
        tab(
            "markers.tsv",
            "scope identifiers distinct numbered codes compact_lexicon_hits GLN_lexicon_hits",
            (
                (
                    area,
                    self.words[area],
                    len(self.unique[area]),
                    self.markers[area, "numbered"],
                    self.markers[area, "codes"],
                    sum(self.tracked[area, w] for w in vocab),
                    sum(self.tracked[area, w] for w in targets),
                )
                for area in sorted(self.words)
            ),
        )


def aligned(row, current, earlier):
    """Verify a saved run against both token streams and yield its identifier positions."""
    x, y, n = [int(row[k]) for k in ("gln_start", "start", "tokens")]
    new = current[x : x + n]
    old = earlier[y : y + n]
    assert len(old) == len(new) == n
    assert (new[0][1], new[-1][1], old[0][1], old[-1][1]) == tuple(
        int(row[k]) for k in ("gln_first", "gln_last", "first", "last")
    )
    assert sum(t[2] for t in new) == sum(t[2] for t in old) == int(row["identifiers"])
    assert sum(a[0] != b[0] for a, b in zip(old, new, strict=True)) == int(row["changed"])
    for j, ((before, line, was_ident), (word, _, ident)) in enumerate(zip(old, new, strict=True)):
        assert was_ident == ident and (ident or word == before)
        if ident:
            yield x + j, y + j, before, line


def alignments(runs, gln, peers):
    """Merge overlapping runs by GLN token, retaining peer positions and heading spellings."""
    positions = defaultdict(set)
    headings = defaultdict(set)
    for row in runs:
        path, peer = row["gln_path"], row["path"]
        for x, y, before, line in aligned(row, gln[path], peers[peer]):
            positions[path, x].add((before, peer, line, y))
            if direct_heading(gln[path], x) and direct_heading(peers[peer], y):
                headings[path, x].add(before)
    return positions, headings


def parallel(versions, earlier, current):
    """List the Resolution changes with the same directed name substitution."""
    return "|".join(sorted(versions.get((earlier, current), ())))


def classify(word: str, prior: set[str]) -> tuple[str, str]:
    """Return the unique earlier reading and verdict, leaving an ambiguous spelling blank."""
    if len(prior) != 1:
        return "", "ambiguous"
    before = next(iter(prior))
    return before, "same" if word == before else "changed"


@dataclass
class Comparison:
    """Summarize aligned GLN positions with their reading ambiguity and heading status."""

    totals: dict = field(default_factory=lambda: defaultdict(Counter))
    """Verdict and heading-length counts for each overlapping scope."""

    folders: dict = field(default_factory=lambda: defaultdict(set))
    """GLN files with at least one aligned identifier per scope."""

    differences: dict = field(default_factory=lambda: defaultdict(Counter))
    """Frequency of each unambiguous spelling change by scope."""

    examples: list = field(default_factory=list)
    """Rows for every changed or ambiguous GLN position."""

    structure: list = field(default_factory=list)
    """All aligned positions in the attributed structure, including agreements."""

    def count(self, area, path, verdict, head, before, word, flag):
        """Count one GLN token, comparing lengths only for unambiguous changed headings."""
        self.folders[area].add(path)
        totals = self.totals[area]
        totals[verdict] += 1
        if head:
            totals["heading_" + verdict] += 1
            if verdict == "changed":
                length = (
                    "shorter"
                    if len(word) < len(before)
                    else "longer"
                    if len(word) > len(before)
                    else "equal"
                )
                totals["length_" + length] += 1
        if verdict == "changed":
            self.differences[area][before, word] += 1
            if flag:
                totals["linked"] += 1

    def collect(self, gln, positions, headings, mentions, versions):
        """Resolve each position once, retaining all earlier witnesses in stable order."""
        for key, witnesses in sorted(positions.items()):
            path, j = key
            word, line, _ = gln[path][j]
            prior = {a for a, _, _, _ in witnesses}
            before, verdict = classify(word, prior)
            head = headings.get(key, set()) == prior
            flag = parallel(versions, before, word) if before != word else ""
            groups = list(scopes(path, line, mentions))
            sites = ",".join(f"{p}:{ln}:{idx}" for _, p, ln, idx in sorted(witnesses))
            row = path, j, line, word, "|".join(sorted(prior)), verdict, int(head), flag, sites
            if verdict != "same":
                self.examples.append(row)
            if "commented_structure" in groups:
                self.structure.append(row)
            for area in groups:
                self.count(area, path, verdict, head, before, word, flag)

    def save(self, words, versions):
        """Write aligned positions, substitution counts, scope summaries and heading lengths."""
        header = "GLN_path token line GLN Sernau verdict heading related_resolution_change Sernau_path_line_token"
        tab("sernau-structure.tsv", header, self.structure)
        tab("sernau-changes.tsv.gz", header, self.examples)
        tab(
            "sernau-pairs.tsv",
            "scope Sernau GLN count resolution_parallel",
            (
                (area, a, b, n, parallel(versions, a, b))
                for area in sorted(self.differences)
                for (a, b), n in self.differences[area].most_common()
            ),
        )
        tab(
            "sernau-summary.tsv",
            "scope GLN_files_with_aligned_names GLN_identifiers aligned same "
            "changed ambiguous heading_same heading_changed heading_ambiguous linked_to_resolution",
            (
                (
                    k,
                    len(self.folders[k]),
                    words[k],
                    t["same"] + t["changed"] + t["ambiguous"],
                    t["same"],
                    t["changed"],
                    t["ambiguous"],
                    t["heading_same"],
                    t["heading_changed"],
                    t["heading_ambiguous"],
                    t["linked"],
                )
                for k, t in sorted(self.totals.items())
            ),
        )
        tab(
            "sernau-lengths.tsv",
            "scope changed_headings GLN_shorter GLN_longer equal_length",
            (
                (
                    k,
                    t["heading_changed"],
                    t["length_shorter"],
                    t["length_longer"],
                    t["length_equal"],
                )
                for k, t in sorted(self.totals.items())
            ),
        )


def main():
    """Replay the 700 Sernau runs against source and rebuild all seven lexical name tables."""
    runs = [r for r in read(PUBLIC / "runs.tsv") if r["snapshot"] == "lsernau--abc-lean"]
    assert len(runs) == 700
    fixed = keywords()
    gln = packed(PUBLIC / "cache/gln.tar.gz", fixed)
    assert sum(map(len, gln.values())) == 911335
    peers = packed(SERNAU, fixed, {r["path"] for r in runs})
    mentions = {r["path"] for r in read(OUT.parent / "credits/files.tsv") if int(r["mentions"])}
    vocab, versions = vocabulary()
    targets = set.union(*vocab.values())
    inventory = Inventory()
    inventory.collect(gln, mentions, set(vocab) | targets)
    positions, headings = alignments(runs, gln, peers)
    comparison = Comparison()
    comparison.collect(gln, positions, headings, mentions, versions)
    comparison.save(inventory.words, versions)
    inventory.save(vocab, targets)
    print("Totals", dict(comparison.totals))
    print("Changes", comparison.differences["AbcAndZeta"].most_common(30))


if __name__ == "__main__":
    main()
