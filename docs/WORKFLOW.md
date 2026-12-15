# Working Workflow

How we work with Claude Code on Nullfront so sessions stay cheap and any fresh
session can pick up where the last one stopped.

## Every session

1. **Read `docs/STATUS.md` first.** It says the current milestone, what is
   next and what is undecided. What is done and decided is one file each in
   `docs/done/` and `docs/decisions/`; `head -qn1 docs/decisions/*.md` lists
   the decisions in one go. Do not re-read the whole repo.
2. **Read only what the task needs.** Open the files named in STATUS.md or
   the task; search (`grep`, `find`) before opening whole folders. Large
   files (GUT in `addons/gut/`, art in `docs/art/`) are almost never needed.
3. **One task per session.** When the task is done, run `/clear` before the
   next one. Don't carry long chats; the repo and STATUS.md are the memory.

## While working

* **Commit small and often.** One logical change per commit, with a message
  that says what and why (`M1: add breaker interactable`), so a session that
  stops halfway loses nothing.
* **Push the branch** at least at every milestone of the task, and open the
  pull request early.
* **Run only the tests that matter** while iterating; the full suite once at
  the end (CI runs it on every PR anyway).
* **Follow the engineering standards.** Run `tools/setup_dev.sh` once per
  clone or session; it installs the pinned linters and a pre-commit hook.

### Developer checklist (before opening or updating a PR)

- [ ] `tools/lint.sh` passes (formatting, lint, repository rules); `tools/lint.sh --fix` fixes formatting.
- [ ] The change follows `docs/CODING_STANDARDS.md` (§13 is the short list) and `docs/ARCHITECTURE.md`; a new module, dependency or rule change has an ADR in `docs/adr/`.
- [ ] New scripts, shaders and imported assets have their `.uid` / `.import` committed.
- [ ] Tests for the new behaviour pass locally; every commit is pushed and CI ran on the head commit.

## Pull request flow (required)

Every change goes through this flow. No step is skipped, including for
docs-only PRs. A trivial doc edit (`docs/PROCESS.md` §6 rule 3, changing no
rule, design or behaviour) still gets step 2, but as a short trivial check by an
independent reviewer on a cheap model instead of the full review.

1. **Developer agent opens the PR.** Branch, small commits, CI green, PR body
   says what changed and how it was checked. Done line and decision files
   added (see "End of every task").
   Tests meet the definition of done in `docs/QA.md` §9.
2. **An unbiased reviewer agent reviews it.** A separate session that did not
   write the change and gets no access to the developer's reasoning or chat:
   only the PR (diff, description, CI) and the repo. When the change affects
   behaviour, the reviewer runs it: the tests, and the game itself (open the
   scene, play the feature, take a screenshot) to check it works as intended,
   not only that it compiles. Which review lenses a PR needs, and
   whether they run as one or several reviewer sessions, comes from the routing
   matrix in `docs/PROCESS.md` §2.
3. **The reviewer leaves findings as one PR comment.** A single issue
   comment (not a GitHub review) that starts with `**Review: <lens>**` (one
   line per lens when a session runs several; `**Re-review: <lens>**` for a
   re-review), says what was checked and run, then numbered findings
   (correctness, not style: `docs/PROCESS.md` §6 rule 5), each
   with a severity (high / medium / low) and the evidence (what was run, what
   was seen), and ends with a verdict. Inline comments may add detail on the
   lines they concern, but every finding is in the summary comment, so the
   merger can count lenses from those comments alone. The reviewer never
   approves, merges, pushes or edits the branch.
4. **The developer answers every high and medium finding.** For each one: fix it and reply with
   the commit and what changed, or reply with the reason it is not fixed (out
   of scope, disagree, or deferred to a follow-up issue, which the reply
   links). Inline threads get a reply in the thread, then are resolved once fixed; numbered findings in a review body get
   one reply comment answering each number. No high or medium finding is left unanswered; low findings are optional
   (`docs/PROCESS.md` §6 rule 5). CI
   must be green again after the fixes.
