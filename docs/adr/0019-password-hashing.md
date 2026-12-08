# ADR-0019: Password hashing: argon2id via pwdlib

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

| Option | Pros | Cons |
| --- | --- | --- |
| **argon2id via pwdlib (chosen)** | Algorithm recommended by OWASP; memory-hard, so expensive to crack on GPUs; pwdlib is highlighted by the FastAPI docs | Parameters to set and calibrate; memory cost on every login |
| bcrypt | Very widespread and proven | Passwords limited to 72 bytes; not memory-hard |
| scrypt | Memory-hard; in the standard library | Less used; tuning less documented |

**Justification.** argon2id is the current default recommendation, used through a library, never reimplemented. Depending on pwdlib carries little risk: hashes use the standard PHC string format and argon2-cffi does the work underneath, so changing library needs no migration. No bcrypt hasher is enabled by default: a new project has no legacy hashes, so it would only add surface; enabling it for an import is documented. This applies only to the local issuer (ADR-0017).

**Calibration for a foundation, not a production server.**

- Explicit, conservative parameters in configuration (OWASP's minimum configuration), not the library defaults.
- A benchmark command shipped with the project reports latency and peak memory for N concurrent hashes × M workers, run on the target machine before going to production.
- A semaphore whose size is derived from a memory budget declared in configuration (budget ÷ memory per hash ÷ workers), never a hard-coded number; rate limits apply before any hashing (ADR-0085); hashing runs in a thread so it never blocks the event loop. A thread is enough here, although ADR-0009 sends substantial pure-Python computation to a process: the Argon2 library is compiled code that releases Python's global lock while it computes.
- Verify-and-update re-hashes when parameters change; unknown accounts get comparable work (a dummy hash); passwords are never truncated; a server-side pepper is possible but not enabled by default.

**Depends on:** ADR-0017, ADR-0046.
