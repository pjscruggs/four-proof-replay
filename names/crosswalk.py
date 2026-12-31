"""Track the 192 numbered Resolution spellings across all aligned Arithmetic codes."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache, partial

if __package__:
    from .name_data import ROOT, analysis, document_info, read, tab
else:
    from name_data import ROOT, analysis, document_info, read, tab


def readings(db, codes):
    """Yield aligned positions in the stable order used to break frequency ties."""
    for table in ("code_match", "other_match"):
        sql = f"""select uid,doc,line,col,peer,peer_line,spelling,peer_token from {table}
                  where code=? order by doc,line,col,peer,peer_token"""
        for code in codes:
            for row in db.execute(sql, (code,)):
                yield code, row


def reverse_conflicts(db, expected):
    """Count occurrences of an expected GLN spelling paired with a different code."""
    params = ",".join("?" for _ in expected)
    sql = f"""select code,spelling,count(*) from code_match
              where spelling in ({params}) group by code,spelling"""
    return Counter(
        {
            (code, spelling): count
            for code, spelling, count in db.execute(sql, tuple(expected))
            if expected[spelling] != code
        }
    )


def frequencies(counts: Counter) -> str:
    """Render a reading histogram as space-separated spelling=count entries."""
    return " ".join(f"{word}={count}" for word, count in counts.most_common())


@dataclass
class Crosswalk:
    """Track code readings, distinguishing repeated alignments from distinct positions."""

    gln: dict = field(default_factory=lambda: defaultdict(Counter))
    """GLN spellings aligned to each Arithmetic code, including repeated placements."""

    outside: dict = field(default_factory=lambda: defaultdict(Counter))
    """GLN readings in folders outside the Resolution subtree."""

    earlier: dict = field(default_factory=lambda: defaultdict(Counter))
    """Readings aligned to the same codes in earlier releases."""

    witnesses: list = field(default_factory=list)
    """Source coordinates for all readings outside Resolution, including agreements."""

    positions: dict = field(default_factory=lambda: defaultdict(set))
    """Distinct GLN document and token pairs for each code."""

    documents: dict = field(default_factory=lambda: defaultdict(set))
    """GLN bodies containing each aligned code."""

    examples: list = field(default_factory=list)
    """Source pairs for the hcen and hgam case studies."""

    def collect(self, db, expected):
        """Accumulate readings from both match tables and retain the reviewed example sites."""
        info = lru_cache(53000)(partial(document_info, db))
        for code, row in readings(db, expected):
            uid, doc, line, col, peer, peer_line, word, token = row
            source, path = info(peer)
            if source == "GLN":
                self.gln[code][word] += 1
                self.positions[code].add((peer, token))
                self.documents[code].add(peer)
                if not path.startswith("AlgebraicGeometry/Resolution/"):
                    self.outside[code][word] += 1
                    self.witnesses.append(
                        (
                            code,
                            expected[code]["GLN"],
                            word,
                            uid,
                            info(doc)[1],
                            line,
                            col,
                            path,
                            peer_line,
                        )
                    )
            else:
                self.earlier[code][word] += 1
            if code in ("w362383", "w152636"):
                self.examples.append(
                    (code, uid, info(doc)[1], line, col, source, path, peer_line, word)
                )

    def summary(self, expected):
        """Include every expected code in audit order, even when no reading was recovered."""
        for code, row in expected.items():
            yield (
                code,
                row["compact"],
                row["GLN"],
                sum(self.gln[code].values()),
                len(self.documents[code]),
                len(self.positions[code]),
                frequencies(self.gln[code]),
                frequencies(self.outside[code]),
                frequencies(self.earlier[code]),
            )


def main():
    """Audit both directions of the code mapping and save crosswalk and witness tables."""
    expected = {row["arithmetic"]: row for row in read(ROOT / "GLN-audit/numbered.tsv")}
    reverse = {row["GLN"]: code for code, row in expected.items()}
    assert len(reverse) == len(expected) == 192
    result = Crosswalk()
    with analysis() as db:
        result.collect(db, expected)
        conflicts = reverse_conflicts(db, reverse)
    tab(
        "crosswalk.tsv",
        "code compact GLN readings GLN_docs GLN_positions inside_and_outside outside earlier_readings",
        result.summary(expected),
    )
    tab(
        "outside.tsv",
        "code expected actual uid Arithmetic_example line col GLN_path GLN_line",
        result.witnesses,
    )
    tab(
        "descent.tsv",
        "code uid Arithmetic_example line col peer peer_path peer_line spelling",
        result.examples,
    )
    tab("reverse.tsv", "code GLN readings", ((*key, count) for key, count in conflicts.items()))
    print(
        "codes recovered",
        sum(bool(c) for c in result.gln.values()),
        "total readings",
        sum(sum(c.values()) for c in result.gln.values()),
    )
    print(
        "exceptions",
        [(key, c) for key, c in result.gln.items() if set(c) != {expected[key]["GLN"]}],
    )
    print("out", {k: v for k, v in result.outside.items() if v}, "reverse", conflicts)


if __name__ == "__main__":
    main()
