# ADR-0056: Storage type, protocol and library

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** File storage

Whatever the library, business code depends only on the `FileStorage` interface (ADR-0055); the library is an implementation detail and can be replaced.

**Product, protocol, provider.** "S3" names two things: Amazon's storage product, and the protocol (HTTP API) Amazon defined to talk to object storage, which most other providers implement. In this register, "S3" and "S3-compatible" always mean **the protocol**. Choosing the protocol and the library does not choose a provider: the provider is chosen per project, like hosting (ADR-0040), and only changes configuration (endpoint, region, bucket, credentials). The same pattern is used for email: an `EmailSender` interface, Mailpit in development, a provider in production (ADR-0020, ADR-0041).

Three levels are therefore distinct:

1. **Where files live** (storage type): this decision.
2. **Which protocol** the application speaks to that storage: this decision.
3. **Which provider** runs it: per project.

**Level 1: where files live.**

| Option | Pros | Cons |
| --- | --- | --- |
| **Object storage (chosen for production)** | Built for files: cheap per gigabyte, unlimited size, durability handled by the provider, shared by every API instance; signed URLs for direct transfers (ADR-0058) | A second system next to PostgreSQL, so consistency must be handled (ADR-0059) |
| **Local disk of the server (chosen for development and tests; acceptable in production for a single server)** | Nothing to run or pay; fast | Lost with the server unless the volume is persistent and backed up; impossible once the API runs on several instances, since each would have its own disk |
| In PostgreSQL (`bytea` column or large objects) | Atomic with the business data, so ADR-0059 disappears; one backup; access control by the same queries | Database grows fast and backups and restores slow down; database storage is the most expensive per gigabyte; streaming a large file holds a connection from the pool (ADR-0009); `bytea` is limited to 1 GB per value. Reasonable only for small files in small volumes |
| Network file system (NFS, SMB) mounted on every instance | Looks like a local disk to the code; shared between instances | Another infrastructure piece to operate; locking and performance pitfalls; rarely offered by application hosts |

**Level 2: protocols for object storage.**

| Protocol | Who implements it | Status |
| --- | --- | --- |
| **S3 API** | Amazon S3, Scaleway, OVHcloud, Cloudflare R2, Backblaze B2, Hetzner, DigitalOcean Spaces, Wasabi, Clever Cloud (Cellar), Outscale; self-hosted SeaweedFS, Garage, Ceph | De facto standard; the default protocol here |
| Google Cloud Storage native API (JSON, gRPC) | Google only | Google also accepts the S3 protocol in an interoperability mode, but its native API is the clean way |
| Azure Blob Storage API | Microsoft only | Azure does not speak the S3 protocol |
| OpenStack Swift API | Historically OVHcloud and other OpenStack clouds | Declining; providers that offered it now offer the S3 API |
| SFTP, WebDAV | Generic file servers | File-transfer protocols, not object storage: no signed URLs, weak tooling for this use |

The chosen library (below) speaks the S3 protocol, Google's and Azure's native APIs, and local disk, so a project can pick any provider of the first three rows without code change.

| Library | Async (ADR-0009) | Backends | Pros | Cons |
| --- | --- | --- | --- | --- |
| **obstore** (Development Seed, Rust core) **(chosen)** | Native | S3 and compatibles, Google Cloud Storage, Azure Blob, local disk, memory, HTTP | One API for cloud, local disk and memory, so tests use the same library as production; streaming in and out; signed URLs; high throughput; no Python dependency; typed | Young project (0.x versions); objects only, no bucket administration (CORS, lifecycle), which is done outside the application; fewer examples available |
| boto3, called in a thread | No; calls offloaded to a thread (ADR-0009 rule) | S3 and compatibles | AWS reference, very mature; documentation and examples everywhere; complete signed URLs | Synchronous: one thread per call, and a long transfer holds a thread for its whole duration; incomplete types (separate stub packages); Google Cloud Storage natively would need a second library |
| aioboto3 / aiobotocore | Yes | S3 and compatibles | Same API as boto3, async | Community-maintained and pinned to exact botocore versions: frequent version conflicts (ADR-0038); bugs specific to the async layer |
| fsspec / s3fs | Internally | Many | Data ecosystem (pandas and others) | Built for data science; a file-system abstraction that misleads over object storage; error handling and caching ill-suited to a web API |

