# QA scenarios

Scripted bot runs through the real main scene. Format, steps and how to run
them: `docs/QA.md` §4 and the header of `tools/godot/qa/qa_scenario.gd`.

* Scenarios tagged `ci` run on every PR (the "QA bot runs" step in
  `.github/workflows/ci.yml`); all of them run nightly (`nightly.yml`, `qa`
  job). `tests/unit/test_qa_harness.gd` checks that every file is valid.
* A scenario whose `requires` names a hook the build lacks (for example
  `"helm"` before M2) skips. CI and nightly run with `--fail-on-skip`, so a
  skip fails unless the scenario sets `"may_skip": true` and says why. The PR
  that lands the hook deletes `may_skip`.
* Replays recorded with `tools/godot/qa/play.gd --record` go in `tests/replays/`
  and are played with a `{"do": "replay", "file": ...}` step.
