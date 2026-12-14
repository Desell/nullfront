# Project Nullfront — Engineering & Design Rules

Before implementing any feature, scene, shader, or Blender asset, read and follow our Game Design Document:
@docs/GDD.md

## Key Architectural Rules
- Follow Section 5 (AI-First Production Guardrails): hard-surface geometry only, no organic creature sculpting.
- Follow Section 6 (Scope Guardrails): do not implement cut features.
- Blender files are always committed to the repo: sources in `art/blender/`, exports in `assets/models/` (see docs/BLENDER_PIPELINE.md).

## Working Workflow (saves credits; details in docs/WORKFLOW.md)
- Start every session by reading docs/STATUS.md; read only the other files the task needs.
- Commit small and often, with clear messages.
- Run `/clear` between tasks; don't carry long chats.
- At the end of every task, update docs/STATUS.md (milestone, done, next, open questions, decisions).
- Keep this file lean: link to docs instead of inlining.

## Project Quick Reference
- Engine: Godot 4.8-stable (pinned in `.godot-version`). Setup, layout and commands: README.md.
- Tests: `godot --headless -s res://addons/gut/gut_cmdln.gd`; Blender: `python -m unittest discover -s tools/blender/tests`.
