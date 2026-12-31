"""Audit the pinned GLN tree for textual attribution and ordinary import paths.

Read blobs directly from Git, without checking out a tree or invoking Lean. Line
numbers in the output are one-based. Import reach and lexical hits are evidence
about the source text only.
"""

import csv
import json
import re
import subprocess
import sys
import threading
from collections import Counter, deque
from collections.abc import Collection, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

OUT = Path(__file__).resolve().parent
"""Directory for the audit tables and summary."""

DEFAULT_REPO = OUT.parents[1] / "GLN-standalone/gln"
"""Local Git repository containing the pinned release objects."""

PIN = "9924a353b78b2920c20fdf585ae0e302d6206451"
"""GLN commit used by the four-release comparison."""

ROOT = "GaussianModel.AbcAndZeta.Model.Adelic"
"""Module prefix containing the attributed definition and its local importers."""

TARGET = ROOT + ".Defs"
"""Module that declares AdelicModel and anchors both reachability searches."""

RESULTS = ("Results.Main", "Results.Definitions", "Results.Beyond")
"""Solution modules containing the comparator's Results declarations."""

EXAMPLES = (
    "GaussianModel/AbcAndZeta/Zeta/CastelnuovoSeveri.lean",
    "Reciprocity/FontaineMazur/Primes/CastelnuovoSeveri.lean",
)
"""Paired copies used for the line-by-line comparison of local reuse."""

IMPORT = re.compile(rb"^[ \t]*(?:(?:public|private|meta|all) +)*import +([^\r\n]+)", re.M)
"""Ordinary import syntax, including the release's visibility and mode prefixes."""

PERSON = re.compile(
    r"Alp[oö]ge|\bLevent\b|Anonymous|Claude|Anthropic|Number Theory of Everything", re.I
)
"""Names and credit phrases to locate in both source and project metadata."""

FLAGS = re.compile(rb"\b(?:sorry|admit|axiom|sorryAx)\b")
"""Standalone byte strings screened for possible proof placeholders or axioms."""

FOCUS = re.compile(r"(?<![\w'])AdelicModel(?![\w'])")
"""Occurrences bounded by characters outside the identifier alphabet."""


