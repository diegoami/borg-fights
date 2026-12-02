# 360-start Track P fight library

Retrospective analysis of the shipped Recall-horde switch at Track P `122ca21134e124ae1c0e3cd4e91a6e0a775eb15b`. The three disjoint roster ranges are 1–18 from Zoo #917, 19–90 from #922, and 91–360 from #923. Each seed has one shipped birth and one paired off run with the same assigned race and class. The five selected dungeon saves stay in their own cohort. [Pilot results](https://github.com/diegoami/borg-zoo/issues/917#issuecomment-7328904159) · [Small tier](https://github.com/diegoami/borg-zoo/actions/runs/46851032963) · [Medium tier](https://github.com/diegoami/borg-zoo/actions/runs/46853216686)

## Build and inspect

```sh
python3 tools/build_db.py build/fights-zoo917-ladder.sqlite --zoo-917-ladder
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/zoo917_ladder.sql
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/ordinary_tiers.sql
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/ordinary_by_depth.sql
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/ordinary_missing.sql
```

The [pilot manifest](../evidence/zoo-917.json) and [continuation manifest](../evidence/zoos-922-923.json) pin the ledgers and original Actions archives by SHA-256. The build downloads about 3.7 GB and verifies the hashes of all indexed archive members against the receipts. Use `--cache DIRECTORY` for a prepopulated evidence cache. The importer stages one continuation shard at a time and publishes the SQLite database only after validation.

In ladder mode, `--manifest PATH` selects the continuation manifest for Zoo #922 and #923. The ladder always reads Zoo #917 and its selected-save inputs from the versioned pilot manifest so every ladder build starts with the same qualified baseline. In standalone `--zoo-917` mode, `--manifest PATH` selects the pilot inputs.

The continuation tiers use the same source, engine and effective profiles as the pilot. Their single binary has SHA-256 `bfb64cbf131d58cbd3bc4dfc517f3b01fc1bb55c31dfdbe167df81e09fdf5ff5`. Zoo replayed both sanity births in both arms on that binary and matched the pilot key hashes. The importer verifies each tier’s expected binary and all four play-stream hashes within each pair. The database preserves each arm’s source paths. [Zoo gate and replay check](https://github.com/diegoami/borg-zoo/issues/923#issuecomment-7341290374) · [Retained continuation evidence](https://github.com/diegoami/borg-fights/tree/f37b9d47a66f15b5d407a36f0e0da8d72cfebe76)

## Ordinary coverage

| Shipped tier | Starts | Sampled dungeon turns | Fights | Wins | Escapes | Fatal fights | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pilot, 1–18 | 18 | 2,877,697 | 3,410 | 2,292 | 327 | 0 | 791 |
| Small, 19–90 | 72 | 11,673,494 | 14,450 | 10,515 | 1,236 | 0 | 2,699 |
| Medium, 91–360 | 270 | 43,633,420 | 53,057 | 38,293 | 4,331 | 2 | 10,431 |
| All | **360** | **58,184,611** | **70,917** | **51,100** | **5,894** | **2** | **13,921** |

Coverage is complete for all 360 births in both arms. The database has 730 real runs and 144,500 fight rows, including both arms of the five selected saves. Three ordinary starts ended in death in each arm. The engine summaries attribute the deaths to a scout, poison and a cave spider. The encounter index associates two deaths with an active exchange. It records the poison death at the run level.

`zoo917_ladder.sql` uses the shipped roster so each ordinary birth contributes once. `zoo917_summary.sql` and `zoo917_pairs.sql` include both arms. `ordinary_by_depth.sql` reports lives, sampled dungeon turns and outcomes by class and depth. Its Recall column counts fights with an observed charge-to-arrival overlap. A retained death trace counts as complete coverage through its observed death turn.

## Follow an outcome to its source

```sh
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/fight_timeline.sql \
  --fight zoo-917-birth-ship-653981117/v654/k8532
```

At turn 86,634 the Hobbit Paladin queued `[43,52]` under `borg_attack` at `trace-core.jsonl` line 4485. The engine reported “You hit the scout” at `messages.log` line 30884. At turn 86,635 the scout hit twice and `You die.` appears at line 30887. The native summary attributes the death to a scout. The query keeps the queued decision and engine messages on separate rows and returns the archive member and original line for each. [Original workflow artifact](https://github.com/diegoami/borg-zoo/actions/runs/46853216686/artifacts/15591047158) · [Retained native archive](https://media.githubusercontent.com/media/diegoami/borg-fights/f37b9d47a66f15b5d407a36f0e0da8d72cfebe76/15591047158.zip)

A key frame can contain messages from several engine turns. When distinct episodes start on one frame, each additional fight ID includes `/m` followed by its first native message line. For shipped seed 330731517, a floating eye gazed at the Borg on turn 190686 and a wild dog missed on turn 190720. Both messages use frame 33333. The second episode starts at line 41784 and carries suffix `/m41784`. An aligned think belongs only to its earliest eligible fight. [Original workflow artifact](https://github.com/diegoami/borg-zoo/actions/runs/46853216686/artifacts/15590158098)

## Rule evidence and uncertainty

All 360 ordinary pairs have identical key, state, message and core trace hashes. The shipped ordinary arm has zero observed horde fires, 415 observed Recall starts, 388 town arrivals, 1,119 observed cure potions and 38 Phase Door scrolls. A completed Recall countdown overlaps 136 fights on 97 shipped lives. The off arm has the same observed totals and the same three deaths.

Under an independent, common-probability model, zero observed activations on 360 lives gives a one-sided 95% upper bound of **0.83% per life**. The bound applies to observed activation in this 200,000-turn design. The number of qualifying conditions and hook visits remains unknown. A predicate census needs a pre-decision snapshot of both Recall countdowns, the count of perceived awake monsters within three grids, the best available group attack’s hits on those monsters, the rank-winning attack, and the hook disposition. These inputs let the evaluation distinguish an earlier caution action, a reached hook, and a changed command. [Rule evaluation issue](https://github.com/diegoami/borg-fights/issues/6)
