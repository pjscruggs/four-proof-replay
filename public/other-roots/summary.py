"""Measure public token overlap in GLN's ForMathlib and Reciprocity trees.

Count each GLN position once per comparison. Report both raw overlap with
abc-lean and the remainder after removing any position also found in Mathlib.
"""

import csv
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

OUT = Path(__file__).resolve().parent
"""Location of the supplementary scanner ledgers and output tables."""

CRITERIA = (
    "all",
    "abc",
    "abc_literal",
    "grh",
    "mathlib",
    "abc_and_mathlib",
    "abc_excluding_mathlib",
    "abc_literal_excluding_mathlib",
)
"""Ordered coverage measures, with the total target length as the first column."""


def rows(name: str) -> list[dict[str, str]]:
    """Load a tab-separated scan ledger by stem, retaining target order."""
    with (OUT / f"{name}.tsv").open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def coverage(doc: dict, hits: list[dict]) -> tuple:
    """Return target length and distinct covered positions for each comparison.

    The supplementary scan has two Sernau snapshots and three Mathlib controls.
    Only runs with zero changed identifiers contribute to the literal subset.
    """
    abc, mathlib, grh, literal = set(), set(), set(), set()
    for hit in hits:
        start = int(hit["gln_start"])
        positions = range(start, start + int(hit["tokens"]))
        if hit["snapshot"] == "lsernau--abc-lean":
            abc.update(positions)
            if hit["changed"] == "0":
                literal.update(positions)
        elif hit["snapshot"] == "lsernau--grh-lean":
            grh.update(positions)
        else:
            mathlib.update(positions)
    return (
        doc["gln_path"],
        int(doc["tokens"]),
        len(abc),
        len(literal),
        len(grh),
        len(mathlib),
        len(abc & mathlib),
        len(abc - mathlib),
        len(literal - mathlib),
    )


def summarize(data: list[tuple]) -> list[tuple]:
    """Count paths with positive coverage and sum tokens by root and criterion."""
    summary = []
    for root in ("ForMathlib", "Reciprocity"):
        subset = [row for row in data if row[0].startswith(root + "/")]
        for index, criterion in enumerate(CRITERIA, 1):
            values = [row[index] for row in subset]
            summary.append((root, criterion, sum(value > 0 for value in values), sum(values)))
        print(root, len(subset), summary[-len(CRITERIA) :])
    return summary


def write(name: str, header: list[str], data: Iterable) -> None:
    """Save a UTF-8 coverage ledger with tab-separated columns and LF endings."""
    with (OUT / f"{name}.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(data)


def main() -> None:
    """Rebuild the two coverage ledgers, including target paths without hits."""
    by_path = defaultdict(list)
    for hit in rows("runs"):
        by_path[hit["gln_path"]].append(hit)
    data = [coverage(doc, by_path[doc["gln_path"]]) for doc in rows("targets")]
    write("summary", ["root", "criterion", "nonempty_paths", "covered_tokens"], summarize(data))
    write("by-path", ["gln_path", "tokens", *CRITERIA[1:]], data)


if __name__ == "__main__":
    main()
