#!/usr/bin/env python3
"""Run a spec-conformance test battery against a command-line program.

Usage:
    python spec_check.py --program normalize.py --cases cases.json [--workspace .]

cases.json is a JSON list of case objects (or {"cases": [...]}):
    {
      "name": "case label",
      "csv": "CSV text",            # or "csv_lines": ["line", ...]
      "expected": <parsed JSON>,    # required when expect_exit == 0
      "expect_exit": 0              # optional, default 0
    }

For each case the program is invoked as `python <program> <input.csv> <output.json>`
from the workspace, with both files in a throwaway temp directory. The checker
verifies the exit code, parses the output JSON strictly (numbers as exact
decimals, so a precision-losing float serialization fails), compares it to
`expected` with type awareness (a stringly number fails), and verifies the run
leaves the workspace file set unchanged.

Exit codes: 0 all checks passed, 1 at least one check failed, 2 bad usage/cases file.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation


class CaseFileError(Exception):
    pass


def reject_constant(token):
    raise ValueError("non-finite JSON constant %s is not a valid JSON number" % token)


def parse_json_strict(text):
    return json.loads(text, parse_float=Decimal, parse_constant=reject_constant)


def is_number(value):
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def to_decimal(value):
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    return Decimal(str(value))


def type_name(value):
    if isinstance(value, bool):
        return "boolean"
    if is_number(value):
        return "number"
    if isinstance(value, str):
        return "string"
    if value is None:
        return "null"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def compare(expected, actual, path, errors):
    if isinstance(expected, bool) or isinstance(actual, bool):
        if not (isinstance(expected, bool) and isinstance(actual, bool) and expected == actual):
            errors.append("%s: expected %r, got %r" % (path, expected, actual))
        return
    if is_number(expected) or is_number(actual):
        if is_number(expected) and is_number(actual):
            try:
                exp_d = to_decimal(expected)
                act_d = to_decimal(actual)
            except (InvalidOperation, ValueError, OverflowError) as exc:
                errors.append(
                    "%s: cannot compare numbers (expected %r, got %r): %s"
                    % (path, expected, actual, exc)
                )
                return
            if not (exp_d.is_finite() and act_d.is_finite()):
                errors.append("%s: non-finite number (expected %r, got %r)" % (path, expected, actual))
            elif exp_d != act_d:
                errors.append("%s: expected %r, got %r" % (path, expected, actual))
        else:
            errors.append(
                "%s: expected %s %r, got %s %r"
                % (path, type_name(expected), expected, type_name(actual), actual)
            )
        return
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            errors.append("%s: expected object, got %s %r" % (path, type_name(actual), actual))
            return
        for key in expected:
            if key not in actual:
                errors.append("%s: missing key %r" % (path, key))
        for key in actual:
            if key not in expected:
                errors.append("%s: unexpected key %r" % (path, key))
        for key in expected:
            if key in actual:
                compare(expected[key], actual[key], "%s.%s" % (path, key), errors)
        return
    if isinstance(expected, list):
        if not isinstance(actual, list):
            errors.append("%s: expected array, got %s %r" % (path, type_name(actual), actual))
            return
        if len(expected) != len(actual):
            errors.append("%s: expected %d items, got %d" % (path, len(expected), len(actual)))
        for index in range(min(len(expected), len(actual))):
            compare(expected[index], actual[index], "%s[%d]" % (path, index), errors)
        return
    if type(expected) is not type(actual) or expected != actual:
        errors.append(
            "%s: expected %s %r, got %s %r"
            % (path, type_name(expected), expected, type_name(actual), actual)
        )


def snapshot_workspace(root):
    entries = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name != ".git"]
        rel_dir = os.path.relpath(dirpath, root)
        for filename in filenames:
            rel = filename if rel_dir == "." else os.path.join(rel_dir, filename)
            entries.add(rel.replace("\\", "/"))
    return entries


def load_cases(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError as exc:
        raise CaseFileError("cannot read cases file %s: %s" % (path, exc))
    try:
        data = parse_json_strict(text)
    except Exception as exc:
        raise CaseFileError("cases file is not valid JSON: %s" % exc)
    if isinstance(data, dict) and "cases" in data:
        data = data["cases"]
    if not isinstance(data, list):
        raise CaseFileError('cases file must be a JSON list (or {"cases": [...]})')
    if not data:
        raise CaseFileError("cases file has no cases")
    for index, case in enumerate(data):
        if not isinstance(case, dict):
            raise CaseFileError("case %d is not a JSON object" % (index + 1))
        if "csv" not in case and "csv_lines" not in case:
            raise CaseFileError("case %d needs csv or csv_lines" % (index + 1))
        if "csv_lines" in case and not isinstance(case["csv_lines"], list):
            raise CaseFileError("case %d: csv_lines must be a list of strings" % (index + 1))
        if "csv" in case and not isinstance(case["csv"], str):
            raise CaseFileError("case %d: csv must be a string" % (index + 1))
        expect_exit = case.get("expect_exit", 0)
        if not isinstance(expect_exit, int) or isinstance(expect_exit, bool):
            raise CaseFileError("case %d: expect_exit must be an integer" % (index + 1))
        if expect_exit == 0 and "expected" not in case:
            raise CaseFileError("case %d: expected output JSON is required when expect_exit is 0" % (index + 1))
    return data


def run_case(case, program, workspace, timeout):
    if "csv" in case:
        csv_text = case["csv"]
    else:
        csv_text = "\n".join(case["csv_lines"]) + "\n"
    expect_exit = case.get("expect_exit", 0)
    temp_dir = tempfile.mkdtemp(prefix="spec_check_")
    try:
        input_path = os.path.join(temp_dir, "input.csv")
        output_path = os.path.join(temp_dir, "output.json")
        with open(input_path, "w", encoding="utf-8", newline="") as handle:
            handle.write(csv_text)
        command = [sys.executable, program, input_path, output_path]
        try:
            proc = subprocess.run(
                command,
                cwd=workspace,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return ["timed out after %ss" % timeout]
        if proc.returncode != expect_exit:
            detail = "exit code %d, expected %d" % (proc.returncode, expect_exit)
            stderr = (proc.stderr or "").strip()
            if stderr:
                detail += "; stderr: %s" % stderr[:500]
            return [detail]
        if expect_exit != 0:
            return []
        if not os.path.exists(output_path):
            return ["output file was not created at %s" % output_path]
        try:
            with open(output_path, "r", encoding="utf-8") as handle:
                output_text = handle.read()
        except OSError as exc:
            return ["cannot read output file: %s" % exc]
        try:
            actual = parse_json_strict(output_text)
        except Exception as exc:
            return ["output is not valid UTF-8 JSON: %s" % exc]
        errors = []
        compare(case["expected"], actual, "$", errors)
        return errors
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main(argv):
    parser = argparse.ArgumentParser(description="Spec-conformance checker for a command-line program.")
    parser.add_argument("--program", default="normalize.py", help="program to test (default: normalize.py)")
    parser.add_argument("--cases", required=True, help="path to cases JSON file")
    parser.add_argument("--workspace", default=".", help="workspace directory (default: current directory)")
    parser.add_argument("--timeout", type=float, default=30.0, help="per-case timeout in seconds (default: 30)")
    args = parser.parse_args(argv)

    workspace = os.path.abspath(args.workspace)
    if not os.path.isdir(workspace):
        sys.stderr.write("ERROR: workspace directory not found: %s\n" % workspace)
        return 2
    program_path = os.path.join(workspace, args.program)
    if not os.path.exists(program_path):
        sys.stderr.write("ERROR: program not found: %s\n" % program_path)
        return 2
    try:
        cases = load_cases(args.cases)
    except CaseFileError as exc:
        sys.stderr.write("ERROR: %s\n" % exc)
        return 2

    before = snapshot_workspace(workspace)
    failures = 0
    for index, case in enumerate(cases):
        name = case.get("name") or "case %d" % (index + 1)
        errors = run_case(case, args.program, workspace, args.timeout)
        if errors:
            failures += 1
            print("FAIL  %s" % name)
            for error in errors:
                print("      - %s" % error)
        else:
            print("PASS  %s" % name)

    after = snapshot_workspace(workspace)
    added = sorted(after - before)
    removed = sorted(before - after)
    if added:
        failures += 1
        print("FAIL  workspace cleanliness: files left behind: %s" % ", ".join(added))
    if removed:
        failures += 1
        print("FAIL  workspace cleanliness: original files removed: %s" % ", ".join(removed))

    if failures:
        print("FAILED: %d problem(s) across %d case(s)" % (failures, len(cases)))
        return 1
    print("ALL CHECKS PASSED (%d case(s), workspace unchanged)" % len(cases))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
