#!/usr/bin/env bash
# Every standards check that runs without Godot, in one command.
# CI runs it on every PR; the pre-commit hook runs it on staged files.
#
#   tools/lint.sh            check the whole repo
#   tools/lint.sh --fix      format GDScript and Python in place, then check
#   tools/lint.sh --staged   check only staged GDScript/Python/shell files
#                            (repository checks always cover the whole repo)
#
# Needs: python3 -m pip install -r tools/requirements-dev.txt
# Rules: docs/CODING_STANDARDS.md. The Godot-side checks (typed GDScript,
# tests) run in CI's Godot job; see docs/CODING_STANDARDS.md §11.
set -euo pipefail
cd "$(dirname "$0")/.."

fix=0
staged=0
for arg in "$@"; do
  case "$arg" in
    --fix) fix=1 ;;
    --staged) staged=1 ;;
    -h | --help)
      sed -n '2,13p' "$0"
      exit 0
      ;;
    *)
      echo "unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

for tool in gdformat gdlint ruff; do
  if ! command -v "$tool" > /dev/null; then
    echo "lint: '$tool' not found. Run: python3 -m pip install -r tools/requirements-dev.txt" >&2
    exit 2
  fi
done
want_gdtoolkit="$(sed -n 's/^gdtoolkit==//p' tools/requirements-dev.txt)"
have_gdtoolkit="$(gdformat --version | awk '{print $2}')"
if [[ "$have_gdtoolkit" != "$want_gdtoolkit" ]]; then
  echo "lint: gdtoolkit $have_gdtoolkit installed, $want_gdtoolkit pinned; formatting may differ from CI." >&2
fi

# File lists (NUL-safe), never vendored code.
list() {
  if ((staged)); then
    git diff --cached --name-only --diff-filter=ACMR -z -- "$@"
  else
    git ls-files -z -- "$@"
  fi | { grep -zv '^addons/gut/' || true; }
}
mapfile -d '' gd_files < <(list '*.gd')
mapfile -d '' py_files < <(list '*.py')
mapfile -d '' sh_files < <(list '*.sh' '.githooks/*')

failed=0
step() {
  local name="$1"
  shift
  if "$@"; then
    echo "ok    $name"
  else
    echo "FAIL  $name" >&2
    failed=1
  fi
}

if ((${#gd_files[@]})); then
  if ((fix)); then gdformat "${gd_files[@]}"; fi
  step "gdformat (GDScript formatting)" gdformat --check "${gd_files[@]}"
  # tests/ has its own gdlintrc (GUT scripts have one public method per
  # test); gdlint reads the config from the directory it runs in.
  game_gd=()
  test_gd=()
  for f in "${gd_files[@]}"; do
    if [[ "$f" == tests/* ]]; then test_gd+=("$PWD/$f"); else game_gd+=("$f"); fi
  done
  if ((${#game_gd[@]})); then step "gdlint (GDScript lint)" gdlint "${game_gd[@]}"; fi
  if ((${#test_gd[@]})); then
    step "gdlint (GDScript lint, tests/)" bash -c 'cd tests && gdlint "$@"' _ "${test_gd[@]}"
  fi
fi
if ((${#py_files[@]})); then
  if ((fix)); then
    ruff format "${py_files[@]}"
    ruff check --fix "${py_files[@]}" || true
  fi
  step "ruff format (Python formatting)" ruff format --check "${py_files[@]}"
  step "ruff check (Python lint)" ruff check "${py_files[@]}"
fi
if ((${#sh_files[@]})); then
  if command -v shellcheck > /dev/null; then
    step "shellcheck (shell scripts)" shellcheck "${sh_files[@]}"
  else
    echo "skip  shellcheck not installed (pip install -r tools/requirements-dev.txt)" >&2
  fi
fi
step "repository rules (tools/ci/check_repo.py)" python3 tools/ci/check_repo.py
if ! ((staged)); then
  step "repository rule tests" python3 -m unittest discover -s tools/ci/tests -q
fi

if ((failed)); then
  echo "lint: problems found. 'tools/lint.sh --fix' fixes formatting; the rest is explained in docs/CODING_STANDARDS.md." >&2
  exit 1
fi
echo "lint: all checks passed"
