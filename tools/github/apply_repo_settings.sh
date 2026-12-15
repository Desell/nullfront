#!/usr/bin/env bash
# Applies the repository settings and rulesets described in docs/REPO.md §1–2.
# Idempotent: safe to run again; it updates rulesets by name. Needs a token
# with admin rights on the repo (the owner's `gh auth login`).
#
# Usage: tools/github/apply_repo_settings.sh [--dry-run] [--no-checks] [owner/repo]
#   --dry-run    change nothing: print every write call and its JSON body
#                (reads, such as finding a ruleset's id, still run).
#   --no-checks  apply the main ruleset WITHOUT required status checks. Use it
#                only before the "CI result" and "PR title" jobs exist on main,
#                so open PRs that never ran them are not blocked.
# Labels and milestones are a separate script: tools/github/setup_repo.sh.
set -euo pipefail
cd "$(dirname "$0")"

checks=1
dry=0
while [[ "${1:-}" == --* ]]; do
  case "$1" in
    --no-checks) checks=0 ;;
    --dry-run) dry=1 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
  shift
done
REPO="${1:-desell/nullfront}"

# Every write goes through w(). In --dry-run it prints the call and any body
# piped to it instead of sending them.
w() {
  if (( dry )); then
    echo "DRY RUN: gh $*"
    if [[ " $* " == *" --input - "* ]]; then sed 's/^/    /'; fi
    return 0
  fi
  gh "$@"
}

echo "== Repository settings ($REPO)"
# Squash only: one commit per PR on main, titled by the PR title
# (docs/REPO.md §5). Merged branches are deleted automatically.
w api -X PATCH "repos/$REPO" \
  -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
  -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=COMMIT_MESSAGES \
  -F delete_branch_on_merge=true -F allow_update_branch=true -F allow_auto_merge=false \
  -F has_wiki=false \
  --jq '"squash=\(.allow_squash_merge) merge=\(.allow_merge_commit) rebase=\(.allow_rebase_merge) delete_branch_on_merge=\(.delete_branch_on_merge)"'

echo "== Security features"
w api -X PUT "repos/$REPO/vulnerability-alerts" && echo "dependabot alerts: on"
w api -X PUT "repos/$REPO/automated-security-fixes" && echo "dependabot security updates: on"
w api -X PUT "repos/$REPO/private-vulnerability-reporting" && echo "private vulnerability reporting: on"
w api -X PATCH "repos/$REPO" --input - --jq '.security_and_analysis | to_entries | map("\(.key)=\(.value.status)") | join(" ")' <<'JSON'
{ "security_and_analysis": {
    "secret_scanning": { "status": "enabled" },
    "secret_scanning_push_protection": { "status": "enabled" } } }
JSON

echo "== Actions: read-only GITHUB_TOKEN by default, workflows can't approve PRs"
w api -X PUT "repos/$REPO/actions/permissions/workflow" \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
echo "default_workflow_permissions=read"

echo "== Environment project-board: holds PROJECT_TOKEN, usable from main only"
# The board workflow (.github/workflows/board.yml) reads its token from this
# environment. Only runs on main may use it, so a workflow pushed on another
# branch can't read the secret. The secret itself is added by the owner
# (docs/REPO.md §3): gh secret set PROJECT_TOKEN --env project-board
w api -X PUT "repos/$REPO/environments/project-board" --input - --jq '"environment \(.name)"' <<'JSON'
{ "deployment_branch_policy": { "protected_branches": false, "custom_branch_policies": true } }
JSON
if (( dry )) || ! gh api "repos/$REPO/environments/project-board/deployment-branch-policies" \
  --jq '.branch_policies[] | select(.name == "main" and .type == "branch") | .id' | grep -q .; then
  w api -X POST "repos/$REPO/environments/project-board/deployment-branch-policies" \
    -f name=main -f type=branch --jq '"branch policy: \(.name)"'
else
  echo "branch policy: main (already there)"
fi

upsert_ruleset() { # json-file [jq-filter]
  local body name id
  body="$(jq "${2:-.}" "$1")"
  name="$(jq -r .name <<< "$body")"
  id="$(gh api "repos/$REPO/rulesets?per_page=100" --jq ".[] | select(.name == \"$name\") | .id")"
  if [[ -n "$id" ]]; then
    w api -X PUT "repos/$REPO/rulesets/$id" --input - <<< "$body" --jq '"updated ruleset \(.name) (#\(.id))"'
  else
    w api -X POST "repos/$REPO/rulesets" --input - <<< "$body" --jq '"created ruleset \(.name) (#\(.id))"'
  fi
}

echo "== Rulesets"
if (( checks )); then
  upsert_ruleset ruleset_main.json
else
  echo "(--no-checks: main ruleset without required status checks)"
  upsert_ruleset ruleset_main.json 'del(.rules[] | select(.type == "required_status_checks"))'
fi
upsert_ruleset ruleset_tags.json
if (( dry )); then echo "Dry run: nothing was changed."; else echo "Done. Check: https://github.com/$REPO/settings/rules"; fi
