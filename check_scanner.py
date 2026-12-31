"""Run a compiled scanner on tiny, temporary archives without any original research data."""

import argparse
import csv
from io import BytesIO
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory


def archive(path: Path, sources: dict[str, str]) -> None:
    """Pack in-memory Lean files in insertion order, recording exact UTF-8 lengths."""
    with tarfile.open(path, "w:gz") as tar:
        for name, text in sources.items():
            payload = text.encode("utf8")
            entry = tarfile.TarInfo(name)
            entry.size = len(payload)
            tar.addfile(entry, BytesIO(payload))


def fixtures(work: Path) -> None:
    """Create the 29-file outside target and probes at and below the 80-token cutoff."""
    (work / "cache").mkdir()
    targets = {f"empty{i}.lean": "" for i in range(28)}
    targets["match.lean"] = "import A\n" + "α β " * 40
    archive(work / "cache/gln.tar.gz", targets)
    probes = {
        "renamed.lean": "/- /- nested -/ -/\n" + "x y " * 40,
        "short.lean": "x y " * 39 + "x",
        "conflict.lean": "x y " * 39 + "x z",
        "collapse.lean": "x " * 80,
        "literal.lean": "α β " * 40,
    }
    archive(work / "comparison archive.tar.gz", probes)
    (work / "jobs.txt").write_text("test comparison archive.tar.gz\n", encoding="utf8")


def check(binary: Path) -> None:
    """Require exactly one consistent rename and one literal run, with the original coordinates."""
    with TemporaryDirectory() as directory:
        work = Path(directory)
        fixtures(work)
        subprocess.run([binary.resolve(), "--outside"], cwd=work, check=True)
        with (work / "runs.tsv").open(encoding="utf8", newline="") as stream:
            runs = list(csv.DictReader(stream, delimiter="\t"))
        assert [r["path"] for r in runs] == ["renamed.lean", "literal.lean"], runs
        assert [r["changed"] for r in runs] == ["80", "0"]
        assert [r["longest_literal"] for r in runs] == ["0", "80"]
        assert all(r["tokens"] == "80" and r["gln_first"] == "2" for r in runs)
        assert runs[0]["first"] == "2"


def abc_fixtures(work: Path) -> None:
    """Keep positions unique so every short or conflicting probe tests a single alignment."""
    (work / "cache").mkdir()
    words = [str(i) for i in range(80)]
    words[16], words[42] = "a", "b"
    words[23] = words[37] = "c"
    targets = {f"abc/empty{i}.lean": "" for i in range(2514)}
    targets["abc/match.lean"] = "import A\n" + " ".join(words)
    archive(work / "cache/abc.tar.gz", targets)
    samples = {}
    for n, a, b in [
        (63, "a", "b"),
        (64, "a", "b"),
        (64, "x", "b"),
        (64, "x", "y"),
        (79, "x", "b"),
        (79, "x", "y"),
        (80, "x", "y"),
        (80, "x", "x"),
    ]:
        sample = words[:n]
        sample[16], sample[42] = a, b
        samples[f"{n}-{a}-{b}.lean"] = " ".join(sample)
    repeated = words[:79]
    repeated[23] = repeated[37] = "z"
    samples["one-name-two-changes.lean"] = " ".join(repeated)
    archive(work / "comparison.tar.gz", samples)
    (work / "jobs.txt").write_text("test comparison.tar.gz\n", encoding="utf8")


def check_abc(binary: Path) -> None:
    """Check both length boundaries, the short-run edit cap and the reverse mapping."""
    with TemporaryDirectory() as directory:
        work = Path(directory)
        abc_fixtures(work)
        subprocess.run([binary.resolve(), "--abc"], cwd=work, check=True)
        with (work / "runs.tsv").open(encoding="utf8", newline="") as stream:
            runs = list(csv.DictReader(stream, delimiter="\t"))
        assert [(r["path"], int(r["tokens"]), int(r["changed"])) for r in runs] == [
            ("64-a-b.lean", 64, 0),
            ("64-x-b.lean", 64, 1),
            ("79-x-b.lean", 79, 1),
            ("80-x-y.lean", 80, 2),
        ]
        assert all(r["abc_path"] == "abc/match.lean" and r["abc_first"] == "2" for r in runs)
        assert all(r["abc_start"] == "0" for r in runs)


def main() -> None:
    """Read the scanner binary path and run the portable integration test."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="compiled public/scan.cpp executable")
    args = parser.parse_args()
    check(args.binary)
    check_abc(args.binary)
    print("PASS  Native token matching, thresholds and coordinates")


if __name__ == "__main__":
    main()
