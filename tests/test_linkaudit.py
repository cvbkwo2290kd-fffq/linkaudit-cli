import tempfile
import unittest
from pathlib import Path

import linkaudit


class SymlinkAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_broken_link_is_reported(self) -> None:
        (self.root / "broken").symlink_to("missing.txt")
        report = linkaudit.scan_tree(self.root)
        self.assertEqual(len(report["issues"]), 1)
        self.assertTrue(report["issues"][0]["broken"])

    def test_absolute_link_is_reported(self) -> None:
        target = self.root / "target.txt"
        target.write_text("data", encoding="utf-8")
        (self.root / "absolute").symlink_to(target)
        report = linkaudit.scan_tree(self.root)
        self.assertEqual(len(report["issues"]), 1)
        self.assertTrue(report["issues"][0]["absolute"])

    def test_healthy_relative_link_is_ignored(self) -> None:
        target = self.root / "target.txt"
        target.write_text("data", encoding="utf-8")
        (self.root / "good").symlink_to(target.name)
        report = linkaudit.scan_tree(self.root)
        self.assertEqual(report["issues"], [])


if __name__ == "__main__":
    unittest.main()
