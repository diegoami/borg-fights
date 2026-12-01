# Five selected late-game saves

All five original native saves are available for viewing or loading. Zoo’s shipped and enabled receipts used integrated Track P 9f319641a3a65dd09c625206d629c5814b7e5ab1 with upstream engine c14fa18b0c94c29904ce834f243a5d2af1152935. The harness kept saved engine RNG with exact, menu and keep-load-rng flags. The run-specific config and resolved settings are retained inside each archive. The arm overrides were shipped hopeless_fight=0, full hopeless_fight=1, and race-only hopeless_fight=1 with hopeless_min_attackers=100. In the shipped and full arms the minimum was 3. [Pinned cohort and save hashes](https://github.com/diegoami/borg-zoo/blob/a1bc5e57855a278e0681fc7eed3f20be1f99ffab/scenario-inputs/hopeless-904-advanced/cohort.json) · [Zoo workflow](https://github.com/diegoami/borg-zoo/actions/runs/46688455476)

| Save ID | Opening state | Local and Zoo reconstruction match through | Status against the original life |
| --- | --- | --- | --- |
| druid24 | CL24 DL12 at 2,500,000 | Before 2,501,000, 35 core rows | Viewable, reconstructed |
| dunadan-mage26-dungeon | CL26 DL19 at 4,664,218 | Before 4,665,218, 110 core rows | Viewable, reconstructed |
| warrior27 | CL27 DL20 at 2,500,006 | Before 2,501,006, 81 core rows | Viewable, reconstructed |
| rogue24 | CL24 DL9 at 2,500,006 | Before 2,501,006, 57 core rows | Viewable, reconstructed |
| mage37-dungeon | CL37 DL1 at 10,815,143 | Before 10,816,143, 151 core rows | Viewable, reconstructed |

Each local check loaded a working copy on the integrated revision and compared keys, per-key state, messages, and core decisions byte for byte with the hosted shipped reconstruction over the first 1,000 game ticks. The verification horizon is exclusive. The matches verify repeatability of a reconstruction. Each reload begins with fresh Borg memory, and parity with the original life remains unverified. The starting RNG is embedded in the original save. The hosted terminal RNG in summary.json is sampled at the end of the run. The untouched saves are the top-level archive members. The run’s save/input.save is a working file and can change. [Local prefixes](https://media.githubusercontent.com/media/diegoami/borg-fights/fff769c39d5372cfadbd738ea732dcd619f895ae/advanced-9f319641-local-prefixes.tgz) · [Retained Zoo shard 0](https://media.githubusercontent.com/media/diegoami/borg-fights/fff769c39d5372cfadbd738ea732dcd619f895ae/hopeless-904-advanced-0.zip) · [Retained Zoo shard 1](https://media.githubusercontent.com/media/diegoami/borg-fights/fff769c39d5372cfadbd738ea732dcd619f895ae/hopeless-904-advanced-1.zip)

The checkpoint rows contain the original Cemetery URL and full save hash, the release member, recorded turn, RNG policy and parity reference. Think 0 identifies a load before the reconstruction’s first core think. Query them with:

```sh
python3 tools/query_db.py build/fights.sqlite queries/checkpoints.sql
```

These five selected starts have zero ordinary frequency weight. The next checkpoint task needs a pre-contact native save with associated serialized Borg memory or a deterministic prefix, plus the original trace window through the decisive action. The prior Mage reload is separately recorded as diverged. [Checkpoint capture task](../tasks/04-checkpoints.md)
