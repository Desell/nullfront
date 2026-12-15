# Process: Roles, Review Routing and the Board

How work on Nullfront is planned, built and reviewed. `docs/WORKFLOW.md` says
how one session works and the base PR flow; this file adds **who** does what,
**which reviewers** a PR needs, and how the **GitHub board** tracks it.

Every role below except Michael is played by a Claude session. A role is a
brief and a checklist, not a person: any session can take it, but one session
never holds two roles on the same PR (a developer never reviews its own PR).

---

## 1. Roles

| Role | Owns | Does not |
|---|---|---|
| **Michael** (product owner) | The GDD, priorities, every design decision, merging | — |
| **Project manager** (the project's coordinating session) | The board and backlog, starting work in the right order, assigning developers and reviewers per the routing matrix (§2), keeping `docs/STATUS.md` and the board in step, escalating to Michael | Write game code, make design decisions |
| **Engine lead** | GDScript systems, scenes, networking and performance (`docs/PERFORMANCE.md`); briefs the code and performance reviewers | Override the architect on structure |
| **Art lead** | Blender sources, exports, the asset pipeline (`docs/BLENDER_PIPELINE.md`) and GDD Appendix A; briefs the asset reviewer | Invent designs the GDD does not define |
| **UX lead** | Player-facing UI, HUD, diegetic screens, input and accessibility (`docs/UX.md`, `docs/BRANDING.md`); briefs the UX reviewer | Add UI for systems that aren't designed |
| **QA lead** | Tests, the milestone "done when" checks, playtest scripts and the bug backlog; decides when a milestone is verified | Fix the bugs they file in the same PR they review |
| **Architect** | `docs/ARCHITECTURE.md` (§2): module boundaries, dependencies, network authority. Approves standards changes through ADRs (`docs/adr/README.md` says how) | Review code style |
| **Lead developer** | `docs/CODING_STANDARDS.md`, CI, tooling, lint, test harness; the "Lead developer review" in that file | Approve their own standards changes alone (ADR, see `docs/adr/README.md`) |
| **Developer** | One backlog item per PR, end to end: branch, code, tests, its Done line and decision files (WORKFLOW "End of every task"), answers to every high and medium finding | Review or merge their own PR |
| **Independent reviewer** | One review lens on one PR (§2), with no access to the developer's reasoning | Approve, merge, push or edit the branch |
| **Merger** (one named session, set by the project manager) | Merging PRs that meet the readiness bar (§5), under Michael's standing approval; keep-both resolution of doc conflicts; checking `main`'s CI after each merge | Merge a PR that misses the bar, resolve code or workflow conflicts itself (it sends them back to the developer), approve PRs |

The leads are the authority for their area's checklist and for breaking a
reviewer disagreement in their area (§3). Leads are briefed fresh for each
task, like any session; they keep no memory beyond the repo.

---

## 2. Review Routing Matrix

Each PR gets the review lenses that match what it touches. The labeler
workflow adds `area:*` and `review:*` labels from the changed paths, so the
routing is visible on the PR; the PR template has the same list as
checkboxes. **`.github/labeler.yml` is the source of truth for the path
rules**; the table below summarises it, and when the two differ the labeler
wins and the table gets fixed.

The developer adds a lens the paths can't see, and says why in the PR:

* `review:performance` for a GDScript change that affects rendering, physics, networking or per-frame cost (the same trigger as the WORKFLOW reviewer checklist). Script-only changes don't get it automatically, to save reviewer sessions.
* `review:architecture` for a new autoload, a new module dependency or a change of network authority (including in `project.godot`).
* `review:ux` for a script outside `ui/` that changes the HUD, prompts or input.

Labels are added, never removed automatically (`sync-labels: false`). If a
later push stops touching a path, the developer removes the stale `review:*`
label; a label still on the PR means the lens is required.

| The PR touches | Area label | Review lenses (labels) | Checklist |
|---|---|---|---|
| GDScript, scenes, data resources, tests, shaders, project settings (`systems/`, `scenes/`, `data/`, `tests/`, `*.gd`, `*.tscn`, `*.gdshader`, `project.godot`) | `area:engine` | `review:code`; plus `review:performance` for scenes and shaders | WORKFLOW Reviewer checklist, `docs/CODING_STANDARDS.md` "Lead developer review"; `docs/PERFORMANCE.md` §6 |
| Architecture and standards (`docs/ARCHITECTURE.md`, `docs/adr/`, `docs/CODING_STANDARDS.md`) | `area:engine` / `area:process` | `review:architecture` | `docs/ARCHITECTURE.md`, `docs/adr/README.md` |
| Blender sources, exports, materials, export tools (`art/`, `assets/models/`, `assets/materials/`, `tools/blender/`) | `area:art` | `review:asset` + `review:performance` | GDD Appendix A, `docs/BLENDER_PIPELINE.md`; `docs/PERFORMANCE.md` §6 |
| UI, HUD, diegetic screens, branding (`scenes/ui/`, `systems/ui/`, `assets/branding/`, `docs/UX.md`, `docs/BRANDING.md`) | `area:ux` | `review:ux` | `docs/WORKFLOW.md` "UX review checklist", `docs/UX.md` |
| Design docs (`docs/GDD.md`, `docs/PLAN.md`, `docs/art/`) | `area:design` | `review:design` | §2.1 below |
| CI, tooling, repo config (`.github/`, `tools/ci/`, `tools/godot/`, `tools/perf/`, `tools/github/`, `tools/claude/`, `tools/*.sh`, `addons/`, `.gutconfig.json`, `export_presets.cfg`, `.gitattributes`, `.gitignore`, `.godot-version`) | `area:tooling` | `review:lead-dev` | WORKFLOW Reviewer checklist, `docs/CODING_STANDARDS.md` "Lead developer review" |
| Process docs and Claude Code config (`CLAUDE.md`, `.claude/`, `docs/WORKFLOW.md`, `docs/PROCESS.md`) | `area:process` | `review:lead-dev` | This file |

**Every PR also gets the base review** in `docs/WORKFLOW.md` (Reviewer
checklist): CI read, tests run, the game run when behaviour changed, GDD
guardrails, the Done line and decision files. The only exception is a trivial doc edit, whose base
review is the shorter trivial check (§6). The first reviewer started on a PR does the base
review as well as its own lens; when a PR changes behaviour, that reviewer
also checks the linked item's acceptance criteria as QA.

### 2.1 Design-fidelity review (`review:design`)

For changes to the GDD, PLAN or design-facing docs:

- [ ] Every change traces to a decision by Michael (quote or link it) or is marked as a proposal / open question; nothing is decided by an agent.
- [ ] No cut feature comes back (GDD §5), and hard-surface only / Appendix A still hold.
- [ ] GDD, PLAN, STATUS Open questions, `docs/decisions/` and affected docs agree with each other; section numbers and links still resolve.
- [ ] Undecided details are written as "to be decided", not filled in.

### 2.2 How many reviewer sessions

Lenses are what is checked; sessions are what costs credits.

* **One lens:** one reviewer session.
* **Two or more lenses on a size `XS` or `S` PR:** one reviewer session runs all the checklists, one section per lens in its review.
* **Two or more lenses on a size `M` or larger PR:** one reviewer session per lens, started in parallel, each with only its own checklist and the base review.
* The project manager may split or merge lenses for a PR and says so on the PR.

---

## 3. Rules for Multiple Reviewers

1. **Independent.** Each reviewer gets only the PR (diff, description, CI) and the repo, never the developer's chat or the other reviewers' findings. Reviewers do not read each other's comments before posting.
2. **Findings as PR comments.** As in `docs/WORKFLOW.md` step 3, with severity and evidence. Each review starts with its lens: `**Review: performance**`.
3. **Developer answers all.** Every high and medium finding from every lens gets a fix or a reason, as in WORKFLOW step 4 (low findings: §6 rule 5). A fix asked for by one lens that touches another lens's area is mentioned in the reply.
4. **Re-review.** When the developer answers a high-severity finding (fixed or "not fixed"), the project manager starts the re-review right away, without waiting to be asked: one reviewer session, scoped to the answered findings and the diff since the review. Medium findings are closed by the developer's reply.
5. **Disagreements.**
   * Developer vs reviewer, or two reviewers who contradict each other: the lead for that area decides, with a short comment on the PR (engine lead for code and performance, art lead for assets, UX lead for UX, architect for structure, lead developer for standards and tooling).
   * The lead's call is final for the PR, unless it changes the design, a standard or scope: then the project manager puts it to Michael as one question with a recommendation, and the PR waits only on that point.
   * Michael's decision goes into a file in `docs/decisions/` (and the GDD/PLAN, or an ADR for a standard).
6. **Ready to merge** when it meets the readiness bar in §5. It is then merged as §5 describes: by the merger under Michael's standing approval, or by Michael.

---

## 4. The Backlog and the Board

### 4.1 Issue types

Templates in `.github/ISSUE_TEMPLATE/`:

| Type | Label | Use |
|---|---|---|
| Backlog item (user story / PBI) | `type:pbi` | A piece of the plan someone can build in one or a few PRs |
| Milestone | `type:milestone` | One per PLAN milestone (M0–M11); the epic its items link to |
| Bug | `type:bug` | Something that doesn't work as the GDD/PLAN says |
| Spike | `type:spike` | Time-boxed research or a stress test; its output is a doc or a number, not a feature |
| Decision | `type:decision` | An open question only Michael can answer (PLAN §6, STATUS Open questions) |

Labels: `area:*` (engine, art, ux, design, tooling, process), `type:*`,
`size:*` (XS < 2 h, S ≤ ½ day, M ≤ 2 days, L ≤ 1 week; split anything bigger),
`status:blocked`, `status:needs-decision` and `review:*` (§2). Column state
lives on the board, not in labels.

### 4.2 Definition of Ready (Backlog → Ready)

An item moves to **Ready** when:

- [ ] It links its PLAN milestone (GitHub milestone set) and, for a PBI, the GDD section it implements.
- [ ] It has acceptance criteria someone else can check, taken from the milestone's "done when" where possible.
- [ ] `area:*` and `size:*` labels are set (the issue form's dropdowns don't become labels, and the board's Area and Size fields are filled from labels); anything larger than `L` is split.
- [ ] Dependencies are merged or explicitly not needed; no open `type:decision` blocks it (or the item says what it assumes and that assumption is in PLAN).
- [ ] It adds no scope the GDD/PLAN doesn't have.
- [ ] The expected review lenses are listed.

### 4.3 Definition of Done (In review → Done)

An item is **Done** when:

- [ ] Its PR(s) are merged (by Michael or by the merger under §5).
- [ ] Acceptance criteria met and checked by a reviewer (tests, plus the game run for behaviour).
- [ ] CI green; required review lenses posted; every high and medium finding answered (low: §6 rule 5). A trivial doc edit has the §6 trivial check instead of lenses.
- [ ] Tests cover the new behaviour; Blender sources committed when assets changed.
- [ ] The PR's Done line and any decision files added (WORKFLOW "End of every task"); GDD/PLAN updated if a decision changed them.
- [ ] Follow-ups filed as new issues, not left in PR comments.

A milestone issue is Done when its "done when" in PLAN is demonstrated
(QA lead) and all its items are Done.

### 4.4 Board columns

The **Nullfront** GitHub Project (v2) has a Status field with:

| Column | Means | Moved by |
|---|---|---|
| Backlog | Filed, not ready | Anyone files; PM grooms |
| Ready | Meets Definition of Ready (labels added, board Area/Size set) | Project manager |
| In progress | A developer has a branch | Developer when starting; automatically when a draft PR links the issue |
| In review | PR open with reviewers routed | Automatically when a ready (non-draft) PR links the issue |
| Done | Meets Definition of Done | Automatically when the PR merges or the issue closes |

Fields: Status, **Area** and **Size** (single select, matching the labels),
and GitHub's built-in **Milestone**. Views: Board (by Status), Backlog (table,
grouped by Milestone) and Roadmap (by Milestone). Link a PR to its issue with
`Closes #N` so merging closes the issue and moves it to Done.

**Cards move by themselves** (`.github/workflows/board.yml`, rules in
`tools/github/board_sync.py`): new issues land in Backlog; a draft PR and
the issues it closes go to In progress, a ready PR and its issues to In
review; merging moves both to Done; closing a PR without merging moves it to
Done and sends its open issues back to Backlog (unless another open PR closes
them); a reopened issue goes to Backlog. Only Backlog →
Ready (grooming) stays a manual move. Anything added to the board by hand
without a Status gets one on the next run, or with **Actions → Board → Run
workflow**.

### 4.5 STATUS.md and the board

They answer different questions and must not drift:

* **The board** is the to-do list: every item, its state, who has it. It is the source of truth for *what is planned and in flight*.
* **`docs/STATUS.md`** is the narrative snapshot a fresh session reads first: the current milestone, the next few things, open questions and action points. It stays short and lives in the repo so it costs no API calls. What is done is in `docs/done/` and decisions in `docs/decisions/`, one file each.
* STATUS **Next** names the next few items with their issue numbers (the top of Ready once the board is in use). STATUS **Open questions** lists the open `type:decision` issues by number; when one is decided, the decision gets a file in `docs/decisions/` and the issue is closed with a link to it.
* A PR adds its Done line and decision files (WORKFLOW "End of every task") and references its issue; the board moves by itself on merge. Only the project manager rewrites STATUS **Current milestone** and **Next**.

### 4.6 Setting up the board

Projects v2 can only be created with a token that has the `project` scope,
which Claude's cloud sessions don't have (they are limited to this repository,
and GraphQL is off). Labels, milestones and issues are created through the
repository API; the board itself is created once by Michael:

```bash
gh auth refresh -s project            # once, adds the project scope
tools/github/setup_project.sh         # creates the board, fields, views; adds all issues
```

Then in the project's **Workflows** settings, turn on: *Auto-add to project*
(filter `repo:desell/nullfront is:issue,pr is:open`), *Item closed → Done*,
*Pull request merged → Done*, *Item reopened → Backlog*. Turn **off** *Item
added to project* and *Pull request linked to issue*: `board.yml` does those
with the In progress / In review split, and the built-ins would race it.
`board.yml` needs the `PROJECT_TOKEN` secret (`docs/REPO.md` §3). If the script reports
a step it could not do (views or Status options, depending on API support), do
that step by hand: Status options are edited in the Status field settings;
views via **+ New view**.

Run `tools/github/setup_project.sh --dry-run` first to see what it would change. Re-running it is safe: it adds missing issues and fills only empty Status, Area and Size values, so cards already moved on the board keep their column. An issue with several `area:*` labels gets the first one as its Area (the field holds one value); the labels keep the rest.

**Don't turn on "Require review from Code Owners"** in branch protection: `CODEOWNERS` lists only Michael, who opens every PR (through the agents' token), and GitHub doesn't let an author approve their own PR, so it would block every merge.

