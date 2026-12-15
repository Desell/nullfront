# Pinned action snapshots

The `action.yml` of every third-party action our workflows use, copied at the
exact commit SHA each workflow pins it to, so agent sessions (which can't read
other GitHub repos) can see its inputs, defaults, outputs and how it runs.
`pins.json` lists action, SHA, version and file.

Don't edit these by hand. Refresh them after any pin changes (a Dependabot
bump, a new action): `python3 tools/ci/vendor_actions.py`. `tools/ci/check_repo.py`
fails while a pin has no snapshot at its SHA. Rules: `docs/REPO.md` §3.
