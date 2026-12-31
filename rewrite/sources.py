"""Recreate the statement pairing inputs from public abc and AAC archives alone."""

import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
import tarfile

from names.sernau import DECLARATIONS, keywords, tokens
from .pairing import proposals, write_proposals
from .tables import read, save

KINDS = {"theorem": "thm", "lemma": "thm", "def": "def", "abbrev": "def"}
"""The two declaration classes allowed in a statement comparison."""

BOUNDARY = DECLARATIONS | {"where", "namespace", "end", "variable", "section"}
"""Top-level commands which terminate an unsuccessful search for a statement."""

DEPTH = {**dict.fromkeys("([{⟨⦃", 1), **dict.fromkeys(")]}⟩⦄", -1)}
"""Bracket depth changes for the frozen statement scanner."""


def statement(stream, start):
    """Read through the first top-level assignment, respecting binder brackets."""
    depth = 0
    for k in range(start, min(start + 700, len(stream) - 1)):
        text = stream[k][0]
        depth += DEPTH.get(text, 0)
        if depth < 0 or (not depth and text in BOUNDARY):
            break
        if not depth and text == ":" and stream[k + 1][0] == "=":
            return stream[start:k]
    return []


def shape(items):
    """Keep fixed tokens literal and encode replaceable names in order of first use."""
    seen = {}
    ordered = [seen.setdefault(s, len(seen)) if rename else s for s, _, rename in items]
    return sha256(
        json.dumps(ordered, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def headings(stream):
    """Yield statement fingerprints without the declaration name, namespace or proof."""
    for index, (word, _, _) in enumerate(stream[:-1]):
        if word not in KINDS or not stream[index + 1][2]:
            continue
        i = index + 1
        while i + 2 < len(stream) and stream[i + 1][0] == "." and stream[i + 2][2]:
            i += 2
        items = statement(stream, i + 1)
        if len(items) >= 12:
            yield (KINDS[word], shape(items), len(items)), stream[i][0], stream[i][1]


def members(path, digest):
    """Check a pinned tarball and stream Lean files without extracting paths to disk."""
    with path.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError(f"Unexpected archive digest for {path.name}")
    with tarfile.open(path, "r:gz") as archive:
        for entry in archive:
            if entry.isfile() and entry.name.endswith(".lean"):
                yield entry.name, archive.extractfile(entry).read()


def sernau(path, digest, fixed, directory):
    """Record abc line denominators and every eligible statement before reading AAC."""
    lines = []
    index = []
    for full, body in members(path, digest):
        name = full.split("/", 1)[1]
        text = body.decode()
        stream = tokens(text, fixed)
        counts = Counter(n for _, n, _ in stream)
        original = text.splitlines()
        sizes = " ".join(str(counts[i]) for i in range(1, len(original) + 1))
        lines.append(
            (name, sha256(body).hexdigest(), sum(bool(s.strip()) for s in original), sizes)
        )
        index.extend((key, word, name, n) for key, word, n in headings(stream))
    save(directory, "abc-lines.tsv.gz", "path sha256 nonblank sizes", sorted(lines))
    return index


def arithmetic(files, fixed, wanted):
    """Scan each AAC body once and retain every possible partner of an abc statement."""
    paths = {}
    matches = []
    for path, digest in files:
        print("Scanning", path.name, flush=True)
        for name, body in members(path, digest):
            doc = sha256(body).digest()
            if doc in paths:
                paths[doc] = min(paths[doc], name)
                continue
            paths[doc] = name
            for key, word, n in headings(tokens(body.decode(), fixed)):
                if key in wanted:
                    matches.append((key, word, doc, n))
    return [(k, w, paths[d], n) for k, w, d, n in matches if "/src/Statements/" not in paths[d]]


def build(abc, archives, directory):
    """Write both matched and ambiguous statement classes for the offline uniqueness test."""
    directory.mkdir(parents=True, exist_ok=True)
    inputs = list(read("archives.tsv"))
    fixed = keywords()
    left = sernau(abc, inputs[0]["sha256"], fixed, directory)
    parts = [
        (archives / r["file"], r["sha256"]) for r in inputs if r["file"].startswith("Arithmetic_")
    ]
    assert len(parts) == 14
    right = arithmetic(parts, fixed, {r[0] for r in left})
    keys = {r[0] for r in right}
    combined = [("ABC", *key, w, p, n) for key, w, p, n in left if key in keys]
    combined.extend(("AAC", *key, w, p, n) for key, w, p, n in right)
    save(directory, "statements.tsv.gz", "release kind shape size name path line", combined)
    guesses = list(proposals(read("statements.tsv.gz", directory)))
    write_proposals(directory, guesses)
    print(
        len(keys),
        "shared statement shapes,",
        len(combined),
        "occurrences,",
        len(guesses),
        "pairings",
    )


def main():
    """Parse local paths for a source-only reconstruction of the two public inputs."""
    if not __debug__:
        raise RuntimeError("Run this check without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("abc", type=Path)
    parser.add_argument("arithmetic_directory", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.abc, args.arithmetic_directory, args.destination)


if __name__ == "__main__":
    main()
