# ADR-0059: Database and storage consistency

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** File storage

A file and a SQL row cannot be written atomically, and ADR-0009 forbids external I/O while a transaction is open.

A file is two things in two places: a row in the `files` table and an object in storage.

**What can go wrong without precautions.**

| Failure | Result |
| --- | --- |
| The person closes the tab mid-upload | A half-written object, or a row announcing a file that does not exist |
| The server restarts between the upload and the database update | A stored object nothing references (orphan, paid for nothing) |
| Deletion removes the object, then fails before removing the row | A row pointing to a missing file: broken download link |
| Deletion removes the row, then fails before removing the object | An orphan object, possibly personal data believed deleted (GDPR) |

**Upload: alternatives.**

| Option | On failure |
| --- | --- |
| **Row first in `pending`, object next, then `ready` (chosen)** | At worst a `pending` row remains, with or without its object; invisible to the application, and found and removed by the cleanup task |
| Object first, row next | At worst an orphan object the database has no trace of; only a full storage scan can find it |
| Files in PostgreSQL | No consistency problem, but rejected in ADR-0056 (size, cost, connection pool) |

**Deletion: alternatives.**

| Option | On failure |
| --- | --- |
| **Row marked `deleting` (or removed with its key recorded in a work table) in a transaction; object deleted afterward by an idempotent task (chosen)** | The task is retried until it succeeds; no broken link, no lasting orphan |
| Object first, row next | Risk of a broken link |
| Row first, object next, in the same request | Risk of an orphan, and the person's request waits for the storage call |

This is the principle of the email outbox (ADR-0041): the intention is recorded in the database inside the transaction, and a worker performs the external effect afterward.

**Upload.**

1. A transaction creates the `files` row in state `pending`, with a server-generated storage key.
2. Outside any transaction, the content is streamed to storage.
3. A transaction sets the row to `ready` and records size, detected type and content hash.
4. If step 2 or 3 fails, the row stays `pending`. A periodic task (ADR-0052) removes `pending` rows older than the delay of the retention table (ADR-0079, 24 hours by default), and their objects if any.

**Deletion.**

1. A transaction sets the row to `deleting` (or removes it and records the object key in a work table), on the same principle as the outbox (ADR-0041) and transactional enqueueing (ADR-0052).
2. After commit, a task deletes the object. It is idempotent: deleting an absent object is not an error.

**Safety net: reconciliation counts, a person deletes.** A periodic reconciliation lists storage objects that have no matching row. It deletes nothing: it reports their number in the health report (ADR-0074). Deletion is a manual operations command (ADR-0074), which shows how many objects are concerned and from which dates, skips objects younger than the grace period declared in the retention registry (ADR-0079), and asks for confirmation.

| Option | Pros | Cons |
| --- | --- | --- |
| **The task counts; a manual command deletes (chosen)** | Nothing is deleted without someone looking; the least code; an abnormal number is seen before any deletion | Orphan objects stay until someone runs the command |
| The task deletes after a grace period (the earlier text) | Storage cleans itself | "No row" has innocent causes: a database restored from an earlier backup, a database paired with the wrong bucket. The task would then delete valid files, which cannot be recovered; the grace period protects an upload in progress, not these cases |
| Automatic deletion made safer: a key prefix per environment, report by default, deletion behind an option and below a ceiling (the review's proposal) | Automatic once enabled | Three additions to configure; the prefix covers only a bucket shared by two environments; nobody knows the right ceiling in advance |

Orphan objects are rare by construction: the row is written first, so an interrupted upload leaves a `pending` row, which the cleanup task removes with its object. An object without a row means a defect or an accident, and neither justifies an automatic deletion. This is "safe by default" (ADR-0009): the cost is a little storage space. The foundation adds no guard against a bucket shared by two environments: with no automatic deletion, such a mistake shows as a large number in the report and destroys nothing.

**Consequences.** Only `ready` rows are visible to the application. Deleting an organization or an account (C08, C11) goes through the same mechanism.

**Tasks required.** Three tasks: cleanup of `pending` rows older than the delay of ADR-0079 (interrupted or abandoned uploads, ADR-0058); deferred deletion of marked objects; periodic reconciliation (for example daily), which only counts. They need the durable task mechanism (ADR-0052, ADR-0053), so this decision is implemented once those are settled, as ADR-0055's order of work states.

**Reversibility.** States and tasks are internal; changing them later touches neither the API nor the frontend.

**Depends on:** ADR-0009, ADR-0041, ADR-0052, ADR-0053, ADR-0055.
