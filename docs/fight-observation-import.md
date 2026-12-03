# Importing fight observations

The library accepts `borg-fights/fight-observation@1` JSONL sidecars after indexing the original runs. The sidecar schema belongs to the library. It can carry normalized records from a native core trace or engine capture, with their original provenance in the artifact manifest and in relevant nested records. Integration with a native producer awaits a pinned fixture for its wire format. [Producer contract and tasks](fight-observation-contract.md)

SQLite `PRAGMA user_version` is 5 whenever the observation table and views are present. This includes empty builds and historical builds with zero observation rows.

Build a historical library and inspect the new coverage queries with:

```sh
python3 tools/build_db.py build/fights.sqlite --pilot
python3 tools/query_db.py build/fights.sqlite queries/observation_declines.sql --case mage
python3 tools/query_db.py build/fights.sqlite queries/observation_danger.sql --case mage
python3 tools/query_db.py build/fights.sqlite queries/observation_turns.sql --case mage
```

Include the sidecar with `--observation-manifest path/to/observations-manifest.json`. Use the usual `borg-fights/source-manifest@1` format with distinct artifact IDs, pinned retained and original locations, the producing revision, SHA-256, byte count and completeness. Each artifact in this additional manifest is a standalone JSONL file, optionally gzip or xz compressed. The builder verifies the bytes before import and records the one-based decompressed line number. `--cache` applies to the base and observation manifests. Use `--inputs DIRECTORY` or any native build mode for the underlying fights and decisions.

Each line has `schema`, `run_id`, `fight_id`, `think` and `engine_turn`. The last four fields must resolve to exactly the indexed decision. There is one sidecar row per decision. Its optional fields are:

| Field | Content |
| --- | --- |
| `decision_id` | Native decision ID available before enqueue, separate from the existing completion-ordered `think`. |
| `checks`, `checks_complete` | Ordered array with `check_id` and `result`, using `acted`, `declined`, `skipped`, or null. Use the boolean flag to report whether the evaluations in scope were all captured. Retain the source location, invocation and parent, predicates and reasons when observed. |
| `candidates` | Array of responses considered, with `kind`, an optional boolean or null `eligible`, and the ordered check links, original scores and units available in the producer evidence. Kinds are `attack`, `defence`, `heal`, `cure` and `escape`. |
| `available_responses`, `availability_complete` | Array of responses at the pre-action snapshot, with `kind`, optional boolean or null `eligible`, and the stack units, charges and constraints that were observed. The boolean flag reports whether the snapshot covers all relevant options. |
| `prediction` | Object with `model`, positive integer `horizon` and `horizon_unit`. Include `predicted_hp_loss` only for an original estimate in HP over that horizon. Preserve any native danger score and its score family, and other estimates the source provides. Use `engine_ticks` when the horizon is in engine ticks. |
| `hp_window` | Object with `start_turn` equal to `engine_turn`, and boolean `complete`. A complete observation needs `end_turn`, `end_boundary` (`next_think` or `terminal_event`) and integer `hp_before` and `hp_after`. Optional `hp_lost` and `hp_gained` are gross nonnegative integer HP amounts. Use optional `start_ref` and `end_ref` strings for the endpoint records and an optional `hp_event_refs` array of strings for the records behind the gross amounts. Each string locates a record in pinned engine evidence, for example by artifact member and one-based line or by artifact and native event ID. |
| `commands`, `monster_events` | Arrays of command receipts and monster observations as defined in the producer contract. Retain their native order, identities, units and source positions when observed. |

Omit a field or use JSON null where its value is unknown. A completeness flag can be false to report partial capture or null for unknown capture coverage. A positive observation can be used from a partial list. A known negative requires complete coverage and no relevant unknown result. For example, an empty checked list proves there were no declines only with `checks_complete: true`.

The parser verifies the fields used for query alignment and coverage. HP window references and detailed producer-specific keys in candidate, command and monster records are retained for review. The normalized importer does not infer a native link or replay a command. A bad record, source hash or duplicate decision rejects the build and leaves an existing database usable.

## Query coverage

`observation_declines.sql` groups fights by class, fight depth and recorded outcome. It counts every fight, including those with no aligned decision. `fights_with_evaluable_think` requires at least one think where both the decline and the eligible-response answers are known. `fights_with_unknown_coverage` includes fights with no evaluable think and fights with both known and unknown decisions. The measure identifies a check decline and a usable response at the same think. `observation_turns.sql` exposes the recorded check and candidate links for interpreting a specific choice.

`observation_danger.sql` groups thinks by class, fight depth, model and horizon. It counts missing predictions, missing HP windows, censored windows, and unknown terminal ordering. Observed net loss is signed as HP before minus HP after. Gross damage and healing use separate denominators. Absolute prediction error requires an original estimate in HP, a complete window of the same length in engine ticks, and observed gross HP lost. A decision after the recorded fight outcome is excluded. On the terminal tick it is comparable only when retained frame order places it before or at the terminal frame.

In the historical pilot, both Fang arms, both kobold arms, and the original DL12 Mage fight have unknown decline and eligibility coverage. The Mage query returns one DL12 death with zero evaluable thinks and one fight without an evaluable think. The danger query finds five Mage thinks and zero comparable HP predictions. These counts describe the retained capture. The [original Mage annotation](reference-fights.md#gnome-mage-dl12-seed-495748224) links the attack choices and the death.
