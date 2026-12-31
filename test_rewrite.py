"""Regression tests for the whole-release abc and inferred-name comparisons."""

from collections import Counter
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from names.sernau import keywords, tokens
from rewrite import audit, coverage, pairing, replay, scan, sources
from rewrite.rule import qualifies
from rewrite.tables import read


class PassageChecks(unittest.TestCase):
    """Exercise partial lines, overlaps and exclusions using small synthetic ledgers."""

    def test_rule(self):
        """The short rule counts positions, even for multiple uses of one renamed name."""
        for n in (63, 64, 79, 80):
            for changes in (0, 1, 2, n):
                self.assertEqual(qualifies(n, changes), n == 80 or (n in (64, 79) and changes <= 1))
        self.assertFalse(qualifies(80, 81))
        self.assertFalse(qualifies(64, -1))

    def test_short_matches(self):
        """Check the field and the short-run distribution independently of the detector."""
        short = [r for r in read("passages.tsv") if int(r["tokens"]) < 80]
        self.assertEqual(len(short), 567)
        counts = Counter((r["release"], r["changed"]) for r in short)
        self.assertEqual(
            counts, {("GLN", "0"): 269, ("GLN", "1"): 217, ("AAC", "0"): 47, ("AAC", "1"): 34}
        )
        self.assertTrue(all(64 <= int(r["tokens"]) and int(r["changed"]) <= 1 for r in short))
        field = [r for r in short if r["path"].endswith("/Model/Adelic/Defs.lean")]
        self.assertEqual(
            [(r["first"], r["abc_first"], r["tokens"], r["changed"]) for r in field],
            [("15", "63", "64", "1")],
        )

    def test_union(self):
        """Credit one line once even if repeated passages from different releases overlap."""
        run = dict(
            abc_start="0", tokens="80", changed="0", abc_first="1", abc_last="1", release="AAC"
        )
        second = dict(run, abc_start="20", release="GLN")
        counts = coverage.weights([100], [run, run, second])
        self.assertEqual(counts, {("AAC", 100): 80, ("GLN", 100): 80, ("any", 100): 100})

    def test_both_sides(self):
        """A flagged earlier source removes the entire unit only in the second exclusion."""
        rows = [
            dict(gln_doc="a", members="a b"),
            dict(gln_doc="c", members="b c"),
            dict(gln_doc="d", members="d e"),
        ]
        self.assertEqual(list(coverage.retained(rows, {"a", "b"}, False)), rows[1:])
        self.assertEqual(list(coverage.retained(rows, {"a", "b"}, True)), rows[2:])

    def test_changed_pattern(self):
        """Reject a broken identifier pairing even when length and change count still agree."""
        row = dict(rid="7", start="0", tokens="80", first="1", last="1", changed="80")
        sample = [("x", 1, True)] * 80
        with self.assertRaises(AssertionError):
            audit.compare([("file", b"y " * 79 + b"z")], {"file": [row]}, {"7": sample}, keywords())

    def test_archive_pin(self):
        """Reject a digest mismatch before attempting to unpack an archive."""
        with self.assertRaisesRegex(ValueError, "digest"):
            list(sources.members(Path(__file__), "0" * 64))

    def test_scan_jobs(self):
        """Resolve paths before changing to the scanner's temporary working directory."""
        inputs = {
            "abc.tar.gz": Path(__file__),
            "november.tar.gz": Path("relative grh.tar.gz"),
            "Resolution_part1of8.tar.gz": Path("resolution/part one.tar.gz"),
        }
        args = SimpleNamespace(gln_repository=Path("gln"))
        with (
            TemporaryDirectory() as folder,
            patch.object(scan, "archives", return_value=inputs),
            patch.object(scan.subprocess, "run"),
        ):
            work = Path(folder)
            labels = scan.prepare(args, work)
            jobs = dict(
                line.split(" ", 1) for line in (work / "jobs.txt").read_text("utf8").splitlines()
            )
            self.assertEqual(list(labels), ["GLN", "GRH", "Resolution_part1of8"])
            self.assertEqual(Path(jobs["GRH"]), Path("relative grh.tar.gz").resolve())
            self.assertTrue(all(Path(p).is_absolute() for p in jobs.values()))


class NameChecks(unittest.TestCase):
    """Test the independent pairing step and the later controls on exposure."""

    def test_signature(self):
        """Keep repeated-name patterns and numbers while dropping the heading and proof."""

        def signature(text):
            """Read a statement containing an assignment nested in a binder."""
            return list(sources.headings(tokens(text, keywords())))[0][0]

        original = "theorem firstName (x : Nat := 2) : x + x = 2 * x := by sorry"
        changed = "lemma secondName (y : Nat := 2) : y + y = 2 * y := proof"
        self.assertEqual(signature(original), signature(changed))
        self.assertNotEqual(signature(original), signature(changed.replace("y + y", "y + z")))
        self.assertNotEqual(signature(original), signature(changed.replace("2 *", "3 *")))

    def test_uniqueness(self):
        """Collapse copies of the same module and reject competing names or locations."""
        a = dict(name="w1", path="a/src/P.lean")
        b = dict(a, path="b/src/P.lean")
        self.assertTrue(pairing.unique([a, b], [{}]))
        self.assertFalse(pairing.unique([a, a], [{}]))
        self.assertFalse(pairing.unique([a, dict(b, name="w2")], [{}]))
        self.assertFalse(pairing.unique([a, dict(b, path="b/src/Q.lean")], [{}]))
        self.assertFalse(pairing.unique([a], [{}, {}]))

    def test_same_site(self):
        """An unexcluded caller cannot replace the evidence for an excluded declaration."""
        pair = dict(aac_path="m", aac_line="6")
        heading = dict(pair, heading="1", gln_doc="a", length="110", gln_line="9")
        caller = dict(heading, gln_doc="b", heading="0", length="210")
        self.assertEqual(pairing.site(pair, [heading, caller], {"a"}), (1, 0, heading))
        self.assertEqual(pairing.site(pair, [caller], {"a"}), (0, 0, caller))

    def test_independent_exclusion(self):
        """Start the abc file test over with every pair, including indirect witnesses."""
        case = dict(same=1, abc_name="x", editorial="y", direct=0, outside=0, abc_match=0)
        rows = list(pairing.tests([case]))
        self.assertEqual(rows[-2], ("long", 0, 0, 0))
        self.assertEqual(rows[-1], ("no_file", 1, 1, 0))

    def test_publication_diff(self):
        """Catch a changed source location even if all aggregate results are unchanged."""
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            for name in replay.OUTPUTS:
                shutil.copyfile(replay.HERE / name, dest / name)
            cases = dest / "cases.tsv"
            cases.write_text(cases.read_text("utf8").replace(".lean", ".changed", 1), "utf8")
            with self.assertRaisesRegex(ValueError, "cases.tsv"):
                replay.check(dest)
