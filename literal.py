"""Find literal three-line Sernau passages after screening Mathlib and earlier releases.

Preserve physical line numbers, indentation and spelling. Excluding a line
creates a barrier, so a run cannot bridge a blank, an import or a comment.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
import re
import tarfile
import zlib

from common import OUT, ROOT, query, read, write

ARCHIVE = ROOT / "lean-provenance-20261217/SERNAU-ABC/abc.tar.gz"
"""Pinned Sernau source archive, read directly without extracting files."""

DIGEST = "c2cdb9d4a9c50ec1fff9cd3803b48245c3fa979b319a830013611a6c70796a3c"
"""Expected SHA-256 of the compressed archive."""


def triples(lines):
    """Yield intact three-line windows and their one-based starting lines."""
    for i in range(2, len(lines)):
        if lines[i] and lines[i - 1] and lines[i - 2]:
            yield (lines[i - 2], lines[i - 1], lines[i]), i - 1


def comment_depth(line: bytes, depth: int) -> int:
    """Track nested block comments, ignoring markers after an active line comment."""
    for marker in re.finditer(rb"/-|-/|--", line):
        if marker[0] == b"--" and not depth:
            break
        if marker[0] == b"/-":
            depth += 1
        if marker[0] == b"-/":
            depth = max(0, depth - 1)
    return depth


def code(raw: bytes) -> list[bytes | None]:
    """Replace excluded physical lines with None, including either end of a comment."""
    depth = 0
    out = []
    for line in raw.splitlines():
        omit = (
            depth
            or b"--" in line
            or b"/-" in line
            or b"-/" in line
            or b"import " in line
            or not line.strip()
        )
        if depth or b"/-" in line:
            depth = comment_depth(line, depth)
        out.append(None if omit else line)
    return out


def index_member(index, path, raw):
    """Mark repeated windows as ambiguous and retain unique windows of 100+ characters."""
    for key, start in triples(code(raw)):
        if len(b"".join(b"".join(key).split()).decode()) >= 100:
            index[key] = None if key in index else (path, start)


def unique_windows():
    """Index qualifying triplets that occur exactly once across Sernau's Lean files."""
    if sha256(ARCHIVE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(f"Unexpected archive digest for {ARCHIVE}")
    index = {}
    with tarfile.open(ARCHIVE, "r|gz") as archive:
        for member in archive:
            if member.isfile() and member.name.endswith(".lean"):
                index_member(
                    index, member.name.split("/", 1)[1], archive.extractfile(member).read()
                )
    return {key: value for key, value in index.items() if value is not None}


def triples_src(raw: bytes):
    """Enumerate candidate windows, skipping comment parsing on unmarked control bodies.

    Only windows already accepted in the Sernau index can contribute a hit.
    """
    if b"/-" not in raw and b"--" not in raw:
        return triples(raw.splitlines())
    return triples(code(raw))


def screen_mathlib(index):
    """Remove every indexed triplet also found in either Mathlib control."""
    for (raw,) in query("select raw_zlib from four_pin_text"):
        for key, _ in triples_src(zlib.decompress(raw)):
            index.pop(key, None)


def scan(index):
    """Collect earlier-release controls and GLN paths before applying the prior-use filter."""
    paths = defaultdict(list)
    for doc, path in query("select doc,path from gln_path"):
        paths[doc].append(path)
    prior, detected, used = [], [], set()
    for doc, raw in query("select doc,raw_zlib from four_source_text"):
        for key, start in triples_src(zlib.decompress(raw)):
            if key not in index:
                continue
            path, line = index[key]
            if doc < 253182:
                prior.append((doc, start, path, line))
                used.add(key)
            else:
                detected.extend((p, start, path, line, key) for p in paths[doc])
    return prior, detected, used


@dataclass
class Scope:
    """Count overlapping hits while giving each physical GLN line one vote."""

    gln: set[str] = field(default_factory=set)
    """GLN paths with a surviving match."""
    abc: set[str] = field(default_factory=set)
    """Distinct source paths on the Sernau side."""
    lines: set[tuple[str, int]] = field(default_factory=set)
    """GLN file and one-based line pairs covered by at least one hit."""
    windows: int = 0
    """Number of matching triplets, including overlaps."""

    def add(self, path: str, source: str, start: int) -> None:
        """Register one surviving match, expanding its three physical line positions."""
        self.gln.add(path)
        self.abc.add(source)
        self.lines.update((path, i) for i in range(start, start + 3))
        self.windows += 1


def summarize(detected, used, marked):
    """Return surviving matches and counts by folder, overall and for AdelicModel mentions."""
    hits = []
    stats = defaultdict(Scope)
    for path, i, source, line, key in sorted(detected):
        if key in used:
            continue
        folder = (
            "AbcAndZeta" if path.startswith("GaussianModel/AbcAndZeta/") else path.split("/")[0]
        )
        hits.append(
            (
                path,
                i,
                i + 2,
                source,
                line,
                line + 2,
                int(path in marked),
                sha256(b"\n".join(key)).hexdigest(),
            )
        )
        scopes = [folder, "Total"]
        if path in marked:
            scopes.append("AdelicModel mentions")
        for scope in scopes:
            stats[scope].add(path, source, i)
    return hits, stats


def main() -> None:
    """Rebuild the controls, surviving line triplets and deduplicated line totals."""
    index = unique_windows()
    print("unique Sernau windows", len(index), flush=True)
    screen_mathlib(index)
    print("after Mathlib whole-line screen", len(index), flush=True)
    prior, detected, used = scan(index)
    write("sernau-prior.tsv", "doc start abc_path abc_first", prior)
    marked = {row["path"] for row in read(OUT / "credits/mentions.tsv")}
    hits, stats = summarize(detected, used, marked)
    write(
        "sernau-literal.tsv",
        "GLN_path start end abc_path abc_first abc_last mentions_AdelicModel sha256_without_final_LF",
        hits,
    )
    write(
        "sernau-summary.tsv",
        "scope GLN_files abc_files distinct_GLN_lines overlapping_triplets",
        [(k, len(s.gln), len(s.abc), len(s.lines), s.windows) for k, s in sorted(stats.items())],
    )
    print(
        "prior windows", len(prior), "GLN before/after first three screen", len(detected), len(hits)
    )


if __name__ == "__main__":
    main()
