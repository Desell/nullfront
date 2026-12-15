# Scene root scripts may be shared reusable classes

* **Date:** 2026-12-15
* **By:** Michael

ARCHITECTURE.md §5 is reworded: a scene's root script is either the scene's own class, named after the scene, or a reusable class named for what it does, which several scenes (such as the props) may share on purpose. No scenes are renamed. This answers Q1 of the coding-standards audit (issue #85). Michael, answering that question: "1.yes". It is an exception to the town hall freeze on new process rules (`2026-12-15-town-hall-action-points-a1-a14.md`), approved by Michael.
