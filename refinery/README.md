# Honeycomb Refinery plugin

Skills for running self-hosted [Honeycomb Refinery](https://docs.honeycomb.io/manage-data-volume/sample/honeycomb-refinery/)
3.x, the tail-based sampling proxy.

## Skills

| Skill | What it does | Needs |
|-------|--------------|-------|
| `refinery-config-review` | Reviews `config.yaml`, `rules.yaml`, and Helm values. Finds settings that stop Refinery from starting, settings with non-obvious effects, and rule mistakes the validator accepts. Reports which Honeycomb team and environment receive Refinery's own telemetry. | The files. No Honeycomb account |

Skills load when a request matches them, such as "review my Refinery config" or "check
my rules.yaml". In Claude Code you can also call one by name:
`/honeycomb-refinery:refinery-config-review`.

Only Refinery 3.x is covered.

## Install

Claude Code:

```bash
claude plugin marketplace add honeycombio/agent-skills
claude plugin install honeycomb-refinery@honeycomb-plugins
```

Codex:

```bash
codex plugin marketplace add honeycombio/agent-skills
codex plugin add honeycomb-refinery@honeycomb-plugins
```

Cursor: import this repository as a Team Marketplace (see the
[top-level README](../README.md#cursor)). There is no cursor.directory listing for this
plugin yet.

## Honeycomb MCP server

This plugin declares the Honeycomb MCP server under the same name and URL as the
`honeycomb` plugin. With both plugins installed, Claude Code and Codex use one
connection and one login.

`refinery-config-review` doesn't use the MCP server.

## Ownership

Owned by the OpenTelemetry team at Honeycomb (`@honeycombio/oss-maintainers`).
