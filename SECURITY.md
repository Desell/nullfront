# Security

Nullfront is a game in early development; there is no live service or player
data yet. Still, please report security issues privately:

* Use GitHub's **private vulnerability reporting** (Security tab →
  "Report a vulnerability"). Don't open a public issue.
* Expect an answer within a week.

What counts: leaked credentials or keys in the repo, a CI workflow that could
run untrusted code with write access or secrets, and, once multiplayer exists,
anything that lets one player crash or take over another player's game.

For contributors (people and agents): never commit secrets, keystores or
export credentials. GitHub secret scanning with push protection is on for this
repo and blocks known token formats at push time. How the repo, CI and
releases are set up: `docs/REPO.md`.
