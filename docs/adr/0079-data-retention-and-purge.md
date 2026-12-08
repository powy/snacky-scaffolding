# ADR-0079: Data retention and purge

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Operations

*Reviewed by a second opinion and a final assessment, whose corrections are included: start of the delay and purge condition per data, expiry independent of the purge, files and copies, a test that catches forgotten tables, every personal-data duration justified.*

**Why it matters.** Several decisions say "purged after a period" without saying who purges, when, or from what point. The real risk is not choosing 7 or 30 days: it is deleting data still needed (a pending email, a retryable task), or believing data is gone while a copy remains (a stored file, an export).

**1. One retention table, defaults configurable per project.**

| Data | Default | Delay starts at | Purge condition | Origin |
| --- | --- | --- | --- | --- |
| Finished jobs | 30 days | End of execution | Succeeded, canceled, aborted, or failed after the last attempt; never a job still retryable | ADR-0053 |
| Idempotency keys | 24 hours | First request | Never a key whose operation is still in progress | ADR-0068 |
| Rate-limit counters | 24 hours | End of the window | Never a window still running; the rows hold a client address and a fingerprint of the account identifier, which are personal data | ADR-0085 |
| Received webhooks | 30 days | Reception | Processed, or definitively failed and reported to operations; the event identifier outlives the provider's redelivery window | ADR-0066 |
| Outbox emails, content | Cleared at once | Actual sending, or definitive failure | Never an email still pending or being retried, whatever its age | ADR-0041 |
| Outbox emails, metadata | 30 days | Actual sending, or definitive failure | Same | ADR-0041 |
| Undeliverable-address marks | Life of the account | Recording of the mark | Deleted with the account (C08) or when the address is confirmed again; a mark whose address is no longer the account's email is ignored when read and purged | ADR-0041 |
| Expired sessions and tokens | 7 days | Expiry or revocation | Except traces a still-active security mechanism needs | ADR-0018, ADR-0072 |
| Invitations | 30 days | Expiry, refusal, acceptance or revocation | The history stays in the audit log (ADR-0077) | C11 |
| Unfinalized uploads | 24 hours | Creation of the pending row | Protected against a concurrent finalization by an atomic state change (ADR-0069); the stored object is deleted too | ADR-0059 |
| Stored objects with no row | At least 7 days before they can be deleted | Creation of the object | Only counted until a person runs the deletion command, which skips younger ones | ADR-0059 |
| Data export files | 7 days | End of generation | Download refused at expiry, even if the purge is late | C08 |
| Inactive accounts | 2 years, then deletion 30 days after a warning email | Last sign-in or use | Never the only owner of an organization with other members; deleted as on request | C08 |
| `auth_events` | 12 months | Recording date | Through its purge function (ADR-0081) | ADR-0072 |
| `audit_events` | 12 months | Recording date | Through its purge function (ADR-0081) | ADR-0077 |

Data tied to an account or an organization follows their lifecycle (deletion, C08 and C11), not a delay.

**2. Expiry is checked when data is read, independently of the purge.** An expired session, token, invitation or export is refused at the moment of use, even if the purge runs three days late. The purge only reclaims space and limits retention.

**3. One purge task per category, no generic engine.** Each is a periodic task (ADR-0052): idempotent, deleting in batches with one commit per batch, resumable after an interruption (same approach as ADR-0075). Finished jobs use Procrastinate's built-in `remove_old_jobs` task, configured to also remove failed, canceled and aborted jobs, rather than custom code.

**4. Specific cases.**

- **Idempotency.** 24 hours is the protection window written in the API contract: after it, a replayed request performs the action again. A project whose clients can replay late (an offline mobile queue, an integrator with long retries) sets 7 days; the cost is a few more rows.
- **Webhooks.** One table. The rule is that the event identifier lives longer than the provider's redelivery window, usually a few days, so a late redelivery is still recognized as a duplicate. Raw content and identifier are split into two tables only if a project shortens the raw content's retention.
- **Emails.** The content holds links carrying tokens, so it is cleared as soon as the email is sent or definitively fails (ADR-0041), while the metadata (recipient, template, status, dates) stays 30 days for diagnosis.
- **Files.** Deleting a row does not delete the stored object. Files go through the `deleting` state of ADR-0059, with retries. Bucket lifecycle rules are a safety net: incomplete multipart uploads are aborted, and objects under the export prefix expire.

