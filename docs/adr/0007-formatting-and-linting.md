# ADR 0007: Formatters and linters in CI and a pre-commit hook

* **Status:** Proposed (2026-12-14)
* **Owner:** lead developer
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

Style debates and hand-fixed nits cost review time and credits. Several
review findings were mechanical (missing sidecars, line endings, names).

## Decision

* **GDScript:** gdformat and gdlint from gdtoolkit (pinned in
  `tools/requirements-dev.txt`), line length 100, tabs, configured in
  `gdformatrc` and `gdlintrc`.
* **Python:** ruff (format and lint), configured in `ruff.toml`.
* **Shell:** shellcheck.
* **Repository rules** that no linter knows: `tools/ci/check_repo.py`
  (names, placement, sidecars, `.gitattributes`, editorconfig hygiene,
  module dependencies, risky patterns), with unit tests.
* `.editorconfig` tells editors the same rules.
* `tools/lint.sh` runs all of it; `--fix` applies the formatters. CI runs
  it on every PR (Standards job). `tools/setup_dev.sh` installs the pinned
  tools and turns on `.githooks/pre-commit`, which runs it on staged files.
* Tool versions change only together, in one PR that reformats the repo.

## Consequences

Formatting is never discussed in review. The first PR reformatted 27
GDScript and 8 Python files mechanically, which open branches must merge
(rerun `tools/lint.sh --fix` after merging main). Agents must run
`tools/setup_dev.sh` once per clone or session.
