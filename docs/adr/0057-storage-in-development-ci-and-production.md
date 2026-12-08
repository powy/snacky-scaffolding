# ADR-0057: Storage in development, CI and production

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** File storage

**Context.** MinIO used to be the obvious S3 emulator. It stopped publishing community Docker images and binaries in October 2025, announced maintenance mode in December 2025, and its repository was archived in 2026. The landscape is still moving, so the emulator is kept replaceable and used only where needed.

| Option | License | Pros | Cons |
| --- | --- | --- | --- |
| **Local disk** (`local` implementation) | — | No service, no configuration; ideal for development and fast tests | Does not exercise S3 behavior (signed URLs, headers, network errors) |
| **SeaweedFS** | Apache 2.0 | Maintained, widely used Docker image; direct MinIO replacement; also usable in self-hosted production | Needs an authentication configuration file |
| S3Proxy | Apache 2.0 | Very simple configuration; disk storage behind an S3 API | Java; an emulator, not production storage |
| Garage | AGPL | Light, designed for self-hosting | Initialization and a TOML file: not a drop-in replacement |
| RustFS | Apache 2.0 | Positioned as a MinIO successor | Alpha, with a recent security advisory |
| MinIO | AGPL | Familiar | No official images any more, frozen project: excluded |

**Chosen.**

- **Development and tests:** local disk, no service.
- **S3 contract tests, locally and in CI:** the contract suite runs against both implementations, the S3 one against SeaweedFS in a `storage` compose profile, next to the services already run with Docker (PostgreSQL, Mailpit). S3Proxy is the fallback if SeaweedFS causes problems. The S3 tests carry a pytest marker (`storage_s3`) and are excluded from the default `mise run test`, so the everyday local run needs no extra container. They run on demand with `mise run test:storage`, which starts the emulator first, and in CI on every pull request and in the merge queue. If measurement shows they are cheap (seconds), they move into the default run.
- **Production:** any S3-compatible provider, chosen per project (ADR-0040); Google Cloud Storage or Azure natively through obstore (ADR-0056).
- **Real bucket check:** the operations command `storage check` (ADR-0074) writes, reads, signs and deletes a test object on the configured bucket, at deployment and whenever the provider changes. It is part of the application, so it exists where mise is not installed; on a development machine, `mise run storage:check` calls it.
- **Local disk in production** is acceptable for a project running on a single server, with a persistent, backed-up volume. It stops working as soon as the API runs on several instances. Moving to object storage is then a configuration change plus a copy of existing files.

**Depends on:** ADR-0032, ADR-0035, ADR-0040, ADR-0056.

## Sources

- [obstore documentation](https://developmentseed.org/obstore/latest/)
- [MinIO CE in 2026](https://dev.to/rosgluk/minio-ce-in-2026-retired-upstream-source-only-and-what-to-use-1k02)
- [Alternatives to MinIO for single-node local S3](https://rmoff.net/2026/01/14/alternatives-to-minio-for-single-node-local-s3/)
- [Self-hosted S3 alternatives in 2026](https://glukhov.org/data-infrastructure/object-storage/self-hosted-s3-alternatives/)
