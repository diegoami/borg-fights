# Import native zoo evidence and publish a rebuildable SQLite pilot

Delivered for the documented v0.1.0 pilot in [PR #8](https://github.com/diegoami/borg-fights/pull/8). See [coverage and known gaps](../docs/coverage.md) and [the published snapshot](https://github.com/diegoami/borg-fights/releases/tag/fight-library-v0.1.0).

Extend the normalized SQLite builder in this repository with an adapter for zoo receipts, trace-core.jsonl, messages and checkpoint manifests. Document fight boundaries including recontact, overlapping threats and censoring. Give each encounter a stable ID scoped to a run/arm, level visit and first contact.

- Rebuild from hash-pinned inputs, validate cross-table consistency, and reconcile totals to source rows. Preserve unknowns. Keep builds repeatable across retries and failed imports.
- Index the three reference cases and all available ordinary fights in the 18-start pilot. Report missing artifacts or replay divergence explicitly.
- Publish a versioned database, source manifest, checksums and retained evidence/references. Document a clean-checkout build and a query from a case to decisive turns. Store schema, importer, validation and release tooling here.

Depends on the reference annotations and trace mapping.
