# Identify the deciding branch and executed action on each turn

Delivered for v0.1.0 in [PR #8](https://github.com/diegoami/borg-fights/pull/8). See [the trace mapping and missing observations](../docs/coverage.md#decision-and-engine-evidence).

Use the three reference fights to map existing trace fields and messages to evidence. Retain engine turn and Borg think, trace schema version, source pin, root check, attack ranking, and observed effects. Keep before-decision values distinct from post-decision trace fields.

- Demonstrate a nested caution decision, an attack winner, and an attempted action that failed in the engine.
- Document unobserved values and untraceable branches. Specify minimal observation-only instrumentation in the core for remaining gaps; verify identical key streams and outcomes with tracing enabled and disabled.
- Record run completeness and terminal windows. A death tail cannot supply a full-life denominator.

[Core trace contract](https://github.com/diegoami/Parametrized-Borg/blob/e1ce74903424b381a5d49f08bb1416b036204fb7/docs/CORE-TRACE.md#L10-L47)
