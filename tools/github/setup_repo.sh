#!/usr/bin/env bash
# Creates or updates the labels and milestones used by docs/PROCESS.md §4.
# Idempotent: safe to run again. Needs only repository access (gh api).
# Usage: tools/github/setup_repo.sh [owner/repo]
set -euo pipefail

REPO="${1:-desell/nullfront}"

label() { # name color description
  if gh api "repos/$REPO/labels/$(printf %s "$1" | jq -sRr @uri)" >/dev/null 2>&1; then
    gh api -X PATCH "repos/$REPO/labels/$(printf %s "$1" | jq -sRr @uri)" \
      -f color="$2" -f description="$3" >/dev/null
  else
    gh api -X POST "repos/$REPO/labels" -f name="$1" -f color="$2" -f description="$3" >/dev/null
  fi
  echo "label  $1"
}

# area:* (what a PR or issue touches)
label "area:engine"  "1d76db" "GDScript, scenes, data, tests, shaders"
label "area:art"     "e99695" "Blender sources, exports, materials, asset pipeline"
label "area:ux"      "0e8a16" "UI, HUD, diegetic screens, input, branding"
label "area:design"  "5319e7" "GDD, PLAN, concept art"
label "area:tooling" "6e7781" "CI, tools, addons, repo config"
label "area:process" "c5def5" "CLAUDE.md, WORKFLOW, PROCESS, standards docs"

# type:*
label "type:pbi"       "0052cc" "Backlog item / user story"
label "type:milestone" "000000" "PLAN milestone (epic)"
label "type:bug"       "d73a4a" "Doesn't work as the GDD/PLAN says"
label "type:spike"     "fbca04" "Time-boxed research or stress test"
label "type:decision"  "d4c5f9" "Open question for Michael"

# size:*
label "size:XS" "ededed" "Under 2 hours"
label "size:S"  "d4d4d4" "Up to half a day"
label "size:M"  "bdbdbd" "Up to 2 days"
label "size:L"  "9e9e9e" "Up to a week (split anything bigger)"

# status:* (column state lives on the board; these flag exceptions)
label "status:blocked"         "b60205" "Waiting on another item"
label "status:needs-decision"  "f9d0c4" "Waiting on a decision by Michael"

# review:* (review lenses, docs/PROCESS.md §2)
label "review:code"         "bfdadc" "Needs code review (lead developer checklist)"
label "review:architecture" "bfdadc" "Needs architecture review"
label "review:performance"  "bfdadc" "Needs performance review (PERFORMANCE.md §6)"
label "review:asset"        "bfdadc" "Needs asset review (Appendix A, pipeline)"
label "review:ux"           "bfdadc" "Needs UX review"
label "review:design"       "bfdadc" "Needs design-fidelity review against the GDD"
label "review:lead-dev"     "bfdadc" "Needs lead developer review (tooling, process)"

milestone() { # title description
  local num
  num=$(gh api "repos/$REPO/milestones?state=all&per_page=100" \
    --jq ".[] | select(.title == \"$1\") | .number")
  if [[ -n "$num" ]]; then
    gh api -X PATCH "repos/$REPO/milestones/$num" -f description="$2" >/dev/null
  else
    gh api -X POST "repos/$REPO/milestones" -f title="$1" -f description="$2" >/dev/null
  fi
  echo "milestone  $1"
}

milestone "M0 — Foundations & Pipeline" "Godot project, Blender → Godot pipeline, flat-shaded materials, CI. docs/PLAN.md M0."
milestone "M1 — Ship Interior & First-Person Movement" "4-room ship greybox, player controller, interactables, decoupled interior/exterior. docs/PLAN.md M1."
milestone "M2 — Bridge: Flight, Star Map & Time/Fuel Planner" "Orbital phase: real-time flight, fast travel in time chunks, countdown, planner, scans, jump. docs/PLAN.md M2."
milestone "M3 — Planetary Landing Zone Prototype" "One biome, descent commitment, 1.5–2 km² zone, extraction timer. docs/PLAN.md M3."
milestone "M4 — Refinery, Cargo & the 4 Currencies" "Items refine into the 4 currencies; cargo grid; sinks wired. docs/PLAN.md M4."
milestone "M5 — Ship Systems & Home" "Breakers, valves, failures with diagnostic cues, repairs, galley and bunk buffs. docs/PLAN.md M5."
milestone "M6 — Death, Downed State & Bio-Core Recovery" "Downed, Bio-Core haul, Reconstitution Pod, Recall Drone. docs/PLAN.md M6."
milestone "M7 — Multiplayer Co-op (1–4)" "Host-based co-op, replication, shared clocks. docs/PLAN.md M7."
milestone "M8 — Merits & Flaws + Equipment Loadouts" "Point-buy traits and gear-driven roles, no classes. docs/PLAN.md M8."
milestone "M9 — The Nothing: Visuals & Pressure" "The storm in orbit and on surfaces, performance-budgeted. docs/PLAN.md M9."
milestone "M10 — Expedition Structure & Meta-Progression" "6–8 sector runs, persistent ship, sidegrades, lore. docs/PLAN.md M10."
milestone "M11 — Content Build-out & Polish" "All biomes, item roster, audio, onboarding, polish. docs/PLAN.md M11."
