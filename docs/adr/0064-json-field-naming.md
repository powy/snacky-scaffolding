# ADR-0064: JSON field naming: snake\_case

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

| Option | Pros | Cons |
| --- | --- | --- |
| **snake\_case everywhere (`created_at`) (chosen)** | No conversion: the name is the same in the database, in Python, in the API, in the generated client and in logs, so one search finds a field everywhere; FastAPI's default; used by many public APIs (Stripe, GitHub, Slack) | TypeScript code reads `item.created_at`, which departs from the JavaScript convention |
| camelCase in the API (`createdAt`), snake\_case in Python | Natural on the JavaScript side; the choice of Google and Microsoft | A conversion at every boundary (Pydantic aliases): two names per field, harder searches, and traps in error messages and filters (`sort=-createdAt` or `sort=-created_at`?) |
| camelCase in the API and automatic conversion in the client | — | Combines both drawbacks |

**Justification.** It removes a translation layer, and so a source of bugs, especially for agents writing both sides. It stays consistent with ADR-0061: the name of a field in `sort=` or in a filter is exactly the name in the response. The only cost is aesthetic, on the TypeScript side.

**Not a universal rule.** An API's casing mostly follows the language it was born in: camelCase for APIs born in JavaScript, Java or C# (Google's JSON style guide and the JSON:API recommendations prefer camelCase), snake\_case for APIs born in Ruby or Python (Stripe, GitHub, Slack, most FastAPI and Django APIs). Both are respectable; the real defect is two names for one field with a conversion between them. This foundation's backend is Python, so snake\_case is the conversion-free choice. A project started from scratch in Node, without this foundation, would naturally choose camelCase, and that would be equally defensible.

**The wire contract stays snake\_case whatever the backend language.** A backend rewritten in another language keeps the existing API names, so clients do not break. Inside the code, each language keeps its own conventions:

| Backend | snake\_case API | Cost |
| --- | --- | --- |
| Python | Native | None |
| Rust | Native: struct fields are snake\_case by convention (the compiler warns otherwise) and serde writes names as they are | None |
| Go | A JSON tag per field (`` `json:"created_at"` ``), needed anyway since exported fields start with a capital letter; a linter (tagliatelle) can check tag casing | Same as camelCase |
| Node | Properties of API data in snake\_case, camelCase for variables and functions | Some distance from JavaScript style |

**TypeScript rule.** Properties of API data (objects received and sent, types generated from OpenAPI) are snake\_case; variables, functions and the rest of the code follow the TypeScript conventions. The frontend already works this way through the generated client. Biome's naming rule (ADR-0027) is configured to allow snake\_case object properties for API data, so the linter does not flag every `created_at`.

**Reversibility.** Changing the casing afterward would break every client, which is why it is fixed before the first endpoint.

**Depends on:** ADR-0006, ADR-0027, ADR-0029, ADR-0061.

## Sources

- [Google JSON Style Guide](https://google.github.io/styleguide/jsoncstyleguide.xml)
- [JSON:API recommendations](https://jsonapi.org/recommendations/)
- [Stripe API reference](https://docs.stripe.com/api)
- [Serde container attributes](https://serde.rs/container-attrs.html)
- [Go encoding/json](https://pkg.go.dev/encoding/json)
- [tagliatelle](https://github.com/ldez/tagliatelle)
- [Kubernetes API conventions](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md)
