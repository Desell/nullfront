# Repository, Branches, CI and Releases

How `desell/nullfront` is set up around the code: settings, branch rules, CI,
Git LFS, conventions and releases. The engineering rules for the code itself
live elsewhere (`docs/WORKFLOW.md`, `docs/PROCESS.md`).

The repo has **one owner (Michael) and many agent contributors**. Agents work
through Michael's GitHub account, so GitHub sees every agent as Michael, with
admin rights. That shapes everything below: rules can stop *anyone* from
pushing to `main` or merging red, but they cannot tell an agent from Michael.
Who merges (Michael, or the merger under his standing approval, `docs/PROCESS.md` §5) stays a process rule, backed by
these rules wherever GitHub can enforce it.

## 1. Repository settings

Applied by `tools/github/apply_repo_settings.sh` (owner runs it, see §2).

| Setting | Value | Why |
|---|---|---|
| Merge methods | **squash only** (merge commits and rebase off) | One commit per PR on `main`; linear history |
| Squash commit title | PR title | The PR title convention (§5) becomes the history |
| Squash commit message | the PR's commit messages | Keeps the small commits' detail in one place |
| Delete branch on merge | on | No stale `claude/*` branches |
| "Update branch" button | on | Bring a PR up to date with `main` in one click |
| Auto-merge | off | PRs are merged by hand: by the merger under Michael's standing approval, or by Michael (`docs/PROCESS.md` §5) |
| Wiki | off | Docs live in `docs/` |
| Default `GITHUB_TOKEN` | read-only; workflows can't approve PRs | Least privilege; each workflow asks for what it needs |
| Secret scanning + push protection | on (already on) | Blocks known token formats at push time |
| Dependabot alerts + security updates | on | Vulnerable action versions get a PR |
| Private vulnerability reporting | on | `SECURITY.md` points to it |

## 2. Branch rules (rulesets)

Rulesets, not classic branch protection: they are JSON in the repo
(`tools/github/ruleset_*.json`), versioned and reviewable like code.

**`main`** (`tools/github/ruleset_main.json`, default branch):

* **Pull request required**: nobody pushes to `main` directly, agents included.
* **0 approvals required.** Every PR is authored by Michael's account and GitHub
  never lets an author approve their own PR, so any approval count above 0
  would block every merge. Reviewer agents leave comments, not approvals
  (`docs/WORKFLOW.md`). Code owner review is off for the same reason
  (`.github/CODEOWNERS` lists only Michael).
* **Review threads must be resolved** before merging: the developer answers
  and resolves every inline finding (`docs/WORKFLOW.md` step 4).
* **Stale reviews dismissed on push** (matters only if approvals are used later).
* **Required checks: `CI result` and `PR title`**, both from GitHub Actions
  (pinned to the Actions app, so a commit status can't fake them). Not
  "strict": a PR need not be rebased on the latest `main` before merging,
  because with many parallel PRs strict mode means endless rebases; CI also
  runs on `main` after each merge and nightly, which catches the rare
  semantic conflict.
* **Squash only, linear history, no force push, no deletion.**
* **No bypass list.** Not even admins can push to `main` or merge red. In a
  real emergency Michael can switch the ruleset to "Disabled" in Settings →
  Rules and back.

**Release tags** (`tools/github/ruleset_tags.json`, `refs/tags/v*`): tags can
be created but not moved or deleted, so a published version always points at
the same commit. Repository admins can bypass this one ruleset, only so a tag
that `release.yml` rejected (not on `main`, wrong version) can be deleted:
`git push origin :refs/tags/vX.Y.Z`. Never delete or move a tag that has a
published release. (Agents act through the admin account too, so this is a
process rule for them: agents never touch tags.)

### Applying them (owner action)

Agent sessions can't change repository settings (the session's GitHub proxy
refuses settings writes), so Michael runs the script once from a machine
with `gh auth login` as Desell:

