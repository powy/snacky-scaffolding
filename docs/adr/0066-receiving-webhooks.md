# ADR-0066: Receiving webhooks: verify, store, answer, process later

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** External services

**The situation.** A third-party service calls the application to report an event: a payment succeeded, an email bounced, a commit was pushed. It is an incoming request from the Internet, without an account session. Four traps: anyone can call the URL and pretend to be the provider; the provider sends the same event several times (it guarantees at-least-once delivery, like the tasks of ADR-0052); events arrive out of order; and if the answer is slow, the provider considers the delivery failed and sends again.

**Rules.**

1. **One dedicated route per provider**, `POST /api/webhooks/{provider}`, outside the organization routes (ADR-0054), since there is no signed-in account. It uses neither the session nor the CSRF protection: its authentication is the signature.
2. **The signature is checked first**, on the **raw** request body, before decoding it (re-serializing the JSON changes the bytes and breaks the signature). HMAC-SHA256 with a shared secret, compared in constant time (`hmac.compare_digest`); timestamp checked with a tolerance of a few minutes, to block the replay of an old intercepted request; several secrets accepted during a rotation, so the secret can change without an outage. The sender chooses the scheme, not the receiver: the application follows the provider's documented scheme, with the provider's own library when it exists. Standard Webhooks (below) applies when the sender uses it, and to webhooks the application itself sends. An invalid signature returns `401`, logged, without detail.
3. **Answer fast, process later.** In one transaction, the route stores the event in a `webhook_events` table, enqueues a processing task (ADR-0052), and answers `200`. The provider gets its answer in milliseconds, and slow or failing processing does not cause cascading redeliveries.
4. **Deduplicate.** The table has a unique constraint on (provider, event identifier). A duplicate answers `200` without doing anything again, and processing itself stays idempotent (ADR-0052).
5. **Order is not trusted.** A "subscription canceled" event can arrive before "subscription created". Either the event's timestamp or the resource's version is compared before writing, so a newer state is never overwritten; or, safer, the event is treated as a signal ("something changed on subscription X") and the current state is read back from the provider through its adapter (ADR-0065).
6. **Unknown event types** are answered `200` and logged, without processing; otherwise the provider resends them indefinitely.
7. **Limited retention.** The raw content of events is kept for a limited time, for debugging and to replay a processing step, then purged. It often contains personal data, so the duration is stated in the privacy policy (C06).
8. **Tests**, with signed events as fixtures: invalid signature refused, old timestamp refused, duplicate processed once, out-of-order events leave a correct state, unknown type ignored.

**Standard Webhooks.** An open specification for sending and signing webhooks uniformly: three headers (`webhook-id`, `webhook-timestamp`, `webhook-signature`), an HMAC-SHA256 signature computed over "id.timestamp.body", and verification libraries in many languages. Several providers follow it, notably those delivering through the Svix service, which uses the same scheme with `svix-` header names. A receiver cannot impose it on a provider that signs differently; it is the format used when a sender supports it, and the format of any webhook the application sends.

**What ships.** The mechanism is built, not left as rules: the first project that needs webhooks would otherwise build it under time pressure, possibly without its subtle parts (raw-body signature, deduplication, order), and a second project would build it differently. It is built with one real consumer, so its design is checked against a real provider's format rather than only against tests.

| Option | Pros | Cons |
| --- | --- | --- |
| **Mechanism and its first real use, the email provider's delivery events (chosen)** | Checked against a real format (Resend signs through Svix); gives the application a useful fact, an address that no longer receives email; settles what ADR-0041 does with bounces | The most to build; the handler is tested with signed fixture events, never live in development or CI; adds a small product behavior (C02) |
| Generic mechanism, no real provider | Ready and tested, in one form | Built without a consumer: never checked against a real provider; code that only tests run |
| Rules only | Nothing to build or maintain | The first project builds it from scratch, maybe without its subtle parts; contradicts the reason the foundation ships common mechanisms with traps in them (see ADR-0058) |

- **Parts.** The route `POST /api/webhooks/{provider}`, the `webhook_events` table, a signature-check interface implemented per provider, the processing task, the list and replay commands (ADR-0074) and the retention entry (ADR-0079).
- **Off without a secret.** A provider's route answers `404` while its signing secret is not configured. Development and CI use Mailpit (ADR-0020) and need no account, as before.
- **The email provider's handler.** It verifies the Svix signature (Svix library, or the provider's SDK if it offers verification; checked when the adapter is built) and deduplicates on the `svix-id` header. It processes delivery, bounce, complaint and suppression events: the outbox row found by the provider's message identifier gets its final status (ADR-0041), and a hard bounce, a complaint or a suppression marks the address undeliverable (ADR-0041, C02). Other event types are ignored as in rule 6.
- **Tests.** The cases of rule 8, with fixture events signed in the provider's format, plus: a bounce marks the address; a later event for an address the account no longer uses changes nothing.

**Not in the foundation.** Sending webhooks of our own to customers (if a project becomes a platform with a public API) is decided per project; Standard Webhooks would then be the natural format.

**Depends on:** C02, C06, ADR-0041, ADR-0052, ADR-0054, ADR-0058, ADR-0065, ADR-0074, ADR-0079.

## Sources

- [Standard Webhooks](https://www.standardwebhooks.com/)
- [Hookdeck, Standard Webhooks](https://hookdeck.com/changelog/standard-webhooks)
- [Webhook Relay, verify Standard Webhooks signature](https://webhookrelay.com/verify-standard-webhooks-signature.md)
- [Resend, verify webhook requests](https://resend.com/docs/webhooks/verify-webhooks-requests)
- [Svix, verifying payloads](https://docs.svix.com/receiving/verifying-payloads/how)
