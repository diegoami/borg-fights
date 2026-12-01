# borg-fights

A searchable library of Angband Borg fights. Each record links a recorded decision to the action the game executed and to the outcome of the encounter. Track the work in [tasks](tasks/).

## Build the database

The schema and the Python builder live in this repository. Python 3 and SQLite with JSON functions are required. From the repository root, create an empty database with:

```sh
mkdir -p build
python3 tools/build_db.py build/fights.sqlite
```

To import normalized evidence, supply a directory containing four UTF-8 JSON Lines files: `run.jsonl`, `checkpoint.jsonl`, `fight.jsonl`, and `decision.jsonl`. An empty file means zero observations for that table. Each line is a JSON object with column names from [the schema](db/schema.sql). Omit unavailable optional fields or set them to null. JSON-valued SQL text columns take serialized JSON strings. A successful build replaces the output file. On import failure an existing output is preserved.

```sh
python3 tools/build_db.py build/fights.sqlite --inputs normalized/
```

The [native import task](tasks/03-ingest.md) covers converting zoo receipts, messages and core traces to this format and publishing the first populated release.

## Evidence and storage

- **Runs** identify the specimen, settings, arm, receipt, starting seed or save, and completeness. Use complete ordinary births for frequency estimates. Keep selected saves, constructed cases and smoke runs separately identifiable.
- **Fights** use an ID derived from run/arm, level visit and first-contact think. An escape records its method. Preserve unresolved encounters and link to original turns.
- **Decisions** distinguish pre-action observations, winning branch, queued input, executed action and reply. A missing field is unknown. A control on the same seed can face a different encounter after divergence.
- **Checkpoints** identify a pre-contact native save and, where available, a matching Borg state. Record whether unchanged play reproduces the original decisions and engine outcomes. A fresh-memory reload is a reconstruction unless a reference comparison establishes parity for a stated window.

Zoo owns execution receipts. Cemetery owns its death investigations. Planned releases here distribute the derived SQLite database, checksum manifests and retained evidence. Share immutable references to existing saves; replay from copies. Raw saves and generated databases belong in evidence storage or release assets.

[Originating investigation](https://github.com/diegoami/borg-reborn-rs/issues/1678#issuecomment-7320388422) · [Zoo pilot and late-game follow-up](https://github.com/diegoami/borg-zoo/issues/904)