```sh
tools/github/apply_repo_settings.sh --dry-run     # optional: print every call and JSON, change nothing
tools/github/apply_repo_settings.sh --no-checks   # now: everything except required checks
# after the PR that adds "CI result" and "PR title" is merged:
tools/github/apply_repo_settings.sh               # adds the required checks
```

The two steps exist because `CI result` and `PR title` don't exist until this
PR merges; requiring them earlier would block every open PR. After step 2, an
open PR that last ran CI before the merge needs a new push or the "Update
branch" button to report `CI result`. A plain re-run is not enough: it reuses
the PR's old merge commit and that commit's `ci.yml`. The script is idempotent and only reports what it set.

Labels and milestones are a separate script, `tools/github/setup_repo.sh`
(`docs/PROCESS.md`).

## 3. CI pipelines

| Workflow | Runs on | What it does |
|---|---|---|
| `ci.yml` | PRs, pushes to `main`, nightly 03:17 UTC, manual | Changed paths → Repo checks, Standards lint (`tools/lint.sh`, every PR, incl. CI tool tests), Blender pipeline, Godot import/tests/QA bot runs/budgets/profile/boot/export → Test report comment (PRs) → **`CI result`** |
| `pr-title.yml` | PR opened, edited, pushed | **`PR title`**: checks the title convention (§5) |
| `nightly.yml` | nightly 03:41 UTC, manual | History audit (large blobs, repo size); Workflow health (below); **the slot for QA's nightly jobs**: `qa` (`docs/QA.md` §5) |
| `release.yml` | tag `vX.Y.Z` | Builds and drafts a GitHub Release (§6) |
| `labeler.yml` | `Board trigger` finished (`workflow_run`), so every PR change but Dependabot's | Adds area/review labels from the changed paths (`.github/labeler.yml`, `docs/PROCESS.md` §2) |
| `board-trigger.yml` | PRs opened, edited, pushed, drafted, closed | Does nothing but name its run `... PR #N`, so `board.yml` hears about the PR (no permissions, no secrets) |
| `board.yml` | issues opened/closed/reopened, `Board trigger` finished (`workflow_run`), manual | Moves cards on the project board (`docs/PROCESS.md` §4.4, `tools/github/board_sync.py`) |

**One required check.** `CI result` needs every other CI job and passes only
when each one passed or was skipped on purpose (a job the path filter asked
for must have passed, not been skipped). Branch protection requires that
one name, so jobs can be added, renamed or split in `ci.yml` without touching
the ruleset. **When you add a job to `ci.yml`, add it to `result.needs`.**
The decision is `tools/ci/ci_result.py`.

**Superseded runs are not red.** A new push to a PR cancels that PR's older
run. That old run's `CI result` then asks the API for the PR's head: if a
newer commit replaced it, the check passes with a "Superseded" notice instead
of failing, and the test report comment is left for the new run. Only the
newest head's `CI result` counts, and branch protection only looks at that
one. A job that failed before the cancel still fails the old head, and a run
cancelled by hand (head unchanged) still fails.

**Workflow health.** A workflow that never starts (`startup_failure`, e.g. a
blocked trigger or invalid YAML) or never gets triggered shows no red check
on any PR, so rules that rely on it check nothing (the labeler, #51). The
nightly `Workflow health` job (`tools/ci/workflow_health.py`) fails when, in
the last 24 hours, a run ended in `startup_failure`, an open PR head has no
run of a workflow every PR head needs, or a `Board trigger` run was not
followed by its `workflow_run` workflows. Which workflows count is data:
`tools/ci/required_workflows.json`; add a workflow there when a rule starts
to rely on it. The merger can check one PR before merging:
`GH_TOKEN=$(gh auth token) python3 tools/ci/workflow_health.py --pr <n>`.

**Path filtering without stuck checks.** The `Changed paths` job
(`tools/ci/changed_paths.sh`) decides per PR: docs, Markdown, `.github/`
metadata and `tools/github/` skip the Godot job; only `art/`, `tools/blender/`,
`tools/perf/`, `assets/models/`, the palette JSON and `.gitattributes` run the
Blender job; a change to `ci.yml` or `tools/ci/` runs everything. Filters live
in a job, not under `on: paths`, because a workflow skipped that way never
reports and a required check would wait forever. Pushes to `main`, the nightly
and manual runs always run everything.

**Speed and caching.**
* Godot binary and export templates: cached per version (`.godot-version`).
* Godot import cache `.godot/`: restored from the last run, so Godot re-imports
  only changed assets. The key covers `project.godot`, every `.import`,
  `assets/` and addon scripts.
* pip cache for `bpy`; LFS objects cached by the set of LFS file ids.
* A new push to a PR cancels that PR's older run (its `CI result` passes as
  superseded, above); runs on `main` are never cancelled (each gets its own
  concurrency group).

