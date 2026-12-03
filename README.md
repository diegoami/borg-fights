# borg-fights

A SQLite library of recorded Angband Borg fights. Follow a fight to the core decision, the queued keys, and the engine messages or state that establish the outcome.

## Build and query

From a clean checkout, with Python 3.11+ and SQLite 3.38+ with JSON functions:

```sh
python3 tools/build_db.py build/fights.sqlite --pilot
python3 tools/query_db.py build/fights.sqlite queries/fang.sql
```

The build downloads about 320 MiB of hash-pinned evidence into `build/evidence/` and needs about 2.5 GiB of temporary disk space. Reruns reuse verified downloads. Point `--cache` at a prepopulated directory to build offline. The [manifest](evidence/manifest.json) records the filename, original URL, retained URL, exact revision, SHA-256, size and coverage of every input.

The Fang query reports the initial action, observed supplies spent, fight outcome and later Recall arrival. Its source URLs, archive member paths and one-based line numbers locate the original decision and terminal message. For the entire reviewed timeline and the source of each observation:

```sh
python3 tools/query_db.py build/fights.sqlite queries/reference_turns.sql --case fang
python3 tools/query_db.py build/fights.sqlite queries/reference_events.sql --case fang
python3 tools/query_db.py build/fights.sqlite queries/coverage.sql
```

Use `kobold` or `mage` as `--case` for the other references. In an archive, open the exact member printed by the query. For a compressed standalone file or member, line numbers refer to the decompressed text. `run_sources` lists receipts, settings, state, keys and trace files with their hashes.

Run the original empty build with `python3 tools/build_db.py build/empty.sqlite`. To supply normalized evidence, use `--inputs DIRECTORY` with `run.jsonl`, `checkpoint.jsonl`, `fight.jsonl` and `decision.jsonl`. Use column names from the [schema](db/schema.sql) and serialized JSON strings for JSON-valued SQL fields. Omit unknown optional fields or set them to null. The importer validates a temporary database and replaces the target only on success.

## Evidence and coverage

- [Three reference encounters](docs/reference-fights.md) documents Fang, the kobold smoke regression, and the original DL12 Mage death.
- [Coverage and evidence mapping](docs/coverage.md) defines the ordinary encounter boundaries and documents evidence gaps.
- [Expanded ordinary-play index](docs/ordinary-cohort.md) gives class and depth coverage, the 360-start roster, and the evidence needed for the next tier.
- [Zoo #917 paired pilot](docs/zoo917.md) covers the shipped Recall-horde switch and its off twin from ordinary births and selected dungeon saves.
- [360-start Track P library](docs/ordinary-ladder.md) adds both ordinary continuation tiers and gives the full build and coverage queries.
- [Recall rule evaluation](docs/recall-rule-audit.md) audits decision coverage, compares paired outcomes, and links the worked examples to their source turns.
- [Fight observation contract](docs/fight-observation-contract.md) defines the records needed to explain declined responses and calibrate danger. The [sidecar importer and acceptance queries](docs/fight-observation-import.md) preserve missing observations on historical builds.
- [Five late-game saves](docs/checkpoints.md) records the native load and reconstruction checks.
- [Versioned SQLite and evidence assets](https://github.com/diegoami/borg-fights/releases/tag/fight-library-v0.1.0) links to the versioned Git LFS evidence snapshot. Zoo and Cemetery own the original records.

The [tasks](tasks/) track later cohort expansion, checkpoint capture, and rule evaluation.
