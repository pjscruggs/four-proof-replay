"""Recount public scan coverage and verify matched field text against archived source.

Coverage is a union of target positions per GLN path. Distinct source matches
can support the same positions. The field check independently compares the
original lines and locates attribution notices in the source snapshots.
"""

import csv
import hashlib
import tarfile
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent
"""Directory containing the public scan ledgers and local target archive."""

STAT_COLUMNS = (
    "runs public_paths gln_paths gln_tokens gln_paths_literal gln_tokens_literal "
    "gln_paths_160 gln_tokens_160 maximum"
)
"""Column order shared by snapshot and folder coverage statistics."""


def rows(name: str) -> list[dict[str, str]]:
    """Read a scanner ledger by stem, preserving its file order."""
    with (PUBLIC / f"{name}.tsv").open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def table(name: str, header: str, data: Iterable) -> None:
    """Write a named UTF-8 ledger with tab-separated columns and LF endings."""
    with (PUBLIC / f"{name}.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(data)


def cover(runs: Iterable[dict]) -> tuple[int, int]:
    """Return the number of GLN paths and the union size of their token intervals.

    Intervals are zero-based and half-open. Merge only within the same path,
    counting each GLN position once even when multiple snapshots cover it.
    """
    grouped = defaultdict(list)
    for run in runs:
        start = int(run["gln_start"])
        grouped[run["gln_path"]].append((start, start + int(run["tokens"])))
    total = 0
    for ranges in grouped.values():
        stop = 0
        for start, end in sorted(ranges):
            total += max(end - max(start, stop), 0)
            stop = max(stop, end)
    return len(grouped), total


def stats(runs: list[dict]) -> tuple[int, ...]:
    """Count runs, source paths, overall and filtered coverage, and the maximum length.

    Literal coverage requires an unchanged maximal run. Long-run coverage uses
    at least 160 tokens regardless of identifier changes.
    """
    return (
        len(runs),
        len({run["path"] for run in runs}),
        *cover(runs),
        *cover(run for run in runs if run["changed"] == "0"),
        *cover(run for run in runs if int(run["tokens"]) >= 160),
        max((int(run["tokens"]) for run in runs), default=0),
    )


def check_counts(sources: dict, results: dict, hits: list[dict], targets: list[dict]) -> None:
    """Check target size, scan inventory and per-snapshot run counts before reporting."""
    assert set(results) == set(sources) | {"GLN"}
    assert len(targets) == 341 and sum(int(row["tokens"]) for row in targets) == 911335
    counts = Counter(hit["snapshot"] for hit in hits)
    for label in sources:
        assert counts[label] == int(results[label]["runs"]), label


def cohort_counts(keys: list[str], sources: dict, results: dict) -> tuple[int, ...]:
    """Return snapshot, distinct repository, file and token counts for one cohort."""
    return (
        len(keys),
        len({sources[key]["repository"] for key in keys}),
        sum(int(results[key]["files"]) for key in keys),
        sum(int(results[key]["tokens"]) for key in keys),
    )


def report_cohorts(sources: dict, results: dict) -> None:
    """Print cohort sizes, reporting zero-file snapshots separately from the totals."""
    empty = [key for key in sources if not int(results[key]["files"])]
    for cohort in ("baseline", "targeted", "original", "public"):
        keys = [
            key
            for key, row in sources.items()
            if key not in empty
            and (row["cohort"] == cohort or (cohort == "public" and row["cohort"] != "original"))
        ]
        print(cohort, cohort_counts(keys, sources, results))
        print("empty", empty)


def read(archive: tarfile.TarFile, member: str) -> list[bytes]:
    """Read a tar member as byte lines, preserving indentation and omitting terminators."""
    return archive.extractfile(member).read().splitlines()


def attribution(archive: tarfile.TarFile, repository: str, root: str, path: str) -> tuple[str, int]:
    """Locate a source notice and the first one-based line containing its credit marker."""
    owner = repository.split("/")[0]
    doc = {
        "AndrewVSutherland": path,
        "jbaelaw": path,
        "FireflySentinel": "lean/vendor/Arithmetic/NOTICE",
        "clareLab": "/".join(path.split("/")[:2]) + "/NOTICE",
        "lsernau": "ATTRIBUTION.md",
    }[owner]
    notice = read(archive, root + "/" + doc)
    marker = b"Alp" if owner == "lsernau" else b"6b1a33c"
    line = next(i for i, text in enumerate(notice, 1) if marker in text)
    return doc, line


def field_row(run: dict, source: dict, gln: list[bytes]) -> tuple:
    """Verify the single renaming and three literal lines of a 64-token field match.

    Return links pinned to the source and attribution lines, with a digest of the
    literal fragment joined by LF and no trailing newline.
    """
    root, path = run["path"].split("/", 1)
    base = f"https://github.com/{source['repository']}/blob/{source['revision']}/"
    assert run["tokens"] == "64" and run["gln_first"] == "15" and run["gln_last"] == "18"
    assert run["longest_literal"] == "60" and run["changed"] == "1"
    with tarfile.open(PUBLIC / source["path"]) as archive:
        lines = read(archive, run["path"])
        last = int(run["last"])
        fragment = lines[last - 3 : last]
        assert fragment == gln[15:18]
        assert gln[14].replace(b" action", b" toGaussianModel") == lines[int(run["first"]) - 1]
        doc, line = attribution(archive, source["repository"], root, path)
    return (
        source["repository"],
        source["date"],
        base + path + f"#L{last - 2}-L{last}",
        base + doc + f"#L{max(line - 1, 1)}-L{line}",
        hashlib.sha256(b"\n".join(fragment)).hexdigest(),
    )


def verify_fields(structure: list[dict], sources: dict) -> None:
    """Check all eight structure runs against GLN and write them in commit-date order."""
    assert len(structure) == 8
    with tarfile.open(PUBLIC / "cache/gln.tar.gz") as archive:
        gln = read(archive, structure[0]["gln_path"])
    records = [field_row(run, sources[run["snapshot"]], gln) for run in structure]
    table(
        "field",
        "repository commit_utc source attribution sha256_lf_without_trailing_lf",
        sorted(records, key=lambda row: row[1]),
    )


def folder_coverage(targets: list[dict], selected: list[dict]) -> None:
    """Break Sernau coverage down by AbcAndZeta subfolder and check additivity."""
    folders = []
    for folder in sorted({row["gln_path"].split("/")[2] for row in targets}):
        files = [row for row in targets if row["gln_path"].split("/")[2] == folder]
        hits = [row for row in selected if row["gln_path"].split("/")[2] == folder]
        folders.append((folder, len(files), sum(int(row["tokens"]) for row in files), *stats(hits)))
    assert sum(row[6] for row in folders) == cover(selected)[1]
    table("sernau", "folder target_paths target_tokens " + STAT_COLUMNS, folders)


def snapshot_coverage(hits: list[dict], context: list[dict]) -> None:
    """Write context coverage per matching snapshot and over their union.

    A snapshot with only structure matches still gets a row with zero coverage.
    """
    by_snapshot = defaultdict(list)
    for run in context:
        by_snapshot[run["snapshot"]].append(run)
    labels = sorted({row["snapshot"] for row in hits})
    summary = [(key, *stats(by_snapshot[key])) for key in labels]
    summary.append(("all", *stats(context)))
    table("coverage", "snapshot " + STAT_COLUMNS, summary)


def main() -> None:
    """Rebuild field, snapshot and Sernau folder tables from existing offline scan results."""
    sources = {row["snapshot"]: row for row in rows("sources")}
    results = {row["snapshot"]: row for row in rows("counts")}
    hits = rows("runs")
    targets = rows("targets")
    check_counts(sources, results, hits, targets)
    report_cohorts(sources, results)
    verify_fields([row for row in hits if row["scope"] == "structure"], sources)
    context = [row for row in hits if row["scope"] == "context"]
    selected = [row for row in context if row["snapshot"] == "lsernau--abc-lean"]
    print("Sernau", stats(selected), "all", stats(context))
    snapshot_coverage(hits, context)
    folder_coverage(targets, selected)


if __name__ == "__main__":
    main()
