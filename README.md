# Honeycomb Agent Skill

Honeycomb observability skills for AI coding agents. Adds query patterns, production investigation workflows, SLOs & triggers, OpenTelemetry instrumentation, and Beeline migration guidance. Designed to complement the [Honeycomb MCP server](https://docs.honeycomb.io/integrations/mcp/).

## What's included

- **9 skills** — observability fundamentals, query patterns, metrics queries, production investigation, SLOs & triggers, OpenTelemetry instrumentation, OpenTelemetry migration, Beeline migration, board creation
- **2 agents** — `honeycomb-investigator` for autonomous multi-step production debugging, `instrumentation-advisor` for codebase-to-Honeycomb gap analysis (Claude Code and Cursor)
- **1 command** — `/honeycomb-setup` for interactive MCP server configuration (Claude Code and Cursor)

## Plugins

This repository is a marketplace, `honeycomb-plugins`, with two plugins:

| Plugin | Directory | For |
|--------|-----------|-----|
| `honeycomb` | [`honeycomb/`](honeycomb/) | Querying and investigating in Honeycomb, SLOs, OpenTelemetry instrumentation |
| `honeycomb-refinery` | [`refinery/`](refinery/) | Running self-hosted [Refinery](https://docs.honeycomb.io/manage-data-volume/sample/honeycomb-refinery/) 3.x; see [its README](refinery/README.md) |

Both declare the same Honeycomb MCP server, so installing both gives one connection
in Claude Code and Codex. The install commands below are for `honeycomb`. To install the
Refinery plugin, use the plugin name `honeycomb-refinery`. GitHub Copilot CLI takes the
directory instead: `copilot plugin install honeycombio/agent-skills:refinery`. The
cursor.directory listing covers `honeycomb` only; in Cursor, install the Refinery plugin
through a Team Marketplace import.

## Supported Tools

**Full Plugin Install:**
| Tool | Install |
|------|---------|
| Claude Code | `claude plugin marketplace add honeycombio/agent-skills` then `claude plugin install honeycomb` |
| OpenAI Codex | `codex plugin marketplace add honeycombio/agent-skills` then install Honeycomb from the plugin directory |
| Cursor | [Install from cursor.directory](https://cursor.directory/plugins/honeycomb) — or Team Marketplace import ([setup](#cursor)) |
| Augment (Auggie CLI) | `auggie plugin marketplace add honeycombio/agent-skills` then `auggie plugin install honeycomb` |
| GitHub Copilot CLI | `copilot plugin install honeycombio/agent-skills:honeycomb` |

**Skills + MCP (manual setup):**
| Tool | Skills Directory | MCP Config |
|------|-----------------|------------|
| VS Code Copilot | `.github/skills/` | `.vscode/mcp.json` |
| OpenAI Codex CLI | `honeycomb/skills/` | `~/.codex/config.toml` |
| Cline | Rules system | `cline_mcp_settings.json` |

**MCP Server Only:**
Windsurf, Amazon Q Developer, Continue, and Copilot Coding Agent can connect the Honeycomb MCP server directly. See [Honeycomb Docs: MCP Configuration](https://docs.honeycomb.io/integrations/mcp/configuration-guide/) for setup instructions.

For detailed setup instructions for each tool, see [Honeycomb Docs: Agent Skills Setup](https://docs.honeycomb.io/integrations/agent-skills/).

## Install

### Claude Code

#### Marketplace (preferred)

```bash
claude plugin marketplace add honeycombio/agent-skills
claude plugin install honeycomb
```

#### Local development

```bash
claude plugin add ./honeycomb
```

Requires the Honeycomb MCP server to be configured (the `/honeycomb-setup` command can help).

### Cursor

Honeycomb is a Cursor **plugin** (skills, agents, the `/honeycomb-setup`
command, hooks, and the MCP server). Install it from the Cursor plugin
directory:

**→ [cursor.directory/plugins/honeycomb](https://cursor.directory/plugins/honeycomb)**

Open the listing and use its **Install** action. The plugin's MCP server config
is shown for review before it's passed to Cursor — confirm it, then reload.

#### Distributing to a team

On Teams/Enterprise plans you can import this repo as a private **Team
Marketplace**: Cursor dashboard → **Settings > Plugins > Team Marketplaces >
Import**, then paste `https://github.com/honeycombio/agent-skills` and grant team
access. See [Cursor: Plugins](https://cursor.com/docs/plugins) for team
marketplace setup.

For a manual / local install (e.g. plugin development), see
[`honeycomb/.cursor-plugin/INSTALL.md`](honeycomb/.cursor-plugin/INSTALL.md).

### OpenAI Codex

```bash
codex plugin marketplace add honeycombio/agent-skills
```

After adding the marketplace, restart Codex, open the plugin directory, select **Honeycomb Plugins**, and install Honeycomb.

### Augment (Auggie CLI)

```bash
auggie plugin marketplace add honeycombio/agent-skills
auggie plugin install honeycomb
```

### GitHub Copilot CLI

```bash
copilot plugin install honeycombio/agent-skills:honeycomb
```

## Tests

```bash
python -m venv .venv && source .venv/bin/activate
make install
make test
```

Structural tests validate plugin layout, frontmatter, and hook behavior — no API keys needed.

## Skill stability

Each skill declares `metadata.stability` in its frontmatter:

- `development`: owned and edited in this repo; contributions welcome.
- `stable`: maintained in an internal source repository and synced here. To suggest a change to a stable skill, open an issue.

## Versioning

Each plugin has its own semantic version. Its version in
`<plugin>/.claude-plugin/plugin.json` is the single source of truth for update
detection. Every pull request that changes files under `honeycomb/` or `refinery/`
must bump that plugin's version so existing installations receive the changes. A
pull request whose
changes should ship in a later release, such as one of several that sync skills,
can carry the `skip-plugin-version-bump` label to skip the check. The release
pull request then bumps the version.

The repository-level marketplace version in `.claude-plugin/marketplace.json` is
the catalog's own version. Bump it when `marketplace.json` itself changes, such as
when a plugin is added. The marketplace plugin entries intentionally omit a version
field because Claude Code gives the plugin manifest precedence.
