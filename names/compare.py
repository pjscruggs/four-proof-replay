"""Compare GLN identifiers in whole commands aligned by a one-to-one renaming."""

import bisect
import itertools
import re
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache, partial

if __package__:
    from .name_data import BOUNDARY, CODE, NUMBERED, RECORD, analysis, document_info, tab
else:
    from name_data import BOUNDARY, CODE, NUMBERED, RECORD, analysis, document_info, tab

DECLARATIONS = {
    "theorem",
    "lemma",
    "def",
    "abbrev",
    "inductive",
    "class",
    "structure",
    "opaque",
    "instance",
    "axiom",
}
"""Fixed Lean atoms that may introduce the heading identifier of a command."""

VARIANTS = ("standalone", "GRH", "embedded")
"""Earlier Resolution versions in compact, GRH and embedded comparison order."""

VERDICTS = (
    "shared_same",
    "shared_changed",
    "earlier_split",
    "ambiguous",
    "compact",
    "expanded",
    "numbered",
    "other",
)
"""Resolution table order, with distinct spelling tuples reported for the last four cases."""


def commands(db, doc: int) -> dict:
    """Group a compressed parser stream by command start, retaining one-based line numbers."""
    raw, packed = db.execute(
        "select raw_zlib, records from body join syntax using(doc) where doc=?", (doc,)
    ).fetchone()
    source = zlib.decompress(raw)
    lines = [match.start() for match in re.finditer(b"\n", source)]
    result = {}
    index = 0
    leaves = []
    for a, b, kind in RECORD.iter_unpack(zlib.decompress(packed)):
        if a == BOUNDARY:
            leaves = []
            result[index] = leaves
        else:
            leaves.append((kind, source[a:b].decode(), bisect.bisect_left(lines, a) + 1))
            index += 1
    return result


def signature(leaves):
    """Number identifiers by first appearance, rejecting unknown kinds and small vocabularies."""
    ids = {}
    shape = tuple(
        text if kind == 1 else ids.setdefault(text, len(ids)) if kind == 2 else None
        for kind, text, _ in leaves
    )
    return shape if len(ids) >= 8 and None not in shape else None


def gather(db):
    """Coalesce adjacent direct placements sharing a GLN document, peer and alignment shift."""
    sql = """select a.doc,a.start,a.stop,b.doc,b.start from instance a
      join instance b using(uid) join unit using(uid)
      join document l on l.doc=a.doc join document r on r.doc=b.doc
      where l.bit=8 and r.bit & 7 and unit.status='direct' and a.links & r.bit and b.links & 8
      order by a.doc,b.doc,b.start-a.start,a.start"""
    for doc, group in itertools.groupby(db.execute(sql), key=lambda row: row[0]):
        spans = defaultdict(list)
        for _, start, stop, peer, other in group:
            ranges = spans[peer, other - start]
            if ranges and start == ranges[-1][1]:
                ranges[-1][1] = stop
            else:
                ranges.append([start, stop])
        yield doc, spans


def matches(current, starts, earlier, delta, ranges):
    """Yield aligned command starts with at least 32 leaves and identical renaming signatures."""
    for a, b in ranges:
        for start in starts[bisect.bisect_left(starts, a) : bisect.bisect_left(starts, b)]:
            leaves = current[start]
            if len(leaves) < 32 or start + len(leaves) > b:
                continue
            other = start + delta
            if other not in earlier or len(earlier[other]) != len(leaves):
                continue
            sig = signature(leaves)
            if sig is not None and signature(earlier[other]) == sig:
                yield start, other


def heading(leaves) -> int:
    """Find the first identifier immediately after a declaration keyword, or return −1."""
    for j in range(1, len(leaves)):
        if leaves[j - 1][0] == 1 and leaves[j - 1][1] in DECLARATIONS and leaves[j][0] == 2:
            return j
    return -1


@dataclass
class Command:
    """A complete GLN command together with all its matching earlier placements."""

    doc: int
    """GLN body ID in the four-release analysis."""

    path: str
    """First archive location for the GLN body."""

    start: int
    """Zero-based leaf index of the first token in the command."""

    leaves: list
    """Parser kind, exact spelling and one-based line of each GLN token."""

    peers: dict
    """Earlier variants mapped to lists of document IDs, start indices and token lists."""

    @property
    def folder(self):
        """Treat the GLN Resolution subtree separately from the rest of AlgebraicGeometry."""
        if self.path.startswith("AlgebraicGeometry/Resolution/"):
            return "Resolution"
        return self.path.split("/")[0]

    def ledger_row(self, head):
        """Serialize the command with each aligned placement in stable source order."""
        partners = "|".join(
            f"{key}/{doc}/{start}"
            for key in sorted(self.peers)
            for doc, start, _ in self.peers[key]
        )
        return self.doc, self.start, self.leaves[0][2], len(self.leaves), head, partners


