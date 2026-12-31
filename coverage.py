"""Recount one-copy credits and path-weighted GLN coverage from the joint-v2 allocation."""

from collections import Counter, defaultdict
from dataclasses import dataclass

from common import OUT, query, read, write

BITS = {1: "GRH", 2: "Dec6", 4: "AAC", 8: "GLN"}
"""Release names in ascending order of membership bit."""

HEADER = "scope paths nonblank touched GLN_covered pct GRH Dec6 AAC all_four"
"""Shared column order for folder and attribution-scope coverage."""

PREFIXES = {
    "definition": "GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean",
    "Adelic": "GaussianModel/AbcAndZeta/Model/Adelic/",
    "Model": "GaussianModel/AbcAndZeta/Model/",
    "AbcAndZeta": "GaussianModel/AbcAndZeta/",
    "GaussianModel": "GaussianModel/",
}
"""Nested path scopes around the AdelicModel definition."""


def label(mask: int) -> str:
    """Expand a membership bitmask into the release names it contains."""
    return "+".join(name for bit, name in BITS.items() if bit & mask)


def credits():
    """Sum repeat-adjusted weights by exact membership and check the recorded totals."""
    values = dict(
        query(
            "select membership,sum(weight) from four_credit join "
            "(select uid,membership from four_unit) using(uid) group by membership"
        )
    )
    for mask, value in query("select membership,equivalents from four_shared"):
        assert abs(values[mask] - value) < 0.0001
    return values


def shared(credit, mask):
    """Return one-copy credit for all groups containing every requested release."""
    return sum(v for k, v in credit.items() if k & mask == mask)


@dataclass
class Coverage:
    """Map each published GLN path to its source body and direct placements."""

    paths: dict[str, tuple[int, int]]
    """Document ID and nonblank line count for each published path."""
    weights: dict[int, Counter]
    """Physical line equivalents by document ID and exact membership mask."""
    placements: dict[int, list]
    """Unit, line and token details for recovering witnesses by document ID."""

    def weight(self, path, mask=8, exclude=0):
        """Sum path weights containing all required bits and none of the excluded bits."""
        doc, _ = self.paths[path]
        return sum(
            v for k, v in self.weights.get(doc, {}).items() if k & mask == mask and not k & exclude
        )

    def stats(self, paths, mask=8, exclude=0):
        """Return path count, nonblank lines, touched paths, covered lines and percent."""
        values = [self.weight(path, mask, exclude) for path in paths]
        n = sum(self.paths[path][1] for path in paths)
        total = sum(values)
        return len(paths), n, sum(v > 0 for v in values), total, total * 100 / n if n else 0

    def row(self, name, paths):
        """Attach GLN coverage against each earlier release and against all three."""
        return name, *self.stats(paths), *(self.stats(paths, m)[3] for m in (9, 10, 12, 15))

    def witnesses(self, paths):
        """Yield earlier placements for each scoped GLN unit with a representative path."""
        for path in sorted(paths):
            doc, _ = self.paths[path]
            for uid, first, last, size, weight in self.placements.get(doc, ()):
                peers = query(
                    "select name,min(path),first,last from four_placements join four_path using(doc) "
                    "where uid=? and bit!=8 group by name,doc,start",
                    uid,
                )
                for peer in peers:
                    yield path, first, last, uid, size, weight, *peer


def load_coverage():
    """Accumulate direct physical weights, checking span lengths and disjointness by body."""
    paths = {
        p: (d, n)
        for p, d, n in query("select path,doc,nonblank from gln_path join gln_doc using(doc)")
    }
    weights = defaultdict(Counter)
    placements = defaultdict(list)
    ends = {}
    for uid, doc, mask, weight, start, stop, first, last, size in query(
        "select uid,doc,membership,physical,start,stop,first,last,size "
        "from four_placements where bit=8 and status='direct' order by doc,start"
    ):
        assert start >= ends.get(doc, 0) and stop - start == size
        ends[doc] = stop
        weights[doc][mask] += weight
        placements[doc].append((uid, first, last, size, weight))
    return Coverage(paths, weights, placements)


