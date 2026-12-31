"""Read the pinned four-release history and exchange UTF-8 ledgers between replay stages."""

import csv
from collections.abc import Iterable, Iterator
from functools import cache
from hashlib import sha256
from pathlib import Path
import sqlite3
import sys
import zlib

OUT = Path(__file__).resolve().parent
"""Directory containing the replay scripts and their output tables."""

ROOT = OUT.parent
"""Workspace containing the study databases and earlier releases."""

THREE = ROOT / "three-proof-replay"
"""Checkout supplying the first article's recognizer, block IDs and evidence."""

PIN = "9924a353b78b2920c20fdf585ae0e302d6206451"
"""GLN commit recorded in the joint-v2 source manifest."""

LICENSE_FILES = {
    "NOTICE": "fa455b2e4a946c3180d9c64ab1f8aefd8337863cd6bd35f1699a61406aed7566",
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "THIRD_PARTY_NOTICES.txt": "2cc2807dae9e37f80ab580e8a37c09551101381f5bf603e2821fe91cbc9a4589",
}
"""Reviewed texts in display order. Recheck the pinned sources before updating these hashes."""


def license_text() -> str:
    """Require all reviewed license documents in the bundle and return their offline text."""
    files = set((OUT / "bundle-files.txt").read_text("utf8").splitlines())
    parts = []
    for name, digest in LICENSE_FILES.items():
        if f"four-proof-replay/{name}" not in files:
            raise ValueError(f"Missing {name} in bundle-files.txt")
        text = (OUT / name).read_text("utf8")
        if sha256(text.encode()).hexdigest() != digest:
            raise ValueError(f"Review changed license document {name}")
        parts.append(text)
    return "\n".join(parts)


@cache
def declarations():
    """Import the original three-release block recognizer only when a stage needs it."""
    sys.path.insert(0, str(THREE))
    try:
        import declarations

        return declarations
    finally:
        sys.path.pop(0)


@cache
def history() -> sqlite3.Connection:
    """Open a read-only connection and reject a different allocation or GLN revision."""
    path = ROOT / "Lean-clones/data/history.sqlite"
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    db.execute("pragma query_only=1")
    if db.execute("select version,gln_commit from four_manifest").fetchall() != [("joint-v2", PIN)]:
        db.close()
        raise ValueError(f"Expected joint-v2 at GLN {PIN} in {path}")
    return db


def query(sql: str, *args: object) -> sqlite3.Cursor:
    """Run a parameterized read against the shared history and stream rows in query order."""
    return history().execute(sql, args)


def get(doc: int) -> str:
    """Return the decoded Lean body for a document ID after checking the raw byte digest."""
    # Joining the two UNION ALL views scans the full document catalog for GLN.
    (packed,) = query("select raw_zlib from four_source_text where doc=?", doc).fetchone()
    (digest,) = query("select sha256 from four_doc where doc=?", doc).fetchone()
    raw = zlib.decompress(packed)
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Source digest mismatch for document {doc}")
    return raw.decode()


def read(path: Path) -> Iterator[dict[str, str]]:
    """Yield TSV records keyed by their header names, preserving the original cell text."""
    with path.open(encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def write(name: str, header: str, rows: Iterable[Iterable[object]]) -> None:
    """Write a replay table with LF endings and six decimal places for fractional weights."""
    with (OUT / name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([f"{cell:.6f}" if isinstance(cell, float) else cell for cell in row])
