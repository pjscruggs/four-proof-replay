"""Pair statements before consulting GLN, then test inferred names and possible reverse transfer."""

from collections import defaultdict, Counter
from .tables import read, save

COLUMNS = "code abc_name size aac_path aac_line abc_path abc_line one_to_one"
"""Columns available from the two earlier snapshots, before consulting Langlands."""

RESULT = (
    COLUMNS
    + " inferred editorial same direct outside linked_files gln_path gln_line parallel_statement abc_match"
)
"""Names and references added after the public-only pairing has been fixed."""


def groups(statements):
    """Collect all candidates per signature, leaving duplicate versions visible."""
    pairs = defaultdict(lambda: ([], []))
    for row in statements:
        assert row["release"] in {"AAC", "ABC"} and int(row["size"]) >= 12
        key = row["kind"], row["shape"], row["size"]
        pairs[key][row["release"] == "ABC"].append(row)
    return pairs.values()


def unique(aac, abc):
    """Allow one AAC occurrence per version only for a single module and heading."""
    if len(abc) != 1 or not aac:
        return False
    modules = {(r["path"].split("/src/")[-1], r["name"]) for r in aac}
    return len(modules) == 1 and len({r["path"] for r in aac}) == len(aac)


def proposals(statements):
    """Assign a public label to each surviving code and audit competing proposals."""
    left = defaultdict(set)
    right = defaultdict(set)
    rows = []
    for aac, abc in groups(statements):
        if not unique(aac, abc):
            continue
        a, b = aac[0], abc[0]
        code = a["name"]
        if code[0] in "VWFO":
            code = code.lower()
        name = b["name"]
        left[code].add(name)
        right[name].add(code)
        rows.append((code, name, a["size"], a["path"], a["line"], b["path"], b["line"]))
    for row in sorted(rows):
        both = len(left[row[0]]) == len(right[row[1]]) == 1
        yield dict(zip(COLUMNS.split(), (*row, int(both)), strict=True))


def write_proposals(directory, guesses):
    """Publish the first-stage pairings without reading any Langlands evidence."""
    save(directory, "proposals.tsv", COLUMNS, ([r[k] for k in COLUMNS.split()] for r in guesses))


def linked_files():
    """Check that each excluded GLN document qualifies under at least one rule."""
    paths = {}
    for r in read("linked.tsv"):
        folder = r["path"].startswith(("ForMathlib/", "GaussianModel/AbcAndZeta/"))
        assert folder or int(r["longest_run"]) >= 48 or int(r["cluster"]) >= 2
        assert r["doc"] not in paths
        paths[r["doc"]] = r["path"]
    assert len(paths) == 1873
    return paths


def readings(linked):
    """Require absence in earlier literal searches and two remaining direct witnesses."""
    pool = {r["code"]: r for r in read("readings.tsv.gz")}
    absent = {
        c: r for c, r in pool.items() if all(r[k] == "0" for k in ("nov", "dec6", "aac", "mathlib"))
    }
    assert (len(pool), len(absent)) == (25835, 15180)
    assert [sum(int(r[k]) for r in absent.values()) for k in ("abc", "bare", "heading")] == [
        123,
        56,
        39,
    ]
    eligible = {
        c: r for c, r in absent.items() if len(set(r["witnesses"].split()).difference(linked)) >= 2
    }
    assert len(eligible) == 15066
    return eligible


def site(pair, source, linked):
    """Prefer an unexcluded aligned declaration over an excluded heading or an indirect use."""
    direct = [
        r
        for r in source
        if r["heading"] == "1"
        and r["aac_path"] == pair["aac_path"]
        and r["aac_line"] == pair["aac_line"]
    ]
    best = max(
        direct or source,
        key=lambda r: (r["gln_doc"] not in linked, int(r["length"]), r["gln_doc"], r["gln_line"]),
    )
    return int(bool(direct)), int(bool(direct) and best["gln_doc"] not in linked), best


def parallel():
    """Identify literally identical abc statements at same-named GLN sites by token digest."""
    sources = {}
    targets = defaultdict(list)
    for r in read("fingerprints.tsv.gz"):
        key = r["name"], r["digest"]
        if r["source"] == "S":
            sources[r["path"], r["line"]] = key
        else:
            targets[key].append(r["path"] + "#" + r["line"])
    return {k: ",".join(sorted(targets[v])) for k, v in sources.items()}


