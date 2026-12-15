# Claude Code best practices adopted: hooks, slim CLAUDE.md, path-scoped rules

* **Date:** 2026-12-15
* **By:** Michael

The best-practices research recommended these changes, and Michael approved implementing all of them as an exception to the A13 freeze on new process rules ("Then lets implement all findings"). CLAUDE.md links the GDD instead of importing it. Hooks enforce the setup and lint-before-push rules for Claude sessions (scripts in `tools/claude/hooks/`), and art and UI rules live in path-scoped `.claude/rules/` files (PR #104).
