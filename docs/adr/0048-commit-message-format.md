# ADR-0048: Commits and pull requests: merge commits, Conventional Commits, messages that explain why

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

**How pull requests are integrated.**

| Option | Pros | Cons |
| --- | --- | --- |
| **Merge commits: every commit kept, one merge commit per pull request (chosen)** | Stacked branches and parallel agents keep working after a parent merges, with no restacking; commit hashes never change; `git log --first-parent` still gives one line per pull request; a whole pull request reverts with one command | The full history is not linear; every commit is permanent, so each one must be written well |
| Squash merge (the former choice) | One commit per pull request; branch commits free | The parent's commits disappear from `main`, so every dependent branch must be restacked; the detail of the work is lost |
| Rebase merge | Linear history | Rewrites commit hashes, with the same restacking problem; no commit marks where a pull request begins and ends |

The project prefers keeping ancestry and development history over a linear history.

**Why it matters.** A shared format makes the history homogeneous, guarantees a minimum of information in every commit, and tells agents where the bar is: without guidance, agent-written messages range from empty to an entire README.

| Option | Pros | Cons |
| --- | --- | --- |
| **Conventional Commits: `type(scope): summary`, then a body (chosen)** | The standard of the owner's project kit, shared by all the owner's projects, with its CI check; widely known; the type makes the history easy to filter (every `fix` since a release); enables changelog generation and semantic versioning, useful for the authentication package (ADR-0046) | Debates on the list of types; some ceremony for tiny commits |
| `<Feature or area>: <what>` (the former choice) | Reads naturally, feature first | Departs from the owner's standard across projects; the kit's check would need rewriting |
| Classic git convention with a short written guide: imperative summary of at most about 72 characters, blank line, body explaining why | Simple and universal; no tooling | Only the length is checkable; content quality relies on the guide |
| Gitmoji (an emoji per type of change) | Visual and quick to scan | Less tooling; meanings are ambiguous; harder to search |
| No convention | Nothing to define | Drift between people and agents, as observed |

**Chosen.** A pull request is integrated with a merge commit: its first line is the pull request's title and number, its body the description. The commits of the branch reach `main` unchanged. The format below applies to both.

- **PR title** = first line of the merge commit, followed by the number, in English, in the Conventional Commits form: `<type>(<scope>): <what this PR does, imperative>`. Types: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `ci`, `chore`, `revert`. The scope is the feature's folder name (`items`, `organizations`; the name of its spec when there is one) or the area touched (`auth`, `db`, `ci`, `deps`), in the glossary's words (ADR-0090); it may be omitted for a change across the repository. A breaking change takes `!` after the scope and a `BREAKING CHANGE:` line in the description; in practice this concerns the authentication package, since the API stays compatible with the previous frontend (ADR-0082). No task identifier.
- **PR description** = body of the merge commit, readable on its own: why and what, important decisions, changes in behavior, migration or compatibility, how it was checked, known limitations, and the references that exist (report, ticket, requirement or default-content IDs, ADRs, the parent pull request). Only what is relevant; no agent logs, conversation, list of files or checklists.
- **PR report, optional.** A report is written when a pull request carries reasoning that the code and the spec do not show: decisions taken during the work, approaches abandoned, debugging findings. Nobody is required to write one; a contributor whose own method calls for reports writes them in this format. When there is one, it is a single file in the kit's format:
  - **Location.** `docs/reports/<task ID>.md` for a standalone task; `docs/reports/<CODE>/S<n>_<task ID>.md` for one slice of a feature spec, so a feature's reports sit together under its spec's code and the spec links to them.
  - **Task ID.** UTC date and time without separators inside the time, an optional ticket and a short summary: `2026-12-04-0915Z_12_sorting`. Reports sort chronologically, and the name contains no `:`, which Windows refuses in file names; it no longer names the branch.
  - **Content.** The kit's template (`docs/reports/_report-template.md`): a header (task ID, spec and slice, ticket, pull request, feature flag), then Context, Decisions made during the work, What was tried, Findings, Open points, Verification. A section with nothing to say is left out; a report never restates the spec, it links to it.
  - **No per-commit detail files.** The reason for each change is in its commit message; what spans the pull request goes in the report.
