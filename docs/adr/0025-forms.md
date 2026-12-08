# ADR-0025: Forms: react-hook-form + zod

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **react-hook-form + zod (chosen)** | Most widespread combination; uncontrolled inputs, so few re-renders; schema-based typed validation; used by shadcn/ui's form components | Two libraries to combine; typing of nested field names is less strict than TanStack Form |
| TanStack Form | Very precise typing of fields; consistent with the other TanStack tools; framework-agnostic | Newer, fewer examples and integrations; smaller community |
| Hand-written controlled forms | No dependency | Validation, error display, dirty and submitting states rewritten for every form |

**Justification.** Forms are where people meet validation, so they need consistent behavior everywhere: inline errors, disabled submit while sending, server errors mapped to the right field. react-hook-form provides this with the largest ecosystem and integrates directly with the component layer (ADR-0042).

**Discussion.**

- **Where validation lives.** The server is the authority (Pydantic, ADR-0006). Client validation is for the experience: instant feedback without a round trip.
- **One source of rules.** zod schemas can be generated from the OpenAPI schema (ADR-0029), so the rules OpenAPI can express (required, length, format, enums) follow the API automatically. Custom Python validators and business rules are not in the schema and are not generated; the server stays the authority.
- **Server errors.** The API returns validation errors with the location of each failing field, in the format of ADR-0083; one helper maps them onto react-hook-form fields, so a validation error appears under the right input. Business outcomes (ADR-0091) are not 422 validation errors: they arrive as problem details with their public code and, when one field is concerned, its location (ADR-0083), which the same helper maps onto that field (for example a slug already taken in the organization).
- **Performance.** Uncontrolled inputs mean typing in one field does not re-render the whole form, which matters for long forms (settings, profile).
- **Why not TanStack Form.** It is a credible choice and aligns with ADR-0023 and ADR-0024; it loses today on ecosystem size and ready-made integration with ADR-0042.
