# Where Refinery's Telemetry Goes

Two kinds of data leave Refinery, and they often go to different Honeycomb teams:

- **Refinery's own telemetry**: its metrics, logs, and traces about itself. These are
  what you need to diagnose Refinery.
- **Sampled traces**: the user's traces that Refinery decided to keep.

Many deployments send Refinery's own telemetry to a separate team, so a different team
for each is normal. Work out both, and don't assume they match.

## Refinery's own telemetry

Three config sections send to Honeycomb. Each is off unless it's turned on.

| Data | Turned on by | Host | API key | Default dataset |
| --- | --- | --- | --- | --- |
| Metrics | `OTelMetrics.Enabled: true` | `OTelMetrics.APIHost` | `OTelMetrics.APIKey`, or env `REFINERY_OTEL_METRICS_API_KEY`, then `REFINERY_HONEYCOMB_API_KEY` | `Refinery Metrics` |
| Logs | `Logger.Type: honeycomb` | `HoneycombLogger.APIHost` | `HoneycombLogger.APIKey`, or env `REFINERY_HONEYCOMB_LOGGER_API_KEY`, then `REFINERY_HONEYCOMB_API_KEY` | `Refinery Logs` |
| Traces about Refinery | `OTelTracing.Enabled: true` | `OTelTracing.APIHost` | `OTelTracing.APIKey`, or env `REFINERY_OTEL_TRACES_API_KEY`, then `REFINERY_HONEYCOMB_API_KEY` | `Refinery Traces` |

Notes:

- **Hosts** default to `https://api.honeycomb.io`. The env var `REFINERY_TELEMETRY_ENDPOINT`
  overrides all three. Environment variables take precedence over values in the file.
- **The traces key variable:** Refinery 3.5.0 reads `REFINERY_OTEL_TRACES_API_KEY`. Its
  config docs name `REFINERY_HONEYCOMB_TRACES_API_KEY`, which it doesn't read.
- **Defaults send nothing to Honeycomb.** `OTelMetrics` and `OTelTracing` are off, and
  `Logger.Type` defaults to `stdout`. The Helm chart turns on `PrometheusMetrics`
  instead, which exposes metrics for scraping and sends nothing to Honeycomb. If none of
  the three sections is on, say that Refinery's own telemetry isn't in Honeycomb, and
  that diagnosing it from Honeycomb needs `OTelMetrics` at least (and preferably
  `Logger.Type: honeycomb`).
- **`LegacyMetrics`** was removed in 3.0. A config that still has it doesn't start; see
  `config-checks.md`.

### Region

| Host | Region |
| --- | --- |
| `https://api.honeycomb.io` | US |
| `https://api.eu1.honeycomb.io` | EU |
| Anything else | A proxy, Collector, or custom endpoint. Ask where it forwards to |

A Honeycomb MCP connection reaches one region. If Refinery's telemetry goes to the other
region, it can't be queried through the user's connection. Say so.

### From API key to team and environment

The config holds an API key, not a team name. Honeycomb's `/1/auth` endpoint returns the
team and environment a key belongs to. It accepts ingest keys as well as configuration
keys.

**Never run this call yourself.** Give the user the command below to run. A key in your
command line ends up in your tool log and the transcript. This applies even when the key
is written in a file you can read. In that case, also report the literal key as a
finding: it belongs in a secret. Keys usually come from a secret, such as a Kubernetes
Secret behind `REFINERY_HONEYCOMB_API_KEY`. Tell the user that the command sends the key
to Honeycomb's API at the same host Refinery uses.

```bash
# Read the key into a variable without echoing it, then ask the host Refinery sends to
read -rs HNY_KEY
curl -s https://api.honeycomb.io/1/auth -H "X-Honeycomb-Team: $HNY_KEY" \
  | jq '{type, team: .team.slug, environment: .environment.slug}'
unset HNY_KEY
```

Use `https://api.eu1.honeycomb.io/1/auth` for EU keys.

- **Empty `environment` slug**: a Honeycomb Classic key. The team is still reported.
- **HTTP 401**: the key is wrong or revoked, or it may belong to the other region. Try
  the other region's host before concluding the key is bad.

If the user doesn't run the command, ask which team and environment hold the dataset
names from the table.

## Sampled traces

Kept traces go to `Network.HoneycombAPI` (default `https://api.honeycomb.io`; env
`REFINERY_HONEYCOMB_API`). Which team receives them depends on which API key Refinery
uses, set by `AccessKeys.SendKeyMode`:

| `SendKeyMode` | Key used for sampled traces |
| --- | --- |
| `none` (default) | The key each sender sent. The config doesn't say which team |
| `all` | `AccessKeys.SendKey` for everything |
| `nonblank` | `SendKey` for events that arrived with a key; events without one stay without |
| `missingonly` | The sender's key, or `SendKey` when the event has none |
| `listedonly` | `SendKey` only for keys listed in `AccessKeys.ReceiveKeys` |
| `unlisted` | `SendKey` for every key except those in `ReceiveKeys` |

`SendKey` usually comes from the env var `REFINERY_SEND_KEY`.

- **When `SendKey` is used**, give the user the same `/1/auth` command for it.
- **With `none`**, ask the user which team or teams the senders' keys belong to.
- **Either way, the rules file helps.** Each key under `Samplers` (other than
  `__default__`) is a Honeycomb environment name the user expects traffic from.
