"""Measure widths, spelling markers and import order once per distinct body in each scope."""

import re
import zlib
from collections import Counter, defaultdict

from common import query, write

RELEASES = {1: "1 GRH", 2: "2 December 6", 4: "3 AAC", 8: "4 GLN"}
"""Labels in publication order, keyed by release membership bit."""

COMPONENTS = {
    1: {"Development.ResolutionOfSingularities.EmbeddedResolution.": "A"},
    2: {
        "Desingularization.LogResolution.ResolutionOverIntegers.HironakaResolution.": "B",
        "ResolutionCharZero.": "C",
    },
    4: {"R.": "D"},
    8: {
        "AlgebraicGeometry.Resolution.": "E GLN Resolution",
        "GaussianModel.AbcAndZeta.": "GLN AbcAndZeta",
    },
}
"""Module prefixes defining the five library copies and the GLN attribution sample."""

NUMBERED = re.compile(r"\b\w+(?:Def|Field|_lemma)[0-9]+\b")
"""Recognize complete words ending in one of the numbered suffixes."""

CODES = re.compile(rb"\b[wv][0-9]{6}\b")
"""Match six-digit w and v codes with ASCII byte boundaries."""

IMPORT = re.compile(r"^(?:(?:public|meta|private|all)\s+)*import\s+([\w.]+)\s*$", re.M)
"""Capture the target of an import that occupies a line by itself."""


def component(bit: int, module: str, path: str) -> str | None:
    """Return a named component, falling back to the top-level folder for other GLN files."""
    for prefix, label in COMPONENTS[bit].items():
        if module.startswith(prefix):
            return label
    if bit == 8:
        return "GLN " + path.split("/")[0]
    return None


def body_scopes():
    """Group paths by document so repeated paths cannot add votes within a scope."""
    scopes = defaultdict(set)
    for doc, bit, module, path in query(
        "select doc,bit,module,path from four_path join four_doc_key using(doc)"
    ):
        scopes[doc].add(RELEASES[bit])
        label = component(bit, module, path)
        if label:
            scopes[doc].add(label)
    assert len(scopes) == 382666
    return scopes


def widths(text: str) -> list[int]:
    """Measure Unicode line lengths including indentation, skipping blank and import lines."""
    return [
        len(line)
        for line in text.splitlines()
        if line.strip()
        and not line.startswith(("import ", "public import ", "private import ", "meta import "))
    ]


def measure(raw: bytes) -> tuple[Counter, Counter]:
    """Return additive file statistics and a spelling histogram for the lexical screen."""
    text = raw.decode()
    lengths = widths(text)
    codes = len(CODES.findall(raw))
    names = (
        Counter(NUMBERED.findall(text))
        if re.search(rb"(?:Def|Field|_lemma)[0-9]", raw)
        else Counter()
    )
    over = sum(width > 100 for width in lengths)
    imports = IMPORT.findall(text)
    return Counter(
        bodies=1,
        code_lines=len(lengths),
        over=over,
        lines_100=lengths.count(100),
        lines_101=lengths.count(101),
        code_hits=codes,
        code_bodies=int(bool(codes)),
        mark_hits=names.total(),
        mark_bodies=int(bool(names)),
        long_files=int(over > 0),
        double_dash=raw.count(b"--"),
        blocks=raw.count(b"/-"),
        lists=int(len(imports) > 1),
        sorted=int(len(imports) > 1 and imports == sorted(imports)),
    ), names


def profile_rows(totals, numbers):
    """Report long-line and alphabetized-list percentages with zero for empty denominators."""
    for label, counts in sorted(totals.items()):
        yield (
            label,
            *counts.values(),
            counts["over"] * 100 / max(1, counts["code_lines"]),
            counts["sorted"] * 100 / max(1, counts["lists"]),
            len(numbers[label]),
        )


def main() -> None:
    """Aggregate the release profiles and save the twenty most frequent markers per scope."""
    scopes = body_scopes()
    totals = defaultdict(Counter)
    numbers = defaultdict(Counter)
    for doc, packed in query("select doc,raw_zlib from four_source_text"):
        stats, names = measure(zlib.decompress(packed))
        for label in scopes[doc]:
            totals[label].update(stats)
            numbers[label].update(names)
    fields = " ".join(next(iter(totals.values())))
    write(
        "profiles.tsv",
        f"scope {fields} pct_long pct_sorted numbered_distinct",
        profile_rows(totals, numbers),
    )
    write(
        "number-examples.tsv",
        "scope name uses",
        [(k, name, n) for k in sorted(numbers) for name, n in numbers[k].most_common(20)],
    )


if __name__ == "__main__":
    main()