def write(filename: str, header: str, rows: Iterable) -> None:
    """Write a UTF-8 ledger with tab-separated columns and LF record terminators."""
    with (OUT / filename).open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def blobs(repo: Path) -> Iterator[tuple[str, bytes]]:
    """Yield each path and its verified blob payload in Git tree order.

    Feed object IDs on a separate thread so large trees cannot fill both pipes
    before the reader starts consuming the batch output.
    """
    git = ["git", "-C", str(repo)]
    items = subprocess.check_output(git + ["ls-tree", "-rz", PIN]).split(b"\0")[:-1]
    entries = [
        (header.split()[-1], name.decode())
        for header, name in (item.split(b"\t", 1) for item in items)
    ]
    with subprocess.Popen(
        git + ["cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:

        def requests() -> None:
            """Send the complete object sequence, then signal end of input to Git."""
            with proc.stdin as stream:
                stream.write(b"".join(key + b"\n" for key, _ in entries))

        thread = threading.Thread(target=requests)
        thread.start()
        for key, name in entries:
            oid, kind, size = proc.stdout.readline().split()
            assert (oid, kind) == (key, b"blob")
            data = proc.stdout.read(int(size))
            assert len(data) == int(size) and proc.stdout.read(1) == b"\n"
            yield name, data
        thread.join()
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, proc.args)


def path(module: str) -> str:
    """Convert a dotted GLN module name to its repository-relative Lean path."""
    return module.replace(".", "/") + ".lean"


def bfs(graph: dict[str, list[str]], start: str) -> dict[str, str | None]:
    """Map each reachable module to its predecessor on a shortest path from start."""
    queue = deque([start])
    parent = {start: None}
    while queue:
        current = queue.popleft()
        for other in graph[current]:
            if other not in parent:
                parent[other] = current
                queue.append(other)
    return parent


def import_names(data: bytes) -> list[str]:
    """Extract ordered import targets, dropping inline comments and the all modifier."""
    return [
        token.strip("«»")
        for group in IMPORT.findall(data)
        for token in group.decode().split("--")[0].split()
        if token != "all"
    ]


def name_hits(name: str, data: bytes) -> Iterator[tuple]:
    """Yield one short excerpt per candidate attribution hit, retaining case."""
    lower = data.lower()
    if not any(
        part in lower
        for part in (
            b"alp",
            b"levent",
            b"onymous",
            b"claude",
            b"anthropic",
            b"number theory of everything",
        )
    ):
        return
    for number, line in enumerate(data.decode().split("\n"), 1):
        for match in PERSON.finditer(line):
            yield name, number, match.group(), line[:230]


def mentions(name: str, data: bytes) -> Iterator[tuple]:
    """Yield non-import lines mentioning AdelicModel with their occurrence counts."""
    if b"AdelicModel" not in data:
        return
    for number, line in enumerate(data.decode().split("\n"), 1):
        count = len(FOCUS.findall(line))
        if count and not IMPORT.match(line.encode()):
            yield name, number, count, line


def compatibility_lines(data: bytes) -> list[int]:
    """Locate later_mathlib directives and reject unfamiliar uses of the marker."""
    lines = []
    for number, line in enumerate(data.split(b"\n"), 1):
        if b"later_mathlib" in line:
            assert line.strip() == b"later_mathlib" or line.strip().startswith(
                b'macro "later_mathlib"'
            )
            lines.append(number)
    return lines


@dataclass
class Inventory:
    """Accumulate file-level observations while streaming a single Git tree."""

    texts: dict[str, str] = field(default_factory=dict)
    """Metadata and selected sources retained for statement and reuse comparisons."""

    imports: dict[str, list[str]] = field(default_factory=dict)
    """Ordered imports by Lean module, including external references."""

    counts: dict[str, tuple[int, int]] = field(default_factory=dict)
    """Nonblank lines and AdelicModel occurrences outside imports by module."""

    names: list[tuple] = field(default_factory=list)
    """Candidate names and phrases across all files with line numbers and excerpts."""

    comments: list[tuple] = field(default_factory=list)
    """Source lines with a line or block comment opener, one row per opener."""

    refs: list[tuple] = field(default_factory=list)
    """AdelicModel mention counts and full text by source line."""

    notes: dict[str, dict[str, int]] = field(default_factory=dict)
    """Files with lexical proof flags and their counts by spelling."""

    compatibility: dict[str, list[int]] = field(default_factory=dict)
    """One-based lines carrying compatibility directives by Lean path."""

    intervals: list[tuple] = field(default_factory=list)
    """Candidate lines containing additive membership tests in unordered intervals."""

    def collect(self, name: str, data: bytes) -> None:
        """Record metadata, then scan imports and textual evidence for Lean files."""
        self.names.extend(name_hits(name, data))
        if not name.endswith(".lean"):
            self.texts[name] = data.decode()
            return
        module = name[:-5].replace("/", ".")
        if module in ("Challenge", *RESULTS) or name in EXAMPLES:
            self.texts[name] = data.decode()
        self.imports[module] = import_names(data)
        refs = list(mentions(name, data))
        self.refs.extend(refs)
        nonblank = sum(bool(line.strip()) for line in data.split(b"\n"))
        self.counts[module] = nonblank, sum(row[2] for row in refs)
        self.collect_markers(name, data)

    def collect_markers(self, name: str, data: bytes) -> None:
        """Screen a Lean blob for comments, proof flags and compatibility markers."""
        if b"--" in data or b"/-" in data:
            self.collect_comments(name, data.decode())
        if any(token in data for token in (b"sorry", b"admit", b"axiom")):
            counts = Counter(token.decode() for token in FLAGS.findall(data))
            if counts:
                self.notes[name] = dict(counts)
        if b"later_mathlib" in data:
            self.compatibility[name] = compatibility_lines(data)
        if b"uIcc" in data:
            self.collect_intervals(name, data.decode())

    def collect_comments(self, name: str, text: str) -> None:
        """Record each comment opener literally, including any inside strings."""
        for number, line in enumerate(text.split("\n"), 1):
            for marker in re.findall("--|/-", line):
                self.comments.append((name, number, marker, line))

    def collect_intervals(self, name: str, text: str) -> None:
        """Retain full lines matching the four literal interval-search clues."""
        for number, line in enumerate(text.split("\n"), 1):
            if all(token in line for token in ("uIcc", "∈", "+", "(")):
                self.intervals.append((name, number, line))


def import_graph(imports: dict[str, list[str]]) -> tuple[dict, dict, Counter]:
    """Build internal forward and reverse edges and count external imports by root."""
    graph = {module: [] for module in imports}
    reverse = {module: [] for module in imports}
    external = Counter()
    for module, targets in imports.items():
        for target in targets:
            if target in imports:
                graph[module].append(target)
                reverse[target].append(module)
            else:
                external[target.split(".")[0]] += 1
    return graph, reverse, external


def compare_target(name: str, texts: dict[str, str]) -> tuple:
    """Locate a challenge theorem and compare its statement with the solution prefix.

    Return both source locations and flags for literal and whitespace-normalized
    agreement through the assignment marker.
    """
    short = name.removeprefix("Results.")
    hits = []
    for module in ("Challenge", *RESULTS):
        file = path(module)
        match = re.search(r"^theorem " + short + r"\b", texts[file], re.M)
        if match:
            hits.append((file, texts[file].count("\n", 0, match.start()) + 1))
    assert len(hits) == 2, (name, hits)
    challenge, solution = ("\n".join(texts[file].splitlines()[line - 1 :]) for file, line in hits)
    spec = challenge.split(":= sorry", 1)[0].strip()
    exact = solution.startswith(spec + " :=")
    collapsed = " ".join(solution.split()).startswith(" ".join(spec.split()) + " :=")
    return name, *hits[0], *hits[1], int(exact), int(collapsed)


def local_reuse(texts: dict[str, str]) -> list[tuple]:
    """Align Reciprocity lines 12–65 with the Gaussian copy 70 lines later."""
    gaussian, reciprocity = (texts[file].splitlines() for file in EXAMPLES)
    return [
        (
            n + 70,
            n,
            int(gaussian[n + 69] == reciprocity[n - 1]),
            gaussian[n + 69],
            reciprocity[n - 1],
        )
        for n in range(12, 66)
    ]


def routes(downstream: dict) -> Iterator[tuple]:
    """Trace a shortest sequence of imports from each reachable result to the definition."""
    for module in ("Results.All", *RESULTS, ROOT + ".Main"):
        while module in downstream and module != TARGET:
            yield module, downstream[module]
            module = downstream[module]


def directory_groups(modules: Collection[str]) -> dict[str, set[str]]:
    """Group modules by each enclosing directory of the attributed definition."""
    groups = {}
    prefix = ROOT
    while prefix:
        groups[prefix.split(".")[-1] + "_dir"] = {m for m in modules if m.startswith(prefix + ".")}
        prefix = prefix.rpartition(".")[0]
    return groups


def scopes(
    inventory: Inventory, reverse: dict, upstream: dict, downstream: dict
) -> dict[str, set[str]]:
    """Define the directory, mention and import populations for the scope ledger."""
    return {
        "definition_file": {TARGET},
        **directory_groups(inventory.imports),
        "mentions_AdelicModel_including_definition": {
            m for m, (_, count) in inventory.counts.items() if count
        },
        "direct_importers": set(reverse[TARGET]),
        "strict_upstream": set(upstream) - {TARGET},
        "strict_downstream": set(downstream) - {TARGET},
    }


def overlap_rows() -> dict[str, dict[str, str]]:
    """Index the earlier pairwise scan by path when its optional ledger is present."""
    file = OUT.parents[1] / "GLN-standalone/gln-files.tsv"
    if not file.is_file():
        return {}
    with file.open(encoding="utf8", newline="") as stream:
        return {row["path"]: row for row in csv.DictReader(stream, delimiter="\t")}


def overlap_totals(modules: set[str], counts: dict, overlap: dict) -> tuple:
    """Check shared files' line counts and sum coverage in deterministic path order."""
    if not overlap:
        return ("",) * 5
    common = [overlap[path(module)] for module in sorted(modules) if path(module) in overlap]
    for row in common:
        module = row["path"][:-5].replace("/", ".")
        assert int(row["nonblank"]) == counts[module][0]
    totals = [
        round(sum(float(row[key]) for row in common), 6)
        for key in ("any", "GRH", "Anonymous", "41")
    ]
    return len(common), *totals


def scope_rows(groups: dict, counts: dict, solution: dict) -> Iterator[tuple]:
    """Combine path, mention and solution counts with optional overlap measures."""
    overlap = overlap_rows()
    written = groups["mentions_AdelicModel_including_definition"]
    for label, modules in groups.items():
        yield (
            label,
            len(modules),
            sum(counts[m][0] for m in modules),
            len(modules & written),
            sum(counts[m][1] for m in modules),
            len(modules & solution.keys()),
            *overlap_totals(modules, counts, overlap),
        )


def file_rows(groups: dict, counts: dict, solution: dict) -> Iterator[tuple]:
    """Emit one file per distinct module, with independent flags for every relationship."""
    for module in sorted(set().union(*groups.values())):
        yield (
            path(module),
            *counts[module],
            int(module == TARGET),
            int(module in groups["direct_importers"]),
            int(module in groups["strict_upstream"]),
            int(module in groups["strict_downstream"]),
            int(module in solution),
        )


def write_evidence(inventory: Inventory, proof: list[tuple], targets: list[tuple]) -> None:
    """Persist the textual evidence and comparison rows in their original schemas."""
    write(
        "local-reuse.tsv",
        "Gaussian_line Reciprocity_line same Gaussian_text Reciprocity_text",
        proof,
    )
    write("intervals.tsv", "path line text", inventory.intervals)
    write(
        "compatibility.tsv",
        "path lines",
        ((name, ",".join(map(str, lines))) for name, lines in inventory.compatibility.items()),
    )
    write("comments.tsv", "path line marker text", inventory.comments)
    write("names.tsv", "path line hit excerpt", inventory.names)
    write("mentions.tsv", "path line occurrences text", inventory.refs)
    write(
        "targets.tsv",
        "name challenge line solution solution_line exact_statement collapsed_spaces_statement",
        targets,
    )


def audit_imports(inventory: Inventory, solution_module: str) -> dict:
    """Write reachability ledgers and return graph statistics for the JSON summary."""
    graph, reverse, external = import_graph(inventory.imports)
    solution = bfs(graph, solution_module)
    downstream = bfs(reverse, TARGET)
    groups = scopes(inventory, reverse, bfs(graph, TARGET), downstream)
    written = groups["mentions_AdelicModel_including_definition"]
    write("routes.tsv", "importer imported", routes(downstream))
    write(
        "scopes.tsv",
        "scope paths nonblank files_mentioning occurrences in_solution matched_files matched_any GRH Anonymous Arithmetic",
        scope_rows(groups, inventory.counts, solution),
    )
    write(
        "files.tsv",
        "path nonblank mentions sole_comment direct_importer upstream downstream in_solution",
        file_rows(groups, inventory.counts, solution),
    )
    return dict(
        lean_paths=len(graph),
        internal_imports=sum(map(len, graph.values())),
        external_import_roots=external,
        solution=len(solution),
        outside_solution=sorted(graph.keys() - solution.keys()),
        mention_roots=Counter(m.split(".")[0] for m in sorted(written)),
        mention_without_import=sorted(written - downstream.keys()),
        targets_reaching_model={m: m in downstream for m in (*RESULTS, "Results.All")},
    )


def scan(repo: Path = DEFAULT_REPO) -> None:
    """Replay the GLN credit audit against a local Git repository and save the evidence."""
    inventory = Inventory()
    for name, data in blobs(repo):
        inventory.collect(name, data)
    cfg = json.loads(inventory.texts["comparator.json"])
    targets = [
        compare_target(s, inventory.texts) for s in cfg["theorem_names"] if s.startswith("Results.")
    ]
    proof = local_reuse(inventory.texts)
    write_evidence(inventory, proof, targets)
    graph = audit_imports(inventory, cfg["solution_module"])
    results = dict(
        commit=PIN,
        lean_paths=graph["lean_paths"],
        internal_imports=graph["internal_imports"],
        external_import_roots=graph["external_import_roots"],
        comparator_targets=len(cfg["theorem_names"]),
        results_targets=len(targets),
        permitted_axioms=cfg["permitted_axioms"],
        toolchain=inventory.texts["lean-toolchain"].strip(),
        solution=graph["solution"],
        outside_solution=graph["outside_solution"],
        lexical_flags=inventory.notes,
        comments=len(inventory.comments),
        name_hits=Counter(hit for _, _, hit, _ in inventory.names),
        mention_roots=graph["mention_roots"],
        mention_without_import=graph["mention_without_import"],
        targets_reaching_model=graph["targets_reaching_model"],
        declaration_range=[11, 20],
        comment_range=[10, 10],
        file=path(TARGET),
        later_mathlib_files=Counter(name.split("/")[0] for name in inventory.compatibility),
        proof_matches=sum(row[2] for row in proof),
        theorem_statements_identical=sum(row[-2] for row in targets),
        theorem_statements_whitespace=sum(row[-1] for row in targets),
    )
    (OUT / "summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(results)


if __name__ == "__main__":
    scan(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_REPO)
