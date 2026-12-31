"""Assemble the GLN scan target and verify all comparison archives offline."""

import csv
import hashlib
import json
import os
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent
"""Base for archive paths in the generated source ledger and scanner job list."""

CACHE = PUBLIC / "cache"
"""Directory populated by acquire.py and the GLN Git archive step."""

ROOT = Path("../../lean-provenance-20261217")
"""Relative path from the scan directory to the earlier research corpus."""

PIN = "9924a353b78b2920c20fdf585ae0e302d6206451"
"""GLN commit to archive before searching its AbcAndZeta subtree."""

ORIGINAL_DATES = {"N": "2026-11-20", "A": "2026-12-06", "D": "2026-12-12"}
"""Release or receipt dates of the three original tarball collections."""

SERNAU = {
    "L": ("lsernau/abc-lean", "2026-12-18T20:35:51Z"),
    "G": ("lsernau/grh-lean", "2026-11-25T20:38:07Z"),
}
"""Sernau source groups mapped to repository names and pinned commit timestamps."""


def archive_target() -> None:
    """Export only the GLN subtree used by the public scan, without a checkout."""
    CACHE.mkdir(exist_ok=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(PUBLIC.parents[1] / "GLN-standalone/gln"),
            "archive",
            "--format=tar.gz",
            "-o",
            str(CACHE / "gln.tar.gz"),
            PIN,
            "GaussianModel/AbcAndZeta",
        ],
        check=True,
    )


def snapshot(
    key: str, repo: str, cohort: str, date: str, revision: str, digest: str, path: Path
) -> tuple:
    """Validate a job's date, digest format and relative path, then verify its bytes."""
    relative = Path(os.path.normpath(path)).as_posix()
    assert date and date < "2026-12-29", (key, date)
    assert len(digest) == 64 and " " not in relative
    with (PUBLIC / relative).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == digest, (key, relative)
    return key, repo, cohort, date, revision, digest, relative


def release_snapshots() -> Iterator[tuple]:
    """Yield the Sernau pins and 23 original tarballs in their recorded input order."""
    base = ROOT / "SERNAU-ABC"
    manifest = json.loads((PUBLIC / base / "sources.json").read_text(encoding="utf8"))
    for row in manifest["inputs"]:
        group = row["group"]
        path = base / row["path"].replace("\\", "/")
        if group in SERNAU:
            repo, date = SERNAU[group]
            revision = row["source"].split("/")[-1]
            yield snapshot(
                repo.replace("/", "--"), repo, "targeted", date, revision, row["sha256"], path
            )
        elif group in ORIGINAL_DATES:
            yield snapshot(
                path.name.removesuffix(".tar.gz"),
                group,
                "original",
                ORIGINAL_DATES[group],
                "",
                row["sha256"],
                path,
            )


def targeted_snapshots() -> Iterator[tuple]:
    """Yield supplemental snapshots in the original case-insensitive receipt order."""
    for file in sorted(CACHE.glob("*.tar.json"), key=lambda path: path.name.casefold()):
        row = json.loads(file.read_text(encoding="utf8"))
        yield snapshot(
            row["repo"].replace("/", "--"),
            row["repo"],
            "targeted",
            row["date"],
            row["rev"],
            row["sha256"],
            Path(row["path"]),
        )


def baseline_snapshots() -> Iterator[tuple]:
    """Reuse the earlier public sample, omitting its separate positive controls."""
    base = ROOT / "PUBLIC-RECHECK"
    with (PUBLIC / base / "sources.tsv").open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["group"] == "positive":
                continue
            key = row["repo"]
            repo = re.sub("-(nov|dec|pin|cut)$", "", key).replace("--", "/", 1)
            date = row["date"]
            if key == "mathlib-GRH":
                repo = "leanprover-community/mathlib4"
                date = "2026-08-21T12:04:53Z"
            path = base / row["path"].replace("\\", "/")
            yield snapshot(key, repo, "baseline", date, row["rev"], row["sha256"], path)


def main() -> None:
    """Write the ledger and scanner job list only after verifying all 116 snapshots."""
    archive_target()
    rows = [*release_snapshots(), *targeted_snapshots(), *baseline_snapshots()]
    assert len(rows) == len({row[0] for row in rows}) == 116
    with (PUBLIC / "sources.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow("snapshot repository cohort date revision sha256 path".split())
        writer.writerows(rows)
    with (PUBLIC / "jobs.txt").open("w", encoding="utf8") as stream:
        for row in rows:
            print(row[0], row[-1], file=stream)
    print("All", len(rows), "archive hashes verified.")


if __name__ == "__main__":
    main()
