# ADR-0049: MCP servers for agents: deferred until a cross-tool standard exists

- **Status:** Proposed
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

As of October 2026 there is no cross-tool standard for project-level MCP configuration: Claude Code reads `.mcp.json` at the root, Cursor `.cursor/mcp.json`, VS Code `.vscode/mcp.json` (with a different top-level key), and Codex `.codex/config.toml`. The ecosystem changes within months, so no file, location or generator is fixed now; a structure chosen today would likely be replaced before it is used.

**What is decided now** holds whatever the format, and applies to the first server anyone adds:

- **No secrets in configuration files.** Credentials come from environment variables, with values in `.env` (never committed).
- **Project-specific needs only.** Personal tools stay in each contributor's own configuration.
- **Read-only by default, development resources only;** never production data.
- **Pinned versions,** so a server cannot change silently.
- **Each server is documented** in AGENTS.md with what it gives access to and why.

**When to revisit.** When a shared location or format is adopted by the main agents (as AGENTS.md and Agent Skills were), or when a first project needs a shared server.

**Depends on:** ADR-0004.
