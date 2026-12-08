# ADR-0027: TypeScript lint and format: Biome

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **Biome (chosen)** | Lint, format and import sorting in one Rust binary; much faster than ESLint plus Prettier; one config file (`biome.json`); formatter designed to match Prettier's output; built-in React, accessibility and part of the type-aware rules | Far fewer rules and no plugin ecosystem; some ESLint plugin rules have no equivalent; custom rules via GritQL only |
| ESLint + Prettier | The standard: used by about 90% of developers in State of JS 2025; thousands of rules via plugins (react-hooks, jsx-a11y, import, TanStack Query); full type-aware linting via typescript-eslint | Two tools, two configs and a glue package; many dependencies; slow on large codebases |
| oxlint (+ Prettier or oxfmt) | Very fast Rust linter; can run some ESLint plugins through a JS plugin layer | Still two tools; rule coverage and formatter maturity behind |

**Justification.** Biome follows the same logic as Ruff (ADR-0013): one fast tool, one configuration. On a new codebase without legacy ESLint plugins, its rule set covers what matters, and speed makes it usable on every save and in the pre-commit hook.

**Discussion: adoption.** Biome remains a minority choice: about 16% of State of JS 2025 respondents used it, against about 90% for ESLint, although it passed 15 million monthly downloads during 2025. ESLint + Prettier is therefore the safer default for familiarity and plugins. If a needed rule is missing in Biome, ESLint can run alongside it for that rule only.

| Criterion | Biome | ESLint + Prettier |
| --- | --- | --- |
| Tools and config files | 1 tool, `biome.json` | 2 tools, `eslint.config.js` + `.prettierrc` + glue config |
| Speed on a medium codebase | Much faster (to be measured on this repository) | Slower; caching helps |
| React and hooks rules | Built in (including exhaustive dependencies) | `eslint-plugin-react-hooks` |
| Accessibility rules | Built in, subset of jsx-a11y | `eslint-plugin-jsx-a11y` |
| Type-aware rules | Partial, own type inference | Complete, via the TypeScript compiler (slower) |
| Library-specific rules (TanStack Query, Tailwind class order) | Few or none | Official or community plugins |
| Custom project rules | GritQL plugins | JavaScript plugin API |
| Familiarity and agent knowledge | Growing | Universal |
| Migration path | `biome migrate eslint` converts configs | n/a |

**Discussion: what to decide.** The choice is between speed and a single configuration (Biome), and maximum rule coverage and familiarity (ESLint + Prettier). On a new codebase the missing rules are mostly library-specific plugins; if one of them becomes important, ESLint can be added for that rule only, with Biome still formatting, which partly defeats the single-tool argument. Switching later in either direction is cheap: both have migration commands and the code style is nearly identical (Biome's formatter is designed to match Prettier).

**Validation before keeping Biome.** The rules the project needs are listed and checked on the selected versions: React hooks dependencies, unawaited promises, the bans of ADR-0047 (`noRestrictedGlobals`, `noRestrictedImports`), hard-coded visible text (ADR-0076) and TanStack Query rules; boundaries between features are dependency-cruiser's (ADR-0003). If several are missing, ESLint + Prettier is the better default.

**Depends on:** ADR-0076.

## Sources

- [Biome vs ESLint adoption figures, State of JS 2025](https://gist.github.com/tkrotoff/8e10c7d63f97b3480a98301af9e8a28e)
- [Biome download growth](https://dev.to/royce_fabbd83cb268312e928/biome-is-56x-faster-than-eslint-is-it-time-to-switch-bll)
