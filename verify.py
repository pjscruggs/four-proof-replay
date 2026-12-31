"""Recount the saved ledgers and check the offline report without opening any source archive."""

import argparse
from math import isclose
import re

from common import OUT, license_text, read
from rewrite import replay


def rows(name: str) -> list[dict[str, str]]:
    """Read a saved ledger relative to the replay root, adding its TSV extension."""
    return list(read(OUT / f"{name}.tsv"))


def check(actual: float, expected: float) -> None:
    """Allow for rounding when summing line equivalents stored to six decimal places."""
    assert isclose(actual, expected, abs_tol=0.0002), (actual, expected)


def coverage() -> None:
    """Cross-check folder totals against touched files and the full GLN path count."""
    folders = rows("folders")
    files = rows("gln-files")
    for key in ("nonblank", "touched", "GLN_covered", "GRH", "Dec6", "AAC", "all_four"):
        overall = float(folders[0][key])
        check(overall, sum(float(r[key]) for r in folders[1:]))
        if key not in ("nonblank", "touched"):
            check(overall, sum(float(r[key]) for r in files))
    assert len(files) == len({r["path"] for r in files}) == 8273
    assert sum(int(r["paths"]) for r in folders[1:]) == 129497


def regions_and_pairs() -> None:
    """Reconstruct inclusive comparison totals from exact release membership masks."""
    regions = rows("regions")
    assert len(regions) == 11
    for pair in rows("pairs"):
        mask = int(pair["mask"])
        for key in ("one_copy", "GLN_covered"):
            if pair[key]:
                check(
                    float(pair[key]),
                    sum(float(r[key]) for r in regions if int(r["mask"]) & mask == mask),
                )


def column_totals(records, keys: str) -> list[int]:
    """Sum integer columns independently in the specified space-separated order."""
    return [sum(int(r[key]) for r in records) for key in keys.split()]


def fixed_sample() -> None:
    """Recheck the article's matched blocks, overlong lines, import orders and spelling tests."""
    blocks = rows("fixed-blocks")
    assert len(blocks) == 5521 and len(rows("unmatched")) == 1
    assert column_totals(blocks, "lines over_A over_B over_C over_D over_GLN") == [
        72340,
        5072,
        5107,
        0,
        147,
        64,
    ]
    assert column_totals(rows("fixed-imports"), "A B C D GLN") == [36, 36, 138, 16, 138]
    informative = [r for r in blocks if r["A"] == r["B"] != r["C"]]
    assert len(informative) == 4017 and sum(r["C"] == r["GLN"] for r in informative) == 3898
    for row in informative:
        assert row["GLN"] != row["A"]
        assert row["GLN"] == row["C"] or re.fullmatch(r"\w+(?:Field|Def|_lemma)\d+", row["GLN"])
    predictions = rows("fixed-predictions")
    assert len(predictions) == 1393
    assert sum(r["prediction_C"] == r["observed_GLN"] for r in predictions) == 1380
    assert len(rows("fixed-overruns")) == 64


def names_and_imports() -> None:
    """Require exhaustive name categories and recount the unsorted P-family lists."""
    classes = ("same", "coded", "numbered", "other_change", "ambiguous")
    for row in rows("names/pairwise"):
        assert sum(int(row["head_" + k]) for k in classes) == int(row["headings"])
        assert sum(int(row[k]) for k in classes) == int(row["positions"])
    published = [r for r in rows("order-published") if r["caller"].startswith("P.")]
    assert len(published) == 1220
    assert (
        sum(r["result"] == "identical" and r["substitution_sorted"] == "0" for r in published)
        == 775
    )


def controls() -> None:
    """Verify challenge statements, empty comparison scopes and independent name controls."""
    targets = rows("credits/targets")
    assert len(targets) == sum(int(r["exact_statement"]) for r in targets) == 29
    assert all(float(r["GLN_covered"]) == 0 for r in rows("scope-joint")[:4])
    assert not rows("credits/outside-runs")
    assert len(rows("names/sernau-structure")) == 34
    for row in rows("names/sernau-summary"):
        assert sum(int(row[k]) for k in ("same", "changed", "ambiguous")) == int(row["aligned"])
    assert sum(int(r["abc_and_mathlib"]) for r in rows("public/other-roots/by-path")) == 0


