# ADR-0083: API error format: RFC 9457 problem details, with public codes

- **Status:** Accepted, subject to the check with the generated client named below
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

*Reviewed by a second opinion, whose corrections are included: a stable problem type in place of `about:blank`, responses built from an allow-list and not by removing one field, codes owned by this contract and not by Pydantic, an OpenAPI contract that is verified, the limits of "one shape", and a more modest wording of resource concealment.*

**What is decided.** When a request fails, the body of the response explains the failure. The frontend reads it to show a message in the account's language (ADR-0076) and to place it under the right form field (ADR-0025). This format is part of the wire contract, like dates and field names (ADR-0062 to ADR-0064), and is fixed before the first route.

FastAPI's default format has two defects here: each validation error echoes the submitted value, so a refused password is sent back and may be logged; and its messages are English sentences, where ADR-0076 wants a code and parameters.

| Option | Pros | Cons |
| --- | --- | --- |
| **RFC 9457 problem details, with extension members (chosen)** | A published standard envelope that tools and other languages recognize, in line with ADR-0062 and ADR-0067; one shape for every error the application produces | FastAPI does not produce it, so its errors are converted; a few standard members are rarely used |
| FastAPI's `{"detail": …}`, corrected | Closest to what FastAPI documents | A private format every other client must learn; it could be made uniform, but without the benefit of a standard envelope |
| A format of our own, such as `{"error": {…}}` | Exactly what is needed | The same work as the standard, without its recognition |

**Justification.** FastAPI's errors must be converted whatever the option, to remove submitted values and add codes, so the standard costs little more. The standard is well established as a specification; many APIs still use private formats, so this is a sound choice, not a universal habit.

**Shape.**

```json
{
  "type": "/problems/validation-failed",
  "title": "Validation failed",
  "status": 422,
  "code": "validation_failed",
  "params": {},
  "errors": [
    { "location": ["body", "title"], "code": "string_too_long", "params": { "max_length": 200 } }
  ],
  "request_id": "…"
}
```

- The response has `Content-Type: application/problem+json`, and its real HTTP status equals `status`.
- `type` identifies a category of problem and never varies per occurrence. By default it is a relative reference under `/problems/`, which the RFC permits. The reason is that the foundation has no address of its own: an absolute address identifies a category of problem, not the current server, so it would be the same in development, staging and production, but it differs per project. The identity of a relative reference depends on how it is resolved, so clients compare `code`, not `type`. A project with a documentation site sets the base of its problem types to an absolute address, once, in the code registry. `about:blank` is not used, since the RFC then expects `title` to be the plain HTTP label.
- `code` is the identifier the frontend translates. It overlaps with `type`; one registry defines both, so they cannot diverge.
- `title` is an English sentence for developers, never shown to the people using the application.
- `errors` lists the fields in error. `request_id` is the reference a person can quote to support (ADR-0050).

**Responses are built from an allow-list.** Removing the submitted value is not enough: sensitive data can also sit in a custom message, an exception, or the context Pydantic attaches to an error. A response contains only a recognized public code, a controlled location, and the parameters explicitly allowed for that code (for example `max_length`). No exception message, SQL, traceback or submitted content is copied automatically, and Pydantic's context is never copied as a whole into `params`. The same care applies to logs: a log line that records the validation exception or the request body leaks what the response no longer does (ADR-0050).

**Codes belong to this contract, not to Pydantic.**

- An explicit mapping translates internal errors into public codes. A name such as `string_too_long` may match Pydantic's, but through the mapping, so a Pydantic update cannot silently change the public API.
- Each code declares the type of its parameters.
- An unrecognized validation error maps to a fallback code.
- The frontend shows a generic message for any code it does not know. The generated client does not remove that need: an open tab can run the previous frontend against a newer API (ADR-0082).

**OpenAPI: verified, not assumed.** A custom exception handler does not document the responses by itself.

- The default `422` schema is replaced, `application/problem+json` is declared, and each operation declares the business errors it can return: the outcomes in its service's return type (ADR-0091).
- Each status in use (400, 401, 403, 404, 405, 409, 412, 413, 422, 428, 429, 503; 413 is an upload over the size limit, 503 the rate limiter being unavailable) has its list of codes in the schema.
- Typed codes with `params` declared as a free dictionary do not give checked parameters: the schema links each code to the schema of its parameters.
- **Check at build time.** The chosen generator (ADR-0029) must expose the errors, their codes and their parameters with the expected types. This record is validated subject to that check. If the generator cannot express it, the frontend's types for errors are generated from the code registry itself.
- A test compares the errors really returned with the declared ones.

**Limits of "one shape".**

- It covers what the application produces: validation, business errors, unknown API routes, authentication, internal errors. A proxy can still answer a `502` with an HTML page, and a network failure has no body: the frontend handles a response that is missing or not in this format.
- Converting errors preserves the HTTP headers that carry meaning: `WWW-Authenticate`, `Retry-After`, `Allow` and the like.
- An internal error is a generic `500` with `request_id`; technical details go to protected logs only. A response of the server that fails its own validation is an internal error, not a `422`.

**Concealed resources.** For a resource whose existence must stay private, "does not exist" and "no access" return the same status and the same public content (ADR-0054); only `request_id` differs. This removes the obvious signal. It does not prove that existence can never be inferred: response times or other routes may still give hints, which ADR-0054 limits by doing no costly work in only one of the two cases.

**Depends on:** ADR-0025, ADR-0029, ADR-0047, ADR-0050, ADR-0054, ADR-0062, ADR-0067, ADR-0076, ADR-0082, ADR-0091, C10.
