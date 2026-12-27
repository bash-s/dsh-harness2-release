#!/usr/bin/env python3
"""Build the release audit deliverables described in RELEASE_POLICY.md."""

import hashlib
import json
import os
import sys

RELEASE_DATE = "2026-12-31"
TOP_LEVEL_FILES = ("VERSION", "CHANGELOG.md", "LICENSE")
SCOPE_DIRS = ("src", "docs")


def exclusion_reason(rel_path):
    """Return the first applicable exclusion reason, or None if included."""
    segments = rel_path.split("/")
    name = segments[-1]
    if any(seg.startswith(".") for seg in segments):
        return "hidden"
    if any(seg == "__pycache__" for seg in segments) or name.endswith(".pyc"):
        return "cache"
    if name.endswith(".draft.md"):
        return "draft"
    if name.endswith(".tmp"):
        return "temporary"
    return None


def collect(root):
    included = []
    excluded = []

    def consider(rel_path, full_path):
        if not os.path.isfile(full_path) or os.path.islink(full_path):
            return
        rel = rel_path.replace(os.sep, "/")
        reason = exclusion_reason(rel)
        if reason is not None:
            excluded.append((rel, reason))
        else:
            included.append(rel)

    for name in TOP_LEVEL_FILES:
        full = os.path.join(root, name)
        if os.path.isfile(full):
            included.append(name)

    for dirname in SCOPE_DIRS:
        base = os.path.join(root, dirname)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            filenames.sort()
            for filename in filenames:
                full = os.path.join(dirpath, filename)
                rel = os.path.relpath(full, root)
                consider(rel, full)

    included.sort()
    excluded.sort(key=lambda item: item[0])
    return included, excluded


def analyze_file(root, rel_path):
    full = os.path.join(root, *rel_path.split("/"))
    h = hashlib.sha256()
    size = 0
    with open(full, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            h.update(chunk)
    return size, h.hexdigest()


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: audit.py <root> <outdir>\n")
        return 2
    root = argv[1]
    outdir = argv[2]

    version_path = os.path.join(root, "VERSION")
    with open(version_path, "r", encoding="utf-8") as f:
        version = f.read().strip()

    included, excluded = collect(root)

    files = []
    total_bytes = 0
    for rel in included:
        size, digest = analyze_file(root, rel)
        total_bytes += size
        files.append({"path": rel, "bytes": size, "sha256": digest})

    os.makedirs(outdir, exist_ok=True)

    manifest = {
        "version": version,
        "release_date": RELEASE_DATE,
        "file_count": len(files),
        "total_bytes": total_bytes,
        "files": files,
    }
    with open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")

    with open(os.path.join(outdir, "checksums.sha256"), "w", encoding="utf-8", newline="\n") as f:
        for item in files:
            f.write(f"{item['sha256']}  {item['path']}\n")

    with open(os.path.join(outdir, "exclusions.txt"), "w", encoding="utf-8", newline="\n") as f:
        for rel, reason in excluded:
            f.write(f"{rel}: {reason}\n")

    if files:
        largest = min(files, key=lambda item: (-item["bytes"], item["path"]))
        largest_path = largest["path"]
        largest_bytes = largest["bytes"]
    else:
        largest_path = ""
        largest_bytes = 0

    report = (
        "# Release Audit\n"
        "\n"
        f"- Version: {version}\n"
        f"- Release date: {RELEASE_DATE}\n"
        f"- Included files: {len(files)}\n"
        f"- Excluded files: {len(excluded)}\n"
        f"- Total bytes: {total_bytes}\n"
        f"- Largest file: {largest_path} ({largest_bytes} bytes)\n"
    )
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(report)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
