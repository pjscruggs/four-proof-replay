"""Replay abc line coverage and the two file exclusions under different denominators."""

from collections import Counter, defaultdict
from fractions import Fraction
from math import fsum

from .rule import qualifies
from .tables import read

RELEASES = ("GLN", "AAC", "GRH", "Dec6", "any")
"""Four comparisons from the abc side, followed by their union."""


def weights(sizes, runs):
    """Union offsets within each abc file before weighting each covered position by its line."""
    positions = defaultdict(set)
    for r in runs:
        start = int(r["abc_start"])
        length = int(r["tokens"])
        assert start >= 0 and qualifies(length, int(r["changed"]))
        for offset in range(start, start + length):
            positions[offset].add(r["release"])
    counts = Counter()
    line_map = {}
    start = 0
    for line, width in enumerate(sizes, 1):
        for i in range(start, start + width):
            if i in positions:
                line_map[i] = line
                for key in positions[i] | {"any"}:
                    counts[key, width] += 1
        start += width
    for r in runs:
        a = int(r["abc_start"])
        assert line_map[a] == int(r["abc_first"])
        assert line_map[a + int(r["tokens"]) - 1] == int(r["abc_last"])
    return counts


def abc_counts(runs):
    """Count distinct positions by line width, including zero-hit paths in the denominator."""
    files = defaultdict(list)
    for r in runs:
        files[r["abc_path"]].append(r)
    counts = Counter()
    abc_lines = 0
    abc_tokens = 0
    paths = set()
    for r in read("abc-lines.tsv.gz"):
        assert r["path"] not in paths
        abc_lines += int(r["nonblank"])
        paths.add(r["path"])
        sizes = list(map(int, r["sizes"].split()))
        abc_tokens += sum(sizes)
        if r["path"] in files:
            counts.update(weights(sizes, files.pop(r["path"])))
    assert not files and (len(paths), abc_lines) == (2515, 488736)
    assert abc_tokens == 5432771
    return counts, abc_lines


def overlap(runs):
    """Sum exact fractions across abc paths for each release and their union."""
    counts, abc_lines = abc_counts(runs)
    results = []
    for release in RELEASES:
        sizes = [(n, width) for (key, width), n in counts.items() if key == release]
        length = sum(Fraction(n, width) for n, width in sizes)
        rows = [r for r in runs if release == "any" or r["release"] == release]
        results.append(
            (
                release,
                len(rows),
                sum(n for n, _ in sizes),
                float(length),
                float(100 * length / abc_lines),
            )
        )
    return results


def retained(placements, blocked, both):
    """Remove GLN placements or whole joint units touching a flagged source on either side."""
    for row in placements:
        if row["gln_doc"] in blocked:
            continue
        if both and not blocked.isdisjoint(row["members"].split()):
            continue
        yield row


def shared_lines(rows, keep):
    """Require identical placements in the baseline and retained four-way intersection."""
    common = [r for r in keep if r["mask"] == "15"]
    assert common == [r for r in rows if r["mask"] == "15"]
    shared = fsum(float(r["weight"]) for r in common)
    assert round(shared, 2) == 120554.61
    return shared


def affected(runs, rows):
    """Trace the lost credit back to the fourteen GLN bodies in the original comparison."""
    paths = {r["doc"]: r["path"] for r in runs if r["release"] == "GLN"}
    weights = defaultdict(list)
    for r in rows:
        doc = r["gln_doc"]
        if doc in paths:
            weights[doc].append(float(r["weight"]))
    return sorted((paths[d], d, len(w), fsum(w)) for d, w in weights.items())


def exclusions(runs, rows):
    """Project the abc scan onto the frozen joint allocation without reallocating credit."""
    groups = {r["doc"] for r in runs}
    gln = {r["doc"] for r in runs if r["release"] == "GLN"}
    assert (len(gln), len(groups - gln)) == (572, 93)
    baseline = fsum(float(r["weight"]) for r in rows)
    results = []
    for test, blocked, both in (
        ("baseline", set(), False),
        ("GLN_only", gln, False),
        ("both_sides", groups, True),
    ):
        keep = list(retained(rows, blocked, both))
        total = fsum(float(r["weight"]) for r in keep)
        shared = shared_lines(rows, keep)
        results.append(
            (test, len({r["gln_doc"] for r in keep}), total, 100 * total / baseline, shared)
        )
    return results


def verify():
    """Check release totals, per-path coverage, union arithmetic and both exclusions."""
    runs = list(read("passages.tsv"))
    assert len({r["rid"] for r in runs}) == len(runs) == 2832
    gln = [r for r in runs if r["release"] == "GLN"]
    assert len({r["path"] for r in gln}) == 572
    assert len({r["abc_path"] for r in gln}) == 554
    longest = max(gln, key=lambda r: int(r["tokens"]))
    assert (longest["tokens"], longest["changed"]) == ("924", "1")
    scores = overlap(runs)
    assert [(n, t, round(eq, 2), round(p, 2)) for _, n, t, eq, p in scores] == [
        (2405, 316184, 18186.57, 3.72),
        (424, 12398, 604.19, 0.12),
        (3, 274, 13.66, 0.0),
        (0, 0, 0, 0),
        (2832, 327197, 18718.31, 3.83),
    ]
    rows = list(read("placements.tsv.gz"))
    cuts = exclusions(runs, rows)
    losses = affected(runs, rows)
    assert len(losses) == 14
    assert abs(fsum(r[-1] for r in losses) - (cuts[0][2] - cuts[1][2])) < 1e-8
    assert [(n, round(eq, 4), round(p, 6)) for _, n, eq, p, _ in cuts] == [
        (8273, 962926.2244, 100),
        (8259, 961877.4671, 99.891086),
        (8256, 961481.6834, 99.849984),
    ]
    return scores, cuts, losses
