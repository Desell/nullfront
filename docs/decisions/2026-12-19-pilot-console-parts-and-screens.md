# Pilot console: parts by name, CRT screens as a shader

Decided by Claude, under Michael's standing art rules (swappable visuals, shared CRT styling).

- The console model is a visual shell; collision and the helm wiring are in `PilotConsole`, which finds every part by name (`REQUIRED_PARTS`), tested against the model.
- Screens are separate thin panels; their look is one shared shader plus palette green, not per-screen overrides.
- The old `prop_helm_console` and the loose drive lever in `helm.tscn` are gone; the left throttle lever of the model is the helm's throttle.
- Right-hand joystick and the second twin lever pair are static greebles (spec open question).