**Chosen:** obstore behind the interface, with boto3 in a thread as the fallback if obstore causes a serious problem. It is the only candidate that is natively async, free of version conflicts, and covers local disk and memory as well as the cloud providers. Its main risk, its youth, is contained by the interface: replacing it means rewriting one class, checked by the contract tests.

**S3 compatibility and other providers.** The S3 API is the de facto standard of object storage.

- **Scaleway** exposes it natively. Its documentation lists PutObject and GetObject, multipart upload, form uploads (POST Object), bucket CORS, lifecycle, versioning and object lock as supported; bucket notifications are still in development. It needs only an endpoint and a region, no specific code. The same holds for OVHcloud, Clever Cloud (Cellar), Outscale, Cloudflare R2, Backblaze B2, Hetzner, DigitalOcean Spaces and Wasabi.
- **Google Cloud Storage** offers two ways. Its XML API has an interoperability mode reached by S3 clients with HMAC keys; Google describes it as interoperable with *some* tools and libraries, and HMAC keys are long-lived secrets where Google's practice is keyless service identities. Its native API, with a service account or workload identity, is the clean way. obstore supports it natively, so moving from an S3-compatible provider to Google Cloud Storage is a configuration change, not a code change.
- **Azure Blob Storage** is not S3-compatible at all; obstore supports its native API.

**"S3-compatible" does not mean "identical to S3".** In January 2025 the AWS SDKs (boto3 1.36 among them) enabled new default checksums on uploads; uploads to several third-party providers failed until each project set `request_checksum_calculation=when_required`. Compatibility is checked, not assumed:

- the foundation uses only the common core: write, read, delete, read object metadata, list by prefix, copy, ranged read, signed GET and PUT URLs (ADR-0055). The library may use multipart upload internally for server-side writes; multipart upload from the browser is not in the foundation (ADR-0058). No AWS-specific features: object tags, notifications, KMS encryption, conditional writes, storage classes;
- contract tests in CI prove the code is correct, not that the real provider behaves like the emulator; `storage:check` against the real bucket covers that (ADR-0057).

**What the foundation promises.**

| Backend | Status |
| --- | --- |
| `local` | Shipped and tested (development, tests) |
| `s3` (AWS, Scaleway, OVHcloud, R2 and other compatibles) | Shipped, tested in CI against an emulator, checked for real by `storage:check` |
| `gcs` (native) | Available through obstore, not tested by the foundation; a project that picks it runs `storage:check` and adds a test |
| `azure` (native) | Same as `gcs` |

Adding Google Cloud Storage to CI later needs only an emulator (fake-gcs-server) and one more configuration, with no change to business code.

**Depends on:** ADR-0009, ADR-0038, ADR-0055.

## Sources

- [obstore documentation](https://developmentseed.org/obstore/latest/)
- [Scaleway, supported Object Storage API calls](https://www.scaleway.com/en/docs/object-storage/api-cli/using-api-call-list/)
- [Google Cloud, interoperability with other storage providers](https://docs.cloud.google.com/storage/docs/interoperability)
- [Google Cloud, HMAC keys](https://docs.cloud.google.com/storage/docs/authentication/hmackeys)
- [AWS SDKs, data integrity protections for Amazon S3](https://docs.aws.amazon.com/sdkref/latest/guide/feature-dataintegrity.html)
- [GitLab Runner, S3 cache broken on third-party providers by SDK checksum defaults](https://gitlab.com/gitlab-org/gitlab-runner/-/merge_requests/6691)
