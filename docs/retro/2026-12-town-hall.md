# Town Hall, December 2026 (retrospective)

*Held 2026-12-15 by the project manager, at Michael's request (`docs/PROCESS.md` §6 rule 4).*
*Covers everything from the first commit to PR #51 (M0, M1 and the M2 flight core).*

Michael approved the action points as listed on 2026-12-15 ("Yes"),
including A13: no new process rules except these action points until M2
ships. Each has a backlog issue; none is implemented in this PR.

## How it was run

Sessions can't meet live, so the record spoke for most roles:

* **All 23 PRs** (#1–#11, #40–#51): every review, re-review and answer,
  how many rounds each took, and how long PRs sat.
* **The Actions runs** (186 when counted, about 07:25 UTC), read by workflow and result.
* **All 28 issues** and the board labels.
* `docs/PROCESS.md`, `docs/WORKFLOW.md`, `docs/STATUS.md`.
* **Live input** from three role sessions, relayed by the project chat: the
  developer of #50 (effort rules), the developer of #51 (labels fix) and the
  merger.

The roles that gave no live input (architect, UX, QA, performance, art) are
represented by their reviews on the record.

## The record in numbers

| | |
|---|---|
| PRs merged / open | 21 / 2 (#45 Dependabot, #51) |
| Game PRs since M1 merged | 1 (#11), against 10 merged process, standards, CI and board PRs (#40–#44, #46–#50) and #51 open |
| PRs with a second review round | 5: #7 (two parallel reviewers), #9 (UX lens added late), #11, #44, #50 |
| PRs with three rounds | 1: #47 (merge rule) |
| Longest wait | #46 ~9 h and #47 ~5 h (both needed Michael); #44 ~5 h (re-review not started for 4.5 h) |
| Merge conflicts raised in reviews | `docs/STATUS.md` in #5, #6, #7, #8, #11, #40, #41, #47, #50; CI files between #43 and #44 |
| `PR labels` workflow | every run `startup_failure` (27 when counted; it never worked before #51) |
| CI runs cancelled by a newer push | 13 of 88 |
| Open decisions waiting on Michael | 13 (#27–#39) |
| Backlog items (`type:pbi`) | 0; only milestone epics, spikes and decisions |

## What works well

1. **Independent review catches real defects.** NaN input poisoning the
   server's ship state (#11), a pause bug in flight (#11, high), a merge rule
   that let a PR in without all its lenses (#47, two highs), a trivial-doc
   exemption that let a PR reach `main` unread (#50), `pull_request_target`
   being blocked (#48). None of these would have been caught by CI.
2. **Numbered findings with severity, and numbered answers with commit SHAs.**
   The merger verifies a reply in about a minute; developers answer fast when
   the finding suggests a fix.
3. **Reviewers run things.** Trial merges with other open PRs (#1, #6, #41),
   scratch over-budget content to prove a check fails (#41), physics scripts
   (#11), labeler source read on the reviewer's side (#51).
4. **One required `CI result` gate and the test-report comment** make "green"
   unambiguous.
5. **Cheap starts.** STATUS.md plus three named files was enough for #50;
   `tools/lint.sh` and the pre-commit hook catch slips before push (#51).
6. **Precise repo docs give the fix pattern.** REPO.md §3 and the `board.yml`
   precedent made #51 obvious.
7. **Decisions stay with Michael.** Reviewers flag invented design (#10
   finding 1, #41 L1, #4 finding 1) and developers turn it into open
   questions instead of deciding.

## What hurts

1. **STATUS.md conflicts on almost every PR.** Every PR appends to the same
   Done list and Key decisions table, so parallel PRs always collide; the
   merger resolves them by hand.
2. **Parallel PRs on the same files.** #43 and #44 shared seven files and
   #44 sat about five hours; #40 depended on files that only existed in #42;
   #47 changed its bar after #50 was written, costing #50 a round. Merge
   order lives in PR bodies and drifts (#44's changed three times).
3. **Silent failures.** The labeler never ran (every run a startup failure), so the
   label-based routing and readiness rules checked nothing for hours, and
   nobody noticed until a reviewer of #50 looked. A run cancelled by the
   developer's own next push shows as a red `CI result` and wakes them for
   nothing.
4. **Fixes wait for someone to ask for the re-review.** #44's answers sat 4.5
   hours. #47 and #50 needed rounds started by hand.
5. **Rules restated in six to eight files.** "Who merges" lived in CLAUDE.md,
   WORKFLOW, PROCESS §1, §3 and §5, REPO, the PR template and the ADR README;
   stale copies were a large part of #47's three rounds and #50's findings 4–5.
6. **Briefs missing a term, a file or Michael's words.** #50's brief said
   "town hall", which the repo didn't define, so the developer invented its
   cadence; #41 added spec rows nobody could trace to Michael.
7. **The same kind of bug is found by hand twice.** Pause not stopping input
   (#6 finding 1, #11 finding 1, high) and key conflicts (#6 finding 3 hard-coded
   `[E]`, #11 finding 5 `E` is both interact and roll). No test was added for
   the class.
8. **Deferred findings live in STATUS prose, not issues.** The helm CRT
   restyle was deferred in #6 and again in #11; the duplicate door, absolute
   prop coordinates and floating origin are only in STATUS Next, although the
   Definition of Done (`docs/PROCESS.md` §4.3) asks for issues.
9. **Review format varies.** `## Independent review`, GitHub reviews with
   inline threads (#48, #49) and `**Review: <lens>**` (from #47) all exist,
   so the merger has to read each comment to count lenses.
10. **The backlog is too coarse.** There are no backlog items, only epics.
    M2's remaining work is one line in #14, and #11 grew to 48 files with two
    full review rounds.
11. **Michael is the bottleneck for decisions.** 13 decisions are open; ADR and
    merge-rule PRs waited 5–9 hours.
12. **Process outweighs the game.** Since M1, one game PR against ten merged
    process and tooling PRs (and #51 open); process docs draw the most review rounds.
13. **CI changes can't be fully tested before merge.** `workflow_run` and
    board workflows run only from `main` (#49 fixed #48 after it merged), and
    threads can't read third-party action source, so #51's developer worked
    from memory.
14. **Small, known noise.** The "request Michael's review" step always fails
    because PRs are opened from his account. It is harmless and comes from
    the session setup, not the repo, so it gets no action here.

## Themes

* **A. Shared files and parallel work** (hurts 1, 2): conflicts are designed in.
* **B. Silent or noisy signals** (3, 13): checks that fail without anyone
  seeing, and red that means nothing.
* **C. Rules too spread out and briefs too thin** (5, 6, 9): most rework on
  process PRs came from stale copies and undefined terms.
* **D. Loops that close only when someone asks** (4, 7, 8): re-reviews,
  regression tests and follow-up issues.
* **E. Focus and decisions** (10, 11, 12): coarse backlog, a queue of
  decisions, and more effort on process than on the game.

## Action points

Owner is a role (`docs/PROCESS.md` §1). Each is a backlog issue; a rule change
goes through the normal PR flow once Michael approves.

| # | Action | Theme | Owner | Issue |
|---|---|---|---|---|
| A1 | PRs stop editing STATUS Done and Next; the merger adds the Done line after each merge. Key decisions become one file per decision, so no two PRs touch the same lines | A | Project manager (rule), merger | #52 |
| A2 | One merge-order list in a pinned issue; each brief names open PRs on the same files; two PRs on one rule doc run one after the other; developers merge `main` as soon as an overlapping PR lands | A | Project manager | #53 |
| A3 | A check that fails when a required workflow didn't start (after #51 lands) | B | Lead developer | #54 |
| A4 | The PM starts the re-review as soon as a high finding is answered | D | Project manager | #55 |
| A5 | Each process rule stated once, every other file links to it | C | Lead developer | #56 |
| A6 | Brief templates for developers and reviewers: files, defined terms, overlapping PRs, Michael's words quoted, model, lenses | C | Project manager | #57 |
| A7 | A run superseded by a newer push doesn't show a red `CI result` | B | Lead developer | #58 |
| A8 | One review format: issue comment opening `**Review: <lens>**`, numbered findings with severity and evidence | C | Project manager, lead developer | #59 |
| A9 | Deferred findings become issues; STATUS Next lists issue numbers | D | Project manager, developers | #60 |
| A10 | Bot-harness invariants: pause stops all input; no two actions share a key in one context | D | QA lead | #61 |
| A11 | Split the rest of M2 into ready backlog items before the next developer starts | E | Project manager | #62 |
| A12 | One digest of the 13 open decisions, each with a recommendation and what it blocks | E | Project manager prepares, Michael decides | #63 |
| A13 | Process budget until M2 ships: recommended, no new process rules except these action points | E | Michael decides | #64 |
| A14 | After-merge check for default-branch-only workflows; vendored `action.yml` snapshots or read access to public action repos | B | Lead developer; Michael for the environment | #65 |

*Note, 2026-12-15 (PR #84):* A1 was built with one change from the
approved wording: the merger can't push to `main`, so each PR adds its own
Done line as a file in `docs/done/` instead of the merger writing it. The
aim (no two PRs edit the same lines) is unchanged.

**Suggested order:** A12 and A13 first (they are Michael's), then A11 so the
next M2 developer has a ready item, then A1, A2, A4 and A8, which remove most
of the rework. A5 waits until A1 and A8 have landed, since it moves the same
text.
