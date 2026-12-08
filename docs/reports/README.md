# Reports

A report keeps the thinking behind a PR that isn't in the code or the spec: decisions taken during the work, approaches abandoned, what debugging revealed. Reports are optional; a PR with nothing to add has none. Format rules in `CONTRIBUTING.md`.

```
RFD/S1_<task ID>.md      ← report of slice S1 of the RFD feature (spec: docs/specs/RFD-….md)
<task ID>.md             ← report of a standalone task
```

Task IDs: `YYYY-MM-DD-HHMMZ_<ticket>_<summary>` (UTC; `none` without a ticket), e.g. `2026-11-02-0442Z_12_full-refund`, so reports sort chronologically. No `:`, which Windows refuses in file names.

Optional CI check: when a PR description links a report, the report exists in the PR, sits at one of the two locations above with a valid task ID, and has the template's header.

Find everything about a requirement: `git grep RFD-R1`. About a decision: `git grep RFD-D3`.
