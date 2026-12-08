# ADR-0028: JavaScript package manager: pnpm

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **pnpm (chosen)** | Fast; one global content-addressable store shared by all projects (much less disk); strict `node_modules` (no phantom dependencies); good workspace support; blocks dependency install scripts by default since v10 | One more tool to install (via mise, ADR-0035); rare tools assume a flat `node_modules` |
| npm | Ships with Node; maximum compatibility; universal knowledge | Slower; flat `node_modules` lets code import undeclared packages; heavier disk use |
| Bun | Very fast; also a runtime, bundler and test runner | Can be used as a package manager alone, with Node as the runtime, but its lockfile and CI integrations are less established; occasional compatibility gaps |
| Yarn (Berry) | Plug'n'Play mode without `node_modules`; mature workspaces | PnP breaks some tools; smaller momentum |

**Justification.** pnpm uses the same commands as npm (`pnpm install`, `pnpm add`, `pnpm run`) but installs faster, uses less disk and makes imports of undeclared packages fail in most cases (hoisting settings and transitive edge cases limit this guarantee), which turns a class of future production bugs into immediate errors. Its downloads doubled in 2025 and it is the recommended manager for monorepo tools.

**Discussion: how pnpm works.**

- **npm's layout.** npm copies every dependency into each project and hoists them into a flat `node_modules`. Code can then import a package it never declared, because it happens to be installed as a sub-dependency; it breaks when that sub-dependency changes.
- **pnpm's layout.** Packages are stored once in a global store and hard-linked into projects. `node_modules` only exposes declared dependencies (symlinks into a hidden `.pnpm` folder), so undeclared imports fail immediately.
- **Security default.** Since v10, dependencies' install scripts (a common attack vector) do not run unless allowed in configuration; the allowlist stays short and is reviewed in PRs.
- **Daily use.** `pnpm install` (lockfile `pnpm-lock.yaml`), `pnpm add <pkg>`, `pnpm <script>`; in CI, `pnpm install --frozen-lockfile`. An existing npm lockfile converts with `pnpm import`.
- **Escape hatch.** For a tool that needs a flat layout, a setting (`node-linker=hoisted`) restores npm-like behavior.

## Sources

- [pnpm in 2025](https://pnpm.io/blog/2025/12/29/pnpm-in-2025)
