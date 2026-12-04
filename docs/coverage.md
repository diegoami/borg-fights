# Coverage and evidence mapping

The library indexes **3,242 fights across 22 runs with fight rows**. Twenty runs are ordinary gameplay and account for 3,240 fights. Two runs are synthetic smoke fixtures, each with a reviewed exchange. Six more run rows retain reload evidence without fight rows, including five selected saves and the divergent Mage reload. Three constructed Mage rows retain summary receipts only.

| Source | Starts or runs with fights | Fight rows |
| --- | ---: | ---: |
| Reviewed pilot, shipped | 18 of 18 starts | 3,238 |
| Reviewed pilot, enabled Fang reference | 1 run paired with a shipped start | 1 |
| Watched Mage, terminal excerpt | 1 run | 1 |
| Same-build kobold smoke | 2 runs from one synthetic fixture | 2 |

The shipped index covers 2,825,281 sampled dungeon turns from the Zoo receipts, 293,152 core thinks and 749,639 message rows from the native files. The 3,238 shipped fights comprise 2,419 wins under the observed-exchange definition, 62 escapes and 757 unresolved exchanges. Of these, 525 have message evidence but no unambiguous linked think. The cohort includes all 18 shipped births and therefore also the starts where the experimental rule never fired. The versioned evidence store preserves the original 54-cell archives and the immutable result ledger. Enabled runs contribute one full-setting Fang fight row. [Per-start query](../queries/coverage.sql) · [Pinned result ledger](https://github.com/diegoami/borg-zoo/blob/2903f44c4a8486b4c7baabc15416044f1353864b/results/reborn-hopeless-fight-1678-69f12883-pilot/46678295938-1/cells.jsonl) · [Original workflow](https://github.com/diegoami/borg-zoo/actions/runs/46678295938)

## Encounter boundaries

The automated index scopes an exchange to one dungeon visit using changes in the depth sampled by the per-key engine state. A targeted Borg combat note, a selected attack note, an engine combat hit, miss, hostile reply or kill starts or extends the exchange. Detection of a monster alone is outside this definition. Contact less than or equal to 30 game ticks apart in the same visit belongs to one exchange. A longer quiet gap or a new visit permits recontact under a new ID. Monster indices can be reused and continuous instance identity is unavailable. The ID uses the run/arm, visit ordinal and first message’s native key frame. Reviewed rows use the first linked think when known. The Fang shipped window replaces the automatic window at its reviewed first contact.

The native cutoff deliberately bounds what the logs can show. A terminal kill of the only named participant closes an exchange as won. A prior kill with later hostility or an exchange with multiple or unidentified participants leaves the outcome open unless an observed level exit or death closes it. Several individuals of one race can share a name, and a kill alone cannot prove that the level or an unseen horde was cleared. A level exit is classified as escape when its engine message and next per-key depth agree while the exchange is still active. For a candidate exit with missing or conflicting next-depth evidence, the importer logs the message source, line, turn and frame for audit. Level exits outside an active exchange remain in the native message log. Quiet gaps, evidence cutoffs, unknown departures and unresolved overlaps are censored as unresolved. A same-level Phase Door is an action, with the exchange outcome evaluated separately. The Mage excerpt is left-censored at the reviewed Recall decision. Fang’s later Recall arrival is retained alongside the earlier kill.

## Decision and engine evidence

| Question | Field and source |
| --- | --- |
| What did the Borg observe before it chose? | Reviewed pre-choice notes populate pre_action_state. Core HP, SP, danger and goals populate trace_state under the trace contract’s post-decision, pre-key boundary. |
| Which branch took the turn? | The native root check and code location are stored separately from any reviewed branch grounded in a Borg note. A missing nested note leaves the branch unknown. |
| Which attack won and why? | The complete available rankings include candidate order, eligibility, raw utility, adjusted utility and incumbent changes. A winner is the selected candidate of the last recorded ranking invocation. An earlier invocation can have its own winner. Historical schema 1 lacks rankings. |
| What input did it queue? | queued_keys holds native numeric keycodes. Review the keys and state sources using the key frame range when a queue can be aligned. Menu prompts and repeated engine turns can prevent a unique alignment. |
| What happened after the queue? | Engine messages and per-key state are observations in event. Recognized ordinary actions and replies join a decision only when their frames are within a unique consumed-queue span. A Borg note records its own assertion, which can differ from engine effect. |
| How is the action displayed? | In reviewed rows, executed_action is a human action label from the annotation. In ordinary indexed rows, it contains the linked engine action or kill message text. Use event for individual observations and queued_keys for the planned input. |
| What did it spend? | Positive deltas in resource_change describe individually supported costs for reviewed decisions. An empty object represents observed no consumable use for the shipped stair step. NULL represents unknown or unmeasured cost. |
| How can I follow a row? | Use decision_sources or event_sources for immutable original and retained URLs, archive member, file SHA-256 and one-based source line. Run sources include the receipt, applied settings and validation streams. |

The trace’s decision schema and limits are pinned at the pilot and watch revisions. The same-source kobold smoke passed trace-on/off comparison for both settings. The watched Mage lacks the original whole-life trace and a recording from before first contact. The reviewed pilot’s three raw shards were all recovered and checked against the pinned ledger. The original source archives and hashes remain available in the versioned evidence store. [Pilot trace contract](https://github.com/diegoami/Parametrized-Borg/blob/69f1288393571305be3bc66529956a30463ca151/docs/CORE-TRACE.md#L10-L47) · [Mage trace contract](https://github.com/diegoami/Parametrized-Borg/blob/e1ce74903424b381a5d49f08bb1416b036204fb7/docs/CORE-TRACE.md#L10-L47) · [Review cases](reference-fights.md)

## Missing observations

- The Mage trace records which priority check succeeded. It lacks the ordered results of earlier caution checks and the precise healing predicate result. To explain why an available cure lost the turn, record each evaluated or skipped priority hook, the outcome/reason, actual Recall countdown, relevant inventory and the modeled reply versus eligible heal at the time of the check. Capture values from the original invocation.
- A trace winner or an attempted read does not bind to a unique engine command, especially when several actions share a game tick. An engine command receipt with originating think and queue sequence, executed command, failed/no-op reason, inventory and charge deltas, and reply event IDs would explain precisely what a Borg action cost. A per-visit instance identifier and observed contact transitions would distinguish overlapping monsters, same-species recontact and true clear.
- The 360-start ordinary audit counts observed fires and paired command changes. Exact eligibility and hook reach need the original Recall timers, caller danger, perceived awake count, best damaging group hits and hook disposition. The proposed fight observation contract specifies those decision-time fields and parity checks. [Recall audit](recall-rule-audit.md) · [Fight observation contract](fight-observation-contract.md)

## Build checks and release packaging

Run the failed-import regression and package a successful pilot build from the repository root.

```sh
python3 -m unittest discover -s tests
python3 tools/pack_release.py build/fights.sqlite build/evidence build/release
(cd build/release && sha256sum -c SHA256SUMS)
```

The regression first imports a populated database, then rejects a decision whose fight is missing. It confirms the previous file is byte-identical and still serves the original row. Native imports additionally check the input lengths and hashes, counts and pins from the Zoo ledger, trace ordering, outcome evidence, the reviewed prefix and local replay parity. The evidence snapshot includes the compressed database, source manifest, checksum list and the large retained artifacts. The production database and source manifest are versioned together.

Compare table and view contents when verifying a rebuild on another SQLite version. SHA256SUMS verifies the published files. SQLite may lay out a logically identical database differently.
