# Working Workflow

How we work with Claude Code on Nullfront so sessions stay cheap and any fresh
session can pick up where the last one stopped.

## Every session

1. **Read `docs/STATUS.md` first.** It says the current milestone, what is
   done, what is next and what is undecided. Do not re-read the whole repo.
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

## End of every task

Update `docs/STATUS.md` in the same pull request. Write it as it will read
**after the PR merges** (say "M0 done (PR #3)", not "in review"), so it is
never stale on `main`:

* Current milestone and its state.
* What was done (one line each, with the PR).
* What is next (the next concrete task).
* Open questions and key decisions (with the date and who decided).

Parallel PRs will often touch STATUS.md at the same time. To keep conflicts
trivial, each task only edits its own lines: add one line under **Done**,
one row under **Key decisions**, and rewrite **Current milestone** / **Next**
only when the milestone changes. When a conflict happens, keep both sides.

If a decision changes the design, update `docs/GDD.md` or `docs/PLAN.md` too,
not only STATUS.md.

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
| This workflow | `docs/WORKFLOW.md` |
| Blender → Godot pipeline | `docs/BLENDER_PIPELINE.md` |
| Setup, layout, commands | `README.md` |
