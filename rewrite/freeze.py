"""Prepare compact, independently countable inputs from the original study workspace."""

from collections import defaultdict
from hashlib import sha256
from functools import lru_cache
import re

from common import ROOT, get, query
from .pairing import proposals
from .rule import qualifies
from .tables import HERE, read, save

COLUMNS = "rid release path first last abc_path abc_first abc_last tokens changed start abc_start"
"""Scanner coordinates needed to rerun the abc-side union, without explorer-specific path IDs."""


def ledger(path):
    """Read an input table relative to the research workspace."""
    return read(path, ROOT)


def passages():
    """Cross-check the qualifying runs against the source paths in the frozen joint scan."""
    paths = dict(query("SELECT path,doc FROM four_path"))
    runs = {
        r["rid"]: r
        for r in ledger("Sernau-Four/runs.tsv.gz")
        if r["edition"] == "ABC"
        and r["release"] in {"GRH", "Dec6", "GLN", "AAC"}
        and qualifies(int(r["tokens"]), int(r["changed"]))
    }
    output = []
    for r in ledger("Four-proof-findings/evidence/abc-passages.tsv"):
        s = runs.pop(r["rid"])
        assert all(
            s[key] == r[key] for key in "release path tokens changed first last start".split()
        )
        assert s["sernau_path"].split("/", 1)[1] == r["abc_path"]
        assert all(s["sernau_" + k] == r["abc_" + k] for k in ("start", "first", "last"))
        assert paths[r["path"]] == int(s["doc"])
        output.append([*(r[key] for key in COLUMNS.split()), s["doc"]])
    assert not runs
    save(HERE, "passages.tsv", COLUMNS + " doc", output)


def placements():
    """Keep all direct GLN placements and the complete body membership of each joint unit."""
    members = defaultdict(set)
    for uid, doc in query("SELECT uid,doc FROM four_placements WHERE status='direct'"):
        members[uid].add(doc)
    sql = """SELECT uid,doc,physical,membership FROM four_placements
           WHERE bit=8 AND status='direct' ORDER BY uid,doc,physical"""
    rows = ((u, d, w, m, " ".join(map(str, sorted(members[u])))) for u, d, w, m in query(sql))
    save(HERE, "placements.tsv.gz", "unit gln_doc weight mask members", rows)


def maxima(table, field):
    """Collect the largest observed match per Langlands path for the chosen measure."""
    hits = defaultdict(int)
    for r in ledger("Sernau-Four/" + table):
        if r["release"] == "GLN":
            hits[r["path"]] = max(hits[r["path"]], int(r[field]))
    return hits


def mask(paths):
    """Retain separate evidence for each route into the wider exclusion list."""
    hits = maxima("runs.tsv.gz", "tokens")
    clusters = maxima("clusters.tsv", "n")
    linked = []
    for doc, path in sorted(paths.items()):
        folder = path.startswith(("ForMathlib/", "GaussianModel/AbcAndZeta/"))
        if folder or hits[path] >= 48 or clusters[path] >= 2:
            linked.append((doc, path, hits[path], clusters[path]))
    assert set(p for _, p, _, _ in linked) == {
        r["path"] for r in ledger("Sernau-AAC-access/mask.tsv")
    }
    save(HERE, "linked.tsv", "doc path longest_run cluster", linked)
    return {doc: path for doc, path, _, _ in linked}


def raw_vocabulary(key):
    """Return every earlier literal occurrence, including substrings and comments."""
    return {r["word"] for r in ledger("GLN-Heritage-test/style/" + key + ".tsv") if r["raw"] == "1"}


def sources(candidates):
    """Recover distinct direct witnesses for each proposed reading without counting callers twice."""
    support = defaultdict(set)
    interesting = {r["code"] for r in proposals(read("statements.tsv.gz"))}
    sites = []
    for r in ledger("GLN-standalone/names/observations.tsv.gz"):
        code = r["code"]
        if code in candidates:
            assert candidates[code]["GLN"] == r["reading"]
            support[code].add(r["G"])
            if code in interesting:
                sites.append(r)
    return support, sites


