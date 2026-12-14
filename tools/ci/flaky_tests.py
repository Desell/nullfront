#!/usr/bin/env python3
"""Compares several GUT JUnit files from the same commit (docs/QA.md §7.3).

A test that fails in some runs and passes in others is flaky. Prints a
Markdown summary. An unreadable file (a truncated run) is listed, not a
crash. Exit code is 0: the GUT step itself fails the job.

Usage: tools/ci/flaky_tests.py run1.xml run2.xml ...
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET


def outcomes(path: str) -> dict[str, str]:
    result = {}
    for case in ET.parse(path).getroot().iter("testcase"):
        key = f"{case.get('classname', '')}::{case.get('name', '')}"
        failed = case.find("failure") is not None or case.get("status") == "fail"
        result[key] = "fail" if failed else "pass"
    return result


def summarize(paths: list[str]) -> str:
    runs = []
    out = []
    for p in paths:
        try:
            runs.append(outcomes(p))
        except (OSError, ET.ParseError) as err:
            out.append(f"- ❌ could not read `{p}`: {err} (did that run crash?)")
    if not runs:
        return "\n".join(["**Flake hunt:** ❌ no readable JUnit files.", *out, ""]) + "\n"
    names = sorted(set().union(*runs))
    flaky = [n for n in names if len({r.get(n, "missing") for r in runs}) > 1]
    always = [n for n in names if all(r.get(n) == "fail" for r in runs)]
    head = (
        f"**Flake hunt:** {len(runs)} runs of {len(names)} tests; "
        f"{len(flaky)} flaky, {len(always)} failing every run."
    )
    lines = [head, "", *out]
    lines += [f"- flaky: `{n}` ({', '.join(r.get(n, 'missing') for r in runs)})" for n in flaky]
    lines += [f"- failing: `{n}`" for n in always]
    return "\n".join(lines) + "\n\n"


def main(argv: list[str]) -> int:
    sys.stdout.write(summarize(argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