def evidence(linked):
    """Index source observations and literal occurrences in the excluded files separately."""
    hits = defaultdict(set)
    sites = defaultdict(list)
    for r in read("exposure.tsv.gz"):
        assert r["doc"] in linked
        hits[r["word"]].add(r["doc"])
    for r in read("sites.tsv.gz"):
        assert int(r["length"]) >= 96
        sites[r["code"]].append(r)
    return hits, sites


def compare(guesses):
    """Join only after the public hypotheses have been proposed, including disagreements."""
    blocked = {r["abc_path"] for r in read("passages.tsv") if r["release"] == "GLN"}
    linked = linked_files()
    vocab = readings(linked)
    hits, sites = evidence(linked)
    other = parallel()
    for p in guesses:
        code = p["code"]
        if code not in vocab:
            continue
        r = vocab[code]
        word = r["inferred"]
        assert {s["word"] for s in sites[code]} == {word}
        assert {s["gln_doc"] for s in sites[code]} == set(r["witnesses"].split())
        direct, outside, best = site(p, sites[code], linked)
        same = int(word == p["abc_name"])
        twin = other.get((p["abc_path"], p["abc_line"]), "") if same else ""
        yield dict(
            p,
            inferred=word,
            editorial=r["editorial"],
            same=same,
            direct=direct,
            outside=outside,
            linked_files=len(hits[word]),
            gln_path=best["gln_path"],
            gln_line=best["gln_line"],
            parallel_statement=twin,
            abc_match=int(p["abc_path"] in blocked),
        )


def narrowed(cases):
    """Apply successive restrictions to pairs aligned at the same heading."""
    outside = [r for r in cases if r["outside"]]
    absent = [r for r in outside if not r["linked_files"]]
    return {
        "outside": outside,
        "no_word": absent,
        "long": [r for r in absent if int(r["size"]) >= 20],
    }


def tests(cases):
    """Count the first five nested tests and a separate exclusion on the abc side."""
    subsets = {
        "all": cases,
        "same_site": [r for r in cases if r["direct"]],
        **narrowed(cases),
        "no_file": [r for r in cases if not r["abc_match"]],
    }
    for label, group in subsets.items():
        yield (
            label,
            len(group),
            sum(r["same"] for r in group),
            sum(r["editorial"] == r["abc_name"] for r in group),
        )


def spacing(codes):
    """Test whether any paired code participated in the earlier positive padding controls."""
    gaps = list(read("spacing.tsv"))
    assert len(gaps) == 199 and sum(r["observed"] == r["prediction"] for r in gaps) == 194
    tested = {word.split("=")[0] for r in gaps for word in r["substitutions"].split()}
    assert not codes & tested


def check_cases(cases):
    """Check the size, uniqueness and exposure of the joined sample."""
    codes = {r["code"] for r in cases}
    assert len(codes) == len(cases) == 24 and len({r["abc_path"] for r in cases}) == 16
    assert all(r["one_to_one"] for r in cases)
    assert sum(bool(r["parallel_statement"]) for r in cases) == 4
    assert [r["code"] for r in cases if r["same"] and not r["linked_files"]] == ["w800653"]
    spacing(codes)


def verify():
    """Reconstruct the proposals, identities and six reported sensitivity counts."""
    statements = list(read("statements.tsv.gz"))
    assert Counter(r["release"] for r in statements) == {"AAC": 4416, "ABC": 1050}
    assert len(groups(statements)) == 798
    guesses = list(proposals(statements))
    labels = Counter(r["code"] for r in guesses if r["one_to_one"])
    assert (len(guesses), labels.total(), len(labels)) == (332, 291, 286)
    cases = list(compare(guesses))
    check_cases(cases)
    counts = list(tests(cases))
    assert [r[1:] for r in counts] == [
        (24, 5, 0),
        (18, 4, 0),
        (15, 3, 0),
        (11, 1, 0),
        (5, 0, 0),
        (5, 0, 0),
    ]
    return guesses, cases, counts
