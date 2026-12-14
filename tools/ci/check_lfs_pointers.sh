#!/usr/bin/env bash
# Fails if a file that .gitattributes routes through Git LFS was committed as a
# raw blob (committed on a machine without `git lfs install`). Reads blobs from
# the index, so it works with or without LFS content checked out.
set -euo pipefail

bad=0
while IFS= read -r -d '' path; do
  filter="$(git check-attr filter -- "$path" | sed 's/.*: filter: //')"
  [ "$filter" = "lfs" ] || continue
  if ! git cat-file blob ":$path" | head -c 40 | grep -q '^version https://git-lfs'; then
    echo "::error file=$path::$path is LFS-tracked but committed as a raw blob. Run 'git lfs install', then 'git rm --cached \"$path\" && git add \"$path\"' and commit."
    bad=1
  fi
done < <(git ls-files -z)

if [ "$bad" -ne 0 ]; then
  exit 1
fi
echo "All LFS-tracked files are LFS pointers."