5. **The PR is merged.** Michael merges, or the merger agent merges under
   Michael's standing approval once the PR meets the readiness bar in
   `docs/PROCESS.md` §5. No other agent merges, and no agent ever approves.

### Reviewer checklist

- [ ] Read the PR description and the linked milestone in `docs/PLAN.md`; does the PR do what it says, and meet the milestone's "done when" if it claims to?
- [ ] Read the whole non-vendored diff.
- [ ] Standards: the Standards CI job is green, and the change follows `docs/CODING_STANDARDS.md` and `docs/ARCHITECTURE.md`. Run the lead developer review list (`docs/CODING_STANDARDS.md` §12) and cite the section a finding breaks.
- [ ] A finding that is a new *kind* of problem suggests a rule or check for the standards (ADR 0001), so it isn't raised again in the next PR.
- [ ] CI is green on the head commit; read the logs, not just the badge.
- [ ] Run the tests locally (`README.md` → Tests).
- [ ] If behaviour changed: run the game or the scene, exercise the feature, and attach a screenshot or log as evidence.
- [ ] If the change affects rendering or scene content (models, scenes, lights, shaders, VFX, physics, terrain, networking): CI's budget check and scene profiling are green; you ran `tools/godot/profile_scene.gd` on each affected scene (`docs/PERFORMANCE.md` §6), attached the summary lines and compared them with the previous report in CI's `perf-reports` artifact. A software renderer (Xvfb + lavapipe, as in CI) is fine for the counters. If you have a real GPU, also report frame time; if not, say so in the review, and real-GPU frame time is checked at the stress tests and milestone ends instead. Flag any new playable scene missing from `profile_scenes` and any budget raised without a reason in `docs/PERFORMANCE.md`.
- [ ] GDD guardrails: hard-surface only, no cut features (GDD §5), Appendix A art direction (faceted, flat-shaded, palette, purple only for The Nothing).
- [ ] Solo-viable and network-aware where the milestone requires it (PLAN ground rules).
- [ ] Content is data (`Resource` files), not hard-coded, where it applies.
- [ ] Blender sources committed in `art/blender/`, exports in `assets/models/`, `.blend` through LFS.
- [ ] No secrets, credentials or large unneeded files; vendored code keeps its license.
- [ ] Tests meet the definition of done in `docs/QA.md` §9 (a bug fix names its regression test); no test skipped or weakened. CI's test report comment shows the bot runs passed.
- [ ] Docs updated: README / pipeline docs if commands changed; Done line and decision files added ("End of every task"), written as they read after merge.
- [ ] Merge conflicts with other open PRs noted; the merge-order list (issue #83, `docs/PROCESS.md` §4.7) is right for this PR.

### UX review checklist (every UI PR)

Also run this list when the PR adds or changes UI, HUD, prompts, menus,
diegetic screens, input or player feedback. Section numbers refer to
`docs/UX.md`; this is the only copy of the list.

Items that depend on a system that doesn't exist yet (gamepad glyph sets,
rebinding, UI scale, comfort options) are marked **N/A** with the gap
noted, not failed. Check what the PR touches.

