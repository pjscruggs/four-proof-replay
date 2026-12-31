"""Check downstream uses outside AbcAndZeta and an additional interval variant.

Read the pinned Git objects and prepared public archives. The scanner uses only
the context threshold here, with no spelling probes or short structure matches.
"""

import csv
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
"""Directory holding the credit audit and the outside-* scan results."""

PUBLIC = OUT.parent / "public"
"""Directory containing the shared scanner and prepared source manifest."""

REPO = OUT.parents[1] / "GLN-standalone/gln"
"""Local Git repository containing the GLN release objects."""

PIN = "9924a353b78b2920c20fdf585ae0e302d6206451"
"""GLN release commit shared with the credit audit."""

VARIANT = "AutomorphicForms/EigenvalueOneQuarter/ExactProducts/Model/Basic.lean"
"""Additional interval variant inspected independently of the explicit name mentions."""


def target_paths() -> list[str]:
    """Select the 28 files mentioning AdelicModel beyond the main scope and add the variant."""
    with (OUT / "files.tsv").open(encoding="utf8", newline="") as ledger:
        targets = [
            row["path"]
            for row in csv.DictReader(ledger, delimiter="\t")
            if int(row["mentions"]) and not row["path"].startswith("GaussianModel/AbcAndZeta/")
        ]
    if len(targets) != 28:
        raise ValueError(f"Expected 28 downstream files, found {len(targets)}")
    return [*targets, VARIANT]


def write_jobs(work: Path) -> None:
    """Resolve every snapshot path from the public ledger for the temporary scan directory."""
    with (
        (PUBLIC / "sources.tsv").open(encoding="utf8", newline="") as ledger,
        (work / "jobs.txt").open("w", encoding="utf8") as jobs,
    ):
        for source in csv.DictReader(ledger, delimiter="\t"):
            archive = (PUBLIC / source["path"]).resolve()
            print(source["snapshot"], archive.as_posix(), file=jobs)


def scan(work: Path) -> None:
    """Build the 29-file target archive, compile the common scanner and replay all jobs."""
    cache = work / "cache"
    cache.mkdir()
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
            *target_paths(),
        ],
        check=True,
    )
    scanner = cache / "scan.exe"
    subprocess.run(
        ["g++", "-std=c++20", "-O3", PUBLIC / "scan.cpp", "-larchive", "-o", scanner],
        check=True,
    )
    write_jobs(work)
    subprocess.run([scanner, "--outside"], cwd=work, check=True)


def main() -> None:
    """Keep only the target inventory, maximal runs and per-snapshot totals after success."""
    with tempfile.TemporaryDirectory(dir=OUT) as directory:
        work = Path(directory)
        scan(work)
        for name in ("targets", "runs", "counts"):
            (OUT / f"outside-{name}.tsv").write_bytes((work / f"{name}.tsv").read_bytes())


if __name__ == "__main__":
    main()
