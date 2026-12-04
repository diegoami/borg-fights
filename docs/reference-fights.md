# Reference encounters

All three annotations are retrospective. The cited state was visible before the decisive action. The recordings were open during annotation, so an outcome-blind prediction is unavailable. Model estimates in the notes are the Borg’s own estimates.

## Fang, Priest seed 515721089

Both arms are Half-Elf Priest births from the reviewed Zoo pilot, with the same core at 69f12883 and the same keys, per-key state and messages before the choice at 162,516. The receipt records the effective settings for each arm. At DL1/CL3, both saw Fang at (53,35) immediately adjacent to the Borg at (53,36) on the up stairs, with 18/18 HP and danger 12. The race note estimated six turns to kill at 4.569 incoming damage per turn. Its modeled 26 HP to defeat Fang and the tracking note’s 25 HP come from different fields. [Reviewed pilot receipt ledger](https://github.com/diegoami/borg-zoo/blob/2903f44c4a8486b4c7baabc15416044f1353864b/results/reborn-hopeless-fight-1678-69f12883-pilot/46678295938-1/cells.jsonl) · [Zoo review](https://github.com/diegoami/borg-zoo/issues/904#issuecomment-7316159751)

| Arm | Engine turn | Recorded action and reply |
| --- | ---: | --- |
| Shipped | 162,516 | Think 8356 chose borg_caution and queued the up-stair key. The engine entry message and next per-key depth confirm the stair escape to town during the same game tick. |
| Enabled | 162,516 | Think 8356 chose borg_caution. The optimistic race loss hook overrode the Recall forecast refusal. The engine consumed the last Word of Recall scroll, the air became charged, and Fang bit twice. |
| Enabled | 162,526 | Think 8357 queued the Phase Door read while Recall was pending. The scroll stack fell to eight and the grid changed from (53,36) to (55,28) at DL1. |
| Enabled | 162,566–162,686 | Six quaffs consumed two Cure Serious Wounds and four Cure Light Wounds potions. Inventory receipts and heal messages establish each use. Fang continued biting between quaffs, retreats and melee attacks. |
| Enabled | 162,706 | Think 8374 queued melee. A good hit and “You have slain Fang, Farmer Maggot’s Dog.” close the fight as a combat win. |
| Enabled | 162,780 | Recall pulled the Priest upward after the kill. The next per-key state shows town at 162,781. |

Both run receipts end alive at the 200,000-turn cap. Zoo’s 5,000-turn control survival report is a separate observation. The shipped fight ended in escape at 162,516. The trace lacks a general nested-rule field. The caution sub-branches above are grounded in the local notes. [Original raw shard](https://github.com/diegoami/borg-zoo/actions/runs/46678295938/artifacts/15505652870) · [Retained native shard](https://media.githubusercontent.com/media/diegoami/borg-fights/fff769c39d5372cfadbd738ea732dcd619f895ae/raw-4.2.6-reborn-rust-trackp-hopeless-69f12883-0.tgz) · [Stair branch](https://github.com/diegoami/Parametrized-Borg/blob/69f1288393571305be3bc66529956a30463ca151/borg-core/src/borg_caution.rs#L4537) · [Hopeless-fight branch](https://github.com/diegoami/Parametrized-Borg/blob/69f1288393571305be3bc66529956a30463ca151/borg-core/src/borg_hopeless.rs#L493-L576)

In each Priest cell, open trace-core.jsonl at line 8356. The shipped messages.log has the contact at line 42186 and the exit at 42199. The enabled log has the selected Recall at 42200 and use at 42201–42202, Phase Door at 42215–42217, the kill at 42420 and the subsequent Recall arrival at 42432.

## Kobold smoke case 4

The case name ends in 4. Its harness seed is **592754909**. The fixture starts a CL1 Kobold Mage on DL2 with two placed kobolds four grids away and birth_no_recall=true. The final PR head contains a later re-recording. The regression lives in the earlier ON reference at 98bb24fd, recorded from affected source 8540f96a. The older surviving reference was recorded from 3657cdb6. The build imports a same-source ON/OFF replay on 8540f96a, with original keys, messages and per-key state reproduced byte-for-byte in both arms. [Smoke suite](https://github.com/diegoami/Parametrized-Borg/blob/8540f96ad668c695ffa24bfa430736c9bb83bcef/harness/suites/smoke#L8-L13) · [Original ON recording](https://github.com/diegoami/Parametrized-Borg/tree/98bb24fd1bb112e192ff85f6d09392ff5620eba7/harness/reference/smoke-borg-rs/smoke-mage-overexert-4) · [Original OFF recording](https://github.com/diegoami/Parametrized-Borg/tree/dff963008cb0028dd4b772ca713b773d4242ccd1/harness/reference/smoke-borg-rs/smoke-mage-overexert-4) · [Same-source traces](https://media.githubusercontent.com/media/diegoami/borg-fights/fff769c39d5372cfadbd738ea732dcd619f895ae/smoke-8540f96-replays.tgz)

At turn 21 and 7/8 HP, the race estimated three turns to kill one kobold at 4.703 damage per turn. ON think 3 chose borg_caution and overrode the forecast refusal. The trace queued the read, the key log consumed rc, then engine messages separately reported “Nothing happens.” and the loss of the last scroll. The kobold hit at turn 27 and killed the Mage at 54. OFF think 3 chose borg_attack and ranked Magic Missile first. Missile casts at turns 21 and 31 ended the examined exchange with the first kobold’s death on turn 31. The second fixture kobold died at 481. The OFF run reached turn 6,001 alive at CL2. [Reported regression](https://github.com/diegoami/Parametrized-Borg/pull/1689) · [No-Recall effect in the affected build](https://github.com/diegoami/Parametrized-Borg/blob/8540f96ad668c695ffa24bfa430736c9bb83bcef/engine/angband/src/effect-handler-general.c#L1096-L1102)

Compare on/trace-core.jsonl and off/trace-core.jsonl at line 3. In on/messages.log, lines 70–73 show the branch, no-op effect, stock use and enemy hit. In off/messages.log, lines 65–75 and 90–96 show the actual alternatives. Reproduce the same-source pair from the affected reborn checkout using the pinned harness.

```sh
git checkout 8540f96ad668c695ffa24bfa430736c9bb83bcef
harness/build.sh
PBORG_SET=borg_param_hopeless_fight=1 harness/run.sh /tmp/kobold-on 592754909 10 1 6000 menu,start-depth=2,start-monsters=kobold:2:4
PBORG_SET=borg_param_hopeless_fight=0 harness/run.sh /tmp/kobold-off 592754909 10 1 6000 menu,start-depth=2,start-monsters=kobold:2:4
```

The retained replay used GCC 14.2.0 on x86-64 with right-to-left argument evaluation and rustc 1.100.1. Repeat with BORG_CORE_TRACE=off and new output directories to compare keys, messages, state, and outcome against the traced pair.

## Gnome Mage, DL12, seed 495748224

The fight row mage-1677-recording/t132454 is from the watched life on e1ce7490. The excerpt begins after contact. The staff’s last Teleportation charge is used on turn 2,709,229 and the last of 15 Phase Door scrolls on 2,710,032. The five Cure Light Wounds quaff notes in this tail are at 2,709,500, 2,709,529, 2,709,586, 2,709,695 and 2,709,907. Earlier excerpts record dropping stacks of 27 and 18 Phase Door scrolls in town. Those supply observations leave the availability and effect of earlier alternatives unknown. [Pinned original excerpts and seed verification](https://github.com/diegoami/borg-cemetery/tree/b4667f923715ca381cd4143892fb8581cdb07af4/incidents/2026-12-01-watch-gnome-mage-snaga-2710105) · [Investigation](https://github.com/diegoami/Parametrized-Borg/issues/1677)

| Turn | Think | HP / SP | Executed action and reply |
| ---: | ---: | --- | --- |
| 2,710,045 | 132454 | 47 / 1 | borg_leave_level chose restock via Word of Recall, citing zero teleports. The air charged, leaving six Recall scrolls. |
| 2,710,057 | 132455 | 48 / 1 | borg_attack ranked the Magic Missile spell first. The target screamed and fled, and the Borg took a hit. |
| 2,710,070 | 132456 | 40 / 0 | borg_attack fired a Wand of Magic Missile, reducing charges from five to four. Snagas hit the Mage repeatedly. |
| 2,710,082 | 132457 | 21 / 0 | borg_attack threw one Flask of oil and killed a snaga. Other snaga replies followed. |
| 2,710,095 | 132458 | 8 / 0 | With 12 nearby monsters and zero safe grids in the Borg note, the winning attack was the wand again, with raw utility 27 and adjusted utility 32. The 43-HP snaga cried out. The wand fell to three charges. |
| 2,710,105 | — | — | A snaga’s hit killed the Mage before the recorded Recall resolved. The final recorder frame and death map establish the death and final stock of 11 Cure Critical Wounds. |

Use decompressed final-decisions.jsonl.gz lines 62–66 and messages-excerpts.jsonl.gz lines 1831–1991. The source branch buy_time_for_recall is gated by caution_recall_wait_as_usual at this revision. The successful-root trace does not show why every earlier caution or heal check failed at each of the four attack turns. [Pinned caution source](https://github.com/diegoami/Parametrized-Borg/blob/e1ce74903424b381a5d49f08bb1416b036204fb7/borg-core/src/borg_caution.rs#L4884-L4892)

The fresh-memory continuation mage-1677-fresh-memory-reload loaded the living save at 2,706,814 and reached 2,710,106 alive. Its summary is a divergent reconstruction. Three additional run IDs, mage-1677-constructed-{a,b,c}-recorded-crowd-1, hold the seed-1 summaries from the deliberately placed orc crowd with fresh Borg memory and scratch variants. Those receipts do not have the watched fight’s prefix or decisions. [Fresh-memory receipt](https://github.com/diegoami/borg-cemetery/blob/b4667f923715ca381cd4143892fb8581cdb07af4/incidents/2026-12-01-watch-gnome-mage-snaga-2710105/checkpoint-reload-summary.json) · [Constructed trial receipts](https://github.com/diegoami/borg-cemetery/blob/c40ba70cf831ce1cb116c7b427dd269976844a1f/incidents/2026-12-01-watch-gnome-mage-snaga-2710105/counterfactual/results.jsonl)

## Observation coverage

These are retrospective annotations against the [fight observation contract](fight-observation-contract.md). Queued inputs, observed effects and resource changes can be followed through the existing rows. The historical captures leave full evaluated-check lists, decision-wide response eligibility, new command identifiers, and generation-scoped monster identifiers unknown.

| Case | What the retained evidence establishes | What remains unknown |
| --- | --- | --- |
| Fang | At think 8356 the two queues diverged. The shipped keys, depth change and entry message establish stairs and escape. The enabled keys, inventory and messages establish a Recall scroll spent with a pending effect, Phase Door and six cures later, and a kill before the later Recall arrival. | Both arms lack a complete account of declined checks, usable alternatives and the live candidate scores. The estimates in the notes lack a paired engine HP-loss window suitable for calibration. |
| Kobold | ON think 3 queued the Recall read. The `rc` key log, no-op message and loss of the scroll are separate observations. The recorded kobold hit followed, and the Mage died at turn 54. OFF selected Magic Missile and won the first exchange. | Command and queue origin IDs are absent. The two placed kobolds have no durable instance IDs in the retained contact records. The trace lacks the full list of declines, eligible responses and comparable HP predictions. |
| DL12 Mage | The original terminal excerpt records four attack checks that acted, pre-action HP of 48, 40, 21 and 8, and a snaga hit that killed the Mage. The death state has 11 Cure Critical Wounds. | The recording has no earlier check results or complete usability snapshot for those turns. It cannot establish whether a cure check ran, whether the potion was eligible at that point, or which predicate or priority decided the attack. The fresh-memory reload and constructed trials retain separate run IDs. |

Use `reference_turns.sql` and `reference_events.sql` for the source positions of these observations. The [new coverage queries](fight-observation-import.md#query-coverage) preserve the missing fields.
