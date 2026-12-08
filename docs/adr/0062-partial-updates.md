# ADR-0062: Partial updates: PATCH with JSON Merge Patch semantics

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

**Why it matters.** A client updating an item sends `{"title": "New title"}`. If an absent field is read as `null` and written to the database, a form that only sends the title silently erases the description. This is a classic, silent bug, typical of generated code, because Pydantic fills absent fields with their default value.

| Option | How it works | Pros | Cons |
| --- | --- | --- | --- |
| **Merge, as defined by JSON Merge Patch (RFC 7396) (chosen)** | Absent = unchanged; `null` = clear; value = replace | Natural for forms; an IETF standard; Pydantic distinguishes absent from explicit `null` (`exclude_unset`) | "Set to null" and "clear" cannot be told apart; in practice they are the same |
| Full replacement (`PUT`) | The client sends the whole object; any absent field is cleared | Simple on the server | The client must send everything; two clients editing two different fields overwrite each other |
| List of operations, as defined by JSON Patch (RFC 6902) | `[{"op": "replace", "path": "/title", "value": "…"}]` | Very precise, including inside lists | Heavy to write, validate and generate; out of proportion for forms |
| Field mask (Google AIP-134 and AIP-161) | `PATCH …?update_mask=title,description` lists the fields to change | Unambiguous, including clearing | Designed for Protocol Buffers, where absent and default values cannot be told apart; with JSON and Pydantic the problem does not exist, so it adds a parameter to every call for nothing |

**References.** Microsoft's Azure REST API guidelines require it ("DO create and update resources using PATCH with JSON Merge Patch request body") and warn that merge patch handles arrays poorly. Zalando's guidelines treat absent and `null` the same in general and name JSON Merge Patch as the accepted exception where `null` means deletion. Google's field masks are the same idea adapted to Protocol Buffers.

**Rules.**

- **`POST` creates, `PATCH` updates, `DELETE` deletes.** No `PUT` for updates of a resource in the foundation. Sending the raw content of a file uses `PUT` (ADR-0058): it replaces a content, it does not update fields.
- **Three cases per field:** absent, nothing changes; `null`, the field is cleared if optional, and a 422 error if required (the title, for example); a value replaces the old one.
- **Lists are replaced whole.** Adding or removing one element goes through a dedicated endpoint (`POST …/tags`, `DELETE …/tags/{id}`), clearer than a partial list syntax.
- **Nested objects are merged recursively**, as the standard defines. This is what account settings need (ADR-0016): one setting changes without resending the others.
- **Responses are unambiguous:** an empty optional field is returned as `null`, never omitted. The absent / `null` ambiguity therefore exists only in `PATCH` requests, where its meaning is fixed.
- **Content type:** `application/json` is accepted, with the meaning of RFC 7396 documented in the API; `application/merge-patch+json` is not required, so the generated client and common tools work without special configuration.
- **Server: one utility, four steps.** `model_dump(exclude_unset=True)` only tells which fields were sent; it does not merge them. Applied naively to a stored nested document, `{"notifications": {"email": false}}` would replace the whole `notifications` object and erase its other settings. The utility therefore (1) extracts what was sent, (2) merges it recursively into the stored document, (3) validates the whole resulting document, (4) writes it with the version check (ADR-0067, ADR-0016). Tests: a `PATCH` containing only the title leaves the description untouched; changing one nested setting leaves its siblings intact.
- **`null` on a required field.** To tell absent from `null`, the patch schema declares every field as nullable, including required ones, so OpenAPI and the generated client show `null` as allowed. The `422` comes from a validator, not from the type. This is deliberate: making the field non-nullable in the schema to "fix" it would lose the distinction between absent and `null`. A test sends `null` on a required field and expects `422`.
- **Frontend:** forms send only changed fields (react-hook-form tracks dirty fields, ADR-0025); the generated client types these fields as optional and possibly `null`.
- **Concurrent updates** (two people editing the same item) are covered by ADR-0067, built on the optimistic locking already used for settings (ADR-0016).

**Independent of the backend language.** The contract is defined in HTTP and JSON. A backend rewritten in another language keeps the same meaning; only the effort to distinguish absent from `null` varies: native in Python (Pydantic) and TypeScript (`undefined` versus `null`, zod `.optional()` versus `.nullable()`); not by default in Rust (serde's `Option<T>` conflates them: a double option or merging on a raw `serde_json::Value` is needed) or Go. Choosing a public standard means each language already has libraries implementing it. Only leaving JSON for a binary format such as Protocol Buffers would require field masks instead.

**Reversibility.** Adding endpoints for fine-grained operations later breaks nothing. Changing the meaning of "absent" afterward would break every client, which is why it is fixed now.

**Depends on:** ADR-0016, ADR-0025, ADR-0029, ADR-0067, C10.

## Sources

- [RFC 7396, JSON Merge Patch](https://rfc-editor.org/rfc/rfc7396)
- [RFC 6902, JSON Patch](https://www.rfc-editor.org/rfc/rfc6902)
- [Microsoft, Azure REST API Guidelines](https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md)
- [Zalando, RESTful API Guidelines](https://opensource.zalando.com/restful-api-guidelines/)
- [Google AIP-134](https://google.aip.dev/134)
- [Google AIP-161](https://google.aip.dev/161)
- [APIs You Won't Hate, PUT vs PATCH vs JSON-PATCH](https://apisyouwonthate.com/blog/put-vs-patch-vs-json-patch)