The repo setup (labels, milestones) is repeatable with
`tools/github/setup_repo.sh`, which needs only repo access.

### 4.7 Parallel work and merge order

* **One merge-order list:** issue #83 "Merge order of open PRs", kept by the project manager. It lists every open PR, the files it touches and what it waits on. PR bodies link to it instead of keeping their own order.
* **Briefs name the overlap.** Before starting a developer, the project manager checks the list and names in the brief every open PR that touches the same files, with its head commit.
* **One rule doc, one PR at a time.** Two PRs that change the same rule or process doc (`docs/PROCESS.md`, `docs/WORKFLOW.md`, `CLAUDE.md` and the other docs §6 rule 3 calls never trivial) run one after the other, unless the project manager says on both PRs why they can't conflict.
* **Merge `main` early.** When a PR that overlaps yours lands, merge `main` into your branch right away, not when your PR is next.

---

## 5. Merging (Michael's standing approval)

On 2026-12-14 Michael gave a standing instruction: **merge every PR that is
ready, without asking him each time.** The merger (§1) acts on it. Michael
can revoke or narrow this at any time by saying so; from then on PRs wait
for him again, and this section is updated to match. Which session holds the
merger role is recorded in `docs/STATUS.md` (Key decisions).

**Not covered, Michael merges these himself:**

