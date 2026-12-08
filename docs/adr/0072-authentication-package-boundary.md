# ADR-0072: Authentication package boundary: ownership, transactions, side effects, deletion

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

*Reviewed by a second opinion, whose corrections are included: side effects go through the outbox, extension points are typed, and deletion blocks access first.*

**Scope.** The package targets one supported stack (FastAPI, SQLAlchemy, Alembic) and depends on no business module of the applications using it. No universal abstraction is built for a hypothetical change of framework.

**Ownership.**

| Subject | Package | Application |
| --- | --- | --- |
| Accounts: identifier, account email (sign-in, recovery, security), authentication status, anonymized deletion | ✓ |  |
| Sign-in methods, credentials, sessions, tokens, factors, `auth_events` | ✓ |  |
| Passwords, OIDC, re-authentication, linking, recovery (ADR-0017–ADR-0019, ADR-0070, ADR-0071) | ✓ |  |
| Authentication routes (`/api/auth/…`), CSRF protection | ✓, provided | Mounts them |
| Content of authentication emails | ✓, default templates | Can override templates; owns delivery |
| Displayed profile (name, avatar), settings (ADR-0016), terms acceptance (C09), business notification emails |  | ✓ |
| Organizations, memberships, `can()` (ADR-0044, ADR-0045, ADR-0054) |  | ✓ |
| Full account deletion | Blocking mechanism and deletion of its own data | Orchestration |

**The tables, in one place.** This list is the reference; ADR-0017, ADR-0070 and C08 point to it.

| Owner | Table | Columns |
| --- | --- | --- |
| Package | `accounts` | `id`, `status`, `email`, `email_verified_at`, `created_at`, `updated_at`, `deleted_at`, `last_active_at`, `inactivity_warned_at` |
| Package | `sign_in_methods` | `id`, `account_id`, `issuer`, `subject`; unique on (`issuer`, `subject`) |
| Package | `credentials` | `sign_in_method_id`, `password_hash`; one row per local sign-in method, deleted with it |
| Package | `auth_factors` | `account_id`, type, factor data |
| Package | `sessions`, `auth_tokens`, `auth_events`, and the rate-limit counters (ADR-0085) | Purpose in ADR-0017, sessions in ADR-0018; columns fixed with the first migration |
| Application | `profiles` | `account_id`, display name, avatar, and what each project adds |
| Application | Settings (ADR-0016), terms acceptance (C09), `organizations`, `memberships` (ADR-0044) | |

Where the email lives was compared:

| Option | Pros | Cons |
| --- | --- | --- |
| **One email, in the package's `accounts` table (chosen)** | The package signs in, recovers and notifies without asking the application; one address, so nothing drifts apart | `accounts` is more than an identifier and a status; the application reads the email through the package |
| Only in the sign-in method (the local method is "this email and this password") | `accounts` stays minimal | An account that only signs in through a provider has no recovery address; changing the email would change the sign-in method, which ADR-0070 forbids |
| In the application's `profiles` | The package holds no personal data besides its logs | The package cannot recover an account without calling the application, which breaks this boundary |

- The `subject` of the local sign-in method is the account's identifier, never the email, which can change (ADR-0070).
- A new email replaces the old one only when its verification link is used; until then it is kept with the token. `accounts.email` is therefore always a verified address: an account is created only once its address is verified (ADR-0070, point 4).
- A second address for business notifications is a product feature, added by a project in its own tables.

`profiles` belongs to the application because its content differs per project (name, avatar, job title, phone): in the package, every project would have to modify the package to add a field. The cost is that the package's emails do not know the account's name unless the application passes it, which the template override already allows.

**Rules of ownership.** The application may reference the account identifier by foreign key, modifies accounts only through the package's public API, and never modifies the package's tables directly. The package knows no business table. Referencing `accounts.id` puts that identifier and that table in the package's compatibility contract: they are no longer internal details free to rename. The account's **authentication status** (active, blocked, being deleted) belongs to the package and is distinct from business statuses such as a subscription.

**Transactions: owned by the caller, with a concrete owner.** The application provides the unit-of-work block of ADR-0009: a transaction exists only inside it, and it commits on success and rolls back on failure. The package's services receive the session of the block they are called from; they never call `commit()`, a global `rollback()` or close the session; they may `flush()`. The package's routes open the same block, which they receive through dependency injection when the application mounts them. The commit happens **before** the response is sent, because the block ends inside the route: a failure at commit produces an error, never an apparent success, and a test checks it. A dependency that commits after `yield` is not used, since FastAPI runs that part after the response (ADR-0009). This follows SQLAlchemy's guidance to keep session and transaction management outside the functions that work with data.

