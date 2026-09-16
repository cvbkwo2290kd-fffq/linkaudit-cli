# Audit notes

This tool is for quick environment checks. It is not a daemon and does not
watch the tree after the scan finishes.

## Behaviour

- The scan uses `os.walk(..., followlinks=False)`.
- A symlink is broken when its target does not exist.
- An absolute target is reported even when it exists.
- Healthy relative symlinks are ignored.
- Unreadable directories are skipped by the default `os.walk` handling.

## JSON shape

The report keeps a small stable shape for scripts:

- `root`: absolute root path
- `symlinks_checked`: number of symlinks seen
- `issues`: list of problem links
- `counts`: broken, absolute, and issue totals

## Tests

```bash
python -m unittest discover -s tests -v
```
