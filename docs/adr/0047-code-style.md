# ADR-0047: Code style: functional core, imperative shell, explicit names

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

ADR-0003 decides where code lives. This decision is about how logic inside a feature is written: where business rules sit, how data is represented, and how things are named. The concrete instructions are in `docs/conventions.md` (ADR-0004); this record keeps the reasons and the alternatives.

**Vocabulary.**

- **Functional core, imperative shell.** Business rules are pure functions over immutable data; the shell (routers, services) performs I/O and calls them.
- **Domain-Driven Design (DDD)** has two halves. *Strategic* DDD: a ubiquitous language shared with the business, and bounded contexts with explicit boundaries. *Tactical* DDD: entities, value objects, aggregates that protect invariants, repositories, domain services and domain events.
- **Rich domain model (object-oriented).** Classes that hold both data and the behavior that keeps it valid (`order.add_line(...)` enforces the rules).
- **Transaction script.** A service function that runs one use case step by step, with plain data structures. The usual shape of CRUD code.

| Option | Pros | Cons |
| --- | --- | --- |
| **Functional core, imperative shell, explicit names (chosen)**: pure functions for business rules, immutable data between layers (frozen dataclasses or Pydantic models, with immutable nested values), data validated at every trust boundary and business rules checked when the operation happens, composition over inheritance, long descriptive names | Rules testable without a database (ADR-0003); no hidden state, so behavior is predictable and easy for humans and agents to read; little ceremony; fits FastAPI and Pydantic, which are already data-first | Invariants are spread between types and functions instead of guarded by one object; less familiar to teams trained on object-oriented DDD; immutability is a convention in Python, not enforced |
| Tactical DDD with a rich domain model: aggregates, repositories, unit of work, domain events (the approach of *Architecture Patterns with Python*) | Invariants guarded in one place; proven for complex domains; vocabulary well known in enterprise teams | Many layers and mappings for CRUD-heavy code; either domain classes double as SQLAlchemy models (persistence leaks into the domain) or a separate domain model needs mapping both ways; more boilerplate for agents to reproduce consistently |
| Object-oriented services and class hierarchies (inheritance for shared behavior, stateful service objects) | Familiar from Java and C# codebases; natural grouping of behavior | Hidden mutable state and deep hierarchies make changes risky; inheritance couples features (ADR-0003); harder to test in isolation |
| Strict functional programming with libraries (Result and Maybe types, monads, point-free composition) | Errors made explicit in types; very composable | Unidiomatic in Python; unfamiliar to most developers and poorly applied by agents; fights FastAPI's exception-based error handling. Errors made explicit in types are kept without the library (ADR-0091) |
| No convention beyond linters | Nothing to write or maintain | Style drifts between sessions and agents; each feature reinvents its structure |

**Justification.** Most code in these projects is CRUD plus a few substantial rules (permissions, token lifecycle, settings evolution). For CRUD, a transaction script in the service is enough; for the substantial rules, pure functions over immutable data give the main benefit sought from a domain model, testability without infrastructure, at a fraction of the ceremony. The proposal therefore keeps **strategic DDD** (a shared vocabulary; features as bounded contexts, ADR-0003) and replaces **tactical DDD** with a functional core. This is close to what is known as functional domain modeling: the domain is described by types, and workflows are functions between them.

**Discussion.**

