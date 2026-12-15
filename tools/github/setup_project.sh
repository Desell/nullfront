#!/usr/bin/env bash
# GraphQL queries are single-quoted on purpose ($vars are GraphQL, not shell),
# and "a && echo ok || manual ..." only reports, so C running after A is fine.
# shellcheck disable=SC2016,SC2015
# Creates the "Nullfront" GitHub Project (v2) board described in
# docs/PROCESS.md §4.4 and adds every issue of the repo to it.
#
# Run once, on your own machine, with a token that has the `project` scope:
#   gh auth refresh -s project
#   tools/github/setup_project.sh [--dry-run] [owner] [owner/repo]
#
# --dry-run prints every change it would make and changes nothing.
# Safe to re-run: it reuses the project, fields and views it finds, adds only
# missing issues, and fills Status, Area and Size only where they are empty,
# so cards already moved on the board keep their column.
# Steps the API refuses (Status options, views) are reported as MANUAL.
set -uo pipefail

DRY=0
if [[ "${1:-}" == "--dry-run" ]]; then DRY=1; shift; fi
OWNER="${1:-Desell}"
REPO="${2:-desell/nullfront}"
TITLE="Nullfront"

# Runs a command that changes something, or only prints it in a dry run.
change() {
  if (( DRY )); then echo "DRY-RUN: would ${CHANGE_DESC:-run: $*}" >&2; return 0; fi
  "$@"
}

die() { echo "ERROR: $*" >&2; exit 1; }
manual() { echo "MANUAL: $*" >&2; }
command -v jq >/dev/null || die "jq is required"
gh auth status 2>&1 | grep -q "'project'" || \
  echo "note: if a step fails with a scope error, run: gh auth refresh -s project" >&2

# 1. Project ------------------------------------------------------------------
NUMBER=$(gh project list --owner "$OWNER" --format json --limit 100 \
  | jq -r --arg t "$TITLE" '.projects[] | select(.title == $t) | .number' | head -1)
if [[ -z "$NUMBER" ]]; then
  if (( DRY )); then
    echo "DRY-RUN: would create project '$TITLE' for $OWNER, add Status columns, Area/Size fields, views, and all issues of $REPO"
    exit 0
  fi
  NUMBER=$(gh project create --owner "$OWNER" --title "$TITLE" --format json | jq -r .number) \
    || die "could not create the project (missing 'project' scope?)"
  echo "created project #$NUMBER"
else
  echo "using project #$NUMBER"
fi
PROJECT_ID=$(gh project view "$NUMBER" --owner "$OWNER" --format json | jq -r .id)
if (( DRY )); then echo "DRY-RUN: would link $REPO to the project (if not linked yet)"
else gh project link "$NUMBER" --owner "$OWNER" --repo "$REPO" >/dev/null 2>&1 || true; fi
CHANGE_DESC="set the project description" change gh project edit "$NUMBER" --owner "$OWNER" \
  --description "Backlog and board for Nullfront. Process: docs/PROCESS.md" >/dev/null || true

fields() { gh project field-list "$NUMBER" --owner "$OWNER" --format json --limit 100; }

# 2. Status columns -----------------------------------------------------------
STATUS_ID=$(fields | jq -r '.fields[] | select(.name == "Status") | .id')
WANT='["Backlog","Ready","In progress","In review","Done"]'
HAVE=$(fields | jq -c '[.fields[] | select(.name == "Status") | .options[].name]')
if [[ "$HAVE" != "$WANT" ]] && (( DRY )); then
  echo "DRY-RUN: would set Status options to $WANT (now $HAVE)"
elif [[ "$HAVE" != "$WANT" ]]; then
  # Replaces the options, which clears Status on existing cards: only done
  # while the columns are not yet the ones above (normally the first run).
  gh api graphql -f query='
    mutation($field: ID!) {
      updateProjectV2Field(input: {fieldId: $field, singleSelectOptions: [
        {name: "Backlog",     color: GRAY,   description: "Filed, not ready"},
        {name: "Ready",       color: BLUE,   description: "Meets the Definition of Ready"},
        {name: "In progress", color: YELLOW, description: "A developer has a branch"},
        {name: "In review",   color: ORANGE, description: "PR open, reviewers routed"},
        {name: "Done",        color: GREEN,  description: "Meets the Definition of Done"}
      ]}) { projectV2Field { ... on ProjectV2SingleSelectField { id } } }
    }' -f field="$STATUS_ID" >/dev/null \
    && echo "status columns set" \
    || manual "set the Status options to Backlog, Ready, In progress, In review, Done (Status field settings)"
fi

# 3. Area and Size fields -----------------------------------------------------
ensure_field() { # name options-csv
  if ! fields | jq -e --arg n "$1" '.fields[] | select(.name == $n)' >/dev/null; then
    CHANGE_DESC="create field $1 ($2)" change gh project field-create "$NUMBER" --owner "$OWNER" --name "$1" \
      --data-type SINGLE_SELECT --single-select-options "$2" >/dev/null \
      && { (( DRY )) || echo "field $1 created"; } || manual "create single-select field $1 with: $2"
  fi
}
ensure_field "Area" "engine,art,ux,design,tooling,process"
ensure_field "Size" "XS,S,M,L"

