#!/usr/bin/env python3
"""Audit a directory tree for broken and absolute symlinks."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any


def link_target_path(link: Path, target: str) -> Path:
    """Return the path a symlink target points to."""
    target_path = Path(target)
    if target_path.is_absolute():
        return target_path
    return link.parent / target_path


def inspect_symlink(path: Path) -> dict[str, Any]:
    """Collect facts about one symlink."""
    target = os.readlink(path)
    absolute = Path(target).is_absolute()
    broken = False
    error = None
    try:
        broken = not link_target_path(path, target).exists()
    except OSError as exc:
        broken = True
        error = str(exc)

    item: dict[str, Any] = {
        "path": str(path),
        "target": target,
        "absolute": absolute,
        "broken": broken,
    }
    if error is not None:
        item["error"] = error
    return item


def scan_tree(root: Path) -> dict[str, Any]:
    """Walk root and return a JSON-friendly report."""
    root = Path(root).expanduser()
    if not root.exists():
        raise FileNotFoundError(f"root does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"root is not a directory: {root}")

    root = root.absolute()
    issues: list[dict[str, Any]] = []
    symlinks_checked = 0

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        for name in sorted(dirnames + filenames):
            candidate = base / name
            if not candidate.is_symlink():
                continue
            symlinks_checked += 1
            item = inspect_symlink(candidate)
            if item["broken"] or item["absolute"]:
                issues.append(item)

    issues.sort(key=lambda item: item["path"])
    broken_count = sum(1 for item in issues if item["broken"])
    absolute_count = sum(1 for item in issues if item["absolute"])
    return {
        "root": str(root),
        "symlinks_checked": symlinks_checked,
        "issues": issues,
        "counts": {
            "broken": broken_count,
            "absolute": absolute_count,
            "issues": len(issues),
        },
    }


def format_human(report: dict[str, Any]) -> str:
    """Build a short text report for terminal use."""
    lines = [
        f"Root: {report['root']}",
        f"Symlinks checked: {report['symlinks_checked']}",
    ]
    if not report["issues"]:
        lines.append("No broken or absolute symlinks found.")
    else:
        for item in report["issues"]:
            labels = []
            if item["broken"]:
                labels.append("broken")
            if item["absolute"]:
                labels.append("absolute")
            lines.append(f"{item['path']} -> {item['target']} [{', '.join(labels)}]")
    counts = report["counts"]
    lines.append(
        f"Issues: {counts['issues']} (broken {counts['broken']}, absolute {counts['absolute']})"
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="linkaudit",
        description="Find broken and absolute symlinks under a directory.",
    )
    parser.add_argument("root", type=Path, help="directory tree to scan")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--fail-on-issues",
        action="store_true",
        help="exit with code 1 when issues are found",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        report = scan_tree(args.root)
    except OSError as exc:
        print(f"linkaudit: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(format_human(report))

    if args.fail_on_issues and report["counts"]["issues"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
