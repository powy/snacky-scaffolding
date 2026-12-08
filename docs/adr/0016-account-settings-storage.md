# ADR-0016: Account settings storage: 1:1 table with a JSONB document validated by Pydantic

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **`account_settings` table (1:1 with `accounts`), one JSONB column validated by a Pydantic model with defaults (chosen)** | New setting = no migration; strict validation on read and write; defaults defined in one place; keeps `accounts` narrow | No SQL constraint per setting; querying one setting across accounts is less natural |
| One typed column per setting | Database-level types and constraints; simple queries | One migration per new setting; ever-widening table |
| Key-value table (`account_id`, `key`, `value`) | Flexible, one row per setting | Untyped values; validation scattered; heavy queries to rebuild a profile |
| JSONB column directly on `accounts` | No join | Every settings write touches and locks the `accounts` row; mixes identity and preferences |

**Justification.** Account settings are read and written as a whole, change often early in a project, and are rarely used in server-side queries. A JSONB document avoids one migration per setting, and Pydantic provides the strict validation the database would not.

**Discussion.**

- **Evolution.** Defaults live in the Pydantic model, so a row written before a new setting existed is read with the default, but the row itself is not updated. Any SQL query on a missing key must apply the same default (COALESCE), or the key is backfilled by a batch task (ADR-0075, never in a migration). Renaming or changing the type of a setting needs either a validator that accepts the old shape or such a backfill; a `schema_version` field inside the document makes this explicit.
- **Old code reading new documents.** During a rolling deployment (ADR-0075), the previous release also reads documents written by the new one. If it rejected unknown fields it would fail; if it ignored them and wrote the whole document back, the new setting would be lost. Stored documents are therefore read keeping unknown fields, and written back with them. Validation of requests stays strict: an unknown field sent by a client is refused (ADR-0062). Rejecting unknown fields in stored documents was the alternative: stricter, but it breaks the previous release at every deployment that adds a setting. A test reads and saves a document containing an unknown setting with a model that does not declare it, and finds the setting still there.
- **Concurrent writes.** Two tabs saving different settings can overwrite each other with a read-modify-write. Decision: optimistic locking. The row carries a version number; a write with a stale version is rejected and the client reloads. PostgreSQL's JSONB merge operator is shallow (nested objects are replaced, not merged), so patches are applied in Pydantic, in the four steps of ADR-0062, and the whole document is written with the version check. Values that change without the person editing their settings, such as the last organization used (ADR-0054), are kept outside the versioned document, or each change would make an open settings form fail.
- **Querying.** If a job needs all accounts with a given setting (for example email notifications enabled), an expression index on that JSONB key keeps the query fast.
- **When to promote a setting to a column.** As soon as a setting becomes a business rule queried by the backend (billing plan, notification schedule), it moves to a typed column with constraints. JSONB is for preferences, not for data the system reasons about.

**Depends on:** ADR-0007, ADR-0075.
