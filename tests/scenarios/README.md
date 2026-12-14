# QA scenarios

Scripted bot runs through the real main scene. Format, steps and how to run
them: `docs/QA.md` §4 and the header of `tools/godot/qa/qa_scenario.gd`.

* Scenarios tagged `ci` run on every PR (`tests/unit/test_qa_harness.gd`)
  and nightly (`.github/workflows/nightly.yml`).
* A scenario whose `requires` names a hook the build lacks (for example
  `"helm"` before M2) is reported as skipped, not failed.
* Replays recorded with `tools/godot/qa/play.gd --record` go in `tests/replays/`
  and are played with a `{"do": "replay", "file": ...}` step.
