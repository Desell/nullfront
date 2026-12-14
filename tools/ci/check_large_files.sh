#!/usr/bin/env bash
# Fails if a file committed as a normal git blob (not through LFS) is over the
# size limit, and warns above the warning size. Large binaries belong in LFS
# (.gitattributes) or outside the repo; see docs/REPO.md §4.
#
# Usage:
#   tools/ci/check_large_files.sh            # files in HEAD (CI)
#   tools/ci/check_large_files.sh --history  # every blob reachable from any ref
# Env: LARGE_FILE_MAX_KB (default 5120 = 5 MB), LARGE_FILE_WARN_KB (default 2048).
set -euo pipefail
cd "$(dirname "$0")/../.."  # repo root

max_kb="${LARGE_FILE_MAX_KB:-5120}"
warn_kb="${LARGE_FILE_WARN_KB:-2048}"
mode="${1:-tree}"

if [[ "$mode" == "--history" ]]; then
  # objectname, size, path; LFS pointers are tiny so they never trip this.
  list="$(git rev-list --objects --all \
    | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
    | awk '$1 == "blob" { $1 = ""; sub(/^ /, ""); print }')"
else
  # ls-tree: "mode type sha size<TAB>path" for each file in HEAD.
  list="$(git ls-tree -r -l HEAD | awk -F'\t' '{ split($1, m, " +"); print m[3], m[4], $2 }')"
fi

bad=0
while read -r _sha size path; do
  [[ -z "${size:-}" ]] && continue
  kb=$(( size / 1024 ))
  if (( kb > max_kb )); then
    echo "::error file=$path::$path is ${kb} KB, over the ${max_kb} KB limit for a non-LFS file. Track its type in .gitattributes (LFS) or keep it out of the repo (docs/REPO.md §4)."
    bad=1
  elif (( kb > warn_kb )); then
    echo "::warning file=$path::$path is ${kb} KB (warning above ${warn_kb} KB). Consider LFS or a smaller export."
  fi
done <<< "$list"

if (( bad )); then exit 1; fi
echo "No non-LFS file over ${max_kb} KB ($mode)."
