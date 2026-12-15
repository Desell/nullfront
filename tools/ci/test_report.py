#!/usr/bin/env python3
"""Turns test results into one Markdown report (docs/QA.md §6).

Reads GUT's JUnit XML, the QA harness report from tools/godot/qa/play.gd and
the scene profiler reports, and writes Markdown to stdout. CI appends it to
the job summary, and the test-report job posts it as one PR comment that is
updated on every push.

Usage:
  tools/ci/test_report.py --junit gut.xml --qa qa/report.json \
      --perf perf-reports [--title "Tests"] [--run-url URL]

Missing inputs are reported as "not run", never as a pass. An input that
can't be read (a truncated file after a crash, bad JSON) is reported as a
failure, never as a crash of this script. The line after the title is the
overall verdict. Exit code is 0: the steps that ran the tests are the gates;
this only reports.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

MARKER = "<!-- nullfront-test-report -->"

# Each section returns (Markdown lines, state); state is "ok", "fail" or "not run".
Section = tuple[list[str], str]


def cell(value: object, limit: int = 160) -> str:
    """One Markdown table cell: no pipe or line break can break the table."""
    text = " ".join(str(value).split())
    return text.replace("|", "\\|")[:limit]


def junit_section(path: str | None) -> Section:
    p = pathlib.Path(path) if path else None
    if not p or not p.is_file():
        return ["**GUT:** not run (no JUnit file).", ""], "not run"
    try:
        root = ET.parse(p).getroot()
    except (ET.ParseError, OSError) as err:
        return [
            f"**GUT:** ❌ results unreadable (`{cell(err)}`); GUT may have crashed mid-run.",
            "",
        ], "fail"
    tests = failures = skipped = 0
    failed: list[str] = []
    slow: list[tuple[float, str]] = []
    for case in root.iter("testcase"):
        tests += 1
        name = f"{case.get('classname', '')}::{case.get('name', '')}"
        try:
            slow.append((float(case.get("time") or 0), name))
        except ValueError:
            pass
        fail = case.find("failure")
        if fail is not None or case.get("status") == "fail":
            failures += 1
            msg = ((fail.get("message") or fail.text or "") if fail is not None else "").strip()
            first = msg.splitlines()[0] if msg else "failed"
            failed.append(f"- `{name}`: {cell(first, 200)}")
        elif case.find("skipped") is not None or case.get("status") in (
            "pending",
            "skipped",
            "risky",
        ):
            skipped += 1
    passed = tests - failures - skipped
    state = "ok" if failures == 0 and tests > 0 else "fail"
    icon = "✅" if state == "ok" else "❌"
    head = f"**GUT:** {icon} {passed} passed, {failures} failed, {skipped} skipped/pending ({tests} tests)"
    if tests == 0:
        head += " (no tests in the file)"
    lines = [head, ""]
    if failed:
        lines += ["Failed tests:", *failed, ""]
    slow.sort(reverse=True)
    if slow:
        top = ", ".join(f"`{n.split('::')[-1]}` {t:.1f} s" for t, n in slow[:3])
        lines += [f"Slowest: {top}", ""]
    return lines, state


def qa_section(path: str | None) -> Section:
    p = pathlib.Path(path) if path else None
    if not p or not p.is_file():
        return ["**QA bot runs:** not run (no report).", ""], "not run"
    try:
        report = json.loads(p.read_text())
        runs = report["runs"]
        if not isinstance(runs, list):
            raise TypeError("'runs' is not a list")
    except (ValueError, KeyError, TypeError, OSError) as err:
        return [
            f"**QA bot runs:** ❌ report unreadable (`{cell(err)}`); the runner may have crashed.",
            "",
        ], "fail"
    failed = sum(1 for r in runs if r.get("result") == "fail")
    skipped = [r for r in runs if r.get("result") == "skip"]
    state = "ok" if failed == 0 and runs else "fail"
    icon = "✅" if state == "ok" else "❌"
    head = f"**QA bot runs:** {icon} {len(runs)} runs, {failed} failed"
    if skipped:
        head += f", ⚠️ {len(skipped)} skipped"
    lines = [
        head,
        "",
        "| Run | Result | Game time | Spaces visited | Controls used | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for r in runs:
        result = {"pass": "✅ pass", "fail": "❌ fail", "skip": "⚠️ skip"}.get(
            r.get("result"), cell(r.get("result"))
        )
        seconds = (r.get("ticks") or 0) / 60.0
        lines.append(
            f"| {cell(r.get('name'))} | {result} | {seconds:.0f} s | {len(r.get('rooms_visited') or [])} "
            f"| {len(r.get('interactables_used') or [])} | {cell(r.get('message') or '')} |"
        )
    lines.append("")
    if skipped:
        names = ", ".join(cell(r.get("name")) for r in skipped)
        lines += [f"⚠️ Skipped (allowed by `may_skip`; check they still should be): {names}", ""]
    return lines, state


def perf_section(folder: str | None) -> Section:
    p = pathlib.Path(folder) if folder else None
    files = sorted(p.glob("*.json")) if p and p.is_dir() else []
    if not files:
        return ["**Scene profiling:** not run (no reports).", ""], "not run"
    lines = [
        "**Scene profiling** (render counters, software GPU):",
        "",
        "| Scene | Draw calls | Primitives | Objects | Within budget |",
        "|---|---|---|---|---|",
    ]
    state = "ok"
    for f in files:
        try:
            data = json.loads(f.read_text())
            peaks = data.get("peaks", {})
            counters = [
                f"{float(peaks.get(k, 0)):.0f}" for k in ("draw_calls", "primitives", "objects")
            ]
        except (ValueError, OSError, AttributeError, TypeError) as err:
            lines.append(f"| {cell(f.name)} | ? | ? | ? | ❌ unreadable: {cell(err)} |")
            state = "fail"
            continue
        problems = data.get("problems") or []
        if problems:
            state = "fail"
        verdict = "✅" if not problems else "❌ " + cell("; ".join(map(str, problems)))
        lines.append(f"| {cell(data.get('scene', f.stem))} | {' | '.join(counters)} | {verdict} |")
    lines.append("")
    return lines, state


def build(
    junit: str | None, qa: str | None, perf: str | None, title: str, run_url: str = ""
) -> str:
    sections = [junit_section(junit), qa_section(qa), perf_section(perf)]
    states = [state for _, state in sections]
    if "fail" in states:
        verdict = "**Verdict: ❌ failing.**"
    elif "not run" in states:
        verdict = "**Verdict: ⚠️ incomplete:** some checks did not run (below)."
    else:
        verdict = "**Verdict: ✅ all reported checks passed.**"
    out = [MARKER, f"### {title}", "", verdict, ""]
    for lines, _ in sections:
        out += lines
    if run_url:
        out += [
            f"Logs and artifacts: [{run_url.rsplit('/', 1)[-1]}]({run_url}). "
            "Bot reports are in the `qa-reports` artifact.",
            "",
        ]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit")
    ap.add_argument("--qa")
    ap.add_argument("--perf")
    ap.add_argument("--title", default="Test report")
    ap.add_argument("--run-url", default="")
    args = ap.parse_args(argv)
    sys.stdout.write(build(args.junit, args.qa, args.perf, args.title, args.run_url))
    return 0


if __name__ == "__main__":
    sys.exit(main())
