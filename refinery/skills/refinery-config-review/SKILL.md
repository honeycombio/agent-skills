---
name: refinery-config-review
description: >
  Review Honeycomb Refinery 3.x config.yaml, rules.yaml and Helm values. Use for
  "review my Refinery config", "lint Refinery rules", "why won't Refinery start",
  "where does Refinery send its metrics". Finds startup errors, settings with
  non-obvious effects, and rules the validator accepts but that misbehave. No
  Honeycomb account needed.
metadata:
  version: "0.1.0"
  stability: development
---

# Reviewing a Refinery Deployment's Files

This skill reads Refinery's config and rules, reports problems, and produces a short
block of **effective values** for later diagnosis. It does not need the Honeycomb MCP
server. If the deployment runs Refinery 2.x or older, say that 2.x is no longer
supported, and recommend upgrading before tuning anything.

The defaults and behavior in this skill were checked against Refinery 3.5.0 and Helm
chart 3.5.0. For another release, check its `config.md` and chart `values.yaml` before
relying on a default.

## Workflow

### 1. Find the files and the Refinery version

Ask for, or look in the repository for:

- The config file. Default path inside the container: `/etc/refinery/refinery.yaml`.
- The rules file. Default path: `/etc/refinery/rules.yaml`.
- Helm values for the `refinery` chart, and the chart version.
- Environment variables set on the Refinery container. Many settings, including
  every API key, are usually set this way rather than in the files. If the user can't
  say, treat the variables in the deployment files (such as the Helm values'
  `environment` list) as the complete set, and say so in the report.

The Refinery version comes from the image tag (`ghcr.io/honeycombio/refinery/refinery:<version>`),
the chart's `appVersion` when `image.tag` is unset, or `refinery --version`.

### 2. Get the effective config, using Refinery itself when you can

Refinery can validate its own files and write the config it would run with, after
applying defaults and environment variables. Use the same Refinery version the
deployment runs.

```bash
# Validate: exit 0 if valid, 1 with a list of errors if not
refinery -c config.yaml -r rules.yaml --validate

# Write the effective config, with defaults and environment variables applied.
# umask 077 makes the file readable only by you; Refinery otherwise creates it as 0644.
(umask 077; refinery -c config.yaml -r rules.yaml --write-config /tmp/effective-config.yaml)
```

**`--write-config` writes secrets in plain text**, including those from environment
variables: `AccessKeys.ReceiveKeys`, `AccessKeys.SendKey`, every `APIKey`,
`Debugging.QueryAuthToken`, and the `RedisPeerManagement` `Username`, `Password`, and
`AuthCode`. Write it to a temporary file and delete the file when done. Never print the
file, and never `cat` or `grep` it. Read only named fields that are not secrets:

```bash
yq '.Collection, .StressRelief, .Traces, .OTelMetrics.Enabled, .OTelMetrics.APIHost' \
  /tmp/effective-config.yaml
```

For a secret field, report only whether it is set: `yq '.OTelMetrics.APIKey != ""'`.

If the keys come from Secrets, run without the secret env vars; don't pass placeholder
keys, because Refinery rejects keys in the wrong format. The key fields will be empty.
Report where each key comes from instead.

For Helm deployments, render the chart first with
`${CLAUDE_PLUGIN_ROOT}/skills/refinery-config-review/references/helm-values.md`.

If you can't run Refinery or Helm, read the files by hand, and say in the report that
the values were not checked by Refinery.

### 3. Report validation errors first

Refinery 3.x refuses to start when the config contains a removed setting, an unknown
field, or a value of the wrong type. The validator names each problem. Report its
messages as they are, with the replacement from `config-checks.md`.

`--write-config` doesn't write anything while the config fails validation. To review
the rest, copy the files to a scratch directory, fix only what the validator reported,
and run `--validate` again until it passes. Then use `--write-config` on the copy. Say
in the report that the effective values come from a corrected copy.

### 4. Check the config

Work through `${CLAUDE_PLUGIN_ROOT}/skills/refinery-config-review/references/config-checks.md`.

### 5. Lint the rules

Work through `${CLAUDE_PLUGIN_ROOT}/skills/refinery-config-review/references/rules-lint.md`.

### 6. Find where the telemetry goes

Work out where Refinery's own telemetry and the sampled traces go with
`${CLAUDE_PLUGIN_ROOT}/skills/refinery-config-review/references/telemetry-destinations.md`.

### 7. Report

Group findings by severity:

1. **Won't start**: validation errors.
2. **Wrong behavior**: settings or rules that don't do what the user meant.
3. **Worth changing**: recommended settings that are off, such as `AddRuleReasonToTrace`
   or `StressRelief.Mode: monitor`.

For each finding, give the file, the setting or rule name, what happens now, and the
change. Don't list settings that are fine.

End with the effective-values block. Say where each value came from: the file, an env
var, the Helm chart, `/1/auth`, or the user.

```text
Refinery version:        3.5.0 (from image tag)
Source:                  refinery --write-config | helm template | read by hand
Memory threshold:        AvailableMemory 8Gi × MaxMemoryPercentage 75 = 6Gi
Queues:                  IncomingQueueSize 30000, PeerQueueSize 30000
TraceTimeout / SendDelay: 60s / 2s
StressRelief:            Mode monitor, Activation 90, Deactivation 75, SamplingRate 100
Rule reasons recorded:   AddRuleReasonToTrace true
Refinery metrics:        OTelMetrics → team acme-refinery, env refinery, dataset "Refinery Metrics" (US; from /1/auth)
Refinery logs:           not sent to Honeycomb (Logger.Type stdout)
Refinery traces:         not sent (OTelTracing.Enabled false)
Sampled traces:          sender's keys (SendKeyMode none) → team: ask the user; environments from Samplers: production, staging (US)
```

## What this skill can't tell you

These files show what Refinery is configured to do, not what it is doing. Questions
about Stress Relief activations, dropped spans, memory use, or the sample rates actually
achieved need Refinery's own telemetry in Honeycomb. Say so, and point to where that
telemetry goes (step 6), or explain that it isn't sent to Honeycomb yet.

Refinery configuration reference: https://docs.honeycomb.io/manage-data-volume/sample/honeycomb-refinery/configure/
