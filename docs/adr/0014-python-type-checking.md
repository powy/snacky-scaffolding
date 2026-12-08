# ADR-0014: Python type checking: mypy (strict)

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **mypy in strict mode (chosen)** | Reference checker; Pydantic plugin; well supported by SQLAlchemy 2.0 typed models | Slower; messages sometimes less clear |
| pyright (or basedpyright) | Fast; finer inference; same engine as the VS Code language server | Behavior differs from mypy on some cases; no plugin system |
| ty (Astral) | Very fast; same vendor as uv and Ruff; detailed diagnostics | Beta since December 2025; stable release targeted for 2026; Pydantic support still in progress |

**Justification.** Strict type checking in CI is a guardrail against regressions, including in agent-written code. mypy is chosen for its Pydantic plugin and maturity; pyright is an equally defensible choice. A checker is chosen on its diagnostics for this codebase and its dependencies, not to align vendors: ty is re-evaluated by running it on the code once its stable status is confirmed. Broad exclusions (global `ignore_missing_imports`, excluded folders) are avoided because they silently weaken strict mode.

## Sources

- [ty beta announcement](https://astral.sh/blog/ty)
