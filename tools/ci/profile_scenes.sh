#!/usr/bin/env bash
# Profiles every scene listed under "profile_scenes" in tools/perf/budgets.json
# with tools/godot/profile_scene.gd and fails if any is over its render budget
# (draw calls, primitives, objects; see docs/PERFORMANCE.md).
#
# Needs a display and Vulkan. CI uses Xvfb and Mesa's software Vulkan
# (lavapipe), which is slow but counts draw calls exactly like a real GPU.
# Frame times from CI are not meaningful and are not gated.
#
# Usage: tools/ci/profile_scenes.sh [out_dir]   (default build/perf)
set -euo pipefail
cd "$(dirname "$0")/../.."  # repo root

out_dir="${1:-build/perf}"
frames="${PROFILE_FRAMES:-120}"
warmup="${PROFILE_WARMUP:-30}"
mkdir -p "$out_dir"
out_dir="$(cd "$out_dir" && pwd)"
# Keep reports out of Godot's import and out of exported builds.
touch "$out_dir/.gdignore"

# A plain assignment, so set -e stops the script if the list can't be read.
scene_list="$(python3 -c '
import json
for key in json.load(open("tools/perf/budgets.json"))["profile_scenes"]:
    if not key.startswith("_"):
        print(key)
')"
mapfile -t scenes <<< "$scene_list"
if [[ -z "$scene_list" || ${#scenes[@]} -eq 0 ]]; then
  echo "::error::no scenes under profile_scenes in tools/perf/budgets.json"
  exit 1
fi

status=0
for scene in "${scenes[@]}"; do
  name="$(basename "$scene" .tscn)"
  echo "::group::profile $scene"
  xvfb-run -a -s "-screen 0 1920x1080x24" \
    godot --path . --audio-driver Dummy --resolution 1920x1080 \
    -s res://tools/godot/profile_scene.gd -- \
    "--scene=$scene" "--frames=$frames" "--warmup=$warmup" "--out=$out_dir/$name.json" \
    2>&1 | tee "$out_dir/$name.log" || status=1
  echo "::endgroup::"
  if grep -q "profile_scene: cannot load" "$out_dir/$name.log"; then
    echo "::error::$scene could not be loaded"; status=1
  elif ! grep -q "within budget" "$out_dir/$name.log"; then
    echo "::error::$scene is over its render budget (or the profiler failed; see the log)"; status=1
  fi
done
exit "$status"
