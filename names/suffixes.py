"""Count numbered identifier components once per parser span and distinct file body."""

import re
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field

if __package__:
    from .name_data import RECORD, analysis, release_bit, tab
else:
    from name_data import RECORD, analysis, release_bit, tab

SYMBOL = re.compile(r"(\w+(Def|Field|_lemma))([0-9]+)")
"""Match a complete numbered component and capture its family, suffix and number."""

SUFFIX = re.compile(rb"(?:Def|Field|_lemma)[0-9]")
"""Cheap byte-level filter for possible numbered names before Unicode decoding."""

PROBE = re.compile(rb"hcen|hgam")
"""Byte-level filter for two earlier spellings followed in the crosswalk."""

RELEASES = {1: "GRH", 2: "Anonymous", 4: "Arithmetic", 8: "GLN"}
"""Archive labels keyed by joint-v2 membership bit."""

FOLDERS = {
    "AlgebraicGeometry/Resolution/": "Resolution",
    "GaussianModel/AbcAndZeta/": "GaussianModel/AbcAndZeta",
    "lean/src/Development/ResolutionOfSingularities/EmbeddedResolution/": "GRH_Resolution",
    "Resolution/Desingularization/LogResolution/ResolutionOverIntegers/HironakaResolution/": "embedded",
    "Resolution/ResolutionCharZero/": "standalone",
}
"""Path prefixes whose subtrees are reported separately from the top-level folder."""


def area(path: str) -> str:
    """Return the audit folder for a document's first archive location."""
    for prefix, folder in FOLDERS.items():
        if path.startswith(prefix):
            return folder
    return path.split("/")[0]


def candidate(source: bytes) -> bool:
    """Skip parser reads for bodies containing neither a suffix nor a short-name probe."""
    if b"hcen" in source or b"hgam" in source:
        return True
    return (b"Def" in source or b"Field" in source or b"_lemma" in source) and bool(
        SUFFIX.search(source)
    )


def components(stream: bytes, source: bytes):
    """Yield byte starts and dotted components, counting each identifier span once."""
    seen = set()
    for a, b, kind in RECORD.iter_unpack(stream):
        if kind != 2 or (a, b) in seen:
            continue
        text = source[a:b]
        if not SUFFIX.search(text) and not PROBE.search(text):
            continue
        seen.add((a, b))
        for word in text.decode().split("."):
            yield a, word


@dataclass
class Counts:
    """Collect parser-confirmed occurrences and first examples in ingestion order."""

    positions: Counter = field(default_factory=Counter)
    """Counts keyed by release, folder, suffix, family and full spelling."""

    examples: dict = field(default_factory=dict)
    """First observed archive path and one-based source line for each spelling key."""

    documents: dict = field(default_factory=lambda: defaultdict(set))
    """Distinct bodies contributing a given numbered spelling."""

    short: Counter = field(default_factory=Counter)
    """Exact hcen and hgam component counts for each release and folder."""

    def record(self, db, doc, release, source):
        """Inspect the parser record of a candidate body at its first archive location."""
        (path,) = db.execute(
            "select path from location where doc=? order by archive,path limit 1", (doc,)
        ).fetchone()
        folder = area(path)
        (payload,) = db.execute("select records from syntax where doc=?", (doc,)).fetchone()
        for start, word in components(zlib.decompress(payload), source):
            if word in {"hcen", "hgam"}:
                self.short[release, folder, word] += 1
            match = SYMBOL.fullmatch(word)
            if match:
                key = release, folder, match[2], match[1], word
                self.positions[key] += 1
                if key not in self.examples:
                    self.examples[key] = path, source.count(b"\n", 0, start) + 1
                self.documents[key].add(doc)

    def summary(self):
        """Yield distinct body, spelling and family counts by folder and whole release."""
        families = defaultdict(set)
        totals = Counter({(case, "ALL"): 0 for case in RELEASES.values()})
        spellings = defaultdict(set)
        files = defaultdict(set)
        for key, count in self.positions.items():
            release, folder, _, family, word = key
            for group in [(release, "ALL"), (release, folder)]:
                families[group].add(family)
                totals[group] += count
                spellings[group].add(word)
                files[group].update(self.documents[key])
        for group, count in sorted(totals.items()):
            yield (*group, count, len(files[group]), len(spellings[group]), len(families[group]))


def main():
    """Check the four document populations before writing occurrence and summary tables."""
    counts = Counts()
    labels = Counter()
    with analysis() as db:
        for doc, blob in db.execute("select doc,raw_zlib from body where doc<=382666 order by doc"):
            case = RELEASES[release_bit(doc)]
            labels[case] += 1
            if doc % 50000 == 0:
                print("processed", doc, len(counts.positions), flush=True)
            source = zlib.decompress(blob)
            if candidate(source):
                counts.record(db, doc, case, source)
    assert labels == dict(Anonymous=38408, Arithmetic=39600, GRH=175173, GLN=129485)
    tab(
        "suffix-examples.tsv",
        "release folder suffix family identifier positions docs first_path line",
        (
            (*key, n, len(counts.documents[key]), *counts.examples[key])
            for key, n in sorted(counts.positions.items())
        ),
    )
    tab("suffixes.tsv", "release folder positions docs spellings families", counts.summary())
    tab(
        "short.tsv",
        "release folder word positions",
        ((*key, n) for key, n in sorted(counts.short.items())),
    )
    print(labels, flush=True)


if __name__ == "__main__":
    main()
