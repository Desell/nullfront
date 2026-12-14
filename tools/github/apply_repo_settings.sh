#!/usr/bin/env bash
# Applies the repository settings and rulesets described in docs/REPO.md §1–2.
# Idempotent: safe to run again; it updates rulesets by name. Needs a token
# with admin rights on the repo (the owner's `gh auth login`).
#
# Usage: tools/github/apply_repo_settings.sh [--no-checks] [owner/repo]
#   --no-checks  apply the main ruleset WITHOUT required status checks. Use it
#                only before the "CI result" and "PR title" jobs exist on main,
#                so open PRs that never ran them are not blocked.
# Labels and milestones are a separate script: tools/github/setup_repo.sh.
set -euo pipefail
cd "$(dirname "$0")"

checks=1
if [[ "${1:-}" == "--no-checks" ]]; then checks=0; shift; fi
REPO="${1:-desell/nullfront}"

echo "== Repository settings ($REPO)"
# Squash only: one commit per PR on main, titled by the PR title
# (docs/REPO.md §5). Merged branches are deleted automatically.
gh api -X PATCH "repos/$REPO" \
  -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
  -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=COMMIT_MESSAGES \
  -F delete_branch_on_merge=true -F allow_update_branch=true -F allow_auto_merge=false \
  -F has_wiki=false \
  --jq '"squash=\(.allow_squash_merge) merge=\(.allow_merge_commit) rebase=\(.allow_rebase_merge) delete_branch_on_merge=\(.delete_branch_on_merge)"'

echo "== Security features"
gh api -X PUT "repos/$REPO/vulnerability-alerts" && echo "dependabot alerts: on"
gh api -X PUT "repos/$REPO/automated-security-fixes" && echo "dependabot security updates: on"
gh api -X PUT "repos/$REPO/private-vulnerability-reporting" && echo "private vulnerability reporting: on"
gh api -X PATCH "repos/$REPO" --input - --jq '.security_and_analysis | to_entries | map("\(.key)=\(.value.status)") | join(" ")' <<'JSON'
{ "security_and_analysis": {
    "secret_scanning": { "status": "enabled" },
    "secret_scanning_push_protection": { "status": "enabled" } } }
JSON

echo "== Actions: read-only GITHUB_TOKEN by default, workflows can't approve PRs"
gh api -X PUT "repos/$REPO/actions/permissions/workflow" \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
echo "default_workflow_permissions=read"

upsert_ruleset() { # json-file [jq-filter]
  local body name id
  body="$(jq "${2:-.}" "$1")"
  name="$(jq -r .name <<< "$body")"
  id="$(gh api "repos/$REPO/rulesets?per_page=100" --jq ".[] | select(.name == \"$name\") | .id")"
  if [[ -n "$id" ]]; then
    gh api -X PUT "repos/$REPO/rulesets/$id" --input - <<< "$body" --jq '"updated ruleset \(.name) (#\(.id))"'
  else
    gh api -X POST "repos/$REPO/rulesets" --input - <<< "$body" --jq '"created ruleset \(.name) (#\(.id))"'
  fi
}

echo "== Rulesets"
if (( checks )); then
  upsert_ruleset ruleset-main.json
else
  echo "(--no-checks: main ruleset without required status checks)"
  upsert_ruleset ruleset-main.json 'del(.rules[] | select(.type == "required_status_checks"))'
fi
upsert_ruleset ruleset-tags.json
echo "Done. Check: https://github.com/$REPO/settings/rules"
