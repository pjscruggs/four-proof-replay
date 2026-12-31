"""Compare GLN challenge scaffolding with the text of 23 earlier release archives.

Count literal substrings, including matches within longer identifiers. Save the
matching lines so readers can distinguish those lookalikes from actual uses.
"""

import csv
import hashlib
import re
import subprocess
import tarfile
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

OUT = Path(__file__).resolve().parent
"""Directory containing the assembly, lookalike and corpus-count ledgers."""

PUBLIC = OUT.parent / "public"
"""Base for the source ledger and its relative archive paths."""

REPO = OUT.parents[1] / "GLN-standalone/gln"
"""Local GLN Git objects used to read the challenge and solution."""

PIN = "9924a353b78b2920c20fdf585ae0e302d6206451"
"""GLN commit against which challenge lines are compared."""

SEARCH = (
    b"AdelicModel",
    b"SubspaceHeight",
    b"new_file",
    b"later_mathlib",
    b"setMainModule",
    b"lattice_step_mem_uIcc",
    b"newer_import",
)
"""Literal case-sensitive markers, ordered as in the controls table."""


def original_snapshots() -> list[dict[str, str]]:
    """Select all 23 original-release archives from the public search manifest."""
    with (PUBLIC / "sources.tsv").open(encoding="utf8", newline="") as stream:
        snapshots = [
            row for row in csv.DictReader(stream, delimiter="\t") if row["cohort"] == "original"
        ]
    assert len(snapshots) == 23
    return snapshots


def lean_files(snapshot: dict[str, str]) -> Iterator[tuple[str, bytes]]:
    """Check the pinned digest before streaming regular Lean members without extraction."""
    file = PUBLIC / snapshot["path"]
    with file.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == snapshot["sha256"], file
    with tarfile.open(file, "r|gz") as archive:
        for member in archive:
            if member.isfile() and member.name.endswith(".lean"):
                yield member.name, archive.extractfile(member).read()


def lookalikes(snapshot: str, path: str, body: bytes, counts: Counter) -> Iterator[tuple]:
    """Count occurrences per marker and yield one record per matching source line."""
    for needle in SEARCH:
        if needle not in body:
            continue
        marker = needle.decode()
        for number, line in enumerate(body.split(b"\n"), 1):
            if needle in line:
                counts[marker] += line.count(needle)
                yield snapshot, path, number, marker, line.decode()


def source(path: str) -> str:
    """Read a UTF-8 file from the pinned GLN commit without changing the checkout."""
    return subprocess.check_output(["git", "-C", str(REPO), "show", PIN + ":" + path]).decode()


def switches(challenge: list[str]) -> list[tuple[int, str]]:
    """Locate the two named module switches among all 643 challenge sections."""
    sections = [(i, line) for i, line in enumerate(challenge, 1) if re.match(r"^new_file\b", line)]
    assert len(sections) == 643
    named = [(i, line) for i, line in sections if line != "new_file"]
    assert len(named) == 2 and named[1][1] == "new_file Challenge"
    return named


def assembly(challenge: list[str], named: list[tuple[int, str]]) -> Iterator[tuple]:
    """Match private completion instances to exact lines inside the named section."""
    (start, command), (end, _) = named
    path = command.split()[1].replace(".", "/") + ".lean"
    section = challenge[start : end - 1]
    for number, line in enumerate(source(path).splitlines(), 1):
        if not line.startswith("private noncomputable instance ") or "AdicCompletion" not in line:
            continue
        included = line in section
        position = start + 1 + section.index(line) if included else ""
        yield path, number, position, line.split(" ")[3], int(included)


def write(name: str, header: list[str], rows: Iterable) -> None:
    """Save a tab-separated evidence table with a header and stable LF endings."""
    with (OUT / name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    """Rebuild the three controls ledgers from verified archives and GLN Git objects."""
    counts = defaultdict(Counter)
    results = []
    for snapshot in original_snapshots():
        corpus = counts[snapshot["repository"]]
        for path, body in lean_files(snapshot):
            corpus["paths"] += 1
            results.extend(lookalikes(snapshot["snapshot"], path, body, corpus))

    challenge = source("Challenge.lean")
    named = switches(challenge.splitlines())
    terms = ["paths", *(needle.decode() for needle in SEARCH)]
    counts["GLN_Challenge_lean_only"] = Counter({term: challenge.count(term) for term in terms[1:]})
    counts["GLN_Challenge_lean_only"]["paths"] = 1

    write(
        "assembly.tsv",
        ["solution", "solution_line", "challenge_line", "private_instance", "included"],
        assembly(challenge.splitlines(), named),
    )
    write("lookalikes.tsv", ["snapshot", "path", "line", "substring", "text"], results)
    write(
        "controls.tsv",
        ["corpus", *terms],
        ((name, *(values[term] for term in terms)) for name, values in counts.items()),
    )
    print(counts, named)


if __name__ == "__main__":
    main()
