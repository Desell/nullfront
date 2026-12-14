#!/usr/bin/env python3
"""Compares several GUT JUnit files from the same commit (docs/QA.md §7).

A test that fails in some runs and passes in others is flaky. Prints a
Markdown summary; exit code is always 0 (the GUT step itself fails the job).

Usage: tools/ci/flaky_tests.py run1.xml run2.xml ...
"""

import sys
import xml.etree.ElementTree as ET


def outcomes(path):
    result = {}
    for case in ET.parse(path).getroot().iter("testcase"):
        key = f"{case.get('classname', '')}::{case.get('name', '')}"
        failed = case.find("failure") is not None or case.get("status") == "fail"
        result[key] = "fail" if failed else "pass"
    return result


def main(paths):
    runs = []
    for p in paths:
        try:
            runs.append(outcomes(p))
        except (OSError, ET.ParseError) as err:
            print(f"- could not read `{p}`: {err}")
    if not runs:
        print("**Flake hunt:** no JUnit files.")
        return
    names = sorted(set().union(*runs))
    flaky = [n for n in names if len({r.get(n, "missing") for r in runs}) > 1]
    always = [n for n in names if all(r.get(n) == "fail" for r in runs)]
    print(
        f"**Flake hunt:** {len(runs)} runs of {len(names)} tests; "
        f"{len(flaky)} flaky, {len(always)} failing every run.\n"
    )
    for n in flaky:
        print(f"- flaky: `{n}` ({', '.join(r.get(n, 'missing') for r in runs)})")
    for n in always:
        print(f"- failing: `{n}`")
    print()


if __name__ == "__main__":
    main(sys.argv[1:])