def scopes(paths):
    """Select nested directories and import or mention groups from the credit audit."""
    flags = ("mentions", "direct_importer", "upstream", "downstream")
    files = {row["path"]: row for row in read(OUT / "credits/files.tsv")}
    groups = {name: [] for name in (*PREFIXES, *flags)}
    for path in paths:
        for name, prefix in PREFIXES.items():
            if path.startswith(prefix):
                groups[name].append(path)
        if path in files:
            for name in flags:
                if int(files[path][name]):
                    groups[name].append(path)
    return groups


def folders_for(paths):
    """Group paths by top-level directory with Resolution split out of AlgebraicGeometry."""
    folders = defaultdict(list)
    for path in paths:
        name = (
            "Resolution" if path.startswith("AlgebraicGeometry/Resolution/") else path.split("/")[0]
        )
        folders[name].append(path)
    return folders


def write_membership(data, credit):
    """Write exact regions and inclusive pair totals, leaving non-GLN path columns blank."""
    regions = []
    for mask, value in sorted(credit.items()):
        covered = sum(data.weights.get(doc, {}).get(mask, 0) for doc, _ in data.paths.values())
        regions.append((mask, label(mask), value, covered))
    write("regions.tsv", "mask releases one_copy GLN_covered", regions)
    pairs = []
    for mask in (3, 5, 6, 9, 10, 12, 15, 8):
        stats = data.stats(data.paths, mask)[2:] if mask & 8 else ("", "", "")
        pairs.append((mask, label(mask), shared(credit, mask), *stats))
    write("pairs.tsv", "mask releases one_copy GLN_files GLN_covered pctGLN", pairs)


def write_paths(data, folders):
    """Check total path weight and export the folder, file and attribution comparisons."""
    overall = data.row("ALL", data.paths)
    (expected,) = query("select path_weight from four_accounting where bit=8").fetchone()
    assert abs(overall[4] - expected) < 1e-4
    rows = [data.row(k, paths) for k, paths in folders.items()]
    write("folders.tsv", HEADER, [overall, *sorted(rows, key=lambda row: -row[4])])
    groups = scopes(data.paths)
    write("scope-joint.tsv", HEADER, [data.row(k, paths) for k, paths in groups.items()])
    write(
        "scope-witnesses.tsv",
        "path first last unit tokens GLN_weight other representative_path peer_first peer_last",
        data.witnesses(set().union(*groups.values())),
    )
    write(
        "gln-files.tsv",
        "path nonblank GLN_covered GRH Dec6 AAC all_four",
        [
            (path, n, *(data.weight(path, m) for m in (8, 9, 10, 12, 15)))
            for path, (doc, n) in sorted(data.paths.items())
            if doc in data.weights
        ],
    )


def report(data, credit, folders):
    """Print the article's GLN comparisons, keeping physical and one-copy measures separate."""
    print("Extra beyond AAC", data.stats(data.paths, exclude=4))
    for mask in (8, 9, 10, 12, 15):
        stats = data.stats(data.paths, mask)
        print(
            label(mask),
            stats,
            "share in Resolution",
            data.stats(folders["Resolution"], mask)[3] / stats[3],
        )
    print("GLN one_copy outside AAC", shared(credit, 8) - shared(credit, 12))
    print("GLN in all of first 3", shared(credit, 15) / shared(credit, 7))
    largest = ("AbcConjecture", "ZilberPink", "Resolution", "AbelianVarieties")
    print(
        "GLN fraction top 4",
        sum(data.stats(folders[k])[3] for k in largest) / data.stats(data.paths)[3],
    )


def main() -> None:
    """Rebuild the coverage ledgers and report the release-level checks."""
    credit = credits()
    data = load_coverage()
    folders = folders_for(data.paths)
    write_paths(data, folders)
    write_membership(data, credit)
    write(
        "totals.tsv",
        "release paths distinct_bodies physical_lines nonblank matched_bodies coverage one_copy",
        [
            (BITS[b], *row)
            for b, *row in query(
                "select bit,paths,bodies,(select sum(lines) from four_doc join four_path using(doc) "
                "where release=a.name),nonblank,matched_bodies,path_weight,credit "
                "from four_accounting a order by bit"
            )
        ],
    )
    report(data, credit, folders)


if __name__ == "__main__":
    main()
