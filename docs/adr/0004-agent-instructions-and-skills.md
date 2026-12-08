# ADR-0004: Agent instructions: open standards first, tool folders only for tool-specific features

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

Two open standards now cover what most coding agents read. **AGENTS.md** is a Markdown file of project instructions, adopted by over 60,000 repositories and stewarded by the Linux Foundation's Agentic AI Foundation since December 2025. **Agent Skills** (a folder per skill with a `SKILL.md` file) is an open specification published at agentskills.io in December 2025, supported by around 40 tools; the shared project location is `.agents/skills/`, read by Codex and GitHub Copilot among others.

| Option | Pros | Cons |
| --- | --- | --- |
| **Open standards as the source of truth: `AGENTS.md` at the root plus nested ones in `backend/` and `frontend/`; skills in `.agents/skills/`; `CLAUDE.md` is a one-line import of AGENTS.md; `.claude/` only for Claude Code-specific features (chosen)** | Every agent finds the same instructions; nothing duplicated; scoped rules close to the code they govern; vendor-specific files stay small and replaceable | Claude Code reads skills from `.claude/skills/`, so the skills folder must be linked or synced; two places to look for agent config |
| Claude-centric: everything in `CLAUDE.md` and `.claude/` | Simplest with a single tool; uses every Claude Code feature directly | Other agents miss the instructions and skills; project tied to one vendor |
| Custom folder (for example `agents/` or `docs/agents/`) referenced from AGENTS.md | Free organization; plain Markdown, reviewable | No tool discovers it automatically; each agent must be told where to look |
| One source file, generated into each vendor's format by a sync tool | Supports tools that only read their own format | Generated files to keep in sync; an extra tool in the chain |

**Justification.** Agents work well when they know the exact commands and conventions; putting them in the standard locations maximizes the chance that agents pick them up without configuration. Support still varies between agents (nested files, skills locations, imports), so the agents actually used are tested on this repository and listed in AGENTS.md. Adoption figures above are context, not the justification. Tool folders are kept for what has no standard yet.

**Discussion.**

- **Why a `.claude/` folder at all.** Claude Code features with no cross-tool equivalent live there: `settings.json` (permissions, and attribution lines turned off, ADR-0048) and, if a project adds them, custom commands. Reviewer agents are each person's own setup, not the project's. Keeping them apart makes it obvious what is portable and what is vendor-specific; if another tool is adopted, only its own folder is added.
- **Import rather than symlink for CLAUDE.md.** A common practice is to symlink `CLAUDE.md` to `AGENTS.md`. A `CLAUDE.md` containing `@AGENTS.md` is one visible line, which can be followed by anything specific to Claude Code, as a symlink cannot.
- **Skills folder: one known place, there from the start.** `.agents/skills/` exists when the project is created, empty except for a `README.md` (not a skill) saying what goes there: skills shared by everyone working on this project, for procedures specific to this codebase. Without a folder decided in advance, skills end up scattered across tool folders and personal setups. The project ships no skill of its own; the folder fills as the project needs it.
- **The link for Claude Code.** As of December 2026, Claude Code reads skills only from `.claude/skills/` (Codex, Cursor and Gemini CLI read `.agents/skills/`). `.claude/skills` is therefore a committed symlink to `../.agents/skills`. It works on every supported platform: Linux, WSL 2 and macOS (ADR-0088). The earlier Windows copy task and its CI check are removed, since native Windows is not supported. The link is removed once Claude Code reads `.agents/skills/`.
- **The project kit's files, adapted to this stack.** The owner's kit is written for an npm project; its files are adopted with this stack's tools:
  - `CONTRIBUTING.md`: the kit's text, with what this register settles: the report locations and task IDs (ADR-0048), the Renovate exemption (ADR-0038), feature flags (ADR-0089), decision comments in each language's comment syntax (`# RFD-D3: …` in Python).
  - `docs/conventions.md`: the owner's code style, followed by a short "In this project" section with what the records add. Where the two conflict, the code style wins. AGENTS.md links to it and does not repeat it.
  - `docs/architecture.md`: the levels of ADR-0003 and their checks (Import Linter, dependency-cruiser), not the kit's `domain/infra/ui` example.
  - Specs, optional: `docs/specs/<CODE>-<slug>.md` from the kit's template, for a feature big enough to need its requirements written down. The foundation's own default content keeps its C-numbers: it is already the foundation's specification.
  - Tests carry the requirement they cover in its exact form, so `git grep RFD-R1` finds the spec, the tests and the reports together: `it("RFD-R1: rejects over-refund")` in Vitest and Playwright, as in the kit; a marker in pytest, whose test names cannot hold `-` or `:` (ADR-0030).
  - `.claude/settings.json`: `mise run *` allowed instead of the kit's `npm run *`; `.env` files and secrets unreadable; attribution off (ADR-0048).
  - `.github/pull_request_template.md`: the kit's, unchanged.
