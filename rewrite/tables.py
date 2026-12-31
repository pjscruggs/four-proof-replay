"""Read and write compact deterministic evidence tables without a workspace database."""

import csv
import gzip
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
"""Directory containing this comparison and the public replay inputs."""


def read(name, base=HERE):
    """Yield tab-delimited records from plain or gzip-compressed ledgers."""
    path = base / name
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")


def save(directory, name, fields, rows):
    """Encode a replay input as UTF-8 with LF endings and no timestamp in its gzip header."""
    text = io.StringIO(newline="")
    writer = csv.writer(text, delimiter="\t", lineterminator="\n")
    writer.writerow(fields.split())
    writer.writerows(rows)
    raw = text.getvalue().encode()
    if name.endswith(".gz"):
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=7) as stream:
            stream.write(raw)
        raw = buf.getvalue()
    (directory / name).write_bytes(raw)