def pairs(db):
    """Yield one GLN command at a time, grouping repeated earlier placements by variant."""
    load = lru_cache(96)(partial(commands, db))
    info = lru_cache(53000)(partial(document_info, db))
    for count, (doc, spans) in enumerate(gather(db)):
        if count % 1000 == 0:
            print("files:", count, flush=True)
        current = load(doc)
        starts = sorted(current)
        grouped = defaultdict(lambda: defaultdict(list))
        for (peer, delta), ranges in spans.items():
            source, _ = info(peer)
            earlier = load(peer)
            for start, other in matches(current, starts, earlier, delta, ranges):
                grouped[start][source].append((peer, other, earlier[other]))
        for start, peers in sorted(grouped.items()):
            yield Command(doc, info(doc)[1], start, current[start], peers)


def tail(word: str) -> str:
    """Strip a qualified Lean identifier down to its last dotted component."""
    return word.rsplit(".", 1)[-1]


def label(current: str, alternatives: set[str]) -> str:
    """Classify one GLN spelling against all earlier readings from a single source."""
    if len(alternatives) != 1:
        return "ambiguous"
    earlier = next(iter(alternatives))
    if current == earlier:
        return "same"
    if CODE.search(earlier):
        return "coded"
    if NUMBERED.fullmatch(tail(current)):
        return "numbered"
    return "other_change"


@dataclass
class Pairwise:
    """Count each GLN identifier once per earlier variant, even with repeated placements."""

    counts: dict = field(default_factory=lambda: defaultdict(Counter))
    """Position, command and heading totals for each earlier variant and GLN folder."""

    docs: dict = field(default_factory=lambda: defaultdict(set))
    """Distinct GLN body IDs by variant and folder."""

    heads: list = field(default_factory=list)
    """Heading-level evidence including exact spellings and all peer locations."""

    changes: dict = field(default_factory=lambda: defaultdict(Counter))
    """Most frequent final-component changes outside coded and numbered classes."""

    def record(self, cmd, ids, head):
        """Accumulate both whole-name and final-component verdicts, with source witnesses."""
        folder = cmd.folder
        for src, placements in cmd.peers.items():
            keys = [(src, folder), (src, "ALL")]
            for key in keys:
                self.docs[key].add(cmd.doc)
                self.counts[key]["commands"] += 1
            for j in ids:
                _, word, line = cmd.leaves[j]
                other = {leaves[j][1] for _, _, leaves in placements}
                opposite = {tail(name) for name in other}
                result = label(tail(word), opposite)
                whole = label(word, other)
                if j == head:
                    locations = ",".join(f"{d}:{leaves[j][2]}" for d, _, leaves in placements)
                    self.heads.append(
                        (
                            src,
                            folder,
                            cmd.doc,
                            line,
                            cmd.start,
                            len(cmd.leaves),
                            cmd.leaves[j - 1][1],
                            word,
                            "|".join(sorted(other)),
                            result,
                            whole,
                            locations,
                            cmd.path,
                        )
                    )
                for key in keys:
                    self.count_position(key, result, whole, j == head)
                if result == "other_change":
                    self.changes[src, folder][tail(word), next(iter(opposite))] += 1

    def count_position(self, key, result, whole, is_heading):
        """Increment both spelling measures and the heading subset where applicable."""
        counts = self.counts[key]
        counts["positions"] += 1
        counts[result] += 1
        counts["whole_" + whole] += 1
        if is_heading:
            counts["headings"] += 1
            counts["head_" + result] += 1
            counts["whole_head_" + whole] += 1

    def save(self):
        """Write pairwise totals, heading evidence and the top 40 changes per folder."""
        cols = [
            "commands",
            "positions",
            "same",
            "coded",
            "numbered",
            "other_change",
            "ambiguous",
            "headings",
            "head_same",
            "head_coded",
            "head_numbered",
            "head_other_change",
            "head_ambiguous",
        ]
        cols += ["whole_" + c for c in cols if c not in ("commands", "positions", "headings")]
        tab(
            "pairwise.tsv",
            "earlier GLN_folder docs " + " ".join(cols),
            (
                (*key, len(self.docs[key]), *(values[c] for c in cols))
                for key, values in sorted(self.counts.items())
            ),
        )
        tab(
            "headings.tsv.gz",
            "earlier GLN_folder GLN_doc line token leaves kind GLN_token earlier_tokens "
            "final_comparison whole_comparison earlier_doc_line GLN_path",
            self.heads,
        )
        tab(
            "changes.tsv",
            "earlier GLN_folder GLN earlier_word positions",
            (
                (*key, a, b, n)
                for key in sorted(self.changes)
                for (a, b), n in self.changes[key].most_common(40)
            ),
        )


