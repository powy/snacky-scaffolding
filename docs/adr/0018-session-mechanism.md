# ADR-0018: Sessions: opaque, stored in Postgres, local whatever ADR-0017 decides

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

| Option | Pros | Cons |
| --- | --- | --- |
| **Opaque token stored hashed in a `sessions` table; cookie for the web, bearer header for mobile and CLI (chosen)** | Immediate revocation; token out of JavaScript's reach on the web; one model for every client type | One indexed read per authenticated request; CSRF defense needed for cookie requests |
| JWT access token + refresh token | No database read to validate; suits several services verifying identity independently | Revocation hard before expiry; refresh rotation to implement; exposed to XSS when kept in localStorage |
| Bearer token only, stored by the SPA | Same mechanism for every client | Token readable by any script on the page |
| Signed stateless cookie | No table | No server-side revocation; size limits |

**Justification.** Token format, server storage and transport are separate choices. Sessions stay local whatever ADR-0017 decides: only the way identity is established changes, and an OIDC callback creates the same session as a password login. The topology is decided, not just preferred: one origin, with the API under `/api` behind the same proxy, which the `__Host-` cookie prefix (no Domain) requires anyway and which removes CORS for the web app. The same table serves bearer tokens for mobile apps and the CLI; this is the cheapest point to plan now and the most painful to add later, because it touches the core of the module.

**Session contract.**

- 256-bit token from a CSPRNG; only its SHA-256 is stored; tokens are never logged.
- Absolute and idle expiry enforced by the server, by default 90 days and 14 days of inactivity, both configurable (a sensitive product sets shorter values); rotation at login and after sensitive changes; deletion at logout; expired sessions cleaned up; `last_seen` updated at a bounded frequency.
- Columns `transport` (cookie or bearer) and `aal` (authentication assurance level, ready for MFA, ADR-0017).
- Web, in production: cookie `__Host-session` with Secure, HttpOnly, Path=/, no Domain, SameSite=Lax. In development and tests the name and the `Secure` flag differ (see "The cookie on `http://localhost`" below).
- Mobile: token kept in the Keychain or Keystore, never in plain app storage, and sent in the Authorization header.
- The `current_account` dependency is written for both transports. A request that carries both a session cookie and a bearer token is refused, so that a bogus bearer header cannot switch off the CSRF check; the rule applies from the day bearer tokens are issued. **Issuing bearer tokens is not built in the foundation**: no client uses them yet, and an untested issuance path would be a risk with no one using it. The model keeps its place for them (the `transport` column), and the first project with a mobile app or a command-line tool adds the issuance and its tests. Until then only the cookie transport is accepted. Building it now was the alternative: tested from the start, but for no client.

**The cookie on `http://localhost`.** The `__Host-` prefix requires `Secure`, and development runs without HTTPS. Browsers disagree there: Firefox accepts a `Secure` cookie on `http://localhost`; WebKit refuses it, so the cookie is never stored and the next page is signed out, in Safari and in the WebKit run of the end-to-end tests (ADR-0034); Chrome was reported in 2023 to refuse the `__Host-` prefix there, and its current behavior was not confirmed.

| Option | Pros | Cons |
| --- | --- | --- |
| **Name and `Secure` flag from configuration (chosen).** Production: `__Host-session` with `Secure`. Development and tests: a plain name without `Secure`. The other attributes are the same everywhere | Works in every browser with nothing to install; the production form cannot be weakened by mistake, since start-up refuses it | Development does not exercise the exact production cookie, which needs its own test |
| HTTPS in development: a local certificate, `https://localhost` | The same cookie everywhere | Every machine, CI and every agent's environment must install and trust a local certificate (administrator rights on Windows): a setup step that can fail before any work starts |
| Keep the strict cookie and drop the browsers that refuse it | Nothing to do | Sign-in broken for anyone developing with Safari; the end-to-end tests lose a browser real people use |

- In production, the application refuses to start with a session cookie that is not `__Host-session` with `Secure` (ADR-0080, point 2).
- The production cookie is tested by the end-to-end stack, which runs the production image behind an HTTPS proxy (ADR-0082). That test is what covers the difference this option accepts.
- **One origin in development too.** The frontend's development server (Vite) forwards every request under `/api` to the API, so the browser sees a single address, as in production. With two addresses, cookies and the Origin check would behave differently from production.

**CSRF contract.** Cookie requests with unsafe methods, login and logout included, must pass an Origin check and carry a mandatory custom header (or a CSRF token). GET never changes state, with one stated exception: the OIDC callback is a GET that creates a session, protected by the `state`, `nonce` and PKCE values of the exchange (ADR-0017). Bearer requests are exempt, since browsers never attach them automatically. HttpOnly prevents reading the cookie but does not stop an active XSS.

**Discussion.**

- **Cost of the lookup.** Indexed and expected to be cheap, but measured rather than assumed; caching it would delay revocation.
- **Cross-site cookies** are excluded by design: possible in some contexts but fragile under current browser restrictions.
- **Consent.** The session cookie is strictly necessary and exempt from consent; see Default Content, C07.
- **Validation.** Production cookies tested through an HTTPS proxy in front of the production image, in the three browsers (ADR-0082); CSRF, expiry, rotation, logout, password reset and denial after revocation covered by the auth test suite (ADR-0046).

**Depends on:** ADR-0007. Valid whatever ADR-0017 decides.

## Sources

- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
