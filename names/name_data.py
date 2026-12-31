"""Read the frozen four-release parser database and write UTF-8 name ledgers."""

import csv
import gzip
import re
import sqlite3
import struct
from contextlib import closing, contextmanager
from pathlib import Path

OUT = Path(__file__).resolve().parent
"""Directory for the name comparison tables beside these scripts."""

ROOT = OUT.parents[1]
"""Workspace containing the analysis database and earlier audits."""

DATABASE = ROOT / "Lean-clones/data/multi/full/analysis.sqlite"
"""Frozen joint-v2 analysis containing the per-document parser streams."""

RECORD = struct.Struct("<III")
"""Little-endian byte start, exclusive byte stop and syntax kind for each leaf."""

BOUNDARY = 0xFFFFFFFF
"""Reserved start offset separating consecutive commands in a syntax stream."""

CODE = re.compile(r"(?:[vwfoVWFO][0-9]{6}|E291425|n746359|m768693|e721402|p531163)(?![0-9])")
"""Opaque spelling patterns and individual exceptions used in the Arithmetic audit."""

NUMBERED = re.compile(r"\w+(?:Field|Def|_lemma)[0-9]+")
"""Final identifier component bearing a numbered GLN suffix."""


@contextmanager
def analysis():
    """Open the frozen analysis read-only and close its SQLite handle after the scan."""
    with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("pragma mmap_size = 536870912")
        yield db


def release_bit(doc: int) -> int:
    """Map joint-v2 document IDs to the four release bits in archive ingestion order."""
    if doc <= 38408:
        return 2
    if doc <= 78008:
        return 4
    if doc <= 253181:
        return 1
    return 8


def read(path: Path):
    """Yield tab-separated rows keyed by the column names in the first line."""
    with path.open(encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def tab(name: str, header: str, rows):
    """Write rows under a space-delimited column list, compressing .gz ledgers."""
    opener = gzip.open if name.endswith(".gz") else open
    with opener(OUT / name, "wt", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def document_info(db, doc: int) -> tuple[str, str]:
    """Return the release or Resolution variant and first archive path of a body."""
    bit, module, path = db.execute(
        "select bit,module,path from document join location using(doc) "
        "where doc=? order by archive,path limit 1",
        (doc,),
    ).fetchone()
    if bit != 2:
        return {1: "GRH", 4: "Arithmetic", 8: "GLN"}[bit], path
    if module.startswith("ResolutionCharZero."):
        return "standalone", path
    if module.startswith(
        "Desingularization.LogResolution.ResolutionOverIntegers.HironakaResolution."
    ):
        return "embedded", path
    return "other_Anonymous", path
