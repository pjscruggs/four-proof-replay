"""Test AAC import order after matching file bodies to unique GLN paths.

Imports never contribute to the body fingerprint. A candidate must resolve
inside its AAC project before its GLN name can enter the comparison.
"""

import re
import zlib
from collections import defaultdict
from hashlib import sha256
from itertools import pairwise
from typing import NamedTuple

from common import declarations, query, write

IMPORT = re.compile(r"^(?:(?:public|meta|private|all)\s+)*import\s+(\S+)\s*$")
"""Capture a single leading Lean import, including imports with access modifiers."""

TOKEN = re.compile(r"[\w'!?₀-₉]+|[^\s]")
"""Split qualified names into components and keep each punctuation mark."""


class Comparison(NamedTuple):
    """One distinct internal import list with a complete, injective GLN translation."""

    family: str
    """Initial of the AAC caller module, used for the family breakdown."""
    project: str
    """AAC project in which the imports were resolved."""
    caller: str
    """Module containing the original import list."""
    doc: int
    """History document ID for the caller's body."""
    mapped_caller: str
    """Unique GLN counterpart of the caller, or a dash if unavailable."""
    n: int
    """Number of internal targets before substitution."""
    sorted_AAC: int
    """One if the published AAC list is alphabetical."""
    sorted_GLN: int
    """One if substituting GLN names makes the list alphabetical."""
    folder: str
    """Common GLN root or 'mixed' for imports from several roots."""
    original: str
    """Space-separated AAC names in source order."""
    substituted: str
    """Space-separated GLN names in that same order."""


def parts(text: str) -> tuple[tuple[str, ...], str]:
    """Split off setup lines and leading imports, preserving declaration modifiers."""
    imports = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        match = IMPORT.fullmatch(line.strip())
        if match:
            imports.append(match[1])
        elif line.strip() not in ("module", "prelude", ""):
            return tuple(imports), "\n".join(lines[i:])
    return tuple(imports), ""


def key(text: str) -> bytes | None:
    """Fingerprint bodies with at least 96 tokens and eight distinct replaceable words.

    Assign each new name its ordinal at first use. Repeated occurrences must
    preserve that ordinal across releases. Keep numerals and Lean syntax literal.
    """
    tokens = TOKEN.findall(text)
    if len(tokens) < 96:
        return None
    keep = declarations().keep
    identifiers = {}
    for i, word in enumerate(tokens):
        if not (word[0].isalnum() or word[0] in "_'!?"):
            continue
        if word not in keep and not word.isdecimal():
            tokens[i] = identifiers.setdefault(word, f"{len(identifiers)}#")
    if len(identifiers) < 8:
        return None
    return sha256(" ".join(tokens).encode()).digest()


def projects():
    """Index AAC modules by project and fail on conflicting local definitions."""
    modules = defaultdict(dict)
    for doc, project, module in query(
        "select doc,project,module from path where doc in (select doc from four_doc_key where bit=4)"
    ):
        existing = modules[project].setdefault(module, doc)
        assert existing == doc
    return modules


def match_bodies():
    """Return AAC imports and body matches with exactly one published GLN path."""
    gln = defaultdict(list)
    for doc, name in query("select doc,module from gln_path"):
        gln[doc].append(name)
    index = defaultdict(list)
    aac = {}
    for doc, packed in query(
        "select doc,raw_zlib from four_source_text where doc between 38409 and 78008 or doc>=253182"
    ):
        imports, text = parts(zlib.decompress(packed).decode())
        signature = key(text)
        if doc not in gln:
            aac[doc] = imports, signature
        elif signature is not None:
            index[signature].extend((doc, name) for name in gln[doc])
    assert len(aac) == 39600
    matches = {doc: index[k][0] for doc, (_, k) in aac.items() if len(index.get(k, ())) == 1}
    return aac, matches


def internal_lists(local, aac, seen):
    """Yield each caller and resolved target sequence once across all AAC projects."""
    for module, doc in sorted(local.items()):
        imports, _ = aac[doc]
        names = tuple(name for name in imports if name in local)
        targets = tuple(local[name] for name in names)
        if len(names) >= 2 and (doc, targets) not in seen:
            seen.add((doc, targets))
            yield module, doc, names, targets


def compare(aac, matches):
    """Translate complete internal lists, discarding any with duplicate target names."""
    seen = set()
    for project, local in sorted(projects().items()):
        for module, doc, names, targets in internal_lists(local, aac, seen):
            if not all(target in matches for target in targets):
                continue
            new = tuple(matches[target][1] for target in targets)
            if len(set(new)) != len(new):
                continue
            roots = {x.split(".")[0] for x in new}
            yield Comparison(
                module[0],
                project,
                module,
                doc,
                matches.get(doc, (None, "-"))[1],
                len(names),
                int(names == tuple(sorted(names))),
                int(new == tuple(sorted(new))),
                roots.pop() if len(roots) == 1 else "mixed",
                " ".join(names),
                " ".join(new),
            )


def counts(rows):
    """Count sorted lists, losses and distinct ordered neighbor pairs in one group."""
    lists = {row.substituted for row in rows}
    adjacent = {pair for names in lists for pair in pairwise(names.split())}
    lost = sum(row.sorted_AAC and not row.sorted_GLN for row in rows)
    return (
        len(rows),
        sum(row.sorted_AAC for row in rows),
        sum(row.sorted_GLN for row in rows),
        lost,
        len(lists),
        len(adjacent),
        sum(a < b for a, b in adjacent),
    )


def summaries(rows):
    """Yield family and folder totals, repeating each group for mapped callers alone."""
    groups = defaultdict(list)
    for row in rows:
        for folder in {row.folder, "ALL"}:
            groups[row.family, folder, 0].append(row)
            if row.mapped_caller != "-":
                groups[row.family, folder, 1].append(row)
    for group, members in sorted(groups.items()):
        yield *group, *counts(members)


def scan() -> None:
    """Rebuild the body crosswalk and the two import-order ledgers."""
    aac, matches = match_bodies()
    print("unique target matches", len(matches), len(set(matches.values())), flush=True)
    write(
        "file-body-links.tsv",
        "AAC_doc GLN_doc GLN_module",
        [(doc, *matches[doc]) for doc in sorted(matches)],
    )
    rows = list(compare(aac, matches))
    write("order-outside.tsv", " ".join(Comparison._fields), rows)
    totals = list(summaries(rows))
    write(
        "order-summary.tsv",
        "family folder mapped_callers_only eligible sorted_AAC sorted_GLN lost "
        "distinct_substituted_lists adjacent_pairs ordered_pairs",
        totals,
    )
    print(*totals, sep="\n")


if __name__ == "__main__":
    scan()
