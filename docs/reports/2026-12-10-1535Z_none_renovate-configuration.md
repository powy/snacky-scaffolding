# build(deps): configure Renovate, and validate its configuration in CI

- **Task ID:** 2026-12-10-1535Z_none_renovate-configuration
- **Spec / slice:** none
- **Ticket:** none
- **PR:** base: main
- **Feature flag:** none

## Context
ADR-0038 chose Renovate and left its settings to be written.

## Decisions made during the work
1. **The allow-list of automatic merging starts empty.** Every update is read before it merges. The alternative was minor and patch updates of the Python development tools. Promoted: ADR-0038.
2. **No periodic lockfile refresh.** Renovate does not pass its waiting period to uv, which then takes the newest indirect releases. Promoted: ADR-0038. Asking uv for the wait itself (`exclude-newer`) was not tried: it would also hold back a security fix.
3. **Renovate stops updating a pull request labeled `queue`**, since the queue would merge what it pushes afterwards (ADR-0093).
4. **The validator runs from Renovate's image, in CI only.** Installing Node for it would come before the frontend needs it.

## Findings
- The validator, run by hand from the pinned image, accepts `renovate.json`, and refuses a copy with a misspelled option and a text where a boolean belongs.

## Open points
- Nothing has been seen of Renovate itself: its application is installed after the merge. To see then: which dependencies it finds, the `uv` group, and the first pull request's checks.
- Renovate chooses its own uv to rewrite `uv.lock`; a newer one could write a lockfile that `--locked` refuses.
- Renovate opens at most two pull requests an hour by default, which may be tight for a four-hour weekly window.
- `min_version` in `mise.toml` is a floor, and moves by hand.

## Verification
`mise run lint`, `typecheck` and `test:unit` pass. Review: one blocking finding fixed (pushes to a labeled pull request), and the refresh that skipped the waiting period turned off.
