# linkaudit-cli

A small Python CLI for environment audits. It walks a directory tree and
reports broken symlinks and symlinks with absolute targets.

## Quick start

```bash
python linkaudit.py /srv --json
```

It uses only the Python standard library and runs on Python 3.10 or newer.

## What it checks

- broken symlink: target does not exist
- absolute symlink: target starts with `/`
- healthy relative symlink: not reported

The walk does not follow symlinked directories.

## Flags

| Flag | Default | What it does |
| --- | --- | --- |
| `ROOT` | required | Directory tree to scan. |
| `--json` | off | Print the report as JSON. |
| `--fail-on-issues` | off | Exit 1 when issues are found. |
| `-h`, `--help` | off | Show help text. |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Scan completed. |
| `1` | Issues found with `--fail-on-issues`. |
| `2` | Missing root or invalid arguments. |

## Sample input and output

```text
/srv/app/current -> /opt/releases/2025-03-01
/srv/app/cache -> missing-cache
/srv/app/config -> ../shared/config
```

```bash
python linkaudit.py /srv --json
```

```json
{
  "root": "/srv",
  "symlinks_checked": 3,
  "issues": [
    {"path": "/srv/app/cache", "target": "missing-cache", "absolute": false, "broken": true},
    {"path": "/srv/app/current", "target": "/opt/releases/2025-03-01", "absolute": true, "broken": false}
  ],
  "counts": {"broken": 1, "absolute": 1, "issues": 2}
}
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests create temporary symlinks and do not need root access.

## Limits

Unreadable directories are skipped by the default `os.walk` error handling.
The report is a point-in-time snapshot.
