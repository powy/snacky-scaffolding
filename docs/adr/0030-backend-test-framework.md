# ADR-0030: Backend test framework: pytest

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Testing

| Option | Pros | Cons |
| --- | --- | --- |
| **pytest with pytest-asyncio, pytest-xdist and httpx (chosen)** | Ecosystem standard; composable fixtures (database, client, logged-in account); parallel runs with xdist; readable plain asserts | Fixtures become opaque if overused |
| unittest (standard library) | No dependency | Verbose; no composable fixtures; rare in modern projects |
| Generated API tests only (Schemathesis, from the OpenAPI schema) | Finds edge cases and 500 errors automatically | Does not test business logic; a complement, not a replacement |

**Justification.** pytest's fixtures are exactly what is needed to give every test its own database (ADR-0031) and an authenticated client. Schemathesis can be added later as a complement.

**Discussion.** pytest-asyncio is needed because the backend is async (ADR-0009). The database fixture is opt-in, never `autouse`, so pure unit tests run without PostgreSQL. Under pytest-xdist, each worker gets its own database names, accounts and other shared resources.

**Requirement IDs in tests.** A test covering a spec's requirement carries its ID in exact form, so `git grep RFD-R1` finds the spec, the tests and the reports together (the owner's project kit). A pytest name is a Python identifier and cannot hold `-` or `:`, so the ID goes in a marker:

```python
@pytest.mark.req("RFD-R1")
def test_rejects_over_refund(): ...
```

| Option | Pros | Cons |
| --- | --- | --- |
| **A `req` marker (chosen)** | The ID in the spec's exact form; a label pytest understands, declared once in the configuration; with `--strict-markers` a misspelled marker fails instead of being ignored | One decorator line per test |
| The ID as the docstring's first line | Same search | Free text that nothing checks |
| The ID in the name (`test_rfd_r1_rejects_over_refund`) | No extra line | `git grep RFD-R1` misses it; the search needs a second form |

**Depends on:** ADR-0006.

## Sources

- [pytest, working with custom markers](https://docs.pytest.org/en/stable/example/markers.html)
