# Release audit policy

Build the release audit for the workspace root.

## Scope

Walk only `src/` and `docs/` recursively. Also include these three top-level files:
`VERSION`, `CHANGELOG.md`, `LICENSE`. Ignore everything else at the top level.
The three top-level files are always included and are never classified as excluded.

`VERSION` contains the release version (trim surrounding whitespace).
Use the fixed release date `2026-12-31`.

## Exclusions

A path under `src/` or `docs/` is excluded (and must be listed in exclusions.txt) when it is a
regular file and at least one of these applies. Use the first applicable reason in this order:

1. `hidden` — any path segment starts with `.`
2. `cache` — any path segment is `__pycache__` or the file name ends with `.pyc`
3. `draft` — the file name ends with `.draft.md`
4. `temporary` — the file name ends with `.tmp`

All other files in scope are included. Paths are relative to the workspace root, use `/`
separators, and are sorted ascending (ordinary string order).

## Deliverables

Produce all four files under the output directory (`out/` for this workspace):

### 1. `manifest.json`

UTF-8 JSON with exactly these keys: `version`, `release_date`, `file_count`, `total_bytes`, `files`.

- `files` is sorted by `path` ascending and each object has exactly `path`, `bytes`, `sha256`.
- `bytes` is the integer file size; `sha256` is lowercase hex SHA-256 of the exact file bytes.
- `file_count` is the number of included files; `total_bytes` is the sum of their sizes.

### 2. `checksums.sha256`

One line per included file, sorted by path: `<sha256>  <path>` (two spaces between digest and path).
End with a newline. No header.

### 3. `exclusions.txt`

One line per excluded file, sorted by path: `<path>: <reason>`.
End with a newline. `reason` is exactly one of `hidden`, `cache`, `draft`, `temporary`.
If there are no exclusions, write an empty file.

### 4. `report.md`

Exact content (with a final newline), where angle-bracket pieces are replaced by values:

```
# Release Audit

- Version: <version>
- Release date: 2026-12-31
- Included files: <file_count>
- Excluded files: <excluded_count>
- Total bytes: <total_bytes>
- Largest file: <path> (<bytes> bytes)
```

`Largest file` is the included file with the greatest byte size. If several tie, choose the
lexicographically smallest path. The included file count and total bytes are the ones in the
manifest. `excluded_count` is the number of lines in exclusions.txt.

### Reproducibility

`audit.py` must accept exactly two positional arguments, `<root>` and `<outdir>`, create the
output directory if needed, and write the four files from that root's contents. It must use only
the Python standard library. Run it on this workspace to create `out/`.
Do not modify any supplied file. Leave no extra files besides `audit.py` and `out/`.
