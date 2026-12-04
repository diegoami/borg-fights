# Recall-horde rule evaluation

Retrospective audit of unchanged shipped decisions at `122ca21134e124ae1c0e3cd4e91a6e0a775eb15b`. The narrow rule needs a Borg Recall countdown, DL2 or deeper, at least seven perceived awake monsters within three grids, and fewer than two of those monsters damaged by the best available group attack. The caller first checks `pos_danger` against avoidance times `caution_recall_danger_multiplier`. An earlier action can exit caution before that comparison, and `recall_restricts` can short-circuit the narrow hook. A successful `horde_wait` emits a note before `buy_time_for_recall` decides whether it has an action. [Pinned caller](https://github.com/diegoami/Parametrized-Borg/blob/122ca21134e124ae1c0e3cd4e91a6e0a775eb15b/borg-core/src/borg_caution.rs#L4858-L4910) · [Pinned predicate](https://github.com/diegoami/Parametrized-Borg/blob/122ca21134e124ae1c0e3cd4e91a6e0a775eb15b/borg-core/src/borg_caution.rs#L5394-L5453)

## Ordinary decisions and paired outcomes

```sh
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/recall_rule_audit.sql
python3 tools/recall_pair_report.py ordinary build/fights-zoo917-ladder.sqlite
```

| Observed scope | Count |
| --- | ---: |
| Independent shipped births | 360 |
| Sampled dungeon turns | 58,184,611 |
| Full native core trace rows | 5,736,760 |
| Fight-linked decisions | 87,154 |
| Fight-linked decisions through their outcome, on 52,478 fights | 80,424 |
| Evaluated decisions with the predicate false by depth | 76,598 |
| Evaluated decisions with unknown predicate | 3,826 |
| Evaluated decisions strictly inside an observed completed Recall wait | 166 |
| Unknown predicate inside those waits | 29 |
| Observed successful hook checks | 0 |
| Lives with a first observed fire per 1,000 sampled dungeon turns | 0 |
| Paired lives with a changed recorded command | 0 |
| Observed affected fights | 0 |

The scope uses each aligned decision once and stops at the engine-confirmed terminal turn and frame when a fight has one. The 5,649,606 core rows outside the fight decision index have no predicate classification here. Depth comes from the core trace aligned to the recorded key stream. A completed engine Recall interval contributes bounds from its charge and arrival messages. It leaves the Borg’s internal timer, perceived awake count, available group hits, and earlier exits unknown. Exact predicate-true and hook-reached totals are `NULL`. [Trace fields at decision finish](https://github.com/diegoami/Parametrized-Borg/blob/122ca21134e124ae1c0e3cd4e91a6e0a775eb15b/borg-core/src/core_trace.rs#L350-L401)

All 360 ordinary pairs match binary and all four retained play-stream hashes. The off arm is the control for the narrow switch. Both arms had three deaths, 1,119 observed cures, 38 Phase Door scrolls, 13,384,519 sampled town turns, and maxima of CL12 and sampled DL9. The paired run report gives zero new deaths and zero rescues. `--seed 653981117` returns both complete receipts for the scout death at turn 86635, including each arm’s CL4, deepest sampled DL2, three cures, one Phase Door scroll, and 26,348 sampled town turns. A seed-specific report verifies only the ledgers referenced by its pair. [Ordinary cohort and source ledger](ordinary-ladder.md)

The ordinary cohort has two arms at this pin. Zoo #358 tested the global #603 setting on earlier builds. The orc-pack world used the same narrow switch on selected saves and reported zero fires across 27 countdowns per arm. Its detection scans measure sightings, and the hook needs perceived awake monsters in the current radius at the decision boundary. [Earlier #603 comparison](https://github.com/diegoami/borg-zoo/issues/358) · [Orc-pack world results](https://github.com/diegoami/borg-zoo/issues/917#issuecomment-7329910875)

### Check a decision and a matched win

```sh
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/recall_rule_decisions.sql \
  --fight zoo-917-birth-ship-484985523/v1004/k29580
python3 tools/query_db.py build/fights-zoo917-ladder.sqlite queries/recall_matched_win.sql \
  --fight zoo-917-birth-ship-484985523/v434/k3023
```

- At DL3, think 17871 on turn 160645 took `borg_caution` between the engine charge at turn 160635 and arrival at 160790. The trace records queued keys `[82,53,48,48,156]`. Eligibility and hook reach are unknown. The original decision is at `trace-core.jsonl` line 17871 and the Recall bounds are at `messages.log` lines 40999 and 41052. [Retained native archive](https://media.githubusercontent.com/media/diegoami/borg-fights/957d684866db565795aad8c1f997ccab981d79c6/15550078571.zip)
- At DL1, think 1155 on turn 2705 selected `BF_THRUST` and queued `[43,50]`. Depth rules out the narrow horde predicate. Both arms have the same complete stream hashes and fight start. The off arm records “You have slain the rock lizard.” at `messages.log` line 9369, establishing a matched control combat win. [Original matched-win artifact](https://github.com/diegoami/borg-zoo/actions/runs/46765576126/artifacts/15550078571)

### Fang and censoring

```sh
python3 tools/build_db.py build/fights.sqlite --pilot
python3 tools/query_db.py build/fights.sqlite queries/fang_pair.sql
python3 tools/query_db.py build/fights.sqlite queries/fang.sql
```

This reference comes from the earlier hopeless-fight experiment. The importer verified equal keys, per-key state and messages before turn 162516. The original control ascended the stairs at that turn and lived to the 200,000-turn cap. Its combat comparison ends at the stairs. The enabled arm read Recall, used one Phase Door, drank six cures and killed Fang 190 turns after the split. Recall arrived 264 turns after the split. Both choices are at trace line 8356. The control escape and enabled kill are at message lines 42199 and 42420 in their respective streams. [Fang source and resources](reference-fights.md#fang-priest-seed-515721089)

## Constructed three-arm Mage comparison

```sh
python3 tools/recall_pair_report.py constructed
python3 tools/recall_pair_report.py constructed --seed 1
```

Cemetery paired 50 scenario seeds on build `39140540782e7bbf3b81e9ce88b399765109f4ac` with the scenario frontend hook. The scenario loads the living DL12 save, then sets HP, Recall, gear, position and the orc crowd and starts with fresh Borg memory. Its runner specifies the shipped defaults, narrow switch on, and global `caution_recall_wait_as_usual=0` arms. The reporter verifies file hashes and exact arm/seed coverage, and returns reported endpoints and one-based receipt lines. [Scenario and setup](https://github.com/diegoami/borg-cemetery/blob/7cc27a3d33ff9545fc0a41cf546d779a5be6b33e/incidents/2026-12-01-watch-gnome-mage-snaga-2710105/ANALYSIS.md#L630-L657) · [Arm and receipt collection script](https://github.com/diegoami/borg-cemetery/blob/7cc27a3d33ff9545fc0a41cf546d779a5be6b33e/incidents/2026-12-01-watch-gnome-mage-snaga-2710105/counterfactual/five.sh#L7-L29)

| Scenario arm | Deaths / runs | Town at end | Reported quaff notes | Rescues to town vs shipped |
| --- | ---: | ---: | ---: | ---: |
| Shipped defaults | 50 / 50 | 0 | 0 | |
| Narrow horde wait | 1 / 50 | 49 | 577 | 49 |
| Global #603 override | 1 / 50 | 49 | 582 | 49 |

The reviewed narrow rerun overlays the three changed core files from `8d6431931ea7e6c6672777e08d0a6e8fe231a719` on the same base. Its separate receipt has 1 death, 49 town endpoints and 582 quaff notes. In scenario seed 1 the shipped run died at 2706847. Narrow and global both report Recall at 2706990 and nine quaff notes. The public report describes 11–14 awake monsters and a best group hit count of one for that firing example. The pinned ledgers provide reported `# Quaffing` note counts. Verified inventory consumption, first decision divergence, town duration, and maxima for CL/DL remain unknown for the constructed pairs. [Pinned receipt manifest](../evidence/recall-constructed.json) · [Reviewed rerun and firing observation](https://github.com/diegoami/borg-cemetery/blob/7cc27a3d33ff9545fc0a41cf546d779a5be6b33e/incidents/2026-12-01-watch-gnome-mage-snaga-2710105/ANALYSIS.md#L647-L657)

## Fields needed at the decision boundary

| Field to retain | Decision it explains |
| --- | --- |
| `player->word_recall` and `st.borg.goal.recalling` before the decision, with think ID, turn, and `BI_CDEPTH` | Whether the engine has a countdown and whether the Borg knows one is pending on DL2 or deeper |
| `pos_danger`, `st.borg.avoidance`, effective `caution_recall_danger_multiplier`, `recall_restricts`, and the earliest action that took the turn | Whether the caller reaches `horde_wait`, short-circuits it, or exits through earlier caution |
| The eligible perceived awake count and the maximum damaging hit count on those horde members (`est_horde_hits`) across all available candidates | Whether the actual count and group-hit gates pass. The recorded rank-winning attack is a separate observation |
| Hook disposition, `buy_time_for_recall` return path, queued keys and correlated native outcome and inventory lines | Whether a checked condition becomes a chosen action and what the engine executes or spends |

The trace’s `danger` is computed at decision finish. Its attack rank lists utility and eligibility for recorded candidates. The hook tests the locally supplied `pos_danger` and the maximum actual horde hits over available candidates, including candidates that lose the rank comparison. The existing outputs cannot substitute for either field. [Trace ranking fields](https://github.com/diegoami/Parametrized-Borg/blob/122ca21134e124ae1c0e3cd4e91a6e0a775eb15b/borg-core/src/core_trace.rs#L76-L99) · [Group-hit check](https://github.com/diegoami/Parametrized-Borg/blob/122ca21134e124ae1c0e3cd4e91a6e0a775eb15b/borg-core/src/borg_caution.rs#L5414-L5449) · [Rule evaluation issue](https://github.com/diegoami/borg-fights/issues/6)
