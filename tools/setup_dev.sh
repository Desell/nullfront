#!/usr/bin/env bash
# One-time setup for a clone (people and agent sessions alike): installs the
# pinned linters and turns on the pre-commit hook. Safe to run again.
#
#   tools/setup_dev.sh
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m pip install --quiet -r tools/requirements-dev.txt
git config core.hooksPath .githooks
echo "setup: linters installed, pre-commit hook on (.githooks/pre-commit)."
echo "setup: check everything with tools/lint.sh; fix formatting with tools/lint.sh --fix."
