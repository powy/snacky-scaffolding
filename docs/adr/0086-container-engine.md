# ADR-0086: Container engine: Docker Engine, locally and in CI

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

**What is decided.** Docker Engine is the only container engine the project supports, locally and in CI. Docker Desktop is never required. Several decisions use containers without the engine ever having been chosen against an alternative: Mailpit (ADR-0020), the test database (ADR-0032), end-to-end tests (ADR-0034), the mise tasks (ADR-0035), CI (ADR-0037), published images (ADR-0040), the observability profile (ADR-0050), image scanning (ADR-0078) and shutdown (ADR-0080).

| Option | Pros | Cons |
| --- | --- | --- |
| **Docker Engine, locally and in CI (chosen)** | Same engine as the GitHub Actions runners and their service containers, so tests behave the same locally and in CI; Compose built in; assumed by most documentation, tools and agents; open source (Apache 2.0) and free on Linux | Daemon running as root by default: membership of the `docker` group is equivalent to root on the machine |
| Podman | No daemon, rootless by default: a container that escapes only gets the developer's own rights; free | Compose goes through a separate provider, with behavior that can differ (`up --wait`, health checks, tmpfs, networks); CI service containers run on Docker, so local and CI would differ |
| Engine configurable, both supported | Each developer chooses | Two paths to test for no clear gain; contradicts the principle of fewest moving parts |

**Justification.** What decides is the value of Podman's extra protection against the compatibility risk it brings.

- **The protection.** Podman's real gain is running without root: a container escape does not give root on the machine. Here that gain is small. Locally, the containers are official, well-known images (PostgreSQL, Mailpit, the observability stack), and the project's own code runs on the machine, not in a container. In CI, runners are disposable virtual machines, so isolation comes from them, not from the engine. In production, the host chooses the engine (ADR-0040). And the protection is not exclusive to Podman: Docker offers a rootless mode, stable since version 20.10 (2020).
- **The risk.** It is concrete and permanent. The differences between engines are not in the images, which are OCI images either way, but in execution: Compose options, health-check waiting, tmpfs mounts, networking, permissions. These are exactly where "works locally, fails in CI" bugs come from, and agents get lost in them.

With one engine, local runs and CI runs behave the same, and that whole class of bugs disappears.

**License.** Docker Engine is free. Only Docker Desktop, the application used on macOS and Windows, requires a paid subscription in companies with 250 or more employees or $10 million or more in annual revenue. The project therefore never requires it.

**Rules.**

1. **Docker Engine everywhere.** Tasks call `docker compose` (ADR-0035); CI uses the runners' Docker Engine (ADR-0037).
2. **Standards in the files.** Images follow the OCI format and services the Compose specification, without engine-specific options where a portable one exists, so a later migration stays possible.
3. **Docker Desktop is not required.** On Linux, Docker Engine is installed directly. On Windows, it is installed inside the WSL 2 distribution where the repository lives (ADR-0088). On macOS, the setup guide in the README states Docker Desktop's license condition and accepts any free engine that provides the `docker` command, without the project testing it.
4. **Rootless mode is allowed, not tested.** A developer may run Docker in rootless mode locally; the project does not test it, and a difference it causes is the developer's to solve.
5. **Access to the Docker socket equals root.** Whoever can use the `docker` command, person or agent, has root rights on that machine. The setup guide states it.

**What would change this decision.** A project that runs untrusted code or third-party images in containers, or a machine where agents start containers on their own, makes the root question central: rootless operation (Docker rootless mode or Podman) is then decided for that project or environment.

**Depends on:** ADR-0020, ADR-0032, ADR-0034, ADR-0035, ADR-0037, ADR-0040, ADR-0050, ADR-0078, ADR-0080.

## Sources

- [Docker Desktop license agreement](https://docs.docker.com/subscription/desktop-license/)
- [GCN, Docker Desktop licensing (Docker Engine and Moby stay under Apache 2.0)](https://gcn.com/docker-desktop-ships-free-every-developer/21055/)
