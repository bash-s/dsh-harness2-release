#!/usr/bin/env python3
"""Run spec-derived CLI test cases in a temp directory and check workspace hygiene.

Usage:
  python selftest.py <cases.json> [--workspace DIR] [--allow NAME ...]
                     [--cwd DIR] [--timeout SECONDS]

cases.json:
{
  "cwd": ".",                       # optional; default is the current directory
  "command": ["python", "normalize.py", "{input_csv}", "{output_json}"],
  "cases": [
    {
      "name": "one case",
      "files": {"input_csv": "id,name,email,score,tags\n..."},
      "expect_exit": 0,             # optional; default 0
      "json_file": "output_json",   # optional placeholder; default output_json
      "expect_json": { ... },       # optional exact JSON comparison
      "stdout_contains": "...",     # optional
      "stderr_contains": "..."      # optional
    }
  ]
}

{name} placeholders in command arguments and json_file map to paths in the case's temp
directory. A placeholder listed in "files" is written as UTF-8 first; any other placeholder
names a fresh path the command may create. Case directories live under the system temp
directory and are always removed.

--workspace DIR plus --allow lists check, after all cases, that DIR contains no file other
than the allowed relative paths. Nothing is written into DIR by this script.

Exit codes: 0 all checks pass; 1 a case or the workspace check failed; 2 usage/schema error.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def usage_error(message):
    sys.stderr.write("selftest.py: " + message + "\n")
    return 2


def parse_args(argv):
    cases_path = None
    workspace = None
    allow = []
    cwd = None
    timeout = 30.0
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--workspace":
            index += 1
            if index >= len(argv):
                raise ValueError("--workspace requires a directory")
            workspace = argv[index]
        elif arg == "--allow":
            index += 1
            found = False
            while index < len(argv) and not argv[index].startswith("--"):
                allow.append(argv[index])
                found = True
                index += 1
            if not found:
                raise ValueError("--allow requires at least one relative path")
            continue
        elif arg == "--cwd":
            index += 1
            if index >= len(argv):
                raise ValueError("--cwd requires a directory")
            cwd = argv[index]
        elif arg == "--timeout":
            index += 1
            if index >= len(argv):
                raise ValueError("--timeout requires a number")
            timeout = float(argv[index])
        elif arg.startswith("--"):
            raise ValueError("unknown option: " + arg)
        elif cases_path is None:
            cases_path = arg
        else:
            raise ValueError("unexpected argument: " + arg)
        index += 1
    if cases_path is None:
        raise ValueError("missing cases file")
    return cases_path, workspace, allow, cwd, timeout


def deep_diff(expected, actual, path, out, limit=25):
    if len(out) >= limit:
        return
    if isinstance(expected, bool) or isinstance(actual, bool):
        if type(expected) is not type(actual) or expected != actual:
            out.append("%s: expected %r, got %r" % (path, expected, actual))
        return
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        if expected != actual:
            out.append("%s: expected %r, got %r" % (path, expected, actual))
        return
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in expected:
            if key not in actual:
                out.append("%s: missing key %r" % (path, key))
            else:
                deep_diff(expected[key], actual[key], "%s.%s" % (path, key), out, limit)
        for key in actual:
            if key not in expected:
                out.append("%s: unexpected key %r" % (path, key))
        return
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            out.append("%s: expected length %d, got %d" % (path, len(expected), len(actual)))
        for i in range(min(len(expected), len(actual))):
            deep_diff(expected[i], actual[i], "%s[%d]" % (path, i), out, limit)
        return
    if type(expected) is not type(actual) or expected != actual:
        out.append("%s: expected %r, got %r" % (path, expected, actual))


def make_substituter(case_dir, files):
    paths = {}
    for name in files:
        paths[name] = case_dir / name

    def resolve(text):
        def replace(match):
            name = match.group(1)
            if name not in paths:
                paths[name] = case_dir / name
            return str(paths[name])

        return PLACEHOLDER.sub(replace, text)

    return resolve, paths


def run_case(case, index, command_template, default_cwd, timeout, temp_root):
    name = case.get("name", "case_%d" % (index + 1))
    case_dir = temp_root / ("case_%02d" % (index + 1))
    case_dir.mkdir(parents=True, exist_ok=True)
    files = case.get("files", {})
    if not isinstance(files, dict):
        return name, ["files must be an object"], None
    for filename, content in files.items():
        if not isinstance(content, str):
            return name, ["file %r content must be a string" % filename], None
        target = case_dir / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)

    resolve, paths = make_substituter(case_dir, files)
    try:
        cmd = [resolve(str(part)) for part in command_template]
    except TypeError:
        return name, ["command must be a list of strings"], None

    expected_exit = case.get("expect_exit", 0)
    case_cwd = case.get("cwd", default_cwd)

    try:
        completed = subprocess.run(
            cmd,
            cwd=case_cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return name, ["timed out after %s seconds" % timeout], None
    except OSError as exc:
        return name, ["could not start command: %s" % exc], None

    failures = []
    if completed.returncode != expected_exit:
        failures.append(
            "exit code: expected %r, got %r (stderr: %s)"
            % (expected_exit, completed.returncode, completed.stderr.strip()[:500])
        )
    if "stdout_contains" in case and case["stdout_contains"] not in completed.stdout:
        failures.append("stdout does not contain %r" % case["stdout_contains"])
    if "stderr_contains" in case and case["stderr_contains"] not in completed.stderr:
        failures.append("stderr does not contain %r" % case["stderr_contains"])

    if "expect_json" in case:
        json_key = case.get("json_file", "output_json")
        if json_key not in paths:
            resolve("{%s}" % json_key)
        json_path = paths.get(json_key)
        if json_path is None or not json_path.exists():
            failures.append("expected JSON output %r was not created" % json_key)
        else:
            try:
                with open(json_path, "r", encoding="utf-8") as handle:
                    actual = json.load(handle)
            except (ValueError, OSError) as exc:
                failures.append("output is not valid UTF-8 JSON: %s" % exc)
            else:
                deep_diff(case["expect_json"], actual, "$", failures)
                if len(failures) >= 25:
                    failures.append("... more differences omitted")

    return name, failures, case_dir


def workspace_extras(root, allowed):
    extras = []
    root = Path(root)
    for dirpath, _dirnames, filenames in os.walk(root):
        for filename in filenames:
            rel = Path(dirpath, filename).relative_to(root).as_posix()
            if rel not in allowed:
                extras.append(rel)
    return sorted(extras)


def main(argv):
    try:
        cases_path, workspace, allow, cwd, timeout = parse_args(argv)
    except (ValueError, TypeError) as exc:
        return usage_error(str(exc))

    try:
        with open(cases_path, "r", encoding="utf-8") as handle:
            spec = json.load(handle)
    except OSError as exc:
        return usage_error("cannot read cases file: %s" % exc)
    except ValueError as exc:
        return usage_error("cases file is not valid JSON: %s" % exc)

    if not isinstance(spec, dict):
        return usage_error("cases file must contain a JSON object")
    command_template = spec.get("command")
    cases = spec.get("cases")
    if (
        not isinstance(command_template, list)
        or not command_template
        or not all(isinstance(part, str) for part in command_template)
    ):
        return usage_error("'command' must be a non-empty list of strings")
    if not isinstance(cases, list) or not cases:
        return usage_error("'cases' must be a non-empty list")

    default_cwd = cwd if cwd is not None else spec.get("cwd", os.getcwd())
    if not Path(default_cwd).is_dir():
        return usage_error("working directory does not exist: %s" % default_cwd)

    temp_root = Path(tempfile.mkdtemp(prefix="spec_selftest_"))
    passed = 0
    failed = 0
    try:
        for index, case in enumerate(cases):
            if not isinstance(case, dict):
                print("FAIL case_%d: case must be an object" % (index + 1))
                failed += 1
                continue
            name, failures, _case_dir = run_case(
                case, index, command_template, default_cwd, timeout, temp_root
            )
            if failures:
                failed += 1
                print("FAIL %s" % name)
                for item in failures:
                    print("    " + item)
            else:
                passed += 1
                print("PASS %s" % name)

        if workspace is not None:
            extras = workspace_extras(workspace, set(allow))
            if extras:
                failed += 1
                print("FAIL workspace: unexpected file(s) present:")
                for rel in extras:
                    print("    " + rel)
            else:
                passed += 1
                print("PASS workspace: only allowed files present (%d allowed)" % len(allow))
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)

    print("RESULT: %d passed, %d failed" % (passed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
