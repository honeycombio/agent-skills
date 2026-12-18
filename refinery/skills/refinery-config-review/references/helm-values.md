# Refinery Helm Values

The `honeycomb/refinery` chart (https://github.com/honeycombio/helm-charts) builds
Refinery's config and rules from the values file. Some settings are filled in by the
chart, not by the user, so the values file alone doesn't show the effective config.

The chart's `values.yaml` and `templates/_helpers.tpl` for the deployed chart version
are the source of truth.

## Render before reviewing

Render the config and rules the chart would produce, then review those files with the
rest of this skill:

```bash
helm repo add honeycomb https://honeycombio.github.io/helm-charts
helm template refinery honeycomb/refinery --version <chart-version> -f values.yaml \
  --show-only templates/configmap-config.yaml \
  | yq '.data."config.yaml"' > config.yaml

# Without yq: the file's lines follow the "config.yaml: |" line, indented 4 spaces
helm template refinery honeycomb/refinery --version <chart-version> -f values.yaml \
  --show-only templates/configmap-config.yaml \
  | awk '/^  config.yaml: \|/{f=1;next} f{sub(/^    /,"");print}' > config.yaml
```

Do the same for `rules.yaml` with `templates/configmap-rules.yaml`. Then run
`refinery --validate` on them (see `SKILL.md`). If `RulesConfigMapName` is set, the rules
come from that ConfigMap instead, so ask for it.

Rendering doesn't include environment variables set from Secrets, so API keys and
anything else under `environment` still need reading from the values file.

## What the chart sets for you

Values under `config:` override these chart defaults:

| Setting | Chart value | Effect |
| --- | --- | --- |
| `Collection.AvailableMemory` | `resources.limits.memory` | The eviction threshold follows the pod's memory limit |
| `Collection.MaxMemoryPercentage` | 75 | Threshold = memory limit × 75% |
| `Collection.ShutdownDelay` | `terminationGracePeriodSeconds` − 5s | Stays below the grace period when you change it |
| `PeerManagement.Type` | `redis`, with the chart's own Redis (`redis.enabled: true`) | Peer discovery works without a static peer list |
| `PrometheusMetrics` | `Enabled: true` on `0.0.0.0:9090` | Metrics for scraping. Doesn't send anything to Honeycomb |
| `RefineryTelemetry.AddRuleReasonToTrace` | `true` | Kept traces record `meta.refinery.reason` |
| Rules `__default__` | `DeterministicSampler` with `SampleRate: 1` if the values don't define one | Keeps everything not matched elsewhere |

### Region

`region` (or `global.region` in a subchart) sets the Honeycomb hosts:

- unset or `us1`: `https://api.honeycomb.io` everywhere.
- `eu1`: `Network.HoneycombAPI`, `HoneycombLogger.APIHost`, `OTelMetrics.APIHost`, and
  `OTelTracing.APIHost` all become `https://api.eu1.honeycomb.io`.
- `custom`: all four use `customEndpoint`.

Hosts set explicitly under `config:` win over `region`.

## Checks specific to the chart

- **`config.Collection.MaxAlloc` is set.** The chart always sets `AvailableMemory`, so
  `MaxAlloc` is ignored (see `config-checks.md`). Remove it, and size memory through
  `resources.limits.memory`.
- **`config.Collection.AvailableMemory` is set by hand.** It no longer follows the pod's
  memory limit. Compare it with `resources.limits.memory` (see `config-checks.md`).
- **`resources.limits.memory` is null or removed.** The chart default is `2Gi`. Without a
  limit, `AvailableMemory` renders as an empty string, which fails validation, so
  Refinery doesn't start. Set a memory limit.
- **`LiveReload: false`.** A change to the rules ConfigMap restarts every pod instead of
  being reloaded in place.
- **`autoscaling.enabled: true`.** Adding or removing pods moves trace ownership between
  instances while traces are in flight. Point this out; whether to autoscale is a sizing
  question that needs Refinery's metrics.
- **API keys.** Look under `environment` for the key variables listed in
  `telemetry-destinations.md`, and for `REFINERY_SEND_KEY`. Each is usually a
  `valueFrom.secretKeyRef`. Report the Secret name and key; don't try to read the Secret.
  A key written directly in the values file is a finding in itself: it belongs in a
  Secret.
