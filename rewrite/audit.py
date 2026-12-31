"""Validate both ends of every published abc passage against locally supplied public sources."""

import argparse
from collections import defaultdict
from io import BytesIO
from pathlib import Path
import subprocess

from common import PIN
from names.sernau import keywords, tokens
from .rule import qualifies
from .sources import members, shape
from .tables import read


def excerpts(stream, rows, prefix):
    """Recover one full token slice per passage and verify its line coordinates."""
    for r in rows:
        start = int(r[prefix + "start"])
        length = int(r["tokens"])
        items = stream[start : start + length]
        assert start >= 0 and len(items) == length and qualifies(length, int(r["changed"])), r[
            "rid"
        ]
        assert items[0][1] == int(r[prefix + "first"]) and items[-1][1] == int(
            r[prefix + "last"]
        ), r["rid"]
        yield r, items


def abc_samples(path, digest, rows, fixed):
    """Keep the abc side of each passage, stripping the enclosing GitHub archive directory."""
    paths = defaultdict(list)
    for r in rows:
        paths[r["abc_path"]].append(r)
    result = {}
    for full, body in members(path, digest):
        name = full.split("/", 1)[1]
        if name in paths:
            for r, items in excerpts(tokens(body.decode(), fixed), paths.pop(name), "abc_"):
                result[r["rid"]] = items
    assert not paths and len(result) == len(rows)
    return result


def gln(repo, paths):
    """Read blobs directly at the pinned revision without consulting the working tree."""
    names = sorted(paths)
    requests = "".join(f"{PIN}:{path}\n" for path in names)
    data = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=requests.encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    stream = BytesIO(data.stdout)
    for name in names:
        header = stream.readline().split()
        if len(header) != 3 or header[1] != b"blob":
            raise ValueError(f"Missing GLN source at {PIN} for {name}")
        body = stream.read(int(header[2]))
        assert stream.read(1) == b"\n"
        yield name, body
    assert not stream.read()


def compare(files, expected, samples, fixed):
    """Verify literal tokens and the identifier bijection in each full passage."""
    for name, body in files:
        if name not in expected:
            continue
        for r, items in excerpts(tokens(body.decode(), fixed), expected.pop(name), ""):
            abc = samples.pop(r["rid"])
            assert shape(abc) == shape(items), r["rid"]
            changed = sum(x[0] != y[0] for x, y in zip(items, abc, strict=True))
            assert changed == int(r["changed"]), r["rid"]
    assert not expected, list(expected)[:3]


def audit(abc, archives, grh, repo):
    """Check the published positive matches without running another discovery search."""
    pins = {r["file"]: r["sha256"] for r in read("archives.tsv")}
    rows = list(read("passages.tsv"))
    fixed = keywords()
    samples = abc_samples(abc, pins["abc.tar.gz"], rows, fixed)
    expected = defaultdict(lambda: defaultdict(list))
    for r in rows:
        expected[r["release"]][r["path"]].append(r)
    parts = (members(archives / p, d) for p, d in pins.items() if p.startswith("Arithmetic_"))
    data = {
        "GLN": gln(repo, expected["GLN"]),
        "GRH": members(grh, pins["november.tar.gz"]),
        "AAC": (entry for part in parts for entry in part),
    }
    for release, files in data.items():
        count = len(samples)
        compare(files, expected[release], samples, fixed)
        print(f"PASS  {release} verified {count - len(samples)} abc passages", flush=True)
    assert not samples and len(rows) == 2832


def main():
    """Accept pinned archives and a local Git repository containing the GLN commit."""
    if not __debug__:
        raise RuntimeError("Run this check without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("abc", "arithmetic_directory", "november", "gln_repository"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    audit(args.abc, args.arithmetic_directory, args.november, args.gln_repository)


if __name__ == "__main__":
    main()
