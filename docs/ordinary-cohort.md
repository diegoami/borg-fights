# Ordinary-play cohort coverage

The expanded ordinary index reuses the 18 complete shipped runs from Zoo #904 at 69f12883. It records **3,501 observed exchanges** across **2,825,281 sampled dungeon turns**. The build also retains the three existing reference cases and excludes their separate enabled, smoke and watched-life runs from the ordinary denominators. [Reviewed pilot](https://github.com/diegoami/borg-zoo/issues/904#issuecomment-7316159751)

| Starts | Planned | Complete at this pin | Partial | Missing at this pin |
| --- | ---: | ---: | ---: | ---: |
| 1–18 | 18 | 18 | 0 | 0 |
| 19–90 | 72 | 0 | 0 | 72 |
| 91–360 | 270 | 0 | 0 | 270 |

The [roster](../evidence/ordinary-roster.json) was generated with Zoo’s catalogue code and suite JSON at 6d9eed7. The `suites_sha256` field hashes `catalogue/suites.json`. The builder binds complete runs to one ordinal and validates the seed, assigned class, assigned race, and specimen pin. Selected saves, constructed trials, reloads and alternate arms cannot enter the roster join. [Suite ranges](https://github.com/diegoami/borg-zoo/blob/6d9eed720ea6c007f46b97117fd920d9a698c7b7/catalogue/suites.json#L979-L1062) · [Zoo birth assignment and seed generator](https://github.com/diegoami/borg-zoo/blob/6d9eed720ea6c007f46b97117fd920d9a698c7b7/zoo/catalogue.py#L53-L99)

## Encounter evidence

The opt-in ordinary index uses the published visit boundaries and 30-tick contact gap. It adds two types of evidence.

- An explicit stair-scum flight note can open an escape-only encounter when a same-turn, same-visit engine stair message is followed by a per-key depth change in the stated direction. The note establishes that a threat prompted flight. Participant identity remains unknown. Druid seed 701310502 at turn 4,466 is now escaped, with native message lines 2421–2423 cited by the row.
- The parser retains native attack, reply and kill message types that the text patterns missed, including monster spores, shrieks and grouped kills. For unclear or grouped identities it preserves the original message and records a null participant. It cannot infer individual combat wins from these identities. The old wild-dog-only win for Warrior seed 484985523 at turn 40,415 is now unresolved because the native shrieker reply is in the same exchange. [Native message index](https://github.com/diegoami/borg-reborn-rs/blob/69f1288393571305be3bc66529956a30463ca151/engine/angband/src/list-message.h)

| Historical shipped index | Wins | Escapes | Unresolved | Total |
| --- | ---: | ---: | ---: | ---: |
| Published v0.1.0 | 2,419 | 62 | 757 | 3,238 |
| Expanded ordinary index | 2,404 | 322 | 775 | 3,501 |

Both rows include the shipped Fang escape. Filtering the expanded build to `boundary = 'observed_exchange_v2'` gives 3,500 fights and 321 escapes.

The revised ordinary index has 615 fights without a uniquely aligned think. Stable encounter IDs use visit and first accepted native frame under the chosen policy, so a newly recognized first contact can change an ordinary ID. The five reviewed rows across the three reference cases retain their verified links. [Published encounter definition and scope](coverage.md)

The class/depth query aggregates elapsed time between adjacent state frames at the preceding depth. This reconciles to the Zoo receipts’ sample-based total and excludes terminal time after the last sampled frame. Each life is counted once in a class/depth row and can appear at multiple depths. The query also reports **8 fights on 5 lives** overlapping native charge-to-arrival pairs, with exact message spans available in a separate query. These are confirmed completed waits, a lower bound for fights with Recall pending. Total Recall-pending and horde fight counts are unknown at this pin. Exact counts require a per-command Recall remaining value and a consistent awake-monster count within the evaluated radius. An evaluated attack race or missing note cannot establish either predicate. [Native Recall start and cancel messages](https://github.com/diegoami/borg-reborn-rs/blob/69f1288393571305be3bc66529956a30463ca151/engine/angband/src/effect-handler-general.c#L1146-L1153) · [Native Recall arrival](https://github.com/diegoami/borg-reborn-rs/blob/69f1288393571305be3bc66529956a30463ca151/engine/angband/src/game-world.c#L718-L730) · [Zoo depth exposure](https://github.com/diegoami/borg-zoo/blob/6d9eed720ea6c007f46b97117fd920d9a698c7b7/zoo/returns.py#L20-L28)

## Build and inspect

The expanded index has its own output file and schema version. The default v0.1.0 build and the pinned checkpoint sampling policy remain reproducible. The expanded and Zoo #917 builders print counts by native type for unclassified engine messages in the dungeon frames scanned for encounters. This includes routine messages such as item pickups. The two engine message tables are byte-identical. Recheck the table and review the diagnostic counts when qualifying a new pin. [Historical engine table](https://github.com/diegoami/borg-reborn-rs/blob/69f1288393571305be3bc66529956a30463ca151/engine/angband/src/list-message.h) · [Zoo #917 engine table](https://github.com/diegoami/borg-reborn-rs/blob/122ca21134e124ae1c0e3cd4e91a6e0a775eb15b/engine/angband/src/list-message.h)

```sh
python3 tools/build_db.py build/fights-ordinary-v2.sqlite --pilot --ordinary-v2
python3 tools/query_db.py build/fights-ordinary-v2.sqlite queries/ordinary_tiers.sql
python3 tools/query_db.py build/fights-ordinary-v2.sqlite queries/ordinary_by_depth.sql
python3 tools/query_db.py build/fights-ordinary-v2.sqlite queries/ordinary_recall_waits.sql
python3 tools/query_db.py build/fights-ordinary-v2.sqlite queries/ordinary_missing.sql
```

## Evidence needed for the next tier

The pinned Zoo results tree contains 200k small and medium runs from older experiments. The 3ba17e2c small and medium workflows expose receipts and death artifacts without retained raw survivor streams. The f9c44b35 kill-flow experiment has raw small/medium shards under a different specimen and profiles. Those runs can support a separate historical cohort. Combining them with the 69f12883 pilot would confound the cohort with changes to the Borg. Cemetery’s pinned main inventory has individual death and selected-save records, with no matching complete ordinary small or medium cohort found. [Zoo results tree](https://github.com/diegoami/borg-zoo/tree/d25fe9b9a44be2bdc8df4cbd77bf7fe7d976ba1b/results) · [Older small workflow](https://github.com/diegoami/borg-zoo/actions/runs/44545692743) · [Older medium workflow](https://github.com/diegoami/borg-zoo/actions/runs/44573385667) · [Kill-flow workflow](https://github.com/diegoami/borg-zoo/actions/runs/44636325647) · [Cemetery inventory](https://github.com/diegoami/borg-cemetery/tree/212d6ee174c4aa3f056fa37e80eec27dc183591c)

Zoo #917 supersedes #904 for the shipped narrow Recall-horde rule. Its completed pilot uses 122ca211, which adds the native horde scoring tests after the requested 2cf31047 revision. The [paired pilot report](zoo917.md) documents the 18 qualified ordinary births, the five selected saves, and the reproducible companion database. The next 72 and 270 ordinary starts still need matching receipts, settings, keys, per-key state, messages and core traces at 122ca211. [Completed Zoo pilot](https://github.com/diegoami/borg-zoo/issues/917#issuecomment-7328904159) · [Supersession note](https://github.com/diegoami/borg-zoo/issues/904#issuecomment-7326576041)
