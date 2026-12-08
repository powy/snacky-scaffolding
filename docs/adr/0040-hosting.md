# ADR-0040: Hosting: deferred to each project

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

| Option | Pros | Cons |
| --- | --- | --- |
| Scaleway (serverless containers + managed Postgres) | European host, data in the EU | Smaller community; less polished CLI |
| Fly.io | Very simple Docker image deployment; many regions | Reduced free offer; Postgres managed separately |
| Render or Railway | Very simple, deploy from GitHub, Postgres included | Costs rise quickly; less control |
| Clever Cloud or Scalingo (French PaaS) | Hosted in France; git-push or Docker deployment; managed Postgres; strong fit for GDPR-sensitive data (Scalingo also offers health-data hosting) | Higher price than raw infrastructure; smaller ecosystems |
| VPS (Hetzner, OVHcloud) with Kamal or Coolify | Lowest cost for always-on services; full control; European providers | Server maintenance, backups, security updates and monitoring are on us |

**Justification.** The right host depends almost entirely on each project: expected traffic, budget, data location, need for preview environments, and the email and auth providers chosen. Deciding now would be deciding without those inputs. What is decided now is that the codebase stays host-agnostic: CI publishes standard Docker images, all configuration comes from environment variables, and nothing in the code depends on a specific provider. Each project picks its host at its first deployment, using the options and criteria below, and records it as its own decision.

**Discussion.**

- **What must be hosted.** The API container, the worker that runs background tasks (ADR-0052; the same image started with another command), the frontend static build (any CDN or the same host), a managed Postgres with backups, and two environments (staging and production). The email provider (ADR-0041) is external.
- **At least one worker always runs.** The worker runs queued tasks and also starts the periodic ones: purges (ADR-0079), retry of stalled jobs (ADR-0080), cleanup of abandoned uploads (ADR-0059). On a host that stops idle processes, a worker scaled to zero stops all of these without any error. The worker is therefore excluded from scale-to-zero, or woken by the host's scheduler at a fixed interval.
- **Three families.** Managed PaaS (Render, Railway, Clever Cloud, Scalingo): least operations, highest price per resource. Container platforms (Fly.io, Scaleway serverless containers): middle ground. Raw servers with a deployment tool (Kamal, Coolify): cheapest and most flexible, but backups, updates and monitoring become our job.
- **Data location.** For French and European audiences, an EU provider simplifies the privacy policy (no transfer outside the EU to justify, C06 in Default Content). US providers with EU regions are possible but require checking their data processing terms.
- **Managed database matters most.** Point-in-time recovery, automated backups and minor-version upgrades are the parts most costly to run ourselves; a VPS setup can still use a managed Postgres from the same provider.
- **Portability.** CI publishes standard Docker images and configuration comes from environment variables, so moving between hosts is a deployment change, not a code change.
- **Decision criteria.** Monthly budget for staging plus production; tolerance for operations work; data location; need for preview environments per PR.
- **What is not deferred.** Some operational rules apply whatever the host: a single origin for app and API (ADR-0018), with the caching, routing and security-header rules of ADR-0082 applied by whichever layer serves the page; how an open tab finds the files of the previous version after a deployment (ADR-0082); TLS termination and trusted proxy headers; a documented connection budget (ADR-0010); migrations run as a separate step before the new version starts; health checks and logs (Default Content, C10); backups whose restore is tested, with their retention period and the reapplying of deletions after a restore (ADR-0079, point 10). Docker images alone do not guarantee portability; these rules do.
- **EU hosting is not the whole answer.** An EU host does not by itself rule out transfers outside the EU through subprocessors or telemetry; those are checked per provider.

**Depends on:** ADR-0010, ADR-0041, ADR-0052, ADR-0079, ADR-0080, ADR-0082.
