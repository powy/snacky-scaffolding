# ADR-0044: Tenancy: organizations from day one

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

| Option | Pros | Cons |
| --- | --- | --- |
| **`organizations` and `memberships(account_id, organization_id, role)` from the start; a personal organization created at sign-up; business data owned by an organization (chosen)** | Teams, sharing and B2B become additions; the experience of someone working alone is unchanged thanks to the personal organization | Every business query is scoped by organization from day one; slightly more code in the default content |
| Data owned by accounts; organizations added when needed | Simplest start | Moving from single-account to multi-tenant later touches every table, query and test |
| Strong tenant isolation (a schema or database per tenant) | Hard isolation between customers | Heavy operations; premature for a foundation |

**Justification.** Of everything that makes an application hard to grow, this is the most expensive to add after the fact. With a personal organization per account, the cost today is a column and a consistent query scope, and the gain is that sharing, teams and B2B customers need no migration.

**Discussion.**

- Roles live in memberships (owner, admin, member to start). Invitations are described in the default content (C11).
- Queries are scoped by organization in one place (a service or repository helper), never by hand in each route, and tests check that one organization cannot see another's data.
- PostgreSQL row-level security is not in the baseline; see *Cross-organization integrity* below.
- Billing, when it comes, usually attaches to the organization, not the account.
- Impact on Default Content: the example entity (C03) is owned by an organization.

**Cross-organization integrity.** Scoping queries prevents reading another organization's data, but not writing a reference to it. A bug can attach an item of organization A to a tag of organization B, and a plain foreign key accepts it, because the tag exists. The leak then shows up later, far from its cause. The database is the place that cannot be bypassed, so it enforces this rule.

**Convention.**

- Every table that holds organization data has `organization_id NOT NULL`, a primary key `id`, and `UNIQUE (organization_id, id)`.
- A reference between two such tables is a composite foreign key `(organization_id, x_id) → (organization_id, id)`. A row can then only reference a row of its own organization.
- A reference to a global table stays a simple foreign key (for example `created_by → accounts.id`).
- **One deliberate exception: `audit_events`.** Its `organization_id` is optional and it has no foreign key, so that a trace survives the deletion of what it describes (ADR-0077, ADR-0081). It is not to be aligned with this convention.
- Business uniqueness rules are per organization: `UNIQUE (organization_id, slug)`, never a global `UNIQUE (slug)`, which would also reveal that a value exists in another organization.
- Membership is re-checked against the database on every request, not cached in the session, so a removed member loses access at once.
- An integration test creates two organizations and checks that the database rejects a cross-organization reference.

```sql
items (id, organization_id, ...,  UNIQUE (organization_id, id))
tags  (id, organization_id, ...,  UNIQUE (organization_id, id))
item_tags (organization_id, item_id, tag_id,
  FOREIGN KEY (organization_id, item_id) REFERENCES items (organization_id, id),
  FOREIGN KEY (organization_id, tag_id)  REFERENCES tags  (organization_id, id))
```

**Key shape: alternatives.**

| Option | Pros | Cons |
| --- | --- | --- |
| **Primary key `id` + `UNIQUE (organization_id, id)` (chosen)** | `id` stays one column for URLs, the ORM and references from global tables; composite keys appear only where integrity needs them | One extra index per table: PostgreSQL requires a unique constraint on exactly the referenced columns, even when `id` alone is already unique |
| Composite primary key `(organization_id, id)` | One index instead of two; the layout required by sharded PostgreSQL (Citus) to co-locate an organization's rows | Every reference, route and ORM relationship carries two columns; heavier relations with global tables; sharding is not a current need and the chosen form can be migrated to it |
| Simple foreign keys, checks in application code only | Simplest schema | A missed check is silent corruption; nothing in the database catches it |

**Row-level security: not in the baseline.** RLS filters which rows a query sees or writes, but PostgreSQL runs integrity checks (unique constraints, foreign keys) outside it. It therefore cannot replace composite foreign keys. It also brings its own failure modes:

- the table owner bypasses it unless `FORCE ROW LEVEL SECURITY` is set; superusers and roles with `BYPASSRLS` always bypass it;
- the organization context is set per connection, and it leaks through the connection pool unless it is set per transaction (`SET LOCAL`);
- queries become harder to debug.

Since every table already carries `organization_id`, RLS can be added later as a second layer, once application scoping is well tested, without changing the model.

**Literature.** The composite-key pattern is the one described by the Citus multi-tenant guide and by the Ecto guide on multi-tenancy with foreign keys. The AWS SaaS isolation guidance describes the shared-table (pooled) model, with RLS as defense in depth. The PostgreSQL documentation states that integrity checks bypass row security. Links are in the Sources section below.

**Depends on:** ADR-0017.

## Sources

- [Citus, Multi-tenant Applications](https://docs.citusdata.com/en/stable/use_cases/multi_tenant.html)
- [Ecto, Multi tenancy with foreign keys](https://ecto.hexdocs.pm/3.14.2/multi-tenancy-with-foreign-keys.md)
- [PostgreSQL, Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [PostgreSQL wiki, Row security](https://wiki.postgresql.org/wiki/Row-security)
- [pgsql-general, composite foreign keys to a superset of unique columns](https://www.postgresql.org/message-id/CAF%2B2_SHQtbxWJe1CGwi6iOgMihorgo3Bt-x%2BPhSia%3Dgm5Qcr-g%40mail.gmail.com)
- [Bytebase, Common Postgres RLS footguns](https://www.bytebase.com/blog/postgres-row-level-security-footguns/)
- [AWS, Pooled storage isolation strategies](https://docs.aws.amazon.com/whitepapers/latest/saas-tenant-isolation-strategies/pooled-storage-isolation-strategies.html)
- [AWS Prescriptive Guidance, RLS recommendations](https://docs.aws.amazon.com/prescriptive-guidance/latest/saas-multitenant-managed-postgresql/rls.html)