def spelling_rows(candidates, support):
    """Project the literal vocabulary controls and editorial guesses for each code."""
    original = {
        r["code"]: r["public_label"] for r in ledger("lean-provenance-20261217/REFINED/names.tsv")
    }
    earlier = [raw_vocabulary(key) for key in ("nov", "dec6", "aac", "mathlib", "abc")]
    abc = {
        r["word"]: int(r["heads"])
        for r in ledger("Sernau-Four/words.tsv.gz")
        if r["snapshot"] == "ABC"
    }
    for code, r in sorted(candidates.items()):
        word = r["GLN"]
        assert len(support[code]) == int(r["G_files"])
        flags = [int(word in group) for group in earlier]
        yield (
            code,
            word,
            original[code],
            *flags,
            int(word in abc),
            int(abc.get(word, 0) > 0),
            " ".join(sorted(support[code])),
        )


@lru_cache(maxsize=64)
def lines(doc):
    """Check source digests before classifying an aligned token as a heading."""
    return get(int(doc)).splitlines()


def examples(sites, paths):
    """Keep all relevant occurrence locations, including callers and excluded declarations."""
    aac = dict(query("SELECT doc,min(path) FROM four_path GROUP BY doc"))
    for r in sites:
        word = r["reading"]
        line = lines(r["G"])[int(r["G_line"]) - 1]
        pattern = r"\b(?:def|theorem|lemma|abbrev)\s+(?:[\w.]+\.)?" + re.escape(word) + r"(?![\w'])"
        yield (
            r["code"],
            word,
            aac[int(r["D"])],
            r["line"],
            r["G"],
            paths[int(r["G"])],
            r["G_line"],
            r["length"],
            int(bool(re.search(pattern, line))),
        )


def exclusions(linked, words):
    """Find case-sensitive substrings anywhere in a linked GLN file, including comments."""
    for doc in sorted(linked):
        raw = get(doc)
        for word in sorted(words):
            if word in raw:
                yield word, doc


def fingerprints(words):
    """Fingerprint literal statement tokens in abc and the two parallel GLN directories."""
    for r in ledger("Sernau-pipeline/sample.tsv.gz"):
        if r["name"] not in words:
            continue
        if r["source"] == "S" or (
            r["source"] == "G"
            and r["path"].startswith(("ForMathlib/", "GaussianModel/AbcAndZeta/"))
        ):
            yield (
                r["source"],
                r["path"],
                r["line"],
                r["name"],
                sha256(r["statement"].encode()).hexdigest(),
            )


def vocabulary(paths, linked):
    """Save the earlier reconstruction, positive spacing controls and raw exposure evidence."""
    candidates = {r["code"]: r for r in ledger("GLN-standalone/names/multi-file.tsv")}
    support, sites = sources(candidates)
    save(
        HERE,
        "readings.tsv.gz",
        "code inferred editorial nov dec6 aac mathlib abc bare heading witnesses",
        spelling_rows(candidates, support),
    )
    save(
        HERE,
        "sites.tsv.gz",
        "code word aac_path aac_line gln_doc gln_path gln_line length heading",
        examples(sites, paths),
    )
    names = {r["reading"] for r in sites if not any(c.isspace() for c in r["reading"])}
    save(HERE, "exposure.tsv.gz", "word doc", exclusions(linked, names))
    save(HERE, "fingerprints.tsv.gz", "source path line name digest", fingerprints(names))
    gaps = (
        (r["observed"], r["GLN"], r["substitutions"])
        for r in ledger("GLN-standalone/names/held-out.tsv")
        if r["type"] == "gap"
    )
    save(HERE, "spacing.tsv", "observed prediction substitutions", gaps)


def main():
    """Refresh only evidence projections, leaving all research inputs untouched."""
    if not __debug__:
        raise RuntimeError("Run this check without -O.")
    paths = dict(query("SELECT doc,path FROM gln_path ORDER BY path"))
    passages()
    placements()
    vocabulary(paths, mask(paths))


if __name__ == "__main__":
    main()
