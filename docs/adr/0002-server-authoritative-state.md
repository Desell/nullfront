# ADR 0002: The server owns shared state; visuals derive from state

* **Status:** Proposed (2026-12-14), recording the M1 decision (PR #6)
* **Owner:** architect
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

The GDD promises 1 to 4 player co-op, and the PLAN ground rules say
multiplayer must be "wiring, not a rewrite" (risk: "Multiplayer retrofitted
late"). M1 built `Interactable` this way. Its review found two ways to break
it: a light toggled from a one-off `pressed` signal (a late joiner goes out
of sync) and a refusal shown only on the server.

## Decision

* Every piece of shared game state has one owner. Shared world state
  (interactables, ship systems, clocks, cargo) is owned by the server
  (peer 1, which is also the solo game). A player's movement is owned by
  that player's peer.
* Clients call `request()`; the server validates (range, enabled,
  resources) and changes state with `set_state()`, which is replicated to
  every peer. Releases always go through so holds never stick.
* Every peer derives visuals and gameplay from the replicated state
  (`state_changed`), never from a one-off event.
* Server-only code checks `multiplayer.is_server()` and uses
  `push_error()` + `return`, not `assert()`.
* Feedback for the acting player is replicated state or sent to that peer.

## Consequences

Each new shared system needs a state dictionary or replicated properties,
and tests that drive it through `request()`. Solo play exercises the same
path. Enforced by review, the GUT tests for interactables, and the
`assert()` check in `tools/ci/check_repo.py`.
