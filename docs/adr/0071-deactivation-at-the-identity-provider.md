# ADR-0071: Deactivation at the identity provider

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

**The problem.** Sessions are local (ADR-0018). When a company deactivates an employee at its identity provider, the session in the application stays valid: deactivation does not propagate on its own.

| Option | How | Pros | Cons |
| --- | --- | --- | --- |
| **Maximum lifetime for sessions opened through an external provider (chosen)** | Past a delay set per provider, the person must sign in again at the provider; if deactivated there, that sign-in fails | No provider secret to store; works with every provider; simple | Deactivation takes effect at the latest when the delay expires, not instantly |
| Periodic revalidation with the provider's refresh token | The application asks the provider in the background whether the session is still valid | Transparent for the person | Stores a refresh token per session, one more secret to protect, plus renewal code |
| Back-channel logout (OpenID Connect Back-Channel Logout) | The provider calls a route in the application to close an account's sessions | Nearly instant | Not supported by every provider; one more route to secure |
| SCIM provisioning | The provider manages the account list in the application (creation, deactivation) | The enterprise reference | Heavy; useful only for large customers |

**Settings.** Company identity providers get a short delay (for example 8 hours), since that is where deactivation matters. Consumer providers keep the normal session duration: the deactivation risk is low and a daily forced sign-in would be a burden.

**Evolutions.** Back-channel logout and SCIM are added with company SSO when immediate effect is required. An operator can always revoke an account's sessions locally (operations tooling, ADR-0074).

**Depends on:** ADR-0017, ADR-0018, ADR-0070.

## Sources

- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html)
- [OpenID Connect Back-Channel Logout 1.0](https://openid.net/specs/openid-connect-backchannel-1_0.html)
- [RFC 7644, SCIM](https://www.rfc-editor.org/rfc/rfc7644)
