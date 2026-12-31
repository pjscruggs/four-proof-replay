"""Independently rediscover all qualifying abc passages in the four pinned releases."""

import argparse
from collections import Counter
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from common import PIN
from .tables import read

FIELDS = "path first last start abc_path abc_first abc_last abc_start tokens changed".split()
"""The two source coordinates and comparison measurements shared by both scans."""


def archives(args):
    """Pin each archive before giving the native scanner any input."""
    parts = {"abc.tar.gz": args.abc, "november.tar.gz": args.november}
    for r in read("archives.tsv"):
        name = r["file"]
        if name.startswith("Arithmetic_"):
            parts[name] = args.arithmetic_directory / name
        if name.startswith("Resolution_"):
            parts[name] = args.resolution_directory / name
        with parts[name].open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != r["sha256"]:
                raise ValueError(f"Unexpected digest for {name}")
    if len(parts) != 24:
        raise ValueError("Expected abc and 23 earlier archives")
    return parts


def prepare(args, work):
    """Create a temporary abc target, GLN tar and unambiguous archive job list."""
    parts = archives(args)
    cache = work / "cache"
    cache.mkdir()
    shutil.copyfile(parts.pop("abc.tar.gz"), cache / "abc.tar.gz")
    gln = work / "gln.tar"
    subprocess.run(
        ["git", "-C", str(args.gln_repository), "archive", "--format=tar", "-o", str(gln), PIN],
        check=True,
    )
    jobs = {"GLN": gln, "GRH": parts.pop("november.tar.gz").resolve()}
    for name, path in parts.items():
        jobs[name.removesuffix(".tar.gz")] = path.resolve()
    text = "".join(f"{label} {path.as_posix()}\n" for label, path in jobs.items())
    (work / "jobs.txt").write_text(text, encoding="utf8")
    return jobs.keys()


def result(row):
    """Normalize the native release label and enclosing GitHub archive directory."""
    name = row["snapshot"]
    if name.startswith("Arithmetic_part"):
        name = "AAC"
    if name.startswith("Resolution_part"):
        name = "Dec6"
    row["abc_path"] = row["abc_path"].split("/", 1)[1]
    return name, *(row[k] for k in FIELDS)


def compare(work, labels):
    """Require a complete set of inputs and the same multiset of source locations."""
    scans = list(read("counts.tsv", work))
    assert [r["snapshot"] for r in scans] == ["ABC", *labels]
    assert all(int(r["files"]) and int(r["tokens"]) for r in scans)
    assert (scans[0]["files"], scans[0]["tokens"]) == ("2515", "5432771")
    assert (scans[1]["files"], scans[1]["tokens"]) == ("129497", "359931223")
    observed = Counter(result(r) for r in read("runs.tsv", work))
    expected = Counter((r["release"], *(r[k] for k in FIELDS)) for r in read("passages.tsv"))
    assert sum(int(r["runs"]) for r in scans) == observed.total()
    if observed != expected:
        raise ValueError(
            f"Missing {(expected - observed).most_common(1)}. Extra {(observed - expected).most_common(1)}"
        )
    assert observed.total() == 2832
    print("PASS  Recovered all 2,832 passages with no extra hits across the four releases")


def main():
    """Run the compiled scanner in temporary storage, optionally retaining its ledgers."""
    if not __debug__:
        raise RuntimeError("Run this check without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (
        "scanner",
        "abc",
        "arithmetic_directory",
        "november",
        "resolution_directory",
        "gln_repository",
    ):
        parser.add_argument(key, type=Path)
    parser.add_argument("--output", type=Path, help="new directory for the native scanner tables")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True)
    with TemporaryDirectory() as directory:
        work = Path(directory)
        labels = prepare(args, work)
        subprocess.run([args.scanner.resolve(), "--abc"], cwd=work, check=True)
        if args.output:
            for f in work.glob("*.tsv"):
                shutil.copyfile(f, args.output / f.name)
        compare(work, labels)


if __name__ == "__main__":
    main()