**Security.**
* `permissions: contents: read` or less at the top of every workflow
  (`board.yml` and `labeler.yml` use `permissions: {}`); a job that needs
  more says so on the job. Known exceptions that write: `release.yml`
  (`contents: write`, to create the draft release), `labeler.yml`
  (`pull-requests: write` on its job, via `workflow_run` from `main`, which
  is safe because it never checks out PR code and takes only the PR's
  number), and any QA job that comments a test report on a PR (`pull-requests: write`, on that job only). Every new
  exception is listed here. `board.yml` gives `GITHUB_TOKEN` no permissions
  at all; it writes to the project board with its own token (below).
* No workflow uses `pull_request_target`: GitHub blocks it by default in
  public repos, so the run ends in `startup_failure`. A PR workflow that has to
  write runs on `workflow_run` after the permission-less `board-trigger.yml`
  (as `board.yml` and `labeler.yml` do).
* Every action is pinned to a full commit SHA with the version in a comment.
  `tools/ci/check_repo.py` enforces this and the rule above, and one SHA per
  action across all workflows.
  Dependabot (`.github/dependabot.yml`) bumps them weekly in one grouped PR.
* **Action source for agents.** Agent sessions can't read other GitHub repos,
  so each pinned action's `action.yml` (inputs, defaults, outputs, how it
  runs) is snapshotted at its pinned SHA in `tools/ci/actions/<owner>/<repo>/`,
  listed in `tools/ci/actions/pins.json`. Read it there instead of relying on
  memory. `check_repo.py` fails when a pin has no snapshot at that SHA, so a
  Dependabot bump needs `python3 tools/ci/vendor_actions.py` run and committed
  on its branch (the diff then shows what changed in the action's interface).
  **Owner: the lead developer.** When the weekly Dependabot `actions` PR
  opens, the project manager briefs a lead-developer session with that PR and
  explicit leave to push to its `dependabot/*` branch. The session runs the
  script, commits the snapshots (`Deps: refresh action snapshots`), pushes,
  and says on the PR what changed in each `action.yml`. Dependabot stops
  rebasing a branch once someone else has pushed to it, so after that the
  session merges `main` into it by hand when needed.
  For an action's code or README, beyond `action.yml`, see the open question
  in STATUS (read access to public action repos is Michael's call).
* Checkouts use `persist-credentials: false` so later steps can't reuse the token.
* Secrets live in **environments that only `main` may use**, never as plain
  repository secrets, so a workflow pushed on another branch can't read them.
  A secret is never used in a `pull_request_target` job that checks out or
  runs PR code. Today there is one:
  * **`PROJECT_TOKEN`** in the `project-board` environment, used only by
    `board.yml`. It is a *classic* personal access token with only the
    `project` scope (GitHub's fine-grained tokens can't reach a user-owned
    project). That scope lets it read and change **every** GitHub Project the
    owner has, and nothing else: no code, no settings, no other repo data
    beyond what is public. `board.yml` runs from `main` (on `issues` and
    `workflow_run`, never `pull_request_target`), checks out only
    `tools/github/board_sync.py` from `main`, and takes nothing from a PR
    but its number, so a PR can't change what runs with the token. `tools/github/apply_repo_settings.sh` creates
    the environment and its `main`-only rule; the owner adds the secret:
    1. <https://github.com/settings/tokens/new> (Settings → Developer settings
       → Personal access tokens → **Tokens (classic)**). Note
       `nullfront board`, expiration 1 year, tick only **project**.
    2. `gh secret set PROJECT_TOKEN --env project-board -R desell/nullfront`
       and paste it (or repo Settings → Environments → `project-board` →
       Add environment secret).
    3. When it expires the Board runs fail with an HTTP 401; make a new one
       and repeat step 2.
* Untrusted text (PR titles) reaches scripts through `env:`, never `${{ }}`
  pasted into `run:`.

**Artifacts.** `nullfront-builds` is kept 7 days for PRs and 14 days on `main`;
`perf-reports` 30 days (PERFORMANCE.md compares against it). The repo is
public, so Actions minutes and artifact storage are free, but short retention
keeps the Actions tab usable. Releases (§6) are the permanent builds.

**Nightly slot for QA.** `nightly.yml` is where slow checks go (soak tests,
long profiles, full-history audits). Add jobs under the `# QA:` line; don't create a second
nightly workflow or schedule. Nightly
jobs are not required checks; a failure shows in the Actions tab and GitHub
emails the owner. CI itself also runs nightly on `main` (`ci.yml` schedule),
so a breakage from a dependency or runner change is noticed within a day.

## 4. Git LFS

**What is in LFS** (`.gitattributes`): Blender `.blend` sources, and the large
or editable source formats (`.fbx .obj .psd .kra .xcf .exr .hdr .tga .tif`,
`.wav .flac .aif`, `.mp4 .mov`, Substance `.spp .sbsar`, `.zip .7z`).

**What deliberately is not**: game-ready exports and docs images (`.glb`,
`.png`, `.jpg`, `.ogg`, fonts). They are small, Godot imports them in CI
without LFS, and git delta-compresses nothing in LFS. Today the whole repo is
about 21 MB; the biggest blobs are the twelve concept images in `docs/art/`
(1–1.5 MB each, about 14 MB together). That is fine for git.

**Quota risk.** LFS storage and bandwidth count against the owner's GitHub
account (GitHub Free includes a small monthly allowance; current numbers on
[GitHub's LFS billing page](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)).
Every LFS download counts, including CI and every fresh agent clone; over the
bandwidth quota without a payment method, LFS is switched off until the next
month. Today LFS holds 5 files, about 0.6 MB, so the risk is far off. To keep
it that way:
* CI pulls LFS only in the Blender job, and from cache when unchanged.
* Never put builds, videos of gameplay or renders in the repo, LFS or not:
  builds go to Releases (§6), screenshots stay small PNGs.
* If `.blend` sources grow past a few hundred MB, consider a budget on the LFS
  billing page so the owner gets an alert before the quota.

**Checks.**
* `tools/ci/check_lfs_pointers.sh` (CI): an LFS-tracked file committed without
  LFS fails.
* `tools/ci/check_large_files.sh` (CI): any non-LFS file over **5 MB** fails,
  over 2 MB warns. With `--history` it scans every blob ever committed
  (nightly). Fix: add the type to `.gitattributes` LFS, or shrink or drop the file.
* LFS files must stay out of Godot-imported folders: CI's Godot job checks out
  without LFS, so an LFS `.wav` or `.exr` under `assets/` would import as a
  pointer and fail. `art/` and `docs/` have a `.gdignore`. If the game needs
  audio, ship `.ogg` (normal blob) and keep the `.wav` master in `art/`.

## 5. Commits, PR titles and branches

* **Squash merges**, so the PR title is the commit on `main`. Titles follow
  **`<Scope>: <summary>`**, matching the history so far (`M1: ship interior...`,
  `Docs: ...`, `Branding: ...`):
  `M<n>` (milestone work), `Docs`, `Design`, `Art`, `Branding`, `Engine`, `UX`,
  `Perf`, `QA`, `CI`, `Repo`, `Process`, `Standards`, `Tools`, `Fix`, `Deps`,
  `Release`, `Revert`. Summary in plain words, no trailing period, at most 100
  characters. GitHub's Revert button title, `Revert "<original title>"`, is
  accepted as is.
  `pr-title.yml` enforces it. This is deliberately not Conventional Commits:
  the scopes say which part of the game changed, which is what the changelog
  needs.
* Commits inside a PR: small, "what and why" (`docs/WORKFLOW.md`); they are
  kept in the squash commit's body.
* Branches: `claude/<topic>` for agent work, anything for Michael's own; deleted
  on merge. Never push to `main`.

## 6. Versions and releases

* **SemVer tags `vX.Y.Z`**, `0.x` until the first public build. A finished
  milestone bumps the minor: M1 → `v0.1.0`, M2 → `v0.2.0`; fixes between
  milestones bump the patch. `config/version` in `project.godot` is the
  version source and must match the tag.
* **Cutting a release:**
  1. PR `Release: vX.Y.Z` that sets `config/version="X.Y.Z"` in `project.godot`
     and adds the release as a Done line in `docs/done/`; merge it.
  2. Check the version first (`grep config/version project.godot` on
     `origin/main` must say `X.Y.Z`), then tag the merge commit on `main` and
     push the tag:
     `git tag -a vX.Y.Z -m "vX.Y.Z" origin/main && git push origin vX.Y.Z`.
  3. `release.yml` checks the tag is on `main` and matches `project.godot`,
     runs the tests, exports Linux and Windows, packages them with
     `SHA256SUMS.txt` and opens a **draft** release with generated notes
     (`0.x` versions are marked pre-release).
  4. Michael reads the draft and publishes it.
  5. If `release.yml` rejects the tag, delete it (`git push origin
     :refs/tags/vX.Y.Z`; admins only, see §2), fix the cause and tag again.
* **Changelog:** the release notes, generated from squash-merged PR titles and
  grouped by the `area:*`/`type:*` labels (`.github/release.yml`). No
  hand-written CHANGELOG file to keep in sync.

## 7. Hygiene

* `.gitignore`: Godot's `.godot/` cache, `build/` and `dist/`, every Blender
  backup (`.blend1` … `.blend32`, `.blend@`, `quit.blend`), key and keystore
  files, `.env`, editor and OS files, merge leftovers. Godot 4's `*.import`
  files next to assets **are committed** (they hold import settings); only the
  Godot 3 `.import/` folder is ignored.
* `.gitattributes`: LF everywhere (`* text=auto eol=lf`, explicit for Godot,
  Python, shell, YAML), CRLF only for `.bat`; binary types marked binary.
* History audit (2026-12-14): linear on `main` (squash merges only), no blob
  over 1.5 MB, no LFS file committed raw, no credentials found by a pattern
  scan over all refs. Secret scanning with push protection is on.
* Security reports: `SECURITY.md`.

## 8. Changing this setup

Repo settings, rulesets and workflows go through the normal PR flow like code.
Change the JSON or the workflow, explain why in the PR, and after merge the
owner re-runs `tools/github/apply_repo_settings.sh`.

**After-merge check.** Some workflows only ever run from `main`: anything on
`workflow_run`, `issues`, `schedule` or `workflow_dispatch`, and any job that
only runs on `push` to `main` (today `board.yml`, `labeler.yml`, `nightly.yml`,
CI's nightly run and `release.yml`). A PR that changes one can't be fully tested
before merge (#48 needed a fix, #49, found only after it merged). So:

1. The developer adds an **After-merge check** section to the PR body naming
   the first run after merge that exercises the change: the workflow, the
   event that starts it (e.g. "the next PR push", "tonight's 03:41 UTC
   nightly", "a manual dispatch") and what a good result looks like.
2. After merging, the merger finds that run (or starts it, for a manual
   dispatch) and reports its result and link in the merge report, the same
   way as `main`'s CI result. A failed or missing run is reported like a red
   `main`, and the PR's developer fixes it in a new PR.
