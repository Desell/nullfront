#!/usr/bin/env bash
# SessionStart hook (.claude/settings.json): runs tools/setup_dev.sh, the
# "once per clone/session" rule in CLAUDE.md, so every Claude session has the
# pinned linters and the pre-commit hook. Fast when nothing changed: it reruns
# setup only when the pinned linter versions or this script changed since the
# last successful run, or when the pre-commit hook is off.
set -euo pipefail
cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../../..}"

# The pip install fills the system Python's package directory, so its record
# lives there too: a new container without the packages reruns setup.
purelib="$(python3 -I -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
hashes="$purelib/.nullfront-setup.sha256"

if [[ "$(git config --get core.hooksPath || true)" == ".githooks" ]] \
  && sha256sum --check --status "$hashes" 2> /dev/null; then
  exit 0
fi

rm -f "$hashes"
# Output goes to stderr so it shows in the transcript only on failure;
# stdout of a SessionStart hook is added to Claude's context.
tools/setup_dev.sh >&2
sha256sum "$PWD/tools/requirements-dev.txt" "$PWD/tools/setup_dev.sh" \
  "$PWD/tools/claude/hooks/session-start.sh" > "$hashes" 2> /dev/null || rm -f "$hashes"
