"""Exercise replay boundaries and the publication checks without the research workspace."""

from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import common
import connections
from credits import audit
import fixed
import lint
import literal
from names import compare, sernau
import order
from public import results
import verify


class PublicationChecks(unittest.TestCase):
    """Keep the complexity limit and documentation rules effective for every source language."""

    def test_license_documents(self):
        """Reject omitted or truncated terms even if all replay tables still match."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (*common.LICENSE_FILES, "bundle-files.txt"):
                shutil.copy(common.OUT / name, root)
            manifest = root / "bundle-files.txt"
            files = manifest.read_text("utf8")
            with patch.object(common, "OUT", root):
                for name in common.LICENSE_FILES:
                    with self.subTest(document=name):
                        entry = f"four-proof-replay/{name}\n"
                        manifest.write_text(files.replace(entry, ""), encoding="utf8")
                        with self.assertRaisesRegex(ValueError, "Missing " + name):
                            common.license_text()
                        manifest.write_text(files, encoding="utf8")
                        path = root / name
                        original = path.read_bytes()
                        path.write_bytes(original[:100])
                        with self.assertRaisesRegex(ValueError, "changed license document"):
                            common.license_text()
                        path.write_bytes(original)

    def test_complexity_boundary(self):
        """Accept nine decisions plus entry, then reject the tenth decision in each language."""
        self.assertEqual(lint.LIMIT, 10)
        samples = {
            "py": ("def sample(value):\n", "    if value:\n        value -= 1\n", ""),
            "cpp": ("/// Count down.\nvoid sample(int value) {\n", "if (value) --value;\n", "}"),
            "js": ("/** Count down. */\nfunction sample(value) {\n", "if (value) --value;\n", "}"),
        }
        for suffix, (header, decision, end) in samples.items():
            with self.subTest(language=suffix):
                path = Path("sample." + suffix)
                self.assertEqual(list(lint.check_functions(path, header + decision * 9 + end)), [])
                errors = list(lint.check_functions(path, header + decision * 10 + end))
                self.assertEqual(len(errors), 1)
                self.assertIn("11 > 10", errors[0])

    def test_lint_command(self):
        """Enforce both limits despite inline suppressions and a project ignore pattern."""
        header = (
            '"""Exercise the complexity boundary."""\n'
            "#lizard forgive\n"
            "def sample(n):  # noqa: C901\n"
            '    """Decrement a positive value repeatedly."""\n'
        )
        decision = "    if n:\n        n -= 1\n"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy(lint.ROOT / "lint.py", root)
            shutil.copy(lint.CONFIG, root)
            (root / ".gitignore").write_text("sample.py\n", encoding="utf8")
            path = root / "sample.py"
            command = [sys.executable, "-B", "lint.py"]
            path.write_text(header + decision * 9, encoding="utf8")
            passed = subprocess.run(command, cwd=root, capture_output=True, text=True)
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
            path.write_text(header + decision * 10, encoding="utf8")
            failed = subprocess.run(command, cwd=root, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            self.assertIn("C901", failed.stdout)
            self.assertIn("11 > 10", failed.stderr)

    def test_native_and_browser_docs(self):
        """Reject undocumented functions even when they contain no branches."""
        for suffix, source in (("cpp", "void sample() {}"), ("js", "function sample() {}")):
            errors = list(lint.check_functions(Path("example." + suffix), source))
            self.assertIn("missing documentation for sample", errors[0])

    def test_missing_private_docs(self):
        """Find undocumented modules, fields, private classes and nested asynchronous functions."""
        source = (
            "class _Example:\n"
            "    limit: int = 5\n"
            "    def __init__(self):\n"
            "        self.value = 3\n"
            "        async def inner(): pass\n"
        )
        errors = list(lint.documentation(Path("example.py"), source))
        self.assertEqual(
            {error.split()[-1] for error in errors},
            {"module", "_Example", "limit", "__init__", "value", "inner"},
        )

    def test_documented_fields(self):
        """Accept inline attribute documentation and reject whitespace-only strings."""
        source = '"Example."\nLIMIT = 10\n"Maximum number of rows."\n'
        path = Path("example.py")
        self.assertEqual(list(lint.documentation(path, source)), [])
        blank = source.replace("Maximum number of rows.", "  ")
        self.assertIn("LIMIT", next(lint.documentation(path, blank)))


class ReplayTests(unittest.TestCase):
    """Check matching, deduplication and counting rules on small independent examples."""

    def test_import_boundaries(self):
        """Stop at declaration modifiers and keep later lines out of the import list."""
        text = "module\npublic import A.B\nimport C\nprivate def f := 3\nimport D"
        self.assertEqual(order.parts(text), (("A.B", "C"), "private def f := 3\nimport D"))

    def test_import_deduplication(self):
        """Collapse duplicate caller/target IDs but retain a different resolution of one name."""
        aac = {1: (("B", "C"), None), 2: ((), None), 3: ((), None), 4: ((), None)}
        first = {"A": 1, "B": 2, "C": 3}
        second = {"A": 1, "B": 2, "C": 4}
        seen = set()
        self.assertEqual(len(list(order.internal_lists(first, aac, seen))), 1)
        self.assertFalse(list(order.internal_lists(first, aac, seen)))
        self.assertEqual(len(list(order.internal_lists(second, aac, seen))), 1)

    def test_injective_translation(self):
        """Omit incomplete mappings and two imports translated to the same GLN path."""
        aac = {1: (("B", "C"), None), 2: ((), None), 3: ((), None)}
        with patch.object(order, "projects", return_value={"one": {"A": 1, "B": 2, "C": 3}}):
            self.assertFalse(list(order.compare(aac, {2: (10, "X")})))
            self.assertFalse(list(order.compare(aac, {2: (10, "X"), 3: (10, "X")})))
            (row,) = order.compare(aac, {2: (10, "Y"), 3: (11, "X")})
            self.assertEqual((row.sorted_AAC, row.sorted_GLN), (1, 0))

    def test_published_order(self):
        """Distinguish extra imports from a different order or a missing module."""
        for printed, result in (
            ("AB", "identical"),
            ("ACB", "preserved_plus"),
            ("BA", "reordered"),
            ("A", "missing"),
        ):
            self.assertEqual(connections.classify(["A", "B"], list(printed)), result)

    def test_literal_barriers(self):
        """Nested comments and blank lines must break physical windows without renumbering."""
        lines = literal.code(b"one\ntwo\n/- /- inner -/\nbody\n-/\nthree\n\nfour\nfive\nsix")
        self.assertEqual(list(literal.triples(lines)), [((b"four", b"five", b"six"), 8)])

    def test_literal_line_union(self):
        """Two adjacent windows on one path cover four distinct physical lines."""
        window = (b"x", b"y", b"z")
        detected = [("A/test.lean", i, "other", i, window) for i in (1, 2)]
        hits, stats = literal.summarize(detected, set(), {"A/test.lean"})
        self.assertEqual((len(hits), len(stats["Total"].lines)), (2, 4))
        self.assertEqual(stats["AdelicModel mentions"].windows, 2)
        self.assertEqual(literal.summarize(detected, {window}, set())[0], [])

    def test_token_union(self):
        """Merge overlapping half-open intervals only within the same GLN path."""
        runs = [
            dict(gln_path=path, gln_start=start, tokens=4)
            for path, start in (("A", 2), ("A", 0), ("B", 0))
        ]
        self.assertEqual(results.cover(runs), (2, 10))
        self.assertEqual(verify.union(runs), results.cover(runs))

    def test_import_cycle(self):
        """A cycle must not overwrite a predecessor or count the root twice."""
        self.assertEqual(
            audit.bfs({"A": ["B", "C"], "B": ["A", "C"], "C": []}, "A"),
            {"A": None, "B": "A", "C": "A"},
        )

    def test_heading_contrasts(self):
        """Check each of the five readable-name classifications in the report filter."""
        for names, result in (
            ("aaade", "A=B=C"),
            ("abcde", "A!=B"),
            ("aacdc", "C"),
            ("aacda", "A=B"),
            ("aacde", "other"),
        ):
            self.assertEqual(fixed.contrast(names), result)

    def test_command_signature(self):
        """Permit consistent renaming, but keep repeated identifier positions tied together."""
        leaves = [(2, ch, 1) for ch in "abcdefgh"]
        renamed = [(2, ch, 1) for ch in "ABCDEFGH"]
        signature = compare.signature([*leaves, leaves[0]])
        self.assertIsNotNone(signature)
        self.assertEqual(signature, compare.signature([*renamed, renamed[0]]))
        self.assertNotEqual(signature, compare.signature([*renamed, renamed[1]]))
        self.assertIsNone(compare.signature(leaves[:-1]))

    def test_lexer_lines(self):
        """Skip nested comments and imports while preserving quoted and Unicode names."""
        text = "import A\n/- a /- b -/\n -/ theorem «a b» α -- trailing"
        self.assertEqual(
            sernau.tokens(text, sernau.keywords()),
            [("theorem", 3, False), ("«a b»", 3, True), ("α", 3, True)],
        )


if __name__ == "__main__":
    unittest.main()
