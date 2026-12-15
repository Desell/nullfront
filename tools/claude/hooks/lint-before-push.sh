#!/usr/bin/env bash
# PreToolUse hook on Bash (.claude/settings.json): before Claude runs a
# `git push`, run tools/lint.sh, the "run tools/lint.sh before every push"
# rule in CLAUDE.md. On a failure, exit 2 blocks the push and the lint output
# goes back to Claude, so formatting is fixed before CI sees it.
set -euo pipefail

cmd="$(jq -r '.tool_input.command // empty')"
# A git push anywhere in the command: `git push`, `git -C dir push`,
# `cd x && git push -u origin b`. Other commands pass straight through.
push_re='(^|[;&|(]|[[:space:]])git([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+push([[:space:]]|$)'
if ! [[ "$cmd" =~ $push_re ]]; then
  exit 0
fi

cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../../..}"
if ! out="$(tools/lint.sh 2>&1)"; then
  {
    echo "Push blocked: tools/lint.sh failed (CLAUDE.md: lint before every push)."
    echo "Fix it ('tools/lint.sh --fix' formats), commit, then push again."
    # Only the problems: drop the lines of checks that passed.
    grep -v -E '^(ok |Success: no problems|All checks passed|[0-9]+ files? (already formatted|would be left unchanged)|Ran [0-9]+ tests|OK$|-+$|vendor_actions:)' <<< "$out" | tail -n 60
  } >&2
  exit 2
fi
exit 0
