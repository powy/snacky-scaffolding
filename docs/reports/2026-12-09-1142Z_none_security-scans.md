# ci: scan every pull request for secrets, vulnerable dependencies and refused licenses

- **Task ID:** 2026-12-09-1142Z_none_security-scans
- **Spec / slice:** none
- **Ticket:** none
- **PR:** base: main
- **Feature flag:** none

## Context
The secret scanner ran only in the commit hook, which can be missing or skipped, and nothing read the dependencies. ADR-0078 asks for both scans in CI, blocking, with dated exceptions; ADR-0039 asks for a license check with the same scanner, once its option is confirmed to fit.

## Decisions made during the work
1. **One job, planned for every change**, documents included. A secret can sit in any file, and ADR-0078 has a newly published advisory block every open pull request. The cost: a change to documents, which started no job, now starts one.
2. **The secret scan reads `HEAD^1..HEAD^2` on the merge commit GitHub checks out**: every commit the pull request introduces, and none of the base branch's. The task fails when the checkout is not such a merge, so it never passes on nothing.
3. **`--diff-merges=remerge`**: git shows no patch for a merge by default, and a branch is updated by merging the base branch into it. What a person types while resolving a conflict is in no other commit.
4. **Every lockfile is named in the task**, and a test fails when a tracked lockfile is missing from it. Alternative: let the scanner search the folders; a lockfile it does not recognize would then be skipped in silence.
5. **Accepted licenses, and corrections without expiry date.** Promoted: ADR-0094.
6. **The expiry date is the first day an exception no longer holds**, for both scanners. OSV-Scanner stops applying an entry at 00:00 UTC on its date; the check follows it. Promoted: ADR-0078.
7. **A key written with other capitals is refused**, not read. Refusing keeps one spelling in the file, and the message says which.

## What was tried
- **The plain range `HEAD^1..HEAD^2`.** A token typed while resolving a conflict was not found (exit 0); with `--diff-merges=remerge` it is.
- **Reading exact key names in `osv-scanner.toml`.** OSV-Scanner 2.7.1 applied an override written `[[packageoverrides]]` with `Ignore = true` to a package with nine known vulnerabilities and reported nothing; the date check did not see the entry.
- **A license correction without date, whatever its scope.** An override without `name` relabeled the sixteen packages of the lockfile: one line would have switched the license check off.
- **The accepted licenses in ADR-0039.** They are a decision of their own; the register allows only corrections in an accepted record.

## Findings
- OSV-Scanner's license option fits: it refuses a license outside the list and exits 1, as for a vulnerability. On the lockfile of `scripts/` (16 packages, no known vulnerability), three cases needed a decision: `pathspec` under MPL-2.0, `colorama` reported as "non-standard" (its license file is the BSD 3-Clause text), and the repository's own unpublished package, unknown to the scanner.
- The scanner takes license data from deps.dev and advisories from osv.dev: the task needs the network, and fails when either cannot be reached.
- Betterleaks exits 1 on a finding and on an error alike.
- For an ignored vulnerability, OSV-Scanner 2.7.1 honors `effectiveUntil` (a past date reports the vulnerability again, a future one hides it) and warns that `ignoreUntil` is deprecated.
- Removing the lower bound of the range (`HEAD^2` alone) makes the test on a secret already in the base branch fail: the test proves the range.

- On GitHub, a throwaway draft pull request (#19, closed without merging) carrying one fault per scan ([run](https://github.com/powy/snacky-scaffolding/actions/runs/48299799411)):
  - A fake token committed without the hook, then removed by the next commit: "leaks found: 1", the job fails.
  - A dependency with known advisories (`jinja2` 2.4.1) and one under GPL (`pylint`): both listed, with the license of a transitive dependency the scanner resolved by itself (`astroid`, LGPL); the job fails.
  - An ignored vulnerability with a reason and no date: OSV-Scanner applied it and hid the vulnerability; the date check refused it, with its sentence on the pull request's page. The scanner alone would have let an exception without end through.
  - The three steps ran although the first had failed, and the final check named the failed jobs.
  - The log of the secret scan only counted the leaks. The task now passes `--verbose`, which names the file, the commit and the rule, the value still hidden.
- On this pull request, the job passes in about fifteen seconds.

## Open points
- Not seen yet: the job on a draft of the merge queue.
- The commit hook's scan does not pass `--verbose` either: it says that a secret was found, not where.
- An expiry date has no upper limit: `2099-12-31` passes.
- A pull request can add a `.gitattributes` that marks files as binary; git then shows no patch for them and the secret scan reads nothing. It is one more way a pull request can change its own checks, and a quiet one.
- A license correction applies to every version of its package (ADR-0094).
- `--ignore-gitleaks-allow` is proven against `gitleaks:allow` comments in the hook's tests; a `betterleaks:allow` comment was not tried.
- A secret pushed then removed by a force-push is in no commit the scan reads. GitHub's own secret scanning and push protection cover it; they are a setting of the repository.
- CodeQL, the nightly scan and the image scan are not part of this change.

## Verification
`mise run lint`, `typecheck` and `test:unit` pass (372 tests); `mise run scan:dependencies` passes on the lockfile. The three refusals were seen on GitHub (run above). Review: three blocking findings, each confirmed by a trial and fixed (merges not read, capitals in key names, overrides without name); several tests tightened.
