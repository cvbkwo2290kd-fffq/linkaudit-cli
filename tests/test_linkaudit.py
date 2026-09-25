import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import linkaudit


class SymlinkAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def make_file(self, name: str) -> Path:
        path = self.root / name
        path.write_text("data", encoding="utf-8")
        return path

    def test_healthy_relative_link_is_not_reported(self) -> None:
        target = self.make_file("target.txt")
        (self.root / "good").symlink_to(target.name)
        report = linkaudit.scan_tree(self.root)
        self.assertEqual(report["symlinks_checked"], 1)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["counts"], {"broken": 0, "absolute": 0, "issues": 0})

    def test_broken_link_is_reported(self) -> None:
        (self.root / "broken").symlink_to("missing.txt")
        report = linkaudit.scan_tree(self.root)
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertTrue(issue["broken"])
        self.assertFalse(issue["absolute"])
        self.assertEqual(issue["target"], "missing.txt")

    def test_absolute_link_is_reported(self) -> None:
        target = self.make_file("target.txt")
        (self.root / "absolute").symlink_to(target)
        report = linkaudit.scan_tree(self.root)
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertFalse(issue["broken"])
        self.assertTrue(issue["absolute"])

    def test_missing_absolute_link_has_both_flags(self) -> None:
        missing = self.root / "missing-target"
        (self.root / "gone").symlink_to(missing)
        report = linkaudit.scan_tree(self.root)
        issue = report["issues"][0]
        self.assertTrue(issue["broken"])
        self.assertTrue(issue["absolute"])

    def test_json_output_parses(self) -> None:
        (self.root / "broken").symlink_to("missing.txt")
        out = io.StringIO()
        with redirect_stdout(out):
            code = linkaudit.main([str(self.root), "--json"])
        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["counts"]["broken"], 1)

    def test_fail_on_issues_returns_one(self) -> None:
        (self.root / "broken").symlink_to("missing.txt")
        with redirect_stdout(io.StringIO()):
            code = linkaudit.main([str(self.root), "--json", "--fail-on-issues"])
        self.assertEqual(code, 1)

    def test_missing_root_returns_two(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = linkaudit.main([str(self.root / "missing")])
        self.assertEqual(code, 2)
        self.assertIn("root does not exist", err.getvalue())

    def test_human_output_lists_issue(self) -> None:
        (self.root / "broken").symlink_to("missing.txt")
        out = io.StringIO()
        with redirect_stdout(out):
            code = linkaudit.main([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("[broken]", out.getvalue())


if __name__ == "__main__":
    unittest.main()