- [ ] **Right layer:** information sits in the lowest layer that can carry it (world → focus → corner HUD → menu, section 1.1); no ship state added to the HUD.
- [ ] **Both devices:** every new control works with keyboard/mouse and with a gamepad only; focus order checked, focus always visible, Back works everywhere, nothing hover-only.
- [ ] **Glyphs from bindings:** prompts show the active device's glyph from the input map, not hard-coded keys (gamepad glyphs N/A until glyph sets exist); a rebind changes the prompt (N/A until rebinding exists).
- [ ] **Verbs and names:** verbs from the table in 1.6, names from the GDD (and the glossary once it exists), labels ≤ 3 words, prompts ≤ 6 words, strings go through `tr()`.
- [ ] **Not colour alone:** each state also has a shape, word or sound; caution and critical differ by icon and sound as well as colour.
- [ ] **Contrast:** text ≥ 4.5:1 on its background (red text large/bold only; no `void_purple` text, storm text in `void_magenta` only), icons and focus outlines ≥ 3:1; checked with the table in 3.1 or a contrast tool.
- [ ] **Colour meaning:** purple/violet only for The Nothing; orange is the one accent/caution; red is critical; BRANDING rules followed.
- [ ] **Text size:** meets section 3.3 at 1080p and still fits at UI scale 200 % once UI scale exists.
- [ ] **Motion and flashing:** nothing flashes > 3 times/s; new shake, bob, easing or flicker respects Reduce motion / Reduce flashing (or is listed for them until those options exist).
- [ ] **Sound ↔ visual:** every meaningful sound has a visual or caption, every important visual has a sound.
- [ ] **Feedback and refusals:** every input gets feedback; refusals say why in the world and the prompt; irreversible actions confirm with the cost and default to the safe choice.
- [ ] **Time:** times use the formats in 1.7; fast-travel costs preview the countdown after the choice; nothing runs a clock the player didn't start.
- [ ] **Scope:** no cut feature (GDD §5: classes, crafting trees, extra currencies, hunger/sleep penalties, stat creep); undecided design is not invented (it goes to Open questions).
- [ ] **Co-op:** shows who is using a shared control; pause and menus don't stop the shared world unless the design says so.
- [ ] **Evidence:** screenshots scaled to the change: one for a prompt or label change; keyboard and gamepad focus states for a new screen or console.

## End of every task

Every task records what it did in new files of its own, so parallel PRs
never edit the same lines. Write them as they will read **after the PR
merges** ("PR #12", not "in review"):

* **Done line:** one new file `docs/done/<YYYY-MM-DD>-pr<NNN>-<topic>.md`
  holding one line: what was done, with the PR (`(PR #12)`). Add it right
  after opening the PR, when its number is known, dated that day.
* **Decisions:** one new file per decision,
  `docs/decisions/<YYYY-MM-DD>-<topic>.md`, with a short title, the date, who
  decided (Michael's words quoted, or "Claude, open for review" for a
  proposal) and the decision. A change to an earlier decision edits that file.
* **Open questions:** add or strike the task's own line in STATUS **Open
  questions**, and link its `type:decision` issue.

Only the project manager rewrites STATUS **Current milestone** and **Next**,
when a milestone or the top of the backlog changes. A task never edits other
tasks' files. If two PRs still conflict in STATUS (Open questions, Action
points), keep both sides.

If a decision changes the design, update `docs/GDD.md` or `docs/PLAN.md` too.

## Keeping CLAUDE.md lean

`CLAUDE.md` is loaded into every session, so every line costs credits on
every turn. Keep it to short rules and links. Put detail in `docs/` and link
to it (`see docs/BLENDER_PIPELINE.md`) instead of pasting it in.

## Where things are documented

| Topic | File |
|---|---|
| Game design (source of truth) | `docs/GDD.md` |
| Milestones and build order | `docs/PLAN.md` |
| Where we are now | `docs/STATUS.md` |
| What is done; decisions | `docs/done/`; `docs/decisions/` |
| This workflow | `docs/WORKFLOW.md` |
| Engineering standards: architecture, ADRs, code rules | `docs/ARCHITECTURE.md`, `docs/adr/`, `docs/CODING_STANDARDS.md` |
| Roles, review routing, board, Ready/Done | `docs/PROCESS.md` |
| Blender → Godot pipeline | `docs/BLENDER_PIPELINE.md` |
| Performance budgets, profiling | `docs/PERFORMANCE.md` |
| Setup, layout, commands | `README.md` |
| Logo, colours, clear space | `docs/BRANDING.md` |
| UX: interaction, input, accessibility, screen flows | `docs/UX.md` |
| QA: test layers, bot harness, bugs, definition of done (tests) | `docs/QA.md` |
