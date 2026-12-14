# ADR 0001: Record decisions as ADRs; change standards only through them

* **Status:** Proposed (2026-12-14)
* **Owner:** architect and lead developer
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

Reviews of PRs 1 to 9 raised the same kinds of findings again and again
(missing `.uid` sidecars, server-only guards as `assert`, silently skipped
checks, docs that disagree with code, hard-coded keys). Each was fixed in
its PR, but nothing stopped the next PR from repeating it. Michael asked
for standards that developer agents know up front, with guardrails "like
.editorconfig in .NET".

## Decision

* Architecture lives in `docs/ARCHITECTURE.md`, code rules in
  `docs/CODING_STANDARDS.md`, and every decision behind them in a numbered
  ADR in `docs/adr/`.
* Rules are enforced by tools wherever possible (`tools/lint.sh`, CI, the
  pre-commit hook); the docs mark machine-checked rules **[checked]**.
* A rule changes only through an ADR reviewed by the other role (architect
  or lead developer) and merged by Michael (process in `docs/adr/README.md`).
* When a review finds a new *kind* of problem, the fix PR also proposes a
  rule (and a check if one is cheap), so it is fixed once.

## Consequences

Agents read one short "read this first" block in CLAUDE.md and the two
standards docs before coding. Changing a rule costs a small ADR. Existing
decisions from M0 and M1 that were "open for review" in STATUS.md are
recorded as ADRs 0002 to 0004; reopening them is a new ADR.
