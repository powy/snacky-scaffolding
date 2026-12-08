# ADR-0091: Error policy: business outcomes returned, failures raised

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

**What is decided.** Errors are of two kinds and travel two ways. A **business outcome** that a caller handles on purpose (a refund larger than the payment, an expired invitation, a declined card) is **returned**, as a typed value in the function's signature, at every level: pure rules, services, adapters. A **failure** (a bug, a broken invariant, a database or network outage, a timeout) is **raised**, and handled once, at the edge. This is the owner's project kit, conventions rule 9; the owner's code style defers to the project's policy (its rule 8), and this record is that policy. It replaces ADR-0047's earlier line that exceptions are the only error mechanism.

| Option | Pros | Cons |
| --- | --- | --- |
| **Business outcomes returned, failures raised (chosen)** | Every business outcome is visible in the signature, so nothing is hidden; the type checker refuses a caller that forgets a case (`match` with `assert_never`); the business errors each route declares (ADR-0083) are written in the code that produces them; the split by kind of error is the one used by the advocates of returned errors themselves | More lines at each call site; a returned outcome does not roll back the transaction, which rule 3 answers; two mechanisms, chosen by the kind of error |
| Everything raised: typed exceptions mapped centrally (ADR-0047's earlier line) | Idiomatic Python and FastAPI; automatic rollback; the least code | Nothing in a signature says what can fail; a forgotten case surfaces as a generic error in production, not at type checking |
| Pure rules return, services raise | Automatic rollback in services | Whether a function is a pure rule or a service is a judgment call, and the same outcome takes two forms depending on where it occurs |
| Everything returned, through a Result library (dry-python's `returns`, neverthrow) | One uniform mechanism | The monad style ADR-0047 excludes; bugs and outages raise anyway; works against FastAPI's handlers and TanStack Query |

**Rules.**

1. **Which kind.** The test question: *would a caller do something specific with this case?* If yes, it is a business outcome and is returned. If the only sensible reaction is to stop, log and answer with a generic error, it is a failure and is raised. A technical failure is raised unless the business has a specific answer to it: a declined card is an outcome; the payment provider's timeout is a failure.
2. **Shape in Python.** Each outcome is a frozen dataclass named after what happened (`RefundExceedsPayment`), carrying what the caller needs (`max_amount_cents`). The return type is a plain union, `Refund | RefundExceedsPayment | OrderNotRefundable`; no library. `None` is not used for a failure whose reason matters. The caller handles the result with `match`, and its last case calls `assert_never`, so mypy fails when an outcome is added and not handled. A simple yes-or-no rule still returns a `bool` (`can_cancel_order`).
3. **Decide, then write.** A service takes every business decision before its first write, so a returned outcome never leaves partial work behind; this is also the owner's code style, rule 5 (decisions pure, effects at the edges). A failure after a write is raised, and the unit-of-work block rolls back (ADR-0009). A database constraint violation is an exception, translated to `409` (ADR-0069). Review checks this rule: no tool can.
4. **At the edge.** The router matches on the service's result and maps each outcome to its public code and parameters (ADR-0083). The outcomes in a service's return type are the business errors its route declares in OpenAPI; ADR-0083's test comparing the errors returned with the errors declared keeps the two aligned. Checks that FastAPI runs as dependencies before the route (session, organization membership, permission, feature flag; ADR-0045, ADR-0054, ADR-0089) raise, since a dependency cannot hand a value back to the route, and their exceptions are mapped centrally. Raised failures reach one handler: a `500` with `request_id`, details in the protected logs only (ADR-0083, ADR-0050).
5. **Tasks.** A returned business outcome ends the job as succeeded, with the outcome logged and without retrying, since it would end the same way (ADR-0052). A raised failure goes through the task's retry policy.
6. **Adapters.** The technical categories of ADR-0065 (transient, permanent, refused) stay exceptions, since the retry machinery acts on them (stamina, ADR-0065). A provider's business answer (a declined card, an address the provider rejects) is returned as an outcome.
7. **Catching.** An exception is caught only to recover from it, to translate it, or to add context and raise again; never swallowed (the owner's code style, rule 8). Ruff checks what it can: no bare `except:` (`E722`), no catch-all `except Exception` (`BLE001`), no `try`/`except`/`pass` (`S110`), no plain `Exception` raised (`TRY002`).
8. **TypeScript.** The frontend's own logic returns discriminated unions (`{ kind: "refund_exceeds_payment", maxAmountCents }`), and parsing returns a result (zod's `safeParse`). Data fetching throws, because TanStack Query shows its error state only when the query function throws; the API's errors arrive typed as problem details (ADR-0083) and are read from the query's `error`. No neverthrow.

**Example.**

```python
@dataclass(frozen=True)
class RefundExceedsPayment:
    max_amount_cents: int


def decide_refund(order: Order, amount_cents: int) -> RefundAllowed | RefundExceedsPayment:
    if amount_cents > order.paid_amount_cents:
        return RefundExceedsPayment(max_amount_cents=order.paid_amount_cents)
    return RefundAllowed(amount_cents=amount_cents)


# In the router: every outcome handled, checked by mypy
match await refund_order(context, order_id, amount_cents):
    case Refund() as refund:
        return RefundResponse.from_refund(refund)
    case RefundExceedsPayment(max_amount_cents=max_amount_cents):
        return problem("refund_exceeds_payment", max_amount_cents=max_amount_cents)
    case unexpected:
        assert_never(unexpected)
```

**Discussion.**

- **Why not return everything.** Scott Wlaschin, who popularized railway-oriented programming, advises against modeling every error as a result: only the domain's own errors, with bugs ("panics") and most infrastructure errors left to exceptions caught at the top. TypeScript practitioners and the neverthrow guide draw the same line between expected and unexpected errors. Bugs and outages raise in any case, so returning them only adds a layer.
- **Why not raise everything.** In Python as in TypeScript, a signature does not say what a function can raise. A returned union does, and with `assert_never` a new outcome breaks the build at every caller that does not handle it, where a new exception would surface in production (Luke Plant, Adam Johnson).
- **Why by kind of error, not by layer.** Drawing the line between pure rules and services was considered first; the owner pointed out that the boundary between the two is a judgment call. The kind of error is easier to decide, and a business outcome keeps one form wherever it occurs.
- **Confidence.** Practitioner consensus, not measured. Checked on the first feature with a substantial rule (ADR-0047's check): are outcomes handled at every caller, and did rule 3 hold without reminders?

**Depends on:** ADR-0009, ADR-0045, ADR-0047, ADR-0050, ADR-0052, ADR-0054, ADR-0065, ADR-0069, ADR-0083, ADR-0089.

## Sources

- [Wlaschin, Against Railway-Oriented Programming](https://fsharpforfunandprofit.com/posts/against-railway-oriented-programming/)
- [Luke Plant, Raising exceptions or returning error objects in Python](https://lukeplant.me.uk/blog/posts/raising-exceptions-or-returning-error-objects-in-python/)
- [Adam Johnson, exhaustiveness checking](https://adamj.eu/tech/2022/10/14/python-type-hints-exhuastiveness-checking/)
- [neverthrow, error handling best practices](https://github.com/supermacro/neverthrow/wiki/Error-Handling-Best-Practices)
- [Wolf-Tech, discriminated unions over thrown exceptions](https://wolf-tech.io/blog/effective-error-handling-in-typescript-discriminated-unions-over-thrown-exceptions)
- [Milan Jovanović, exception handling in clean architecture](https://milanjovanovic.tech/blog/exception-handling-clean-architecture)
- [TanStack Query, query functions](https://tanstack.com/query/v5/docs/framework/react/guides/query-functions)
- [dry-python/returns](https://github.com/dry-python/returns)