* ADR PRs: a new ADR, or a change to an ADR's status (`docs/adr/README.md`
  step 3, ADR 0001).
* Changes to this section or to who may merge.

**A PR is ready only when all of these hold:**

1. **Reviewed.** At least one independent reviewer (§3.1) has reviewed the
   PR, and every lens it needs has posted: the base review plus every lens
   the §2 routing matrix gives for the paths it changes, every lens §2 has
   the developer add by hand, and every `review:*` label on the PR. A missing
   or removed label doesn't remove a lens the matrix gives. Since every
   agent posts as Michael's account, the merger counts a lens as posted when
   there is a `**Review: <lens>**` comment from a reviewer session that isn't
   the PR's developer. The merger never merges a PR that no independent
   reviewer has read, whatever exemption it claims (only Michael can waive
   this, as in the last bullet below).
2. **High findings closed.** Every high finding is either fixed and the fix
   confirmed by a reviewer's re-review (§3.4), on the head commit or one whose
   later changes are only `main` merged in; or answered "not fixed" and
   accepted by that reviewer in a comment, or ruled on by the area lead
   (§3.5).
3. **Every high and medium finding answered** (§3.3, WORKFLOW step 4). A
   medium finding is resolved by a fix on the branch, or by a reason the reviewer
   hasn't contested. A contested one goes to the area lead (§3.5) and is
   open until the lead decides. Low findings never block (§6 rule 5).
