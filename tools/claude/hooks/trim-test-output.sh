#!/usr/bin/env bash
# Two roles, both for the GUT test run (a full run prints ~400 lines):
#
# 1. PreToolUse hook on Bash (.claude/settings.json), no arguments: when
#    Claude runs the GUT command line, rewrite the command to run through
#    this script. Any other command passes through unchanged.
# 2. Wrapper, with the test command as arguments: run it, keep the full log
#    in a file, and print only script errors, GUT's run summary (which lists
#    every failing test) and the log's path. The exit code is the test's.
set -euo pipefail

if (($# == 0)); then
  input="$(cat)"
  cmd="$(jq -r '.tool_input.command // empty' <<< "$input")"
  # Only a plain GUT run: no shell operators, redirects or expansions, so
  # appending it as arguments can't change what runs.
  safe='[^;&|<>`$#\\[:cntrl:]]*'
  pattern="^([^[:space:]]*/)?godot( $safe)? -s ([^[:space:]]*/)?(res://)?addons/gut/gut_cmdln\\.gd( $safe)?\$"
  if [[ "$cmd" =~ $pattern ]]; then
    self="$(printf '%q' "$(cd "$(dirname "$0")" && pwd)/$(basename "$0")")"
    jq --arg c "$self $cmd" \
      '{hookSpecificOutput: {hookEventName: "PreToolUse", updatedInput: (.tool_input + {command: $c})}}' \
      <<< "$input"
  fi
  exit 0
fi

log="$(mktemp "${TMPDIR:-/tmp}/gut-XXXXXX.log")"
status=0
"$@" > "$log" 2>&1 || status=$?
plain="$(sed 's/\x1b\[[0-9;]*m//g' "$log")"

errors="$(grep -E 'SCRIPT ERROR|Parse Error|Failed to load|Compile Error' <<< "$plain" | sort -u | head -n 20 || true)"
if [[ -n "$errors" ]]; then
  echo "Script errors (first 20, deduplicated):"
  echo "$errors"
  echo
fi
if grep -q '^= Run Summary' <<< "$plain"; then
  sed -n '/^= Run Summary/,$p' <<< "$plain" | grep -v -E '^GUT .* is now available|^=+$' | cat -s
else
  echo "No GUT run summary; last 60 lines:"
  tail -n 60 <<< "$plain"
fi
echo "Full output ($(wc -l < "$log") lines): $log"
exit "$status"
