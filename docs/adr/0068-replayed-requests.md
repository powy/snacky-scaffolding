# ADR-0068: Replayed requests: idempotency keys

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

**The case.** The person clicks "Create", the network drops before the response, the browser or the person sends again: two items are created. For an order or a payment, it is serious.

| Option | How | Pros | Cons |
| --- | --- | --- | --- |
| Button disabled while sending | Interface only (ADR-0025) | Simple | Covers neither a network drop nor an API client that retries |
| **Idempotency key (chosen, in addition to the disabled button)** | The client sends an `Idempotency-Key` header (one UUID per action); the server stores the key with the response for 24 hours; seeing the same key again, it returns the same response without doing anything again | Covers every case; Stripe's practice, and the IETF is standardizing the header (draft `Idempotency-Key`, not yet an RFC) | A key table and some logic |

**Rules.**

- **Identity of a request.** A key is bound to the account, the method, the full route including the organization, and a fingerprint of the body. The same key with any of these different is a `422` error, so the response of another request is never returned: without the route, a key sent to organization A and then to organization B would return A's response to B.
- **Permission first.** The session and the membership are checked (ADR-0054) before a stored response is returned. A member removed since the first request cannot replay it.
- **One transaction.** The key row is inserted in the same unit-of-work block as the creation, under a unique constraint (ADR-0069). Two simultaneous requests therefore create once. A failed creation is rolled back with its key, so a retry runs again. Looking the key up before the transaction was the alternative: it is the read-then-write that ADR-0069 forbids, and two simultaneous requests would both create.
- **A request still in progress.** A second request that arrives while the first has not finished receives `409`, as in the IETF draft; the client retries shortly. An operation in several blocks around an external call (ADR-0009) writes its key in the first block, marked in progress, and its response in the last; the purge never removes a key in progress (ADR-0079).
- **What is stored.** The status and body of a successful operation only. Never a server error, and never a `Set-Cookie` header or another credential: a replayed response must not hand out a session.
- **Required** on creations with a sensitive effect: payment, email sent to others, costly operation. **Accepted but optional** elsewhere.
- **Frontend:** a key is generated automatically for each form submission and reused if that submission is retried, so nobody has to think about it.
- Stored keys expire after 24 hours and are purged by a periodic task (ADR-0052).

**Tests:** two `POST` with the same key create one item and return the same response, including when they are sent at the same time; the same key with a different body, route or organization returns `422` and never an unrelated response; a member removed after the first request cannot replay it.

**Depends on:** ADR-0009, ADR-0025, ADR-0052, ADR-0054, ADR-0069, ADR-0079.

## Sources

- [IETF draft, The Idempotency-Key HTTP Header Field](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- [Stripe, idempotent requests](https://docs.stripe.com/api/idempotent_requests)
