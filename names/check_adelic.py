"""Search earlier parser streams for short spans of the GLN AdelicModel definition."""

import zlib
from collections import Counter
from dataclasses import dataclass, field

if __package__:
    from .name_data import BOUNDARY, RECORD, analysis, release_bit, tab
else:
    from name_data import BOUNDARY, RECORD, analysis, release_bit, tab

TARGET_DOC = 346094
"""GLN document ID for GaussianModel.AbcAndZeta.Model.Adelic.Defs in joint-v2."""

RANGES = [(11, 20), (12, 20), (16, 18), (17, 18), (17, 17), (18, 18), (19, 20), (20, 20)]
"""Inclusive one-based GLN line ranges, from the whole command down to individual fields."""

RELEASES = {1: "GRH", 2: "Anonymous", 4: "Arithmetic", 8: "self-check"}
"""Source labels in output order, with GLN restricted to the positive control."""


def shape(leaves, source: bytes, keep: bool) -> tuple:
    """Preserve literal atoms and either mask identifiers or number them by first use.

    With keep enabled, equality of shapes requires a bijection between spellings,
    even when one identifier appears several times in the span.
    """
    seen = {}
    return tuple(
        source[a:b] if kind == 1 else seen.setdefault(source[a:b], len(seen)) if keep else None
        for a, b, kind in leaves
    )


def target_patterns(db):
    """Build the kind, masked and bijective patterns for each target line range."""
    (module,) = db.execute("select module from location where doc=?", (TARGET_DOC,)).fetchone()
    assert module == "GaussianModel.AbcAndZeta.Model.Adelic.Defs"
    raw, packed = db.execute(
        "select raw_zlib, records from body join syntax using(doc) where doc=?", (TARGET_DOC,)
    ).fetchone()
    source = zlib.decompress(raw)
    stream = zlib.decompress(packed)
    patterns = {}
    for first, last in RANGES:
        leaves = [
            (a, b, kind)
            for a, b, kind in RECORD.iter_unpack(stream)
            if a != BOUNDARY and first <= source.count(b"\n", 0, a) + 1 <= last
        ]
        kinds = bytes(kind for _, _, kind in leaves)
        patterns[first, last] = kinds, shape(leaves, source, False), shape(leaves, source, True)
    return patterns


def candidates(stream: bytes, kinds: bytes, pattern: bytes):
    """Yield overlapping matches for a sequence of kinds within a single command."""
    pos = kinds.find(pattern)
    while pos >= 0:
        leaves = list(
            RECORD.iter_unpack(stream[pos * RECORD.size : (pos + len(pattern)) * RECORD.size])
        )
        if all(a != BOUNDARY for a, _, _ in leaves):
            yield leaves
        pos = kinds.find(pattern, pos + 1)


@dataclass
class Results:
    """Accumulate progressively stricter hit counts and the source behind each atom match."""

    totals: Counter = field(default_factory=Counter)
    """Document and parser barrier counts per release."""

    matches: Counter = field(default_factory=Counter)
    """Within-command hits keyed by line range, release and test strength."""

    hits: list = field(default_factory=list)
    """Short source excerpts for candidates whose nonidentifier atoms coincide."""

    def scan(self, db, doc, stream, patterns):
        """Check a single document, fetching source bytes only for a kind match."""
        bit = release_bit(doc)
        kinds = stream[8 :: RECORD.size]  # The low byte of the third little-endian integer.
        source = None
        for span, (pattern, atoms, strict) in patterns.items():
            for leaves in candidates(stream, kinds, pattern):
                self.matches[span, bit, "kinds"] += 1
                if source is None:
                    (raw,) = db.execute("select raw_zlib from body where doc=?", (doc,)).fetchone()
                    source = zlib.decompress(raw)
                if shape(leaves, source, False) != atoms:
                    continue
                self.matches[span, bit, "atoms"] += 1
                same = shape(leaves, source, True) == strict
                self.matches[span, bit, "bijective"] += int(same)
                first, last = leaves[0][0], leaves[-1][1]
                self.hits.append(
                    (
                        *span,
                        bit,
                        doc,
                        source.count(b"\n", 0, first) + 1,
                        source.count(b"\n", 0, last) + 1,
                        int(same),
                        " ".join(source[first:last].decode().split())[:400],
                    )
                )

    def rows(self, patterns):
        """Yield one summary per range and release, verifying the GLN self-match."""
        for span, (pattern, _, _) in patterns.items():
            for bit, name in RELEASES.items():
                if bit == 8:
                    assert self.matches[span, bit, "bijective"] >= 1
                yield (
                    *span,
                    len(pattern),
                    name,
                    self.totals[bit],
                    self.totals[bit, "barriers"],
                    self.matches[span, bit, "kinds"],
                    self.matches[span, bit, "atoms"],
                    self.matches[span, bit, "bijective"],
                )


def main():
    """Scan all earlier document bodies and the GLN control, then save both ledgers."""
    result = Results()
    with analysis() as db:
        patterns = target_patterns(db)
        sql = "select doc,records,barriers from syntax where doc<=253181 or doc=? order by doc"
        for doc, compressed, barriers in db.execute(sql, (TARGET_DOC,)):
            bit = release_bit(doc)
            result.totals[bit] += 1
            result.totals[bit, "barriers"] += barriers
            result.scan(db, doc, zlib.decompress(compressed), patterns)
            if doc % 25000 == 0:
                print(doc, len(result.hits), flush=True)
    assert [result.totals[bit] for bit in RELEASES] == [175173, 38408, 39600, 1]
    tab(
        "adelic-check.tsv",
        "GLN_first GLN_last leaves source docs barriers kind_sequences masked_matches bijective_matches",
        result.rows(patterns),
    )
    tab("adelic-hits.tsv", "GLN_first GLN_last bit doc first last bijective snippet", result.hits)
    print(result.matches, flush=True)


if __name__ == "__main__":
    main()
