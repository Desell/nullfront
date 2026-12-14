#!/usr/bin/env bash
# Decides which heavy CI jobs a pull request needs, from the files it changes.
# Writes godot=true|false and blender=true|false to $GITHUB_OUTPUT (or stdout).
# Anything that is not a pull request (push to main, nightly, manual) runs all.
#
# Env: EVENT (github.event_name), BASE_SHA (the PR's base commit).
# Local use: EVENT=pull_request BASE_SHA=$(git merge-base origin/main HEAD) tools/ci/changed_paths.sh
set -euo pipefail
cd "$(dirname "$0")/../.."  # repo root

out="${GITHUB_OUTPUT:-/dev/stdout}"
emit() { echo "godot=$1" >> "$out"; echo "blender=$2" >> "$out"; }

if [[ "${EVENT:-}" != "pull_request" || -z "${BASE_SHA:-}" ]]; then
  echo "Not a pull request: running every job."
  emit true true
  exit 0
fi

files="$(git diff --name-only "$BASE_SHA"...HEAD)"
echo "Changed files:"
while IFS= read -r f; do echo "  $f"; done <<< "$files"

# Changing CI itself runs everything.
ci_paths='^(\.github/workflows/ci\.yml$|tools/ci/)'
# Files that never affect the game build: docs, Markdown, GitHub metadata and
# other workflows, repo admin scripts. Everything else (including unknown
# paths) runs the Godot job.
non_game='^(docs/|[^/]*\.md$|LICENSE$|\.github/|tools/github/)'
# Files the Blender pipeline reads or writes.
blender_paths='^(art/|tools/blender/|tools/perf/|assets/models/|assets/materials/palette/palette\.json$|\.gitattributes$)'

godot=false
blender=false
while IFS= read -r f; do
  [[ -z "$f" ]] && continue
  if [[ "$f" =~ $ci_paths ]]; then godot=true; blender=true; continue; fi
  [[ "$f" =~ $non_game ]] || godot=true
  [[ "$f" =~ $blender_paths ]] && blender=true
done <<< "$files"

echo "godot=$godot blender=$blender"
emit "$godot" "$blender"
