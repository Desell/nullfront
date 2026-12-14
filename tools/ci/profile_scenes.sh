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

out_dir="${1:-build/perf}"
frames="${PROFILE_FRAMES:-120}"
warmup="${PROFILE_WARMUP:-30}"
mkdir -p "$out_dir"
out_dir="$(cd "$out_dir" && pwd)"

mapfile -t scenes < <(python3 -c '
import json
for key in json.load(open("tools/perf/budgets.json"))["profile_scenes"]:
    if not key.startswith("_"):
        print(key)
')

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
  grep -q "within budget" "$out_dir/$name.log" || { echo "::error::$scene is over its render budget"; status=1; }
done
exit "$status"