**Side effects: never inside the transaction.** The package never sends an email directly: it enqueues an email request in the business transaction, through the email port the application implements (outbox of ADR-0041, mechanism of ADR-0052; see the ports below), and delivery happens after commit. A canceled sign-up therefore never sends a link to an account that does not exist. Sending right after commit was considered and rejected: it leaves a loss window if the process stops between commit and sending, and ADR-0052 already chose the stronger guarantee. The package decides the content of authentication emails; the application owns delivery.

**Extension points: a few explicit callbacks, two contracts.**

| Kind | Example | Contract |
| --- | --- | --- |
| Transactional extension | Create the personal organization at sign-up | Same session; no network call. A business refusal (terms not accepted) is returned as an outcome, which the sign-up route answers; a failure is raised (ADR-0091). Either one cancels the whole operation |
| After-commit processing | Notify an external service | A task enqueued in the transaction (ADR-0052), run after commit, retried |

No plugin system or event bus. The documentation states which extension points can make an operation fail: that is part of the public API.

**Ports: what the package needs from the application.** The package cannot import the application, or it could not be installed in another project. For each thing it needs, the package defines a small contract (a port), and the application provides the implementation when it mounts the package.

| Port | The package asks for | The application provides |
| --- | --- | --- |
| Email | Sending one email: a template, a recipient, the values to fill in | The writing of the outbox row and its task, in the current transaction (ADR-0041, ADR-0052) |
| Sign-up data | Nothing: the sign-up route accepts fields the application declares (a typed model), validates them, and passes them to the transactional extension | The fields and what is done with them, such as recording the acceptance of the terms (C09) and the interface language in the sign-up transaction |
| Rate-limit storage | Consuming one unit of a quota (ADR-0085) | The PostgreSQL implementation shipped with the package by default, or another store |

Letting the package import the application's task interface was the alternative: one contract less to write, but a package tied to one application. Proof: the consumer project of ADR-0073 provides the three ports, with one extra sign-up field, and a sign-up succeeds.

**Account deletion: block access first.** Deleting organizations and files, then calling the package, would leave an active account on half-deleted data if cleanup failed midway, and deleted files cannot be rolled back. The order is:

1. Check business conditions (for example the last owner of a shared organization, C11).
2. In one transaction: set the account to *being deleted*, which makes it unusable (sessions revoked, sign-in refused), and enqueue the cleanup work.
3. Clean up through idempotent, resumable tasks (organizations, files, following ADR-0059).
4. Finalize the anonymization or deletion of the package's data.

Personal data sits in tables of both owners, so each erases its own part, and neither assumes the other does it:

- **The package** deletes sign-in methods and their credentials, sessions, tokens and factors, replaces `accounts.email` with a unique non-routable value and sets `deleted_at`. The `accounts` row stays, so references such as `created_by` remain valid (C08).
- **The application** deletes the `profiles` row (name, avatar) during step 3, with the settings and the terms acceptance.

| How the name is erased | Pros | Cons |
| --- | --- | --- |
| **The profile row is deleted; the interface displays "Deleted account" (chosen)** | Nothing personal is left; the text is translated like any other (ADR-0076), as for the personal organization's name (ADR-0054) | The API states that an account is deleted, and the interface handles an account with no profile |
| The profile row is kept, with "Deleted account" written in the name | Nothing special in the interface | A text stored in the database and shown untranslated; a leftover row to explain in the privacy policy |

The package owns the blocking mechanism and the deletion of its data; the application owns the orchestration.

**Migrations.** The package has its own Alembic branch (ADR-0011, `upgrade heads`). An application migration referencing the package's tables declares `depends_on` a **specific** package revision that introduces the needed schema. Migrations ship inside the built package, and how the consuming application's Alembic environment discovers them is documented. `upgrade heads` fixes the order of execution, not compatibility: a destructive change (removing a column the application uses) needs explicit coordination, in two steps (add, migrate, then remove), covered by the production migration rules.

**Depends on:** ADR-0009, ADR-0011, ADR-0041, ADR-0044, ADR-0046, ADR-0052, ADR-0059, ADR-0070, C08, C11, ADR-0091.

## Sources

- [SQLAlchemy 2.0, session basics: when to construct, commit and close a session](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [Alembic, working with branches (depends\_on)](https://alembic.sqlalchemy.org/en/latest/branches.html)