- **Branch names** follow `<type>/<ticket>-<slug>`, or `<type>/<slug>` without a ticket, with the same types as titles: `feat/12-full-refund`, `fix/session-expiry`. Branches are short-lived and start from `main`. A convention only, not checked: a branch disappears at merge.
- **No attribution lines.** No `Co-Authored-By` trailer for a tool and no "Generated with…" line in titles, descriptions or commits: a tool advertising itself in the permanent record says nothing about the change. The shared `.claude/settings.json` turns Claude Code's attribution off for commits and pull requests (`attribution`, which replaced the deprecated `includeCoAuthoredBy`); other agents are configured in each contributor's own setup. GitHub's own credit of commit authors is real authorship and stays. Whether a project discloses the use of AI tools is a policy of its own, not decided here.
- **Commits** are permanent records. One coherent change each; a title in the same Conventional Commits form as pull requests; a body saying what changes and why, with decisions, side effects, limitations and existing references when relevant. No generic message (`fix`, `updates`, `WIP`, `address review`). A merge that only synchronizes two branches keeps Git's message. Tests may fail on a commit in the middle of a branch, not at the pull request (ADR-0036).
- **Published branches are not rewritten.** Once pushed, a branch is updated by merging its target into it: no rebase, amend or force-push, since other branches and agents may build on its commits. Before the first push, anything goes if nobody else uses them.
- **Check on commits: a `commit-msg` hook** (ADR-0036), which runs before publication, while a message can still be rewritten. It checks the title's form, refuses the generic titles above, requires a body and refuses tool attribution; it lets merge and revert messages through. Whether the body really explains the change is for the author and the reviewer. No CI check on commit messages: failing one after the push could only be fixed by rewriting published commits. The cost: a skipped or missing hook goes unnoticed until review.
- **Configuration.** Merge commits only (squash and rebase merging disabled), merged branches deleted, no linear-history requirement. The merge queue writes the title and description into the merge commit (ADR-0043), and the repository's default merge message is set the same way; the pull request template (`.github/pull_request_template.md`) gives the structure of the description; `CONTRIBUTING.md` states the rules with examples, and AGENTS.md points to it.
- **Check in CI.** Only formats: the title follows Conventional Commits with an allowed type; the title and description contain no attribution line (a Claude Code issue reports a session trailer added even with attribution off, so the setting alone is not enough; Renovate's pull requests, recognized by their author account, are exempt, ADR-0038); when the description links a report, the report exists in the pull request, sits at one of the two locations with a valid task ID, and has the template's header. A pull request without a report passes. These checks read untrusted text and follow ADR-0037's rule for it.
- **How the checks run.** One workflow of the project's own, `.github/workflows/pr-checks.yml`, runs on `pull_request` (opened, edited, synchronize, reopened) and holds the three checks; the title check is one regular expression on the allowed types, with an error message that shows the expected form. The checks are code of the repository with its own tests (`scripts/src/repo_checks/pr_text.py`), sharing the title and attribution rules with the `commit-msg` hook; a tool's attribution is a line of its own, so a sentence that mentions a tool passes. The workflow checks out the pull request to read a linked report, with the same two actions as the CI workflow, pinned by SHA, and only a read token. On Mergify's temporary queue pull requests (branches starting with `mergify/merge-queue/` by default, ADR-0043) its steps are skipped and it passes: their titles are Mergify's, and the real title was checked before queuing. A branch name alone does not make a queue pull request; ADR-0093 says what does.
  - **Not kept: the kit's `pr-title.yml`.** It runs a third-party action (`amannn/action-semantic-pull-request`) on `pull_request_target`, a trigger that gives the workflow the repository's rights even for a fork's pull request and that zizmor rejects (ADR-0078), and references it by tag rather than by commit SHA. Fixing both (`pull_request`, SHA kept current by Renovate) was the alternative: the same result with the action's own error messages, but one more outside action to watch and update, for a check that fits in one line.
- **Considered and not kept.** A report for every pull request, with CI checking its presence: useful to make agents stop and record their reasoning, but it asks every human contributor for a document, against the principle of the owner's project kit (formats are enforced, extra work is not). A required `Report:` line in every description, either a link or `none`, which forces the choice without the document: not kept either, by the owner's choice; prompting agents to write reports belongs to a contributor's own setup (ADR-0004). The former report format, a folder per report holding a detail file per branch commit and named by an ISO date-time with `:`, replaced by the kit's single file: a file per commit was extra work, and the `:` broke on Windows.

**Examples.**

```
feat(scheduler): add schedule table and enqueue endpoint
feat(scheduler): send due messages from a periodic task
fix(auth): expire sessions on password change
chore(deps): update SQLAlchemy
```

A generic summary (`feat(scheduler): initialization`, `fix(scheduler): fixes`) is not allowed: the history would no longer say what each commit changed, which is what the title is for when looking for the commit that broke something.

**Rejected for now.** One commit per pull request with commit-level review (stacked commits, as in Mergify Stacks): too heavy at this stage. A CI check on every commit message (see above).

**Depends on:** ADR-0036, ADR-0037, ADR-0038, ADR-0043.

## Sources

- [Claude Code `attribution` setting](https://dev.classmethod.jp/en/articles/claude-code-attribution-setting/)
- [Claude Code issue 77830, session trailer with attribution off](https://github.com/anthropics/claude-code/issues/77830)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [GitHub Docs, securely using pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- [zizmor audits, dangerous-triggers](https://docs.zizmor.sh/audits/)
- [action-semantic-pull-request](https://github.com/amannn/action-semantic-pull-request)
- [action-semantic-pull-request, issue 249 on forks](https://github.com/amannn/action-semantic-pull-request/issues/249)
- [OWASP GitHub Actions Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/GitHub_Actions_Security_Cheat_Sheet.html)
- [Mergify, queue branch prefix](https://docs.mergify.com/changelog/2022-07-20-queue-branch-prefix-is-now-configurable/)