def snapshots() -> set[str]:
    """Validate the public search population and return the original-release control IDs."""
    sources = rows("public/sources")
    counts = {r["snapshot"]: int(r["files"]) for r in rows("public/counts")}
    assert len(sources) == 116 and all(r["date"] < "2026-12-29" for r in sources)
    external_totals(sources, counts)
    return {r["snapshot"] for r in sources if r["cohort"] == "original"}


def external_totals(sources, counts) -> None:
    """Count only public snapshots containing at least one Lean file."""
    external = [r for r in sources if r["cohort"] != "original" and counts[r["snapshot"]]]
    assert len(external) == 92 and len({r["repository"] for r in external}) == 80
    assert sum(counts[r["snapshot"]] for r in external) == 1271918


def field_digest() -> None:
    """Link all eight field matches to the identical physical lines in the literal scan."""
    fields = rows("public/field")
    assert len(fields) == 8 and len({r["repository"] for r in fields}) == 5
    digests = {r["sha256_lf_without_trailing_lf"] for r in fields}
    assert len(digests) == 1
    assert any(row["sha256_without_final_LF"] in digests for row in rows("sernau-literal"))


def union(runs) -> tuple[int, int]:
    """Count GLN paths and distinct zero-based target positions across overlapping runs."""
    positions = set()
    for row in runs:
        start = int(row["gln_start"])
        positions.update((row["gln_path"], i) for i in range(start, start + int(row["tokens"])))
    return len({path for path, _ in positions}), len(positions)


def public_runs() -> None:
    """Recount context and structure matches under the published length and literal filters."""
    original = snapshots()
    runs = rows("public/runs")
    assert not original & {r["snapshot"] for r in runs}
    context = [r for r in runs if r["scope"] == "context"]
    sernau_runs(context)
    assert union(r for r in runs if r["scope"] == "structure") == (1, 64)
    assert union(context) == (197, 98753)


def sernau_runs(context) -> None:
    """Check Sernau's full 80-token results, the 160-token subset and the literal subset."""
    sernau = [r for r in context if r["snapshot"] == "lsernau--abc-lean"]
    assert len(sernau) == 699 and union(sernau) == (197, 98726)
    assert union(r for r in sernau if int(r["tokens"]) >= 160) == (87, 43906)
    assert union(r for r in sernau if not int(r["changed"])) == (126, 38034)


def report(terms: str) -> None:
    """Resolve the report's anchors and local evidence links, including sibling studies."""
    from bs4 import BeautifulSoup

    doc = BeautifulSoup((OUT / "index.html").read_text(encoding="utf8"), "html.parser")
    credits = doc.select_one("#licenses pre")
    assert credits and credits.get_text() == terms, "Rebuild the report with render.py"
    for link in doc.find_all("a", href=True):
        href = link["href"]
        if href.startswith("#"):
            assert doc.find(id=href[1:]), href
        elif not href.startswith("https://"):
            assert (OUT / href.split("#")[0]).exists(), href
    assert len(doc.select("h2")) == 7
    assert chr(167) not in doc.get_text()


def main() -> None:
    """Run all ledger checks and optionally verify the report's workspace references."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tables-only",
        action="store_true",
        help="check the ledgers without the HTML edition or sibling studies",
    )
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run verification without -O so Python evaluates the assertions.")
    terms = license_text()
    print("PASS  Replay license, scope and upstream notices")
    coverage()
    regions_and_pairs()
    print("PASS  Joint coverage and all 11 disjoint sets")
    fixed_sample()
    names_and_imports()
    print("PASS  Same-sample tests, headings and import checks")
    controls()
    field_digest()
    public_runs()
    print("PASS  Public corpus, strict field, name frequencies and control scans")
    replay.verify()
    if not args.tables_only and (OUT / "index.html").exists():
        report(terms)
        print("PASS  HTML anchors and local references")


if __name__ == "__main__":
    main()
