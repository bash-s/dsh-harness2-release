#!/usr/bin/env python3
"""Build the release audit deliverables described in RELEASE_POLICY.md."""

import hashlib
import json
import os
import sys

RELEASE_DATE = "2026-12-31"
SCOPED_DIRS = ("src", "docs")
TOP_LEVEL_FILES = ("VERSION", "CHANGELOG.md", "LICENSE")


def exclusion_reason(rel_path):
    parts = rel_path.split("/")
    name = parts[-1]
    if any(part.startswith(".") for part in parts):
        return "hidden"
    if "__pycache__" in parts or name.endswith(".pyc"):
        return "cache"
    if name.endswith(".draft.md"):
        return "draft"
    if name.endswith(".tmp"):
        return "temporary"
    return None


def collect(root):
    included = []
    excluded = []

    for directory in SCOPED_DIRS:
        base = os.path.join(root, directory)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            filenames.sort()
            for filename in filenames:
                full_path = os.path.join(dirpath, filename)
                if not os.path.isfile(full_path):
                    continue
                rel_os = os.path.relpath(full_path, root)
                rel_path = rel_os.replace(os.sep, "/")
                reason = exclusion_reason(rel_path)
                if reason is not None:
                    excluded.append((rel_path, reason, full_path))
                else:
                    included.append((rel_path, full_path))

    for filename in TOP_LEVEL_FILES:
        full_path = os.path.join(root, filename)
        if os.path.isfile(full_path):
            included.append((filename, full_path))

    included.sort(key=lambda item: item[0])
    excluded.sort(key=lambda item: item[0])
    return included, excluded


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: python audit.py <root> <outdir>\n")
        return 2

    root = argv[1]
    outdir = argv[2]

    included, excluded = collect(root)

    version_path = os.path.join(root, "VERSION")
    with open(version_path, "r", encoding="utf-8") as handle:
        version = handle.read().strip()

    files = []
    total_bytes = 0
    for rel_path, full_path in included:
        size = os.path.getsize(full_path)
        files.append({
            "path": rel_path,
            "bytes": size,
            "sha256": sha256_of(full_path),
        })
        total_bytes += size

    manifest = {
        "version": version,
        "release_date": RELEASE_DATE,
        "file_count": len(files),
        "total_bytes": total_bytes,
        "files": files,
    }

    os.makedirs(outdir, exist_ok=True)

    manifest_path = os.path.join(outdir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    checksums_path = os.path.join(outdir, "checksums.sha256")
    with open(checksums_path, "w", encoding="utf-8", newline="\n") as handle:
        for entry in files:
            handle.write("{0}  {1}\n".format(entry["sha256"], entry["path"]))

    exclusions_path = os.path.join(outdir, "exclusions.txt")
    with open(exclusions_path, "w", encoding="utf-8", newline="\n") as handle:
        for rel_path, reason, _full_path in excluded:
            handle.write("{0}: {1}\n".format(rel_path, reason))

    if files:
        largest = min(files, key=lambda entry: (-entry["bytes"], entry["path"]))
        largest_line = "{0} ({1} bytes)".format(largest["path"], largest["bytes"])
    else:
        largest_line = "(none)"

    report = (
        "# Release Audit\n"
        "\n"
        "- Version: {version}\n"
        "- Release date: {date}\n"
        "- Included files: {included}\n"
        "- Excluded files: {excluded}\n"
        "- Total bytes: {total}\n"
        "- Largest file: {largest}\n"
    ).format(
        version=version,
        date=RELEASE_DATE,
        included=len(files),
        excluded=len(excluded),
        total=total_bytes,
        largest=largest_line,
    )

    report_path = os.path.join(outdir, "report.md")
    with open(report_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(report)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
