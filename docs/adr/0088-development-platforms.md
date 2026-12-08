# ADR-0088: Development platforms: Linux, Windows through WSL 2, macOS expected to work

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

**What is decided.** Development runs on Linux. On Windows it runs inside WSL 2, with the repository in the WSL file system; native Windows is not supported. macOS is expected to work and is not tested. "Windows supported, with documented workarounds" was a promise that nothing checked: no Windows job in CI, no Windows step in the build.

**Why it matters.** On Windows, Docker always runs its Linux containers inside WSL 2 (ADR-0086), so a Windows developer already has a Linux system underneath. On native Windows, the code would run on Windows, talk to services in a Linux virtual machine, and be tested in CI on Linux: three setups, where the traps below hide.

| Option | Pros | Cons |
| --- | --- | --- |
| **Windows means WSL 2 (chosen)** | The same system as CI and the production images, so the Windows-only traps disappear; Docker Engine runs in the same distribution for free (ADR-0086); fast installs and file watching, since the files are on the Linux side; editors open WSL folders directly; `localhost` is forwarded to the Windows browser | Developers work inside WSL: terminal, Git and agent run there; a clone on the Windows side (`C:\…`) used from WSL is slow and not supported |
| Native Windows, tested | Developers keep their usual Windows tools | A second platform to keep green: an event-loop fix at every entry point, the symbolic link of ADR-0004, paths and line endings; Windows CI runners are slower and, on private repositories, count double against the minutes; Docker still runs in WSL 2 underneath |
| Native Windows, best effort (former text) | Nothing to build | A promise nobody checks, which breaks silently with each tool update |

**The trap that decided it.** psycopg's async mode cannot use the default event loop of native Windows (the proactor loop) and fails at the first query. The fix is one argument per program that starts an event loop (API server, worker, operations command line, test runner, async scripts), choosing the selector loop through a loop factory, since Python 3.14 deprecates the global policy. Each entry point forgotten works on Linux and in CI and fails only on a Windows machine, and the selector loop on Windows has its own limits (no subprocesses, a cap on open sockets). Under WSL 2 the trap does not exist. Reopening native Windows means accepting this cost and a Windows CI job.

**Rules.**

1. **Platforms.** Linux, and Windows through WSL 2 with the repository in the WSL file system; CI covers both, since it is the same system. macOS is expected to work and is not tested; a difference found there is the developer's to solve, as for the engines ADR-0086 does not test.
2. **Nothing may block Windows (WSL 2) or macOS.** Since macOS is not tested, the choices that would break it are avoided up front:
   - every service image used in development and tests publishes both `linux/amd64` and `linux/arm64` (Apple Silicon, and arm64 Linux machines);
   - every dependency with compiled code publishes a ready-made package for Linux (x86-64 and arm64) and macOS (arm64) for the chosen Python version (ADR-0012);
   - mise tasks and scripts use only portable commands: no option that exists only in the GNU tools (`sed -i` without a suffix, `readlink -f`, `date -d`); anything more involved is written in Python and run through `uv run`;
   - no two files whose names differ only by case, since the default macOS and Windows file systems do not tell them apart.
3. **Setup guide (README).** Installing WSL 2 and a distribution; Docker Engine inside it (ADR-0086); cloning into the Linux file system and opening the folder from the editor. It states that a clone under `C:\` is not supported. For macOS, it lists the tools to install and says the platform is not tested.
4. **The Windows warning is shown where it cannot be missed.** A Windows developer, or an agent running on native Windows, must learn before the first failure that the project needs WSL 2, and why:
   - **README:** the quick start opens with the warning, before any command;
   - **AGENTS.md:** the same warning under "Commands", for agents;
   - **`mise run setup`** checks the platform first and stops on native Windows with the same message, instead of letting the installation run and fail later at the first database query. A check is kept because a warning in a document can be skipped.

   The message, in substance: *"This project does not run on native Windows. Clone it inside a WSL 2 distribution (not under `C:\`) and run every command there. Why: the database driver's async mode (psycopg) cannot use the default event loop of native Windows and fails at the first query; the containers run in WSL 2 anyway (ADR-0086); and CI tests Linux only, so a native Windows setup would break without anyone noticing. Details: ADR-0088."*

**Settled since.** The rule on `:` in branch and report names (ADR-0048) is gone: branches no longer carry the task ID, and the task ID has no `:`. The symbolic link for the skills folder is settled in ADR-0004: it works on every supported platform, and the Windows copy task is removed.

**Depends on:** ADR-0004, ADR-0010, ADR-0012, ADR-0035, ADR-0037, ADR-0086.
