# Control-taking modes ship with a QA bot exit

* **Date:** 2026-12-16
* **By:** Michael

A mode that takes the player's controls (the helm, console focus, later
menus) ships with QaBot hooks to enter and leave it, and the random-play
monkey leaves it whenever it ends up there (CODING_STANDARDS §8, docs/QA.md
§4). Proposed in the PR #107 lead-dev review after the monkey got stuck at a
console. Asked whether this may join the coding standards with PR #107
despite the A13 freeze on new process rules, Michael: "Yes".
