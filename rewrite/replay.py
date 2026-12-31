"""Recount the whole-release abc results and compare every output row with the publication."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from . import coverage, pairing
from .tables import HERE, save

OUTPUTS = (
    "coverage.tsv",
    "exclusions.tsv",
    "affected.tsv",
    "proposals.tsv",
    "cases.tsv",
    "counts.tsv",
)
"""Tables reconstructed by the offline replay."""


def format_rows(rows):
    """Use a stable precision for reporting fractional line weights and percentages."""
    for row in rows:
        yield [f"{v:.8f}" if isinstance(v, float) else v for v in row]


def compute(directory):
    """Regenerate the six result ledgers from the compact observations."""
    if not __debug__:
        raise RuntimeError("Run this check without -O.")
    scores, cuts, losses = coverage.verify()
    guesses, cases, counts = pairing.verify()
    save(
        directory,
        "coverage.tsv",
        "release passages distinct_tokens abc_lines percent",
        format_rows(scores),
    )
    save(
        directory,
        "exclusions.tsv",
        "test gln_bodies gln_lines retained_percent all_four_lines",
        format_rows(cuts),
    )
    save(directory, "affected.tsv", "path doc placements gln_lines_removed", format_rows(losses))
    pairing.write_proposals(directory, guesses)
    save(
        directory,
        "cases.tsv",
        pairing.RESULT,
        ([r[k] for k in pairing.RESULT.split()] for r in cases),
    )
    save(directory, "counts.tsv", "test pairs same editorial_same", counts)


def check(directory):
    """Reject changes in individual pairings or source references even when totals agree."""
    for name in OUTPUTS:
        if (directory / name).read_text("utf8") != (HERE / name).read_text("utf8"):
            raise ValueError(f"Recomputed {name} differs from the published rows")
    print("PASS  abc coverage across four releases and both file exclusions")
    print("PASS  332 abc–AAC pairings and all six name comparisons on 24 cases")


def verify():
    """Verify the publication in a temporary directory without changing its files."""
    with TemporaryDirectory() as folder:
        compute(Path(folder))
        check(Path(folder))


def main():
    """Verify the results, optionally retaining a fresh copy of the recomputed tables."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="create a new directory for the six tables")
    dest = parser.parse_args().output
    if dest is None:
        verify()
    else:
        dest.mkdir(parents=True)
        compute(dest)
        check(dest)


if __name__ == "__main__":
    main()
