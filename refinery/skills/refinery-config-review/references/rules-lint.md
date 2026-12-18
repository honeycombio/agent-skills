# Refinery Rules Lint

Refinery's validator checks the rules file's structure: `RulesVersion: 2`, a
`__default__` sampler, known field names, and value types. It accepts every problem
below. Each one makes a rule behave differently from what its author intended.

## Contents

- How rules are applied
- Checks: catch-all rule first, missing `Datatype`, negative operators,
  `has-root-span` with `Scope: span`, `root.` fields with `not-exists`, field names
  that don't exist
- Dynamic samplers: `FieldList` without `root.`, high-cardinality fields, per-instance
  throughput goals
- Drop rules

## How rules are applied

- **`Samplers` keys are targets.** Each key is a Honeycomb environment name, matched
  against the environment of the API key the trace arrived with. For Honeycomb Classic
  keys, the key is the dataset name. Classic keys are 32 hex characters, or 64-character
  Classic ingest keys such as `hcxic_...`. `__default__` covers every target that isn't
  listed. A key that doesn't match the environment's name exactly is never used, so that
  environment's traffic gets `__default__` instead. Ask the user to confirm environment
  names if they aren't sure.
- **The decision covers the whole trace.** All spans in a trace are kept or dropped
  together.
- **Rules in a `RulesBasedSampler` run top to bottom, and the first match wins.**

## Checks

### A catch-all rule before other rules

A rule with no `Conditions` always matches. Every rule after it is unreachable. A
no-condition rule belongs last, as the default.

A rule that sets only a `Sampler` (such as an `EMADynamicSampler`) and no `Conditions` is
also a catch-all. If a sampler has two catch-alls, moving one to the end isn't enough:
ask which one should handle unmatched traffic, then remove the other or give it
conditions.

### Missing `Datatype`

Without `Datatype`, a condition compares values by the type each one arrives with. A
field that one service sends as the string `"500"` and another sends as the number `500`
then matches for only one of them, and an unquoted number in `Value` never matches a
string field. Set `Datatype` (`string`, `int`, `float`, or `bool`) on every condition.

Use `int` or `float` for numeric comparisons. With `Datatype: string`, `>` and `<`
compare text, so `"99"` is greater than `"500"`.

### Negative operators

A negative operator (`!=`, `does-not-contain`, `not-exists`, `not-in`) is true if **any**
span in the trace satisfies it. That's almost always true. For example, a trace where one
span has `error` and another doesn't matches `error not-exists`. A lone negative condition
behaves this way with `Scope: trace` and with `Scope: span`.

`Scope: span` helps only when the rule's other conditions must hold on the same span as
the negative one. The usual fix is to match the positive case first, such as `error
exists`, and let other traces fall through to later rules.

### `has-root-span` with `Scope: span`

`has-root-span` is a trace-level check. In a rule with `Scope: span`, the rule fails
evaluation and is skipped at runtime, so traces it was meant to catch fall through to
later rules.

### `root.` fields with `not-exists`

A condition on a `root.`-prefixed field is evaluated against the root span. If the root
span hasn't arrived when the decision is made, `not-exists` on a `root.` field is true,
even when other spans have the field. So a `root.` `not-exists` rule also matches every
trace whose root span is late. If that rule drops traces, those traces are lost. Add a
`has-root-span: true` condition to the same rule. Root spans are usually missing because
they finish after `TraceTimeout`.

### Field names that don't exist

Field names are case-sensitive and must match what reaches Refinery, after any renaming
by an OpenTelemetry Collector in front of it. Ask for a sample span, or check the field
names in Honeycomb, when a rule "never matches". Semantic convention changes are a
common cause, such as `http.status_code` becoming `http.response.status_code`, or
`http.target` becoming `url.path` and `url.query`. A rules file that mixes old and new
names suggests some of its fields no longer exist on the spans.

## Dynamic samplers

These apply to `DynamicSampler`, `EMADynamicSampler`, `EMAThroughputSampler`,
`WindowedThroughputSampler`, and `TotalThroughputSampler`, used either directly or as a
rule's `Sampler`.

### `FieldList` without `root.` on fields that vary across spans

The sample key is built from every value of each listed field across the trace's spans.
A field that differs from span to span, like `http.target` or `name`, turns each trace
into its own key. The sampler then keeps nearly everything. Prefix such fields with
`root.` so each trace contributes one value, and prefer templated fields like
`http.route` over raw URLs.

### High-cardinality fields in `FieldList`

Fields that are unique per trace or per instance, like IDs, pod names, or user IDs, make
every key rare, and rare keys are kept. Good fields have a few common values for routine
traffic and distinct values for interesting traffic, such as status codes and error
flags.

### Throughput goals are per instance

`GoalThroughputPerSec` is per Refinery instance unless `UseClusterSize: true`. Without
it, the cluster sends the goal × the number of instances, and the total changes whenever
the cluster scales. Either divide the intended total by the instance count, or set
`UseClusterSize: true` and give the cluster-wide total.

## Drop rules

A rule with `Drop: true` discards matching traces, and nothing about them reaches
Honeycomb, not even `meta.refinery.reason`. Check that each drop rule's conditions are
as narrow as intended. To test a rule change without losing data, the user can turn on
`Debugging.DryRun` (see `config-checks.md`).
