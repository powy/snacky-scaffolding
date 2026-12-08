# ADR-0017: Identity: in-house, designed as one provider among others

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

Provider prices below are as published in 2026; they change often and are re-confirmed before any choice.

| Option | Pros | Cons |
| --- | --- | --- |
| **In-house, several sign-in methods per account, with a tested OIDC adapter (chosen)** | Works offline, in CI and from the first clone; no per-account fee; data and UX under control; written and reviewed once for all projects | Security responsibility is ours, mitigated by a shared package and test suite (ADR-0046); advanced features (SAML, SCIM) still require a provider |
| fastapi-users | Ready-made routes for register, login, reset, verify and OAuth | In maintenance mode: a dependency that is already debt for a long-lived foundation; useful as reading material only. Rejected |
| Auth0 (Okta) | Very mature; every protocol and enterprise feature | Free plan up to 25,000 MAU with many features gated; high per-MAU prices |
| Clerk | Polished React components; 50,000 free "monthly retained users" (Clerk's metric); full account export on every plan | JavaScript-first; session model is Clerk's; MFA and SSO on paid add-ons |
| Supabase Auth | 50,000 free MAU; open-source server that can be self-hosted | Best with the whole Supabase platform; a second account store next to ours |
| WorkOS AuthKit | Free up to 1 million MAU; social login, passkeys, MFA; SAML SSO and SCIM paid per connection | Hosted login on a custom domain is paid; enterprise features priced per customer |
| Self-hosted identity provider (Keycloak, Zitadel, Ory) | Full OIDC, MFA and SSO with no per-account fee; stays off third-party clouds | One more critical service to run, secure and upgrade |

**Justification.** In-house is the default because this is a multi-project foundation that must work without any external dependency. The local password is only one `issuer` in the sign-in methods table, at the same level as Google or an enterprise identity provider. A generic OIDC adapter built on Authlib is implemented and tested from the start, so replacing or adding a provider is a working feature, not a promise. When a project needs SAML SSO, SCIM or advanced MFA, it plugs a provider (WorkOS first) next to the local issuer; the rest of the code and the data model do not change.

**Data model.** ADR-0072 is the reference for the owner of each table, package or application, and for its columns. This table gives the purpose of each.

| Table | Content | Why |
| --- | --- | --- |
| `accounts` | id (UUID), authentication status, the account's email and its verification date, timestamps; no displayed data | The only table the rest of the application references |
| `sign_in_methods` | account\_id, issuer, subject; unique on (issuer, subject); the local password is the method of the local issuer | Several ways into one account: password, Google, an enterprise IdP |
| `credentials` | The password hash of a local sign-in method, and nothing else reads it | Listing sign-in methods can never expose a hash |
| `sessions` | See ADR-0018 | Local sessions whatever the sign-in method |
| `auth_tokens` | Pending sign-ups, email changes and password reset tokens, stored hashed, single-use, consumed atomically, expiring | Safe email-based flows |
| `auth_factors` | account\_id, type and factor data; present but unused at first | TOTP or passkeys (WebAuthn) become an addition, not a redesign |
| `auth_events` | Audit log: sign-ins, failures, password changes, revocations | Required later by enterprise SSO and compliance; cannot be rebuilt after the fact |
| `profiles` (application) | 1:1 with accounts; displayable data | Differs per project, so it is not in the package; GDPR deletion removes it (ADR-0072) |
| `organizations`, `memberships` (application) | See ADR-0044 | Multi-organization from day one |

**Why `sign_in_methods`.** Supabase and Auth0 call such a record an *identity*, and the screens say "sign-in method". The owner chose one name for one thing, while nothing is built and renaming costs only words. It is not called a credential: a provider's method holds no secret here.

**Where the password hash lives.** There is no single practice: Keycloak keeps credentials in their own table, Better Auth in the table of sign-in methods; OWASP says how to hash, not where to store.

| Option | Pros | Cons |
| --- | --- | --- |
| **A `credentials` table of its own (chosen)** | Sign-in methods are read by the account pages, the data export and the operations commands; none of them can show a hash by mistake | One more table; sign-in reads two rows |
| A column of `sign_in_methods` | One table fewer | Every reader of sign-in methods must remember to leave the hash out |

**Discussion.**

- **Primitives, never hand-written.** Argon2 through pwdlib (ADR-0019), tokens from Python's `secrets`, standard cookies, Authlib for OIDC and social login. The in-house part is limited to the data model and the workflows.
- **The OIDC adapter.** Off by default, and activated by configuration: sign-in through external providers is planned for, built and tested in the foundation, but a project that does not configure a provider shows none. Its callback creates a session (ADR-0018) exactly as a password login does, so identity comes from outside while the session stays local. It is tested against a provider run as a container, with the contract below.

  **The adapter's contract.**

  | Option for the provider used in tests | Pros | Cons |
  | --- | --- | --- |
  | **A light mock OIDC server run as a container (chosen)** | Starts in seconds, locally and in CI, with no account, secret or network; written by someone else, so it also checks our reading of the standard | Not a real provider: the particularities of Google or Microsoft are not covered |
  | Keycloak as a container | A real, widely used provider | Slow to start and heavy to configure, for little extra proof |
  | A hosted provider (WorkOS) | The most realistic | An external account, a secret and network access; unavailable to pull requests from forks; against "no external service" |
  | A fake provider written in our own tests | Full control over every case | Our code is tested against our own understanding: the same mistake on both sides goes unseen |

  The image is chosen when the adapter is built, among the maintained ones (candidate: `navikt/mock-oauth2-server`), and pinned like any tool (ADR-0035). A hosted provider stays an optional manual check, run by a project when it turns a real provider on.

  - **Callback.** The adapter asks for `response_mode=query`. With `form_post`, the callback is a cross-site POST: the `SameSite=Lax` cookie is not sent and the Origin check of ADR-0018 rejects it. `state`, `nonce` and the PKCE verifier are kept in a short-lived server-side record, never in the session cookie.
  - **Negative cases, all tested:** wrong `state`, wrong issuer, wrong audience, expired token, bad signature, and a re-authentication callback that returns a different subject.
  - **Re-authentication fails closed (ADR-0070).** Not every provider honors `max_age` or returns `auth_time`. A response without `auth_time`, or with an old one, does not count, and the flow falls back to the code sent by email.
  - **First arrival of an unknown sign-in method** creates no account before the announced address is verified by our own link (ADR-0070, point 4).
- **Account linking.** A sign-in method is attached to an account by issuer and subject only. An email announced by a provider never proves ownership of an existing account, whatever the provider and whatever its `email_verified` claim: accounts are never linked automatically on a matching email. Linking is an explicit action of the signed-in account (ADR-0070).
- **Scope of the local flows.** Limited to the default flows (Default Content, C02): email verification and change, single-use reset tokens consumed atomically, expiry, anti-enumeration responses, shared rate limiting (ADR-0085), re-authentication for sensitive operations, revocation.
- **When to plug in a provider, project by project.** A customer asks for SAML SSO or SCIM: WorkOS next to the local issuer. MFA becomes mandatory and no one can maintain the authentication code: a provider for identity, sessions still local. Otherwise, stay in-house.
- **What a later migration still involves.** People signing in through a new provider keep their account through `sign_in_methods`; accounts without a transferable password hash need a passwordless or reset path; recovery must work on both sides during the transition.

## Sources

- [Keycloak, credential entity](https://github.com/keycloak/keycloak/blob/main/model/jpa/src/main/java/org/keycloak/models/jpa/entities/CredentialEntity.java)
- [Better Auth, database](https://better-auth.com/docs/concepts/database)
- [OWASP, password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [fastapi-users repository (maintenance mode notice)](https://github.com/fastapi-users/fastapi-users)
- [Clerk pricing explained](https://clerk.com/articles/clerk-pricing-explained)
- [Auth0 community: free plan MAU limit](https://community.auth0.com/t/regarding-free-plan-mau-vs-users/152282)
- [Supabase pricing](https://supabase.com/pricing.md)
- [WorkOS pricing](https://workos.com/pricing)
- [Authlib documentation (OIDC client)](https://docs.authlib.org/)
