# ADR-0041: Production email provider: Resend

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Email

| Option | Pros | Cons |
| --- | --- | --- |
| **Resend (chosen)** | Simple HTTP API with an official Python SDK; free tier of 3,000 emails per month; test addresses that simulate delivered, bounced and complained outcomes | Test mode simulates events rather than capturing mail; US company (check data processing terms) |
| Brevo | European (French) company, EU data hosting; transactional and marketing in one account; generous free daily quota | API and developer experience less modern; marketing-oriented product |
| Postmark | Strong reputation for transactional deliverability; separate message streams for transactional and broadcast; sandbox servers that accept but do not deliver | No real free tier; stricter account approval |
| Amazon SES | Lowest price at volume; starts in a sandbox that only delivers to verified addresses | Raw infrastructure: bounce handling, reputation and templates are on us; AWS account required |
| Mailgun | Full-featured API; email validation; sandbox domain limited to authorized recipients | Pricing and developer experience middling |
| Mailtrap Email Sending | Same vendor as the hosted sandbox (ADR-0020 alternative): test and send in one account | Smaller sending reputation track record than Postmark or SES |

**Justification.** Resend offers a simple HTTP API with a Python SDK, test addresses that simulate delivery outcomes, and a free tier suited to an early-stage product (prices are re-confirmed, with their date, before going to production). Its React Email templates are a JavaScript library that a Python backend cannot render without an extra Node step, so templates are written in Python (Jinja2) instead. Brevo is the strongest alternative when EU data hosting matters, which is likely for French and European audiences.

**Discussion: testing with real email.**

- **What Mailpit cannot test.** Real delivery: SPF, DKIM and DMARC records, spam filtering, rendering in Gmail or Outlook, and the provider's webhooks (bounces, complaints).
- **Staging.** Uses the real provider with a dedicated sending subdomain (for example `mail.staging.example.com`) and its own DNS records, plus a recipient allowlist enforced by the `EmailSender` (or the provider's sandbox: SES sandbox, Mailgun sandbox domain, Postmark sandbox server) so a staging bug can never email real people.
- **Automated checks.** A scheduled job can send a message to a test inbox and assert it arrives, catching broken DNS or a suspended account before the people using the application do.
- **Provider test modes matter** for this staging tier, which is why they appear in the comparison above.
- **The interface.** `EmailSender` is the one way the application hands an email to a provider: Mailpit behind it in development, the provider of ADR-0020 in production. This record is where it is defined.
- **Reliable sending.** The `EmailSender` interface alone does not prevent losing an email when the process stops right after a database commit. Every email, whatever its importance, so there is one way to send and nothing to judge, is written to an outbox table in the same transaction and sent by a worker, with an idempotency key, bounded retries and backoff.
- **What the outbox row holds, and for how long.** The outbox is a table of its own; the sending task carries only the row's identifier (ADR-0052). The row stores the recipient's address when it is created, so an email that confirms an account deletion can still be sent after the account's address is anonymized (C08). An email may contain a link with a secret token, which the database otherwise stores only hashed, so the content is cleared as soon as the email is sent, or declared definitively failed.

  | Option | Pros | Cons |
  | --- | --- | --- |
  | **Content cleared at sending (chosen)** | No working link stays in the database; safe by default | What an account received cannot be reread; which email, to whom, when and with what result stays known for 30 days |
  | Content kept 7 days | Answers "what did this account receive?" | Reset and verification links stay readable in the database |
  | Cleared at once only for emails with a token | Other emails stay readable | Each email must be labeled; a forgotten label leaves a link |
- **Templates.** Emails are rendered with Jinja2 and its translation extension, with Babel catalogs (ADR-0076). Each email has an HTML and a text version.
- **Bounces and complaints.** The provider keeps the suppression list: after a hard bounce or a spam complaint, Resend stops delivering to the address on its own, which protects the sending reputation. The application does not keep a second list and does not block sending. It receives the provider's delivery events by webhook (ADR-0066) so that it knows:
  - the outbox row records its final status (`delivered`, `bounced`, `complained`, `suppressed`) instead of stopping at "accepted by the provider"; the provider's message identifier is stored on the row when it is sent, to find it;
  - a hard bounce, a complaint or a suppression marks the account's address **undeliverable**, with the reason and the date, in a table of the application (`email_deliverability`, keyed by account, holding the address concerned). The mark applies only while that address is still the account's email: the comparison is made when the mark is read, so changing the address clears it with no event from the authentication package (ADR-0072);
  - the person sees it on the Profile page and can change the address, or ask to check it again (C02). Checking again removes the address from the provider's suppression list through the adapter (ADR-0065), then sends a confirmation link; using the link clears the mark. Without the removal, the provider would suppress the link too. The request is rate-limited (ADR-0085).

**Depends on:** ADR-0020, ADR-0052, ADR-0065, ADR-0066, ADR-0072, ADR-0076, ADR-0079, ADR-0085.

## Sources

- [Resend free tier](https://www.buildmvpfast.com/tools/api-pricing-estimator/mailtrap)
- [Resend, email suppressions](https://resend.com/docs/dashboard/emails/email-suppressions)
- [Resend changelog, suppression list support](https://www.resend.com/changelog/suppression-list-support)
