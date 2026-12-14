#!/usr/bin/env python3
"""Turns test results into one Markdown report (docs/QA.md §6).

Reads GUT's JUnit XML, Python unittest output is not parsed (its log is in
the CI job), the QA harness report from tools/godot/qa/play.gd, and the scene
profiler reports. Writes Markdown to stdout: CI appends it to the job
summary and posts it as one PR comment that is updated on every push.

Usage:
  tools/ci/test_report.py --junit gut.xml --qa qa/report.json \
      --perf perf-reports [--title "Tests"] [--run-url URL]
Missing inputs are reported as "not run", never as a pass.
"""

import argparse
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

MARKER = "<!-- nullfront-test-report -->"


def junit_section(path):
    p = pathlib.Path(path) if path else None
    if not p or not p.is_file():
        return ["**GUT:** not run (no JUnit file).", ""], False
    root = ET.parse(p).getroot()
    tests = failures = skipped = 0
    failed = []
    slow = []
    for case in root.iter("testcase"):
        tests += 1
        suite = case.get("classname", "")
        name = case.get("name", "")
        status = case.get("status", "")
        slow.append((float(case.get("time", "0") or 0), f"{suite}::{name}"))
        if case.find("failure") is not None or status == "fail":
            failures += 1
            fail = case.find("failure")
            msg = (fail.get("message") or fail.text or "").strip() if fail is not None else ""
            failed.append(f"- `{suite}::{name}`: {msg.splitlines()[0][:200] if msg else 'failed'}")
        elif case.find("skipped") is not None or status in ("pending", "skipped", "risky"):
            skipped += 1
    passed = tests - failures - skipped
    icon = "✅" if failures == 0 and tests > 0 else "❌"
    lines = [
        f"**GUT:** {icon} {passed} passed, {failures} failed, {skipped} skipped/pending ({tests} tests)",
        "",
    ]
    if failed:
        lines += ["Failed tests:", *failed, ""]
    slow.sort(reverse=True)
    if slow:
        top = ", ".join(f"`{n.split('::')[-1]}` {t:.1f} s" for t, n in slow[:3])
        lines += [f"Slowest: {top}", ""]
    return lines, failures == 0 and tests > 0


def qa_section(path):
    p = pathlib.Path(path) if path else None
    if not p or not p.is_file():
        return ["**QA bot runs:** not run (no report).", ""], False
    report = json.loads(p.read_text())
    runs = report.get("runs", [])
    failed = sum(1 for r in runs if r.get("result") == "fail")
    icon = "✅" if failed == 0 and runs else "❌"
    lines = [
        f"**QA bot runs:** {icon} {len(runs)} runs, {failed} failed",
        "",
        "| Run | Result | Game time | Spaces visited | Controls used | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for r in runs:
        result = {"pass": "✅ pass", "fail": "❌ fail", "skip": "⏭ skip"}.get(
            r.get("result"), r.get("result")
        )
        seconds = r.get("ticks", 0) / 60.0
        note = (r.get("message") or "").replace("|", "\\|")[:160]
        lines.append(
            f"| {r.get('name')} | {result} | {seconds:.0f} s | {len(r.get('rooms_visited', []))} "
            f"| {len(r.get('interactables_used', []))} | {note} |"
        )
    lines.append("")
    return lines, failed == 0 and bool(runs)


def perf_section(folder):
    p = pathlib.Path(folder) if folder else None
    files = sorted(p.glob("*.json")) if p and p.is_dir() else []
    if not files:
        return ["**Scene profiling:** not run (no reports).", ""], True
    lines = [
        "**Scene profiling** (render counters, software GPU):",
        "",
        "| Scene | Draw calls | Primitives | Objects | Within budget |",
        "|---|---|---|---|---|",
    ]
    ok = True
    for f in files:
        try:
            data = json.loads(f.read_text())
        except (ValueError, OSError):
            continue
        peaks = data.get("peaks", {})
        within = not data.get("problems")
        ok = ok and within
        lines.append(
            f"| {data.get('scene', f.stem)} | {peaks.get('draw_calls', 0):.0f} | {peaks.get('primitives', 0):.0f} "
            f"| {peaks.get('objects', 0):.0f} | {'✅' if within else '❌ ' + '; '.join(data['problems'])} |"
        )
    lines.append("")
    return lines, ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit")
    ap.add_argument("--qa")
    ap.add_argument("--perf")
    ap.add_argument("--title", default="Test report")
    ap.add_argument("--run-url", default="")
    args = ap.parse_args()
    out = [MARKER, f"### {args.title}", ""]
    all_ok = True
    for lines, ok in (junit_section(args.junit), qa_section(args.qa), perf_section(args.perf)):
        out += lines
        all_ok = all_ok and ok
    if args.run_url:
        out += [
            f"Logs and artifacts: [{args.run_url.rsplit('/', 1)[-1]}]({args.run_url}). "
            "Bot reports are in the `qa-reports` artifact.",
            "",
        ]
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