# 4. Views --------------------------------------------------------------------
view() { # name layout
  if (( DRY )); then echo "DRY-RUN: would create view '$1' ($2)"; return 0; fi
  gh api graphql -f query='
    mutation($p: ID!, $n: String!, $l: ProjectV2ViewLayout!) {
      createProjectV2View(input: {projectId: $p, name: $n, layout: $l}) { projectV2View { id } }
    }' -f p="$PROJECT_ID" -f n="$1" -f l="$2" >/dev/null 2>&1 \
    && echo "view $1 created" || manual "add view '$1' ($2) with + New view"
}
EXISTING_VIEWS=$(gh api graphql -f query='query($p: ID!) { node(id: $p) { ... on ProjectV2 { views(first: 20) { nodes { name } } } } }' \
  -f p="$PROJECT_ID" --jq '[.data.node.views.nodes[].name]' 2>/dev/null || echo '[]')
for v in "Board:BOARD_LAYOUT" "Backlog:TABLE_LAYOUT" "Roadmap:ROADMAP_LAYOUT"; do
  name="${v%%:*}"; layout="${v#*:}"
  echo "$EXISTING_VIEWS" | jq -e --arg n "$name" 'index($n)' >/dev/null || view "$name" "$layout"
done
manual "in each view: Board = group by Status; Backlog = group by Milestone, show Area and Size; Roadmap = by Milestone"

# 5. Add missing issues; fill only empty Status, Area and Size ---------------
F=$(fields)
fid() { jq -r --arg n "$1" '.fields[] | select(.name == $n) | .id' <<<"$F"; }
oid() { jq -r --arg n "$1" --arg o "$2" '.fields[] | select(.name == $n) | .options[] | select(.name == $o) | .id' <<<"$F"; }
set_select() { # item field option label
  local f o; f=$(fid "$2"); o=$(oid "$2" "$3")
  if [[ -z "$f" || -z "$o" ]]; then
    (( DRY )) && echo "DRY-RUN: would set $2 = $3 on $4 (field or option is created by this run)"
    return 0
  fi
  CHANGE_DESC="set $2 = $3 on $4" change gh project item-edit --project-id "$PROJECT_ID" --id "$1" \
    --field-id "$f" --single-select-option-id "$o" >/dev/null
}

# Items already on the board: {url: {id, Status, Area, Size}}
EXISTING=$(gh api graphql --paginate -f p="$PROJECT_ID" -f query='
  query($p: ID!, $endCursor: String) {
    node(id: $p) { ... on ProjectV2 { items(first: 100, after: $endCursor) {
      pageInfo { hasNextPage endCursor }
      nodes { id content { ... on Issue { url } }
        fieldValues(first: 20) { nodes { ... on ProjectV2ItemFieldSingleSelectValue {
          name field { ... on ProjectV2FieldCommon { name } } } } } } } } }
  }' --jq '.data.node.items.nodes[]
    | select(.content.url != null)
    | {key: .content.url, value: ({id: .id} + ([.fieldValues.nodes[] | select(.field != null) | {key: .field.name, value: .name}] | from_entries))}' \
  | jq -s 'from_entries') || die "could not read the project's items"

page=1
while :; do
  batch=$(gh api "repos/$REPO/issues?state=all&per_page=100&page=$page")
  [[ $(jq length <<<"$batch") -eq 0 ]] && break
  while read -r issue; do
    url=$(jq -r .html_url <<<"$issue")
    label=$(jq -r '"#\(.number) \(.title)"' <<<"$issue")
    item=$(jq -r --arg u "$url" '.[$u].id // empty' <<<"$EXISTING")
    if [[ -z "$item" ]]; then
      if (( DRY )); then
        echo "DRY-RUN: would add $label"; item="(new)"
      else
        item=$(gh project item-add "$NUMBER" --owner "$OWNER" --url "$url" --format json | jq -r .id) || continue
        echo "added $label"
      fi
    fi
    has() { jq -e --arg u "$url" --arg f "$1" '.[$u][$f] // empty' <<<"$EXISTING" >/dev/null; }
    status=$([[ $(jq -r .state <<<"$issue") == closed ]] && echo Done || echo Backlog)
    has Status || set_select "$item" Status "$status" "$label"
    area=$(jq -r '[.labels[].name | select(startswith("area:"))][0] // empty | sub("area:"; "")' <<<"$issue")
    [[ -n "$area" ]] && ! has Area && set_select "$item" Area "$area" "$label"
    size=$(jq -r '[.labels[].name | select(startswith("size:"))][0] // empty | sub("size:"; "")' <<<"$issue")
    [[ -n "$size" ]] && ! has Size && set_select "$item" Size "$size" "$label"
  done < <(jq -c '.[] | select(.pull_request | not)' <<<"$batch")
  page=$((page + 1))
done

URL=$(gh project view "$NUMBER" --owner "$OWNER" --format json | jq -r .url)
echo
echo "Board: $URL"
manual "Project settings > Workflows: turn on Auto-add to project (repo:$REPO is:issue,pr is:open), Item closed -> Done, Pull request merged -> Done, Item reopened -> Backlog; turn OFF Item added to project and Pull request linked to issue (.github/workflows/board.yml does them)"
manual "add the PROJECT_TOKEN secret for .github/workflows/board.yml (docs/REPO.md section 3)"
