# Refinery Config Checks

Checks for a Refinery 3.x config file.

## Contents

- Removed settings: Refinery won't start
- Memory
- Stress Relief
- Telemetry about sampling decisions
- Trace timing
- Cluster and network
- Queues

## Removed settings: Refinery won't start

Refinery 3.x treats these as validation errors and exits at startup. Remove them, and
apply the replacement if there is one.

| Setting | Removed in | Replacement |
| --- | --- | --- |
| `LegacyMetrics` (whole group) | 3.0 | `OTelMetrics`, with the same `APIHost`, `APIKey`, and `Dataset` |
| `BufferSizes` (whole group: `UpstreamBufferSize`, `PeerBufferSize`) | 3.0 | None; remove |
| `Collection.CacheCapacity` | 3.0 | Set `Collection.IncomingQueueSize` and `Collection.PeerQueueSize` to 3 × the old `CacheCapacity` |
| `Collection.DisableRedistribution`, `Collection.RedistributionDelay` | 3.0 | None. Refinery 3.x doesn't move in-flight traces to other peers when the cluster changes size |
| `Collection.TraceLocalityMode`, `MaxDropDecisionBatchSize`, `DropDecisionSendInterval`, `MaxKeptDecisionBatchSize`, `KeptDecisionSendInterval` | 3.0 | None; this was an experimental feature |
| `RedisPeerManagement.Prefix` | 2.6 | `RedisPeerManagement.ClusterName` |
| `RedisPeerManagement.Database` | 2.6 | None; remove |
| `StressRelief.MinimumStartupDuration` | 2.6 | None; remove |
| `RedisPeerManagement.Strategy`, `Specialized.Collector`, `Specialized.CacheOverrunStrategy`, `SampleCache.Type` | 1.21 | None; remove |

A misspelled field name is also an error. The validator suggests the closest real name.

A Refinery built from source without a version (`refinery --version` prints `dev`)
reports removed settings as warnings: `--validate` exits 0 and `--write-config` still
writes the file. Release builds and images treat them as errors.

Use the 3 × `CacheCapacity` rule only to convert an old config, not as sizing guidance.

## Memory

Refinery evicts traces from its cache early once heap use reaches a threshold:

- **If `Collection.AvailableMemory` is set:** threshold = `AvailableMemory` ×
  `MaxMemoryPercentage` / 100. `MaxMemoryPercentage` defaults to 75.
- **Otherwise:** threshold = `Collection.MaxAlloc`, which defaults to 0.

Check:

- **Neither `AvailableMemory` nor `MaxAlloc` is set.** The threshold is 0, and Refinery
  never evicts traces to save memory. On a container with a memory limit, it grows
  until it is OOM-killed. Set `AvailableMemory` to the container's memory limit.
- **Both are set.** The validator accepts this, but `MaxAlloc` is ignored, even when its
  value equals the computed threshold. Remove whichever the user didn't mean.
- **`AvailableMemory` doesn't match the container's memory limit.** If it's higher, the
  container is OOM-killed before eviction starts. If it's lower, memory is wasted.
  `AvailableMemory` is often set by the environment variable `REFINERY_AVAILABLE_MEMORY`
  or by the Helm chart, so check those before calling it unset.
- **`MaxMemoryPercentage` is above 90.** The docs give 70–90 as useful values. Higher
  values leave little room for Go garbage collection and spikes.

## Stress Relief

Stress Relief makes Refinery sample deterministically by trace ID, at
`StressRelief.SamplingRate`, when it is overloaded. That protects the cluster at the
cost of ignoring the rules.

- **`StressRelief.Mode` is unset or `never`.** The default is `never`, so nothing sheds
  load when Refinery is overloaded. The docs recommend `monitor`.
- **`Mode: always`.** Stress Relief stays on and the rules are never used. The docs
  describe this as an emergency setting. Ask whether it was left on by mistake.
- **`SamplingRate` keeps more than normal sampling does.** It defaults to 100. It must
  keep fewer traces than the rules normally do. The docs' example: for a normal average
  of 1 in 10, use at least 1 in 30. A lower value can overload the upstream send queue.
- **`ActivationLevel` must be greater than `DeactivationLevel`.** Defaults: 90 and 75.

## Telemetry about sampling decisions

- **`RefineryTelemetry.AddRuleReasonToTrace` is false** (the default; the Helm chart
  sets `true`). Kept traces then don't record `meta.refinery.reason` (which rule matched)
  or `meta.refinery.send_reason` (why the trace was sent). Without them, nobody can tell
  why a trace was kept. Recommend `true`.
- **`Debugging.DryRun: true`.** Refinery sends every trace and only marks what it would
  have dropped (`meta.refinery.dryrun.kept`). That's useful for testing rules, but it
  sends everything to Honeycomb. Ask whether it was left on by mistake.

## Trace timing

`Traces.TraceTimeout` (default 60s) is how long Refinery waits for a root span before
deciding on an incomplete trace. If traces normally last longer than this, their root
spans arrive after the decision. The decision is then made without root-span fields,
and rules that use them don't match. Raising it costs memory.

## Cluster and network

- **`PeerManagement.Type`** defaults to `file`, which uses the static
  `PeerManagement.Peers` list. With more than one instance and no `Peers` list, each
  instance works alone, and spans of one trace reach different instances. That splits
  traces. Kubernetes deployments normally use `redis`.
- **`GRPCServerParameters.MaxConnectionAge: 0s`** keeps gRPC connections open forever.
  Senders stay pinned to the instances they first connected to, and load becomes uneven.
  The default is 3m.
- **`Collection.ShutdownDelay`** (default 15s) must be a bit less than the time the
  platform allows for shutdown (Kubernetes `terminationGracePeriodSeconds`). Otherwise
  the instance is killed while it is still sending traces to its peers.

## Queues

`Collection.IncomingQueueSize` and `Collection.PeerQueueSize` default to 30000 spans.
When a queue is full, new spans are dropped. Queues that keep filling usually mean the
instances are short of CPU. Raising the queue sizes alone doesn't fix that. Report the
current values. Choosing new sizes needs Refinery's metrics, not the config.