def verdict(current, compact, grh, embedded):
    """Distinguish disagreement among earlier versions from GLN's choice of spelling."""
    if grh != embedded:
        return "earlier_split"
    if compact == grh:
        return "shared_same" if current == compact else "shared_changed"
    if current == compact:
        return "compact"
    if current == grh:
        return "expanded"
    if NUMBERED.fullmatch(tail(current)):
        return "numbered"
    return "other"


@dataclass
class Resolution:
    """Compare GLN with the compact version and two earlier expanded alternatives."""

    counts: dict = field(default_factory=lambda: defaultdict(Counter))
    """Verdicts by whole token or final component, across all roles or headings only."""

    spellings: dict = field(default_factory=lambda: defaultdict(set))
    """Distinct four-version spelling tuples for each discriminating verdict."""

    interesting: list = field(default_factory=list)
    """Expanded and unexplained choices plus headings separating compact and expanded forms."""

    by_compact: dict = field(default_factory=lambda: defaultdict(set))
    """Pairs of GLN and expanded headings indexed by the compact final component."""

    def record(self, cmd, index, is_heading):
        """Compare one position twice, collapsing equivalent qualified names only in final mode."""
        word = cmd.leaves[index][1]
        peers = [{v[index][1] for _, _, v in cmd.peers[key]} for key in VARIANTS]
        final = [{tail(name) for name in names} for names in peers]
        self.compare(cmd, index, is_heading, "final", tail(word), final)
        self.compare(cmd, index, is_heading, "whole", word, peers)

    def compare(self, cmd, index, is_heading, mode, current, alternatives):
        """Count ambiguity separately and retain examples of diagnostic name choices."""
        roles = ("all", "heading") if is_heading else ("all",)
        if any(len(names) != 1 for names in alternatives):
            for role in roles:
                self.counts[mode, role]["ambiguous"] += 1
            return
        compact, grh, embedded = [next(iter(names)) for names in alternatives]
        names = current, compact, grh, embedded
        result = verdict(*names)
        for role in roles:
            self.counts[mode, role][result] += 1
            if result in VERDICTS[-4:]:
                self.spellings[mode, role, result].add(names)
        self.example(cmd, index, is_heading, mode, names, result)

    def example(self, cmd, index, is_heading, mode, names, result):
        """Save a witness when the two earlier forms compete or GLN uses an unexpected form."""
        current, compact, grh, embedded = names
        diagnostic = is_heading and mode == "final" and compact != grh == embedded
        if diagnostic:
            self.by_compact[compact].add((current, grh))
        if diagnostic or result in ("expanded", "other"):
            self.interesting.append(
                (
                    cmd.doc,
                    cmd.leaves[index][2],
                    cmd.start,
                    index,
                    len(cmd.leaves),
                    mode,
                    int(is_heading),
                    *names,
                    result,
                    cmd.path,
                )
            )

    def reused(self):
        """Yield compact headings observed with more than one distinct alternative pair."""
        for compact, pairs in sorted(self.by_compact.items()):
            if len(pairs) > 1:
                yield (
                    compact,
                    "|".join(sorted({a for a, _ in pairs})),
                    "|".join(sorted({b for _, b in pairs})),
                )

    def save(self):
        """Write aggregate verdicts, source disagreements and reused compact headings."""
        columns = (
            " ".join(VERDICTS)
            + " distinct_compact distinct_expanded distinct_numbered distinct_other"
        )
        tab(
            "which.tsv",
            "mode scope positions " + columns,
            (
                (
                    *key,
                    sum(counts.values()),
                    *(counts[c] for c in VERDICTS),
                    *(len(self.spellings[*key, c]) for c in VERDICTS[-4:]),
                )
                for key, counts in sorted(self.counts.items())
            ),
        )
        tab(
            "disagreements.tsv",
            "GLN_doc line token offset leaves mode heading GLN compact GRH embedded verdict path",
            self.interesting,
        )
        tab("reused-headings.tsv", "compact GLN expanded", self.reused())


def analyze(db, pairwise, resolution):
    """Update both comparisons while streaming the ledger of commands with all three peers."""
    for cmd in pairs(db):
        head = heading(cmd.leaves)
        ids = [j for j, (kind, _, _) in enumerate(cmd.leaves) if kind == 2]
        pairwise.record(cmd, ids, head)
        if cmd.folder != "Resolution" or not set(VARIANTS) <= cmd.peers.keys():
            continue
        for index in ids:
            resolution.record(cmd, index, index == head)
        yield cmd.ledger_row(head)


def main():
    """Rebuild the pairwise and three-variant name ledgers from the joint analysis."""
    pairwise = Pairwise()
    resolution = Resolution()
    with analysis() as db:
        tab(
            "resolution-commands.tsv",
            "doc start line leaves heading_offset partners",
            analyze(db, pairwise, resolution),
        )
    pairwise.save()
    resolution.save()
    for key, counts in sorted(pairwise.counts.items()):
        if key[1] == "ALL":
            print(key, counts)
    print(resolution.counts)


if __name__ == "__main__":
    main()