- **Personal method stays personal.** A contributor's own skills, reviewer agents and working method live in their own setup, not in the project (the owner's project kit draws the same line). The project promises only what its tools, tests and CI enforce.
- **Nested AGENTS.md.** The root file holds shared commands and conventions; `backend/AGENTS.md` and `frontend/AGENTS.md` hold language-specific rules, so an agent working in one part is not loaded with the other's details.
- **Keep it short and true.** Instructions that describe a structure that no longer exists are worse than none; AGENTS.md is updated in the same PR as the change it describes, like the decision records (ADR-0005).

**Where the rules live.** Rules have two kinds of readers, so they are split by kind, not all placed in one file nor all moved out of it.

| Option | Pros | Cons |
| --- | --- | --- |
| **Split by kind (chosen)**: AGENTS.md keeps the project rules (organization data, transactions, migrations, audit and the like) and a short "where things are"; coding conventions live in `docs/conventions.md`, git and pull-request rules in `CONTRIBUTING.md`, the levels and boundaries of ADR-0003 in `docs/architecture.md`; AGENTS.md links to all three, and asks agents to read `docs/conventions.md` before writing code | The rules agents break silently, and no tool fully checks, are in the file every agent loads; style and process sit where the owner's other projects keep them (project kit); humans get one readable file per topic | AGENTS.md stays longer than the kit's template; whether an agent opens a linked file is not guaranteed and has not been measured |
| Everything in the linked files: AGENTS.md lists only commands, reference modules and links (the project kit's template as written) | Same layout as every other project of the owner; shortest AGENTS.md | The project rules depend on an agent following a link; `docs/conventions.md` would mix generic style with rules specific to this codebase |
| Everything in AGENTS.md, with `CONTRIBUTING.md` added for humans only | Least change | The same rules in two places for two readers; diverges from the project kit |

- **Evidence, as of December 2026.** Rules in the file an agent loads are followed: in one study, a tool named in the context file was used 1.6 times per task against under 0.01 times when it was not (Gloaguen et al., four agents, Python). Between 25 and 500 lines, the file's length had no detectable effect on compliance (McMillan, 1,650 Claude Code sessions, TypeScript); "keep it short" is common advice, not a measured result in that range. No study found measures whether agents follow a link from AGENTS.md to another file. Even in the loaded file, a simple rule was followed about two times in three, less as the session went on, so a rule that matters gets a check (layer 1 below) wherever it is written.
- **Contribution rules behind a link.** The pull-request title is checked by CI and a branch name is harmless if wrong, so these rules can live in `CONTRIBUTING.md`; the pull-request template (or a contributor's own skill) brings them back at the moment an agent opens a pull request.
- **Conventions behind a link.** `docs/conventions.md` holds each rule with its reason, readable by humans; ADR-0047 keeps the choice and its alternatives. Whether agents read it before writing code is checked on the first feature; if they do not, its short rules move back into AGENTS.md or are imported for Claude Code (`@docs/conventions.md` in `CLAUDE.md`).
- **Target state.** Until the stage that builds them is delivered, AGENTS.md says at its top that its "Checked automatically" list and the `features/items/` reference describe code that does not exist yet.

**How agents follow the decisions without a heavy instruction file.** Decisions are not copied into AGENTS.md: a copy drifts from the register, and every line is loaded in every session for every task. Four layers, from the most to the least binding:

1. **Tools check what they can**: feature boundaries (Import Linter, dependency-cruiser), naming and complexity (Ruff, Biome), strict types (mypy, `tsc`), the membership check on every organization route (generic test), PR title and report format (CI), generated client freshness. A rule enforced this way is not repeated for agents; the failure message says what to fix.
2. **Reference code shows the pattern**: `features/items/` with its attachments is the model to copy for any new entity.
3. **Skills carry procedures**, when the project has any (`.agents/skills/`, for example "add an endpoint"), loaded only when the task needs them. The folder starts empty.
4. **AGENTS.md is a short map** at the root: commands, structure, the project rules that no tool fully checks, each citing its decision, and links to `docs/conventions.md`, `docs/architecture.md`, `CONTRIBUTING.md` and `docs/adr/README.md`. It holds no fixed number of lines or rules; a rule earns its place by being non-negotiable and unchecked, and leaves when a tool checks it. `backend/AGENTS.md` and `frontend/AGENTS.md` are shorter still and read only when working there.

An agent therefore always has the map and the essential rules, reads the index line of a domain before touching it, and the full record only when in doubt; tools and tests catch the rest. Reviewers check a pull request against the decisions its description cites (ADR-0048).

**A decision reviewer is personal, not part of the project.** Checking a change against every decision it touches is useful: one agent writes with a light context, another verifies with the full records. It is part of a contributor's method, not of the project's standard, so it runs from the contributor's own setup (the owner's reads the decision records a change touches, in any project). The project does not promise it: a contributor without one relies on tools, tests, CI and human review.

- **Considered and not kept:** a review skill committed in `.agents/skills/review-decisions/` and announced in AGENTS.md as run before every merge. It was written before the owner's project kit separated the project's standard from personal method; nothing ran it for contributors without that setup, so AGENTS.md promised a check that did not exist for them. Making it a required CI step would put an LLM call, its key and its cost into every pull request.

**Depends on:** ADR-0003, ADR-0005, ADR-0047, ADR-0048, ADR-0088.

## Sources

- [AGENTS.md under the Agentic AI Foundation](https://zuplo.com/blog/ai-coding-agents-understand-api-gateway)
- [AGENTS.md best practices (nesting, tool-specific files)](https://github.com/devskale/skale-skills/blob/main/docs/agents-md-best-practices.md)
- [Agent Skills open standard](https://atlan.com/know/ai-agent/ai-agent-skills/what-are-agent-skills/)
- [Skills locations per tool](https://docs.tabulareditor.com/en/features/te-cli/te-cli-skill.html)
- [Gloaguen et al., Evaluating AGENTS.md (ETH Zurich, 2026)](https://arxiv.org/html/2602.11988v3)
- [McMillan, Instruction adherence in coding agent configuration files (2026)](https://arxiv.org/pdf/2605.10039)
- [On the impact of AGENTS.md files on the efficiency of AI coding agents (2026)](https://www.alphaxiv.org/abs/2601.20404)
- [Ona, AGENTS.md pointing to CONTRIBUTING.md](https://ona.com/docs/ona/agents-md)
- [Claude Code issue 16345, support for `.agents/skills/`](https://github.com/anthropics/claude-code/issues/16345)
- [Claude Code issue 31005](https://github.com/anthropics/claude-code/issues/31005)
- [Agent Skills 101](https://blog.serghei.pl/posts/agent-skills-101/)
