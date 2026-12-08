# ADR-0076: Translation

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

*Reviewed by two second opinions and a final assessment, which this record follows.*

**From day one.** The language setting exists (C04), so the translation system ships with the foundation: adding it afterward means finding every text scattered through the code, one of the most tedious catch-up projects. Same reasoning as organizations (ADR-0044): almost free at the start, costly later.

**What is translated where.**

- **Interface texts:** in the frontend.
- **API error messages are never translated on the server.** The API returns a stable error code with its parameters (ADR-0083); the frontend shows the message in the account's language, and an unknown code shows a generic message.
- **Emails:** on the server, since they leave without a browser; this includes the authentication emails of the package (ADR-0072).
- **Dates, numbers, amounts:** the `Intl` functions (ADR-0063), with the application's chosen language passed explicitly; otherwise they follow the browser's language.
- **Language choice:** the account's setting, else the browser's language among enabled ones, else English (C04). The English messages are US English (ADR-0090).

**Frontend library: Paraglide JS.**

| Option | Assessment |
| --- | --- |
| **Paraglide JS (chosen)** | Each message compiles to a typed function (`m.items_count({ count: 3 })`): a missing key, a missing parameter or a misnamed one is a type error, with no configuration. No hook or provider needed. Plurals and ordinals through `Intl.PluralRules`, variants for other cases, ICU by plugin. Version 2 announced stable, with named production adopters, SvelteKit's official integration and an example tested by TanStack Router (ADR-0023). A typed markup adapter for React handles sentences containing links. |
| react-i18next | The most widely used (i18next since 2011), known to every translation tool. Since i18next 26.5, with `parseInterpolation: 'icu'` and react-i18next 17.1 or later, ICU parameters can also be type-checked, given generated literal types: comparable guarantees, with more configuration and type generation to organize. The documented alternative. |
| Lingui | Precompiled messages, small runtime; supports explicit, stable identifiers as well as generated ones. Not chosen out of preference, not for a limitation. |
| react-intl (FormatJS) | Native ICU; keys not typed by default; more verbose API. |

**Justification.** Generated translation functions are chosen for their simplicity of use and of typing in this foundation: the guarantee comes without configuration, in line with ADR-0004 (tools catch errors, not agents' attention). It does not rest on a weakness of i18next or Lingui. Code generation is already accepted for the API client (ADR-0029); Paraglide's generated files, unlike the API client, are not committed and are rebuilt at build time.

**Trade-offs accepted.**

- Changing language reloads the page by default; the settings form is saved before the reload, so no input is lost. Disabling the reload would make React re-rendering and document state our responsibility.
- Plurals and variants use Paraglide's own message format: catalogs are JSON files, but moving back to i18next would mean converting variants, rich text and locale handling, not only replacing `m.x()` with `t("x")`.
- Weight is a secondary criterion here and did not drive the choice.

**Server side, for emails:** Babel and gettext catalogs (`.po`), the Python standard, with Jinja2's translation extension for email templates. An email uses the recipient's language, else English.

**Enabled languages.**

- `ENABLED_LOCALES` is configuration, `en` by default. The language selector in settings offers only enabled languages and stays hidden while there is one.
- **French is maintained as a draft, disabled.** Its catalog stays complete: the agent that adds an English text adds its French translation in the same change. It is marked *draft, not reviewed* in a language status file next to the catalogs. Enabling a language for a project requires a complete review by someone fluent in it: the one human step, done once, when the need is real.
- **A pseudo-locale in development and tests**, generated from English ("Settings" becomes "\[Ŝéţţîñĝš·····\]"): a text still in plain English on screen is hard-coded, cut brackets reveal truncation, accented characters check encoding. No translation effort.

**Safeguards.**

- **CI:** missing or empty translations, invalid syntax and parameter mismatches between languages fail the check, for the frontend JSON catalogs **and** the server `.po` catalogs, so emails do not drift silently. `tsc` runs in CI, since the Vite build alone does not type-check.
- **Lint:** visible texts written directly in the code are flagged, with explicit exceptions for proper names and content written by people. Catalog comparison alone cannot see a hard-coded English text.
- **Writing rule:** translate complete sentences; never assemble translated fragments.

**Acceptance tests of the translation slice.** A simple message and one with a required parameter; a plural for 0, 1 and 2 in French and English (in French, 0 takes the singular); a sentence containing a React link whose position the translator can change; an API error with parameters, and an unknown code showing a generic message; a language change persisting after reload; and a missing key, a missing parameter and a misnamed parameter that actually fail the TypeScript check. These run in French too, although disabled.

**Depends on:** C04, C10, ADR-0004, ADR-0022, ADR-0023, ADR-0029, ADR-0063, ADR-0072.

## Sources

- [Paraglide JS, README v2.21](https://unpkg.com/@inlang/paraglide-js@2.21.0/README.md)
- [Paraglide JS, React](https://paraglidejs.com/react)
- [Paraglide JS on GitHub](https://github.com/opral/paraglide-js)
- [i18next, TypeScript](https://www.i18next.com/overview/typescript)
- [i18next-icu](https://github.com/i18next/i18next-icu)
- [react-i18next, ICU format](https://react.i18next.com/misc/using-with-icu-format)
- [Lingui, explicit vs generated IDs](https://lingui.js.org/tutorials/explicit-vs-generated-ids)
- [Babel (Python)](https://babel.pocoo.org/)
