"""Check translated imports against GLN and compare the relative paths of Sernau matches."""

from collections import Counter, defaultdict
import gzip
import json

from common import OUT, ROOT, query, read, write

GROUPS = ("total", "identical", "sorted", "unsorted", "preserved_plus", "reordered", "missing")
"""Import classifications in the published summary's column order."""

ROOTS = {"ForMathlib": "src/Lib/", "GaussianModel/AbcAndZeta": "src/New/"}
"""GLN roots and corresponding Sernau path prefixes for the layout test."""


def classify(proposed: list[str], printed: list[str]) -> str:
    """Distinguish exact order, intervening imports, reordered targets and missing targets."""
    if printed == proposed:
        return "identical"
    if [module for module in printed if module in proposed] == proposed:
        return "preserved_plus"
    if set(proposed).issubset(printed):
        return "reordered"
    return "missing"


def published_imports():
    """Compare mapped callers with their actual import lists and summarize by family and root."""
    graph = json.loads(gzip.decompress((ROOT / "GLN-audit/graph.json.gz").read_bytes()))
    out = []
    counts = defaultdict(Counter)
    for row in read(OUT / "order-outside.tsv"):
        caller = row["mapped_caller"]
        if caller == "-":
            continue
        gln = graph[caller]
        result = classify(row["substituted"].split(), gln)
        for group in (row["family"], row["folder"]):
            counts[group]["total"] += 1
            counts[group][result] += 1
            if result == "identical":
                counts[group]["sorted" if gln == sorted(gln) else "unsorted"] += 1
        out.append(
            (
                row["doc"],
                row["caller"],
                caller,
                row["folder"],
                result,
                " ".join(gln),
                row["sorted_GLN"],
            )
        )
    write(
        "order-published.tsv",
        "doc caller GLN_module folder result printed_GLN_list substitution_sorted",
        out,
    )
    write(
        "published-summary.tsv",
        "group " + " ".join(GROUPS),
        [(name, *(c[key] for key in GROUPS)) for name, c in sorted(counts.items())],
    )


def matches():
    """Index literal and renamed Sernau source paths separately for each GLN path."""
    literal = defaultdict(set)
    masked = defaultdict(set)
    for row in read(OUT / "sernau-literal.tsv"):
        literal[row["GLN_path"]].add(row["abc_path"])
    for file in (OUT / "public/runs.tsv", OUT / "public/other-roots/runs.tsv"):
        for row in read(file):
            if row["snapshot"] == "lsernau--abc-lean" and row["scope"] == "context":
                masked[row["gln_path"]].add(row["path"].split("/", 1)[1])
    return [("3-lines", literal), ("80-tokens", masked)]


def path_counts(root, paths, index):
    """Count matched GLN paths and paths with at least one same-location counterpart."""
    found = {path for path in paths if index.get(path)}
    same = {p for p in found if ROOTS[root] + p[len(root) + 1 :] in index[p]}
    return len(paths), len(found), len(same), 100 * len(found) / len(paths)


def path_controls():
    """Stratify path matches by use of the compatibility macro, excluding its definition."""
    uses = {row["path"] for row in read(OUT / "credits/compatibility.tsv")}
    uses.discard("ForMathlib/Compatibility02/ScopedAutomation.lean")
    paths = {path for (path,) in query("select path from gln_path")}
    comparisons = matches()
    for root in ROOTS:
        group = {p for p in paths if p.startswith(root + "/")}
        subsets = {"all": group, "later_mathlib": group & uses, "without": group - uses}
        for method, index in comparisons:
            for state, subset in subsets.items():
                yield root, method, state, *path_counts(root, subset, index)


def main() -> None:
    """Write the import comparisons and the independent path controls."""
    published_imports()
    write(
        "path-controls.tsv",
        "scope comparison macro GLN_files matched same_relative_path pct",
        path_controls(),
    )


if __name__ == "__main__":
    main()
