# Console focus: leave with F / B, free cursor, placeholder bridge screens

* **Date:** 2026-12-15
* **By:** Claude, open for review (M2 #71)

Console focus (docs/UX.md §1.4) is built as proposed, with these choices:

* **Back is F / B**, the same keys as leaving the helm, not Esc: Esc is
  pause in every context, and binding it to Back too would clash
  (`tools/godot/qa/input_contexts.json`). Back closes the screen's open
  level first (`CrtScreen.back()`) and leaves the console from its top
  level. The screen's Leave button is the visible way back, and leaving is
  never refused, even out of range.
* **Gamepad A confirms** on screens as well as Interact (X), through a new
  `console_confirm` action (pad A): Godot's built-in `ui_accept` has no pad
  button.
* **Mouse:** in console focus the cursor is free and clicks the control it
  points at on the glass; keys, D-pad, left stick and Tab move focus, and
  Interact confirms.
* **Who is using it:** until players have names (M7), crewmates see
  "Crew <peer id>" in the prompt (`[in use: Crew 2]`) and on the screen
  header (`IN USE: CREW 2`).
* **Placeholder screens:** the bridge's port and starboard console banks get
  a "Star map" and a "Time & Fuel Planner" console that only show "No chart
  data" / "No plan data" and Leave. #72 and #73 replace their content with
  the real screens (`ConsoleScreen.content_scene`, a `CrtScreen` root).
* **Not built yet:** reduced motion (the camera move is 0.25 s, the option
  doesn't exist), gamepad glyphs (the Leave button shows the keyboard key),
  the brand body font (screens use a system monospace face).
