# ADR-0069: Server-side races: the database as last guard

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

**The case.** Two requests check at the same time "is this name free?", both get "yes", and both create. Or two requests read a counter at 10, add 1, and write 11 instead of 12. There is no real alternative here: these are coding rules, recorded so an agent looking for "how to avoid a duplicate" finds them.

**Rules.**

1. **The database is the last guard.** Every uniqueness rule is a database constraint (ADR-0044). Code may check first to give a friendly message, but the constraint is what guarantees it. Its violation is converted to `409 Conflict` with a stable error code (C10). Other violations are told apart: a foreign key on a reference supplied by the client, such as an identifier that does not exist in this organization (ADR-0054), is a `422`; any violation the code does not recognize is a server error, logged, and never shown raw (ADR-0083).
2. **Changes happen in the database, not by reading then rewriting:** `UPDATE … SET count = count + 1`, or `UPDATE … WHERE status = 'pending'` checking the number of rows affected.
3. **`SELECT … FOR UPDATE`** only for a short server-side critical section, in a short transaction (ADR-0009), never across a person's wait.

   **A rule that spans several rows: lock one parent row, re-check, write.** Example: an organization always keeps at least one owner (C11). With two owners who each remove the other at the same moment, each request sees another owner and both commit: no owner remains. Checking again inside each transaction does not prevent it, since each looks before the other has written, and no row constraint expresses a count.

   | Option | Pros | Cons |
   | --- | --- | --- |
   | **Lock the parent row, re-check under the lock, write (chosen)** | The second request waits, then sees the true state and is refused; the rule stays in the application's code, next to its message | Requests that change the same organization's memberships run one after the other |
   | A database trigger that counts | Cannot be forgotten by a new code path | The rule is hidden in the database, and the trigger needs the same lock to be correct |
   | Serializable isolation for these transactions | No explicit lock | Every caller must retry on a serialization failure (rejected in ADR-0009) |

   - Every operation that can remove an owner (demotion, removal, leaving, account deletion) locks the organization's row with `FOR UPDATE`, re-checks the rule, then writes.
   - **Lock order.** Every unit-of-work block locks the caller's membership row in shared mode (ADR-0009). If the organization's row were locked after that, two owners acting on each other would each hold their own membership and wait for the other's: PostgreSQL would cancel one of them, correctly but with an error the person cannot understand. A block that changes memberships therefore locks the organization's row first, before the membership check.
   - An operation that concerns several organizations, such as an account deletion, locks them in a fixed order (by identifier).
   - This is the reference recipe for any rule that spans several rows.
4. Background tasks and webhooks already follow the same logic (ADR-0052, ADR-0066).

**Tests:** two simultaneous creations of the same unique name: one succeeds, the other gets `409`. The last two owners of an organization leave, demote each other and delete their accounts at the same time, in every combination: one owner always remains, and no request ends on a deadlock. The organization has a third, ordinary member, so that deleting the organization is not a way to pass the test.

**Depends on:** ADR-0009, ADR-0044, ADR-0052, ADR-0066, C10.