**5. Every table is declared.** Each table of the schema is declared either with a retention entry, or as permanent with its lifecycle stated (for example "until account deletion, C08", "until deleted by its organization"). A test lists the tables really present in the migrated database, in the schemas the project manages, and fails on any undeclared table, so a forgotten table is caught, not only a missing task. Listing the SQLAlchemy models would miss the tables they do not describe: the queue's (ADR-0053) and anything created by plain SQL. A new table holding temporary or personal data declares its lifecycle in the same change.

What is required is a policy, not necessarily a duration. A declaration is one of: purged after a stated period counted from a stated event; deleted with its parent or its account; kept while operationally required; technical metadata with no routine purge, with the reason (Alembic's version table, the project identity of ADR-0080). The queue's tables are declared according to their role: finished jobs are purged after their period, and a job that is waiting or running is never purged by age.

The test proves that every table has a policy. It does not prove that a purge works: each purge has its own test.

**6. Configuration with floors.** Durations are configurable per project, except the two logs (`audit_events`, `auth_events`), whose period is in their purge function and changes by a migration (ADR-0081). Startup refuses values below a floor: idempotency never shorter than the window promised by the API, webhook identifiers never shorter than the provider's redelivery window.

**7. Proof that the purge works.**

- Tests show that expired data is deleted and data still needed is kept.
- Each purge task records its last success; the diagnostics command (ADR-0074) reports any delay, and a delay beyond a threshold raises an alert.

**8. Purge of the logs.** The audit tables are purged only through a database function that deletes nothing younger than the retention period; the application role has no other way to delete from them (ADR-0081). This protects against accidents, not against a compromised process able to insert false events. Acceptable for a foundation, and stated as such.

**9. Personal data.**

- Every retention of personal data is justified by its purpose, even when no text sets a number of days.
- Audit logs: 12 months, the top of the CNIL's recommended range of six months to one year. Justification: investigating security incidents, detecting fraud, handling disputes with organization owners. A project without particular security stakes can set 6 months, by a migration that replaces the purge function (ADR-0081). When an account is deleted, the logs keep the pseudonymized identifier rather than deleting the rows (ADR-0077).
- The privacy policy (C06) states the durations actually configured, in plain language, not table names.

**10. Backups and restores: before the first production deployment.** A restore puts the database back as it was at the time of the backup: an account deleted since then is back, with its data, and nothing in the restored database remembers the deletion. This happens at the first restore of any project, whatever its volume, and ADR-0040 already requires backups whose restore is tested. It is therefore settled before the first production deployment, not later:

- **Backups have a retention period,** set with the host and written in the retention table of the project, so that deleted data disappears from the backups after a known time.
- **A list of completed deletions is kept outside the database.** When an account deletion completes, one entry is written in file storage (ADR-0055): the account's identifier and the date, no other data. A database restore does not touch it. Entries older than the retention period of the backups are purged.
- **After a restore, deletions are applied again before the service reopens.** One operations command (ADR-0074) reads the list and runs the deletion again for every account in it; the cleanup tasks are idempotent (ADR-0052). The restore procedure includes this step and is tested once.
- Reconciliation of stored files deletes nothing automatically (ADR-0059), so a restore cannot make it delete valid files.

| Option | Pros | Cons |
| --- | --- | --- |
| **A list of completed deletions outside the database, and a command (chosen)** | Reliable and quick during an incident; the usual practice, known as a suppression list | One small write and one command to build |
| A written procedure only | Nothing to build | The operator must find the deletions by hand in the logs, during an incident; if the logs have expired or are incomplete, deleted accounts stay restored |

Data protection authorities do not require erasing a person from every backup at once; they expect backups to expire on a schedule and a restore not to bring erased data back into use. The two first points above answer these. This was checked through secondary summaries, not the authorities' own texts: to verify with the project's legal review (C06).

**Deferred to the first project with volume.** Dedicated indexes for batch selection; object versions in storage.

**Depends on:** ADR-0018, ADR-0040, ADR-0041, ADR-0055, ADR-0081, ADR-0085, ADR-0052, ADR-0053, ADR-0059, ADR-0066, ADR-0068, ADR-0069, ADR-0072, ADR-0074, ADR-0075, ADR-0077, C06, C08, C11.

## Sources

- [CNIL, tracing operations (log retention)](https://www.cnil.fr/fr/securite-tracer-les-operations)
- [Procrastinate, delete finished jobs](https://procrastinate.readthedocs.io/en/main/howto/production/delete_finished_jobs.html)
