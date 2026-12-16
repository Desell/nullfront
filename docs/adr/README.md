# Architecture Decision Records (ADRs)

An ADR is a short note that records one decision about how we build
Nullfront: what we decided, why, and what it costs. Together they explain
why [ARCHITECTURE.md](../ARCHITECTURE.md) and
[CODING_STANDARDS.md](../CODING_STANDARDS.md) say what they say.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-record-decisions-and-change-standards.md) | How we record decisions and change the standards | Accepted |
| [0002](0002-server-authoritative-state.md) | Server-authoritative shared state; visuals derive from state | Accepted |
| [0003](0003-interior-exterior-decoupling.md) | Interior fixed at the origin, universe moves around it | Accepted |
| [0004](0004-content-is-data.md) | Content is `Resource` data keyed by `StringName` ids | Accepted |
| [0005](0005-module-boundaries.md) | Modules in layers, dependencies checked by CI | Accepted |
| [0006](0006-static-typing.md) | Static typing required; typing warnings are errors | Accepted |
| [0007](0007-formatting-and-linting.md) | gdformat, gdlint, ruff, shellcheck and repo rules in CI and a pre-commit hook | Accepted |
| [0008](0008-autoloads-and-signals.md) | Signals up, calls down; no event bus; autoloads only by ADR | Accepted |
| [0009](0009-flight-module.md) | In-system flight is its own `flight` module (domain); ship, exterior and ui may use it, it uses neither | Accepted |
| [0010](0010-star-system-module.md) | Generated star systems are their own `star_system` module (domain); `exterior` may use it, it uses nothing | Proposed |

## Roles

Both roles are hats an agent session (or a person) wears for a task, set out
in the session's task; they are not separate tools. Michael has the final
say on everything and is the only one who merges ADR PRs (other PRs:
`docs/PROCESS.md` §5).

* **Architect:** owns [ARCHITECTURE.md](../ARCHITECTURE.md),
  `tools/ci/architecture.json` and the ADRs about structure, networking,
  data and persistence. Proposes architecture ADRs; reviews code standards
  ADRs for their effect on the architecture.
* **Lead developer:** owns [CODING_STANDARDS.md](../CODING_STANDARDS.md),
  the linter configs (`gdlintrc`, `gdformatrc`, `ruff.toml`,
  `.editorconfig`, `project.godot` `[debug]` warnings) and
  `tools/ci/check_repo.py`. Proposes code standards ADRs; reviews PRs
  against the standards ([CODING_STANDARDS.md](../CODING_STANDARDS.md)
  §12, "Lead developer review").

## How a standard changes

The standards only change through an ADR, so nobody "fixes" a rule in one PR
and breaks the next ten.

1. **Propose.** Copy [`template.md`](template.md) to the next number
   (`00NN-short-title.md`), status **Proposed**. Say what changes, why (link
   the PR finding or bug that shows the need), and what it costs. Put the
   rule change itself in the same PR: the doc, the config, the check, and
   any code needed to keep CI green.
2. **Review.** The PR follows the normal flow (docs/WORKFLOW.md). In
   addition, the *other* role reviews it: the lead developer reviews an
   architecture ADR, the architect reviews a code standards ADR. The
   reviewer says in a PR comment whether they agree and what they'd change.
3. **Decide.** Michael decides. Once he confirms (in the thread or on the
   PR), the PR's last commit sets the status to **Accepted** with the date
   and updates the matching STATUS.md Key decisions rows; then he merges.
   An ADR merged while still **Proposed** is a draft rule: follow it, and
   flip it to Accepted in a follow-up once he confirms.
4. **Replace, don't edit.** An accepted ADR is not rewritten. A later ADR
   that changes it says "Supersedes 00NN", and the old one gets "Superseded
   by 00MM" in its status line. Typos and links can be fixed in place.

What does **not** need an ADR: fixing a check that is wrong (a false
positive or a crash), wording in the docs that doesn't change a rule, and
adding a model category or module the architecture already describes
(still needs the architect's review in the PR).

**Exceptions** to a rule in one place are allowed only with an inline
comment that names the rule and the reason (CODING_STANDARDS §1), for
example `# gdlint: disable=max-returns` with the reason on the line above.
A rule that needs many exceptions should be changed by ADR instead.
