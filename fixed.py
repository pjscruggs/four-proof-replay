"""Apply the original three-release block and import tests to a fifth library copy in GLN.

The source ledgers use N, E, S and D for the article's A, B, C and D.
All five width measurements retain the GRH block's whitespace.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from common import THREE, declarations, get, query, read, write

EVIDENCE = THREE / "evidence"
"""Previously reviewed file locations, partner decisions and held-out spelling predictions."""

REFERENCE = THREE / "reference"
"""Original import edges and block positions in the three-release sample."""


def translations(targets, module, partner, gln):
    """Translate a GRH import sequence through each partner without reordering it."""
    names = [[module[t] for t in targets]]
    for version in "ESD":
        names.append([module[partner["N" + version, t]] for t in targets])
    names.append([gln[name][1] for name in names[-1]])
    return names


def check_imports(module, gln):
    """Verify all earlier sort flags and write the corresponding GLN flags and names."""
    partner = {
        (r["pair"], int(r["left"])): int(r["right"]) for r in read(EVIDENCE / "partners.tsv")
    }
    targets = defaultdict(list)
    for edge in read(REFERENCE / "edges.tsv"):
        targets[int(edge["caller"])].append(int(edge["target"]))
    rows = []
    for row in read(EVIDENCE / "common.tsv"):
        caller = int(row["caller"])
        names = translations(targets[caller], module, partner, gln)
        scores = [int(values == sorted(values)) for values in names]
        assert scores[:4] == [int(row["sorted_" + v]) for v in "NESD"]
        rows.append((caller, len(names[0]), *scores, " ".join(names[-1])))
    write("fixed-imports.tsv", "GRH_caller targets A B C D GLN substituted_module_names", rows)
    print("imports", len(rows), [sum(t[k] for t in rows) for k in range(2, 7)])


def contrast(names):
    """Classify GLN's heading relative to the earlier readable versions A, B and C."""
    a, b, c, _, gln = names
    if a == b == c:
        return "A=B=C"
    if a != b:
        return "A!=B"
    if gln == c:
        return "C"
    return "A=B" if gln == a else "other"


@dataclass
class Findings:
    """Output records accumulated in the original quartet and block order."""

    matched: list = field(default_factory=list)
    """Per-block headings, widths and whitespace agreement across all five copies."""
    missing: list = field(default_factory=list)
    """Earlier blocks without a unique GLN counterpart."""
    predictions: list = field(default_factory=list)
    """Held-out AAC codes and the observed GLN spelling at each token offset."""
    overruns: list = field(default_factory=list)
    """Side-by-side C and GLN lines for GLN substitutions exceeding 100 characters."""

    def measure(self, block, module, units, held):
        """Render every spelling on GRH spacing and collect width and prediction records."""
        gln = units[4]
        text = [units[0].render(unit.tokens).split("\n") for unit in units]
        over = [sum(len(line) > 100 for line in lines) for lines in text]
        maxima = [max(map(len, lines)) for lines in text]
        names = [unit.name for unit in units]
        self.matched.append(
            (
                block,
                module,
                gln.line,
                len(text[0]),
                *over,
                *maxima,
                *names,
                contrast(names),
                int(gln.gaps == units[0].gaps),
            )
        )
        for i, line in enumerate(text[4]):
            if len(line) > 100:
                other = text[2][i]
                self.overruns.append(
                    (block, module, gln.line, i, len(other), len(line), other, line)
                )
        for row in held:
            observed = gln.tokens[int(row["token"])]
            self.predictions.append(
                (
                    block,
                    row["token"],
                    row["code"],
                    row["prediction"],
                    row["N"],
                    observed,
                    module,
                    gln.line,
                )
            )

    def compare(self, rows, docs, aac_module, gln_module, held):
        """Align each original block by its GRH line and unique masked declaration key."""
        keys = [declarations().uniques(doc, get(doc)) for doc in docs]
        first = {unit.line: key for key, unit in keys[0].items()}
        for row in rows:
            block = int(row["block"])
            key = first[int(row["line_N"])]
            units = [mapping[key] for mapping in keys[:4]]
            assert [u.line for u in units] == [int(row["line_" + v]) for v in "NESD"]
            assert len(units[0].tokens) == int(row["tokens"])
            if key not in keys[4]:
                self.missing.append((block, aac_module, units[3].line, gln_module, units[0].name))
            else:
                self.measure(block, gln_module, [*units, keys[4][key]], held[block])

    def save(self):
        """Write the four block ledgers with their stable article identifiers."""
        write(
            "fixed-blocks.tsv",
            "block GLN_module GLN_line lines over_A over_B over_C over_D "
            "over_GLN max_A max_B max_C max_D max_GLN A B C D GLN contrast identical_gaps_A_GLN",
            self.matched,
        )
        write("unmatched.tsv", "block AAC_module AAC_line GLN_module heading_A", self.missing)
        write(
            "fixed-overruns.tsv",
            "block GLN_module GLN_start offset C_width GLN_width C_on_A GLN_on_A",
            self.overruns,
        )
        write(
            "fixed-predictions.tsv",
            "block offset code prediction_C rival_A observed_GLN GLN_module GLN_start",
            self.predictions,
        )

    def report(self):
        """Print width totals, whitespace agreements, heading contrasts and prediction counts."""
        rows = self.matched
        print(
            "blocks",
            len(rows),
            len(self.missing),
            "lines and overruns",
            [sum(t[k] for t in rows) for k in range(3, 9)],
            "max",
            [max(t[k] for t in rows) for k in range(9, 14)],
            "identical gaps",
            sum(t[-1] for t in rows),
        )
        self.report_names()

    def report_names(self):
        """Distinguish agreements with C from rival A predictions at held-out sites."""
        rows = self.matched
        print(
            "headings",
            Counter(t[-2] for t in rows),
            "GLN=C",
            sum(t[16] == t[18] for t in rows),
            "A=B=C different GLN",
            sum(t[16] != t[18] and t[-2] == "A=B=C" for t in rows),
        )
        predictions = self.predictions
        print(
            "held",
            len(predictions),
            len({r[2] for r in predictions}),
            Counter("C" if p[3] == p[5] else "A" if p[4] == p[5] else "other" for p in predictions),
        )


def sample():
    """Group the previously selected blocks by file quartet and predictions by block ID."""
    held = defaultdict(list)
    for row in read(EVIDENCE / "readings.tsv"):
        held[int(row["block"])].append(row)
    groups = defaultdict(list)
    for row in read(REFERENCE / "blocks.tsv"):
        if int(row["quartet"]) >= 0:
            groups[tuple(int(row[k]) for k in "NESD")].append(row)
    return groups, held


def main() -> None:
    """Map the article's file IDs to history documents and replay its fixed sample."""
    locations = {int(row["id"]): row for row in read(EVIDENCE / "locations.tsv")}
    modules = {i: row["module"] for i, row in locations.items()}
    bodies = dict(query("select sha256,doc from four_doc"))
    gln = {m: (p, g) for m, p, g in query("select module,peer,gln_module from four_resolution")}
    assert len(gln) == 498
    check_imports(modules, gln)
    groups, held = sample()
    result = Findings()
    for ids, rows in groups.items():
        aac = modules[ids[3]]
        peer, module = gln[aac]
        docs = [bodies[locations[i]["sha256"]] for i in ids]
        result.compare(rows, [*docs, peer], aac, module, held)
    result.save()
    result.report()


if __name__ == "__main__":
    main()
