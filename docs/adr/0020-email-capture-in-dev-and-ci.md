# ADR-0020: Email capture in development and CI: Mailpit

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Email

| Option | Pros | Cons |
| --- | --- | --- |
| **Mailpit, a fake SMTP server with a web inbox and an HTTP API, run in docker compose (chosen)** | Every email visible and clickable locally; end-to-end tests read the reset link through its API; no account, no network, no risk of real sends | One more container |
| Mailtrap Email Sandbox (hosted) | Shared inboxes per project, spam score and HTML checks; same vendor can also send in production | External account and network needed in CI; free plan limited to about 50 test emails per month |
| Log emails to the console | Nothing to install | Rendering and full flows cannot be tested; end-to-end tests must parse logs |
| MailHog | Same idea as Mailpit, long-standing | No longer maintained; Mailpit is its maintained successor in practice |

**Justification.** Password reset is the feature most likely to break silently. Mailpit lets the whole flow be tested end to end, locally and in CI, without any external service or credentials.

**Discussion.**

- **How tests use it.** The application sends to Mailpit's SMTP port; tests then call Mailpit's HTTP API to find the message for a given recipient, extract the link and continue the journey. No mocking of the email layer, so the real templates and the real sending code are exercised.
- **Isolation between tests.** Each test uses a unique recipient address (for example with a random suffix), so parallel tests never read each other's messages; the inbox is never cleared globally while tests run in parallel; each test filters on its own recipient.
- **Beyond capture.** Mailpit shows the HTML and text versions side by side and offers a basic HTML compatibility check, enough to catch broken templates before staging.
- **Why not the hosted sandbox.** Mailtrap's sandbox adds spam scoring and shared team inboxes, useful for QA on staging; in CI it adds network, credentials and a quota that tests can exhaust. It can still be used on staging alongside ADR-0041.
- **Why not console logging.** It is enough to read a link by eye, but not to test the rendered email or to automate the flow; it also tempts code paths that differ between environments.
- **Cost.** One small container defined in docker compose, also started in CI as a service; nothing to configure per developer.
- **What Mailpit covers.** Mailpit receives SMTP. If the production provider is called through its HTTP API (ADR-0041), that adapter is a different code path: it is tested separately, against the provider's test mode or a stubbed HTTP endpoint, together with the provider's webhooks.

## Sources

- [Resend vs Mailtrap testing models](https://thegtmdirectory.com/compare/resend-vs-mailtrap)
- [Mailtrap sandbox pricing](https://toolquestor.com/vs/resend-vs-mailtrap)
