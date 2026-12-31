"""Scan ForMathlib and Reciprocity against Sernau and three Mathlib controls.

Run after public/prepare.py. This comparison shares the 80-token context scan
with the main public search and writes separate ledgers under other-roots/.
"""

import csv
import hashlib
import json
import subprocess
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent
"""Directory containing the scanner source and primary public snapshot ledger."""

TARGET = PUBLIC / "other-roots"
"""Separate working directory for the two additional GLN roots."""

REPO = PUBLIC.parents[1] / "GLN-standalone/gln"
"""Local Git repository containing the GLN release objects."""

PIN = "9924a353b78b2920c20fdf585ae0e302d6206451"
"""GLN release commit used to build the target tarball."""

SERNAU = Path("../../lean-provenance-20261217/SERNAU-ABC")
"""Path from the public ledger to the Sernau archive and Mathlib manifest."""

SNAPSHOTS = (
    "lsernau--abc-lean",
    "lsernau--grh-lean",
    "mathlib-GRH",
    "leanprover-community--mathlib4",
)
"""Snapshots shared with the main search, in addition to Sernau's own Mathlib pin."""


def mathlib_control() -> dict[str, str]:
    """Verify Sernau's Mathlib archive and describe it in the public ledger schema."""
    manifest = (PUBLIC / SERNAU / "sources.json").read_text(encoding="utf8")
    control = next(row for row in json.loads(manifest)["inputs"] if row["group"] == "M")
    path = SERNAU / control["path"]
    with (PUBLIC / path).open("rb") as archive:
        if hashlib.file_digest(archive, "sha256").hexdigest() != control["sha256"]:
            raise ValueError(f"Mathlib archive digest mismatch for {path}")
    return {
        "snapshot": "mathlib-abc",
        "repository": "leanprover-community/mathlib4",
        "cohort": "library",
        "date": "2026-11-16T18:06:17Z",
        "revision": control["source"].split("/")[-1],
        "sha256": control["sha256"],
        "path": path.as_posix(),
    }


def write_jobs() -> None:
    """Retain manifest order and rebase archive paths for the other-roots scan."""
    with (PUBLIC / "sources.tsv").open(encoding="utf8", newline="") as ledger:
        rows = csv.DictReader(ledger, delimiter="\t")
        selected = [row for row in rows if row["snapshot"] in SNAPSHOTS]
    if sorted(row["snapshot"] for row in selected) != sorted(SNAPSHOTS):
        raise ValueError("Expected one row per Sernau and Mathlib baseline snapshot")
    selected.append(mathlib_control())
    with (
        (TARGET / "jobs.txt").open("w", encoding="utf8") as jobs,
        (TARGET / "sources.tsv").open("w", encoding="utf8", newline="") as ledger,
    ):
        writer = csv.DictWriter(
            ledger, fieldnames=selected[0].keys(), delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        for row in selected:
            row["path"] = "../" + row["path"]
            writer.writerow(row)
            print(row["snapshot"], row["path"], file=jobs)


def main() -> None:
    """Archive both GLN roots and run the shared scanner with its larger window index."""
    cache = TARGET / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "git",
            "-C",
            REPO,
            "archive",
            "--format=tar.gz",
            "-o",
            cache / "gln.tar.gz",
            PIN,
            "ForMathlib",
            "Reciprocity",
        ],
        check=True,
    )
    write_jobs()
    scanner = cache / "extrascan.exe"
    subprocess.run(
        ["g++", "-std=c++20", "-O3", PUBLIC / "scan.cpp", "-larchive", "-o", scanner],
        check=True,
    )
    subprocess.run([scanner, "--other-roots"], cwd=TARGET, check=True)


if __name__ == "__main__":
    main()