- **The anemic domain model objection.** In object-oriented DDD, data classes with the logic in services are called an anti-pattern, because nothing guards invariants. The functional answer is "parse, don't validate": invariants are enforced when data enters a type (a Pydantic model with validators, a value object built by a constructor function), so a value that exists is already valid. This works only if every way of creating the type goes through that constructor; it is a discipline, not something Python enforces.
- **Where the rich model really wins.** Long-lived entities with many state transitions and invariants that span several fields or children (an order with lines, stock and payment states; a booking with overlapping rules). There, one aggregate method that guards everything is safer than several functions that each must remember the rules. A feature with such a domain may adopt an aggregate internally; ADR-0003 allows a feature to choose a stricter internal structure.
- **Persistence.** With SQLAlchemy, a rich domain model either puts behavior on ORM classes (convenient, but every rule is coupled to the database mapping and to lazy-loading rules, ADR-0009) or keeps a separate domain model mapped both ways (clean, but double the classes). The functional approach keeps ORM classes as plain persistence, Pydantic schemas at the API, and immutable values for the rules, with no extra mapping layer.
- **Errors.** Business outcomes are returned as plain union types and failures are raised, by kind of error (ADR-0091). No Result or Maybe library.
- **Immutable means nested values too.** A frozen dataclass or Pydantic model refuses a new value for its fields, but a `list` or `dict` it holds can still be changed in place. Where a rule relies on immutability, nested values are `tuple`, `frozenset` or a read-only mapping (`types.MappingProxyType`); Pydantic accepts these types. The owner's code style (rule 6) asks for immutable types where practical; this is how the project applies it.
- **One way to do common things** (the owner's kit, conventions rule 10). Each common task already has one way, decided in its record; the linters ban the alternatives, so an agent reaching for the library it knows best is stopped at once.

  | Task | The one way | Ban |
  | --- | --- | --- |
  | HTTP calls | The service's adapter and its shared `httpx` client (ADR-0065) | Import Linter: only adapter modules import `httpx`; Ruff (`TID251`): `requests`, `urllib.request` |
  | Identifiers | The UUIDv7 helper, which also gives UUIDv4 where a time must not be encoded (ADR-0084) | Ruff: `uuid.uuid1`, `uuid.uuid4` outside the helper |
  | Current time | `utc_now()` in `core/`, called at the edge and passed down as an argument (the owner's code style, rule 5); aware UTC values only (ADR-0063). One exception: rate-limit windows use the database's clock (ADR-0085) | Ruff: `datetime.now`, `datetime.utcnow`, `date.today`, `time.time` outside the helper; naive datetimes (`DTZ`) |
  | Configuration | The typed settings object | Ruff: `os.environ`, `os.getenv` outside the settings module |
  | Logging | Python's `logging`, JSON lines (ADR-0050) | Ruff: `print` (`T20`); `structlog` and `loguru` imports, until a project decides otherwise (ADR-0050 allows structlog on top) |
  | Frontend API calls | The generated client and TanStack Query (ADR-0029) | Biome: the global `fetch` outside `lib/api/`; `axios` |
  | Frontend dates and numbers | `Intl`, with the language passed explicitly (ADR-0076) | Biome: `moment`, `dayjs`, `date-fns`, `luxon` |

  A ban is lifted the way any choice changes: a decision first (ADR-0005), then the configuration.
- **When to add an abstraction** (the owner's code style, rule 7; the points on duplication come from the kit's rule 11 and current practice).
  - An interface, base class or generic layer needs a second real use case, or makes possible a test that couldn't be written otherwise. The interfaces this register decided (`FileStorage`, `EmailSender`, the task interface, each platform module's `api.py`, the authentication package) are not premature: each record gives the reason, a provider to replace or a boundary used by others. Pure logic is tested directly, so it needs no interface for its tests. The earlier wording (a second use, or a seam at the outside world) gave way to the code style's when it was updated.
  - Similar code is merged when the copies are the same knowledge, meaning they change together for the same reason, whatever their number; code that looks alike by coincidence stays duplicated. The kit's "rule of three" (Roberts, popularized by Fowler) counts copies; the count is a hint, the reason to change is the test.
  - A shared function that grows parameters and conditions to serve different callers is copied back into them, not patched further ("duplication is far cheaper than the wrong abstraction", Sandi Metz).
  - Duplication is the likelier failure here: in code written with AI assistants, copied code rose and refactoring fell between 2021 and 2024 (GitClear). Reviews look for near-copies as much as for needless layers.
- **Comments** (the owner's kit, conventions rule 12). A comment carries what the code cannot: a contract (what a function needs, returns and may return as an outcome, ADR-0091), a decision with its identifier (`# ADR-0044: …`, `# RFD-D3: …` for a spec's decision), a warning, or an overview of a complex algorithm. A comment that repeats the code is removed. Checked by Ruff: a `TODO` cites a ticket (`TD003`); the docstring rules apply to the modules other code is meant to call, the `api.py` of each platform module and the authentication package's public modules, where a caller relies on the contract without reading the code. Elsewhere, contract comments are a matter of review: in Python almost every function is technically public, so a tool would demand them on trivial helpers.
- **Agents.** Pure functions with explicit inputs and outputs are the easiest code for an agent to read, change and test, because everything that matters is in the signature. Layered DDD patterns are well represented in public code but generate a lot of structure that agents tend to reproduce inconsistently. Explicit names reduce the context an agent needs to understand a function. These are expected benefits, not measured ones.
- **What stays a rule and what stays a recommendation.** Checked by tools: naming conventions, function complexity and argument count (Ruff, Biome); the bans of "one way to do common things"; TODOs citing a ticket; docstrings on public interfaces. Written as preferences in `docs/conventions.md`: pure functions for rules, business outcomes returned and failures raised (ADR-0091), validation at every trust boundary, business rules checked at operation time, immutability, composition, long names, no FP libraries. Preferences are applied with judgment; exceptions are stated.
- **Validation: two kinds of checks.** *Clarified after review: the boundary is not only the HTTP router, and "do not re-validate" applies to the shape of data, never to permissions or states.*

  |  | Example | Can it change after the check? | Rule |
  | --- | --- | --- | --- |
  | **Shape of data** | A title of 1 to 200 characters, a date-time with an offset, a valid UUID | No: valid data stays valid | Parsed once, at each trust boundary, into typed immutable objects; not re-validated inside a typed path |
  | **Permissions and states** | The account is a member, the quota is not reached, the item is still a draft | Yes: they change between two moments | Checked when the operation happens, every time, in the same transaction, and protected by database constraints where possible (ADR-0069) |

  **Trust boundaries** are every place where data enters typed code from outside: HTTP requests (Pydantic schemas in the router); task arguments read back from the queue, possibly written by an older version of the code (ADR-0052); incoming webhooks, after signature verification (ADR-0066); responses of external services, which may change format without notice (ADR-0065); imported files and command arguments; semi-structured data read from the database, such as settings JSONB written under an older schema (ADR-0016). Services accept only typed objects, never raw dictionaries, so every entry point converts its data first; strict type checking (ADR-0014) flags a `dict` passed where a typed object is expected.

  Three cases show why permissions and states are re-checked: a member removed after enqueueing an export must not receive it when the task runs (ADR-0052, ADR-0054); two members creating the last allowed project at the same instant must not exceed the quota (ADR-0069); an item published while someone edits it must not accept the stale edit (ADR-0067).
- **Confidence.** The arguments above are reasoned, not yet tested on this codebase. The choice is confirmed in practice after implementing one feature with a non-trivial rule (for example authorization, ADR-0045) and checking: are the rules testable without a database, is the code clear to a reader new to it, did agents follow the conventions without being reminded?
- **When to revisit.** If several features need aggregates with complex invariants, or a team experienced in object-oriented DDD joins, the tactical DDD option is reconsidered for those features.

**Depends on:** ADR-0003, ADR-0004, ADR-0006, ADR-0008.

## Sources

- [PEP 8 naming conventions](https://peps.python.org/pep-0008/)
- [Functional core, imperative shell (Gary Bernhardt)](https://www.destroyallsoftware.com/screencasts/catalog/functional-core-imperative-shell)
- [Domain Modeling Made Functional (Scott Wlaschin)](https://pragprog.com/titles/swdddf/domain-modeling-made-functional/)
- [Parse, don't validate (Alexis King)](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)
- [Anemic domain model (Martin Fowler)](https://martinfowler.com/bliki/AnemicDomainModel.html)
- [Transaction script (Martin Fowler)](https://martinfowler.com/eaaCatalog/transactionScript.html)
- [Architecture Patterns with Python (tactical DDD in Python)](https://www.cosmicpython.com/)
- [Rule of three (Wikipedia)](https://en.wikipedia.org/wiki/Rule_of_three_(computer_programming)
- [J.B. Rainsberger, Clarifying the Rule of Three](https://blog.thecodewhisperer.com/permalink/clarifying-the-rule-of-three-in-refactoring)
- [Industrial Logic, coincidental duplication](https://www.industriallogic.com/blog/spot-and-coincidental-duplication/)
- [Mark Seemann, Why DRY?](https://blog.ploeh.dk/2014/08/07/why-dry/)
- [Sandi Metz, The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction)
- [Kent C. Dodds, AHA Programming](https://kentcdodds.com/blog/aha-programming)
- [GitClear, AI code quality 2025](https://www.gitclear.com/ai_assistant_code_quality_2025_research)
- [Victor Rentea, overengineering in hexagonal architectures](https://victorrentea.ro/blog/overengineering-in-onion-hexagonal-architectures/)
- [Julik Tarkhanov, interfaces and DDD](https://blog.julik.nl/2024/02/interfaces-and-ddd-and-oh-my)
- [Mark Seemann, ports and fat adapters](https://blog.ploeh.dk/2025/04/01/ports-and-fat-adapters/)
- [Martin Fowler, Yagni](https://www.martinfowler.com/bliki/Yagni.html)
- [Ruff, missing-todo-link](https://docs.astral.sh/ruff/rules/missing-todo-link)
- [Import Linter, forbidden contracts](https://import-linter.readthedocs.io/en/latest/contract_types/forbidden/)
