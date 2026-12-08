# ADR-0021: Frontend language: TypeScript (strict)

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **TypeScript in strict mode (chosen)** | Errors caught at compile time; API types imported from the generated client (ADR-0029); market standard | Build step; typing sometimes verbose |
| JavaScript (optionally with JSDoc) | No compilation step | Typing through JSDoc is possible but weaker; more errors found at runtime |

**Justification.** For an application meant to grow, TypeScript's compile-time checks make it far more reliable in practice, and it carries the API types from Pydantic to the components. JavaScript with JSDoc can be type-checked too, with weaker tooling. Strict mode checks the code, not runtime data: network data is trusted only through the generated client and explicit validation where needed. Vite only transpiles TypeScript, so CI runs `tsc --noEmit` separately.