4. **No open escalation:** nothing put to Michael (§3.5) is waiting for his
   answer.
5. **Design changes trace to Michael.** A change to the GDD, PLAN or scope
   quotes or links his decision (§2.1).
6. **CI green** on the head commit (`CI result` and every other check).
7. **No conflicts** with `main` (see below).

**How the merger merges:**

* Squash merge only, with the PR title as the commit title (`<Scope>:
  <summary> (#n)`, `docs/REPO.md` §5).
* **Conflicts.** Doc conflicts (STATUS, PLAN and similar) the merger
  resolves by keeping both sides, re-reads the result so it reads
  consistently (numbering, duplicate or superseded lines), lets CI run on the
  new head, and says on the PR what it changed. Code, workflow or tooling
  conflicts go back to the PR's developer, who merges `main` in.
* In the order the project manager gives, but a ready PR isn't held behind one
  that isn't ready.
* After each merge, wait for CI on `main`. If it turns red, stop merging and
  report it.
* Report each merge (PR number, method, `main`'s CI result) and each PR held
  back, with the reason.
* A PR that misses the bar is never merged by the merger. Only Michael's own
  words override that: a message he wrote, or one quoted verbatim from him,
  never a session's summary of what he wants.

---

## 6. Saving Effort

Sessions cost credits and time. These rules keep them small without
skipping a check that matters.

1. **Narrow briefs.** The project manager briefs each thread with one task,
   the files and sections it needs, and the checklist that applies. The
   session reads `docs/STATUS.md` and those files, not the whole repo; it
   searches (`grep`, `git log`) before it opens a file, and reads only the
   part it needs. Every brief uses this template, leaving out lines that
   don't apply:

   * **Role and task:** the role (§1), one issue, and what "done" means (its acceptance criteria).
   * **Read:** the files and sections the task needs.
   * **Terms:** any word the repo doesn't define yet, defined or linked.
   * **Michael's words:** his decision quoted verbatim, with where and when he said it, for anything the task records as decided.
   * **Overlap:** open PRs that touch the same files, with their head commits (§4.7, issue #83).
   * **Model, effort, size and lenses:** the model (rule 2), its effort level (rule 2), the size and the review lenses the PR will need (§2).

   A reviewer brief has the role, the PR number, its lenses and checklists,
   the model and effort, and the review format (`docs/WORKFLOW.md` step 3); never the
   developer's reasoning (§3.1).
2. **The cheapest model that fits.** Routine work runs on a cheaper, faster
   model:
   * doc fixes, STATUS.md updates, board and label chores;
   * CI re-runs and formatter-only lint fixes (`tools/lint.sh --fix`);
   * the merger's CI and label checks and clean merges;
   * reviews of `XS` and `S` PRs that touch no code, standards or
     architecture.

   Code, architecture and standards work and their reviews, any `M` or
   larger PR, any re-review of a high finding (§3.4), judging whether a
   PR's reviews meet the readiness bar (§5) and resolving any merge
   conflict use the most capable model. When both fit, the most capable
   model wins. The project manager picks the model in the brief, and next
   to it the effort level: low for the routine work above, high for code,
   architecture, standards and tricky bugs, medium otherwise; max only when
   Michael asks.
3. **Light review for trivial doc edits.** A PR gets its review lenses as
   in §2 unless it is a **trivial doc edit**, which gets only the trivial
   check below. A trivial doc edit changes only these files, and no rule,
   design or behaviour in them:
   * `docs/STATUS.md`, except the **Action points** section;
   * Done lines in `docs/done/`;
   * `README.md`.

   Decision files in `docs/decisions/` are never trivial.

   Every other file is never trivial, however small the change: rule,
   standard and design docs (including `docs/REPO.md`, `docs/QA.md`,
   `docs/BLENDER_PIPELINE.md`, `docs/FLIGHT_MODEL.md`, `SECURITY.md`), code
   and config. A typo there gets its normal lenses, on a cheap model (rule 2).
   If in doubt, it is not trivial.
   * The developer writes "Trivial doc edit (PROCESS §6)" in the PR body. CI
     must still be green.
   * **Trivial check.** One independent reviewer session (§3.1), on a cheap
     model, reads the diff and posts `**Review: trivial**` saying whether it
     fits this rule. This is the PR's base review: no tests, game run or
     other lens. If it doesn't fit, the PR goes through §2 as usual.
     The merger counts this as the PR's independent review and its only
     required lens (§5 item 1).
4. **Town hall: learn from rework.** The project manager holds a town hall
   at each milestone end, or when Michael asks. It collects where effort was
   lost to rework (PRs reopened or rewritten, findings that came back,
   briefs that were missing a file or a decision, long CI fix loops) and
   turns each into an action point: a change to a brief, checklist or rule,
   with an owner. Action points go in `docs/STATUS.md` **Action points**
   until done. A rule change follows the normal PR flow. Before each town
   hall, the project manager records token usage from `/usage` and
   `/insights`, where the sessions offer them, in the town hall notes, so
   rework is weighed by what it cost.
5. **Reviews look for correctness, not style.** Reviewers report what is
   wrong: bugs, broken rules or standards, missing tests, behaviour that
   doesn't match the brief. Style and taste are not findings (`tools/lint.sh`
   owns formatting). A low finding is optional: the developer may fix it,
   but it needs no reply, no re-review and never blocks a merge.
