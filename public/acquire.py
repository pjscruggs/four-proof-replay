"""Cache the pinned supplementary GitHub snapshots for the public source scan.

Only the command-line entry point initiates downloads. Archives remain compressed
and the companion JSON receipts record the revision, commit date and byte digest.
"""

import concurrent.futures
import hashlib
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent / "cache"
"""Local directory for tarballs and their companion receipts."""

REPOS = {
    "RayVR/filtrations-lean": "c6116c892c2ad34338af53866c73e222df41cec1",
    "jbaelaw/tense-transcending-grammars-lean4": "b7ff334a0b508cfcca403696de935bef7323a0df",
    "1337isnot1337/alpoge-lean-deobfuscated": "689036575fdc898ee63cf78a7255d1b9e98a8534",
    "AndrewVSutherland/alpoge-anon-claude": "d4095ece07abc1a29b3b774a14932f72dc158b13",
    "AndrewVSutherland/ecq-conductor-count": "586ef9390a4645915ca6794c80fd1071c0ca0c30",
    "ultronozm/grh-workbook": "c2b9b0b46d2f1ac47ce2aba889b0ecc0e06fd692",
    "FireflySentinel/selberg-class-counterexamples": "bee3461a86a2bd7780a54873a5a3b2cc907bcce2",
    "clareLab/math": "28e6205e232520880953e1f5760b96f9e78395f2db78575ec7799d8267d5ebb5",
    "HIIMHEY/erdos-410": "cad67abf8915e72640b1bf5f3a14903aa29077e1",
}
"""Targeted repositories and the exact commit IDs selected for the comparison."""


def api(path: str) -> dict:
    """Read repository or commit metadata using the configured GitHub CLI."""
    return json.loads(subprocess.check_output(["gh", "api", "repos/" + path]))


def fetch(name: str) -> None:
    """Cache a missing public snapshot after checking its creation and commit dates.

    Skip complete archive/receipt pairs. Store the archive path relative to the
    public scan directory so the receipt remains usable after moving the replay.
    """
    revision = REPOS[name]
    archive = CACHE / (name.replace("/", "--") + ".tar.gz")
    receipt = archive.with_suffix(".json")
    if receipt.exists() and archive.exists():
        return
    repo = api(name)
    date = api(name + "/commits/" + revision)["commit"]["committer"]["date"]
    assert repo["visibility"] == "public" and max(date, repo["created_at"]) < "2026-12-29"
    url = "https://codeload.github.com/" + name + "/tar.gz/" + revision
    with urllib.request.urlopen(url, timeout=300) as src, archive.open("wb") as dst:
        shutil.copyfileobj(src, dst, 1 << 20)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    row = dict(
        repo=name,
        rev=revision,
        date=date,
        created=repo["created_at"],
        url=url,
        sha256=digest,
        path=archive.relative_to(CACHE.parent).as_posix(),
    )
    receipt.write_text(json.dumps(row, indent=2) + "\n", encoding="utf8")
    print(row, flush=True)


def main() -> None:
    """Create the cache and fetch missing pins with at most three concurrent requests."""
    CACHE.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, REPOS))


if __name__ == "__main__":
    main()
