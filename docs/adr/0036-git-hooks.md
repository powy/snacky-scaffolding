# ADR-0036: Git hooks: lefthook

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

**What a git hook is.** A script that Git runs automatically at a precise moment of a Git command, on the developer's own machine. If the script fails, Git aborts the command (for the hooks that run before an action). Hooks live in `.git/hooks/`, which is not versioned, so a project needs a *hook manager*: a tool that reads a versioned configuration file and installs the hooks for everyone.

**When hooks run.** Client-side hooks that matter for this project:

| Hook | When it runs | Can block the action | Typical use | Used here |
| --- | --- | --- | --- | --- |
| `pre-commit` | After `git commit`, before the commit is created | Yes | Format and lint the staged files | Yes: Ruff and Biome on staged files, auto-fixed and re-staged |
| `prepare-commit-msg` | Before the message editor opens | Yes (a non-zero exit aborts the commit); mainly used to edit the message | Prefill the message, for example with a ticket ID from the branch name | No |
| `commit-msg` | After the message is written | Yes | Enforce a message format (for example Conventional Commits) | Yes: title form, no generic title, a body, no tool attribution (ADR-0048) |
| `post-commit` | After the commit is created | No | Notifications | No |
| `pre-push` | After `git push`, before anything is sent | Yes | Slower checks that should not slow every commit | Yes: type checks (mypy, tsc) |
| `post-checkout`, `post-merge` | After switching branch or pulling | No | Re-install dependencies when a lockfile changed | Optional: `uv sync` and `pnpm install` when lockfiles changed |

Server-side hooks (`pre-receive`, `update`) run on the Git server; GitHub does not allow custom ones, so their role is played by branch protection, required CI checks and the merge queue (ADR-0037, ADR-0043).

**Where each check runs.** Each layer catches problems earlier but less completely than the next one; CI is the only layer that cannot be skipped.

| Check | Git `pre-commit` | Git `pre-push` | CI (ADR-0037) |
| --- | --- | --- | --- |
| Format | Yes | — | Yes (check only) |
| Lint | Yes | — | Yes |
| Type checks | — | Yes | Yes |
| Unit tests | — | — | Yes |
| Integration tests | — | — | Yes |
| End-to-end tests | — | — | In the merge queue only (ADR-0043) |
| Time budget | A few seconds | Under a minute | Minutes |

**The three managers compared.**

| Criterion | lefthook | pre-commit | husky + lint-staged |
| --- | --- | --- | --- |
| Configuration | `lefthook.yml` | `.pre-commit-config.yaml` | `.husky/` scripts + lint-staged config in `package.json` |
| Installation of the hooks | `lefthook install` once (run by `mise run setup`) | `pre-commit install` once | Automatic on `pnpm install` through a `prepare` script |
| Runtime needed | None (single Go binary) | Python | Node |
| Where hook code comes from | Commands of the project itself | External hook repositories pinned by version, each in its own isolated environment, or local hooks that run the project's own commands | Commands of the project itself |
| Staged files only | Built in (`{staged_files}`) | Built in (filenames passed to each hook) | Through lint-staged |
| Parallel execution | Yes, per command | Hooks run one after another | lint-staged runs tasks concurrently |
| Re-stage auto-fixed files | Built in (`stage_fixed`) | Manual (the commit fails and must be redone) | Built in |
| Main strength | Fast, language-neutral, simple | Huge catalog of ready-made hooks; can also run in CI | Default in JavaScript projects |

| Option | Pros | Cons |
| --- | --- | --- |
| **lefthook (chosen)** | Single fast binary, no runtime; language-neutral; parallel; staged-file filtering and re-staging built in | Less known than pre-commit or husky; no catalog of shared hooks |
| pre-commit | Most common in Python; hundreds of ready-made hooks; reproducible isolated environments | With external hooks: slower first run and tool versions duplicated outside uv and pnpm (avoidable with local hooks); hooks run one after another |
| husky + lint-staged | Standard in JavaScript; installs itself on `pnpm install` | Node-centric; two packages; awkward for the Python half of the repository |
| No hooks, CI only | Nothing to install or bypass | Formatting and lint errors found minutes later, in CI, after a push |

**Justification.** lefthook runs the tools already pinned by uv and pnpm on the staged files, in parallel, with no extra runtime. pre-commit configured with local hooks would be an equivalent alternative; lefthook is preferred for parallel execution, built-in re-staging and no Python dependency at the repository root.

**Discussion.**

- **Speed is the rule.** A slow hook gets bypassed. `pre-commit` stays within a few seconds by touching only staged files. `pre-push` runs type checks only and stays under a minute. Tests never run in a hook.
- **Green at the pull request, not at each commit.** Tests may fail in the middle of a branch; all of them pass before the pull request is opened, and again in CI and the merge queue. `main` is what stays working, and it only moves by whole pull requests. Requiring tests to pass at every commit or push was considered and dropped: tests written first could not be committed on their own, so the history would not show which were approved, and agents would be tempted to skip them or to make bigger commits. The cost: a commit in the middle of a branch may not work, so a regression is searched pull request by pull request (`git bisect --first-parent`). That requirement dated from squash merging, where only the finished pull request reached `main`.
- **Hooks can be skipped** (`git commit --no-verify`), and a fresh clone has none until `lefthook install` runs. They are a convenience for fast feedback, never a guarantee; CI enforces the same checks.
- **Agents and people.** Git hooks apply to both; no separate agent hook is configured.
- **Setup.** `mise run setup` (ADR-0035) installs tools, dependencies and hooks in one command, so no one forgets the hooks.
- **Platforms.** lefthook is a single binary on Linux, WSL 2 and macOS (ADR-0088).
- **Hooks call the pinned tools directly**, not mise tasks: `uv run` and `pnpm` for the linters, `mise exec` for the secret scanner (ADR-0092), each on the staged files only. A mise task runs on the whole project and would not stay within seconds; the versions are the same pinned ones (ADR-0035). Secrets are checked on every commit (ADR-0078).
- **Partially staged files.** When a file has both staged and unstaged changes, auto-fixing and re-staging must not pull the unstaged changes into the commit. This behavior is tested on the chosen lefthook version before relying on `stage_fixed`: `scripts/tests/test_git_hooks.py` keeps that test, so a lefthook upgrade runs it again.

```yaml
# root: each command runs inside its project; {staged_files} are relative to it
pre-commit:
  parallel: true
  commands:
    python:
      # one Ruff for the repository, installed in scripts/, with the root ruff.toml (ADR-0013)
      glob: "*.py"
      run: uv run --locked --project scripts ruff check --fix {staged_files} && uv run --locked --project scripts ruff format {staged_files}
      stage_fixed: true
    frontend:
      root: "frontend/"
      glob: "*.{ts,tsx,json,css}"
      run: pnpm biome check --write {staged_files}
      stage_fixed: true
    secrets:
      run: mise exec -- betterleaks git --pre-commit --staged --redact --no-banner --ignore-gitleaks-allow   # ADR-0078, ADR-0092
pre-push:
  parallel: true
  commands:
    mypy-backend:
      root: "backend/"
      run: uv run mypy .
    mypy-auth:
      root: "packages/auth/"
      run: uv run mypy .
    tsc:
      root: "frontend/"
      run: pnpm tsc --noEmit
```

**Depends on:** ADR-0013, ADR-0014, ADR-0027, ADR-0035, ADR-0048, ADR-0078, ADR-0088.
