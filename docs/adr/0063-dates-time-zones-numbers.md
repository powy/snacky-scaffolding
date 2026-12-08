# ADR-0063: Dates, time zones, decimals and large integers in the API

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

**Principle.** An exact, unambiguous format on the wire; conversion for display happens only on screen.

**1. Instants** (creation, update, sending times).

- **On the wire:** an ISO 8601 string in the RFC 3339 profile, **in UTC** with a `Z` suffix and always six fractional digits: `2026-11-13T14:49:24.123456Z`. `Z` means an offset of zero from UTC, strictly equivalent to `+00:00` (the letter comes from "Zulu", the military and aviation name for the zero time zone).
- **In the database:** `timestamptz`. psycopg returns such a value in the time zone of the connection, so a server or a managed database not set to UTC would produce `+01:00` instead of `Z`: every connection sets its time zone to UTC (ADR-0010), and one shared serializer converts to UTC and writes the format above. No response formats an instant by other means.
- **Precision: microseconds, always written.** Six digits is what PostgreSQL stores, so nothing is rounded and a value sent back equals the stored one. Three digits (milliseconds, what JavaScript's `Date` keeps) was the alternative: the API would round what the database stores, and two rows created in the same millisecond would show the same instant. A fixed number of digits is also what makes instants sortable as strings: with a variable number, `…24.5Z` sorts before `…24Z`.
- **On input:** any offset is accepted (`+09:00`, `Z`…) and converted to UTC. A date-time without offset (`2026-11-13T14:49:24`) is **rejected** with 422: a time zone is never guessed. Pydantic does this with `AwareDatetime`.
- **On output:** the server always writes `Z`.
- **Display:** the frontend converts to the account's time zone (setting of C04) with the browser's `Intl.DateTimeFormat`.

Why UTC rather than keeping the local offset, although offsets are equally valid and unambiguous:

- **One spelling per instant.** Dates compare, and even sort, as plain strings, given the fixed precision above. With mixed offsets, `2026-11-13T23:53+09:00` would sort after `2026-11-13T15:00Z` while it is earlier.
- **No false information.** An offset is not a time zone: `+01:00` does not say whether it is Paris, Lagos or Algiers, nor what happens at the daylight-saving change. When the zone matters, its IANA name is stored separately (point 3).
- **Aligned logs and traces** across servers, workers and external services.

| Writing | Meaning |
| --- | --- |
| `2026-11-13T23:53:00+09:00` | 23:53 in Seoul |
| `2026-11-13T14:53:00Z` | 14:53 UTC, **the same instant** |
| `2026-11-13T15:53:00+01:00` | 15:53 in Paris, the same instant again |
| `2026-11-13T23:53:00` | **Ambiguous**: rejected |

**2. Dates without time** (birthday, due date, invoice date). A `YYYY-MM-DD` string, `date` type in the database, **never** stored as midnight UTC. Otherwise `2026-11-14` stored as `2026-11-14T00:00Z` displays as 13 November for a person in New York.

**3. Local recurring times** ("every day at 9:00, Paris time"). Store the local time and the IANA zone name (`09:00` + `Europe/Paris`), **not** a UTC instant nor an offset (`+01:00`); otherwise the reminder shifts by one hour at the daylight-saving change. This concerns scheduled tasks (ADR-0052) and any project doing calendars.

**4. Durations.** An integer with the unit in the name: `timeout_seconds: 30`, `retention_days: 90`. More readable and less fragile than ISO 8601 durations (`PT30S`), which few clients parse.

**5. Decimals and money.** Never a binary float: `0.1 + 0.2` is not `0.3`, and a rounding error on an amount is a real fault.

| Option | Example | Pros | Cons |
| --- | --- | --- | --- |
| **Decimal as a string (chosen)** | `"amount": "12.30", "currency": "EUR"` | Exact, readable, no conversion; `Decimal` in Python, `numeric` in the database | The client uses a decimal library to compute |
| Integer in the smallest unit (Stripe's choice) | `"amount": 1230, "currency": "EUR"` | Exact, no decimal library | The number of decimals of each currency must be known: 0 for the yen, 3 for the Kuwaiti dinar |
| JSON number (`12.3`) | — | Natural | A JavaScript client reads it as a floating-point number: imprecise |

Money is always **an amount and an ISO 4217 currency together**, never an amount alone.

**6. Large integers.** JavaScript loses precision beyond 2^53. Any integer that can exceed it (counter, external identifier) is sent **as a string**. The application's own identifiers are UUIDs, already strings.

**In code.** Everything goes through dedicated types, so each format is checked in one place: Pydantic `AwareDatetime`, `date`, `Decimal`; typed strings in the generated client (ADR-0029); one test per format on the example `items` (creation with and without offset, for example).

**Reversibility.** Changing a field's format afterward breaks clients, which is why formats are fixed before the first endpoint.

**Depends on:** ADR-0007, ADR-0029, ADR-0052, C04.

## Sources

- [RFC 3339, Date and Time on the Internet](https://www.rfc-editor.org/rfc/rfc3339)
- [Pydantic types](https://docs.pydantic.dev/latest/api/types/)
- [Stripe, currencies and zero-decimal amounts](https://docs.stripe.com/currencies)
- [ISO 4217, currency codes](https://www.iso.org/iso-4217-currency-codes.html)
