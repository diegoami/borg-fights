# Rolling pre-contact checkpoint pilot

Nine local starts ran with capture on and off on the same pinned build. All nine pairs matched in consumed keys, per-key engine state, engine and Borg messages, core decisions, and resolved settings. Their terminal summaries matched after omitting wall time. The retained root input and both complete streams establish a deterministic continuation from that root through each reviewed encounter. The later selected-save runs start from fresh Borg memory at their historical root saves. The prefix establishes parity with those new pilot runs. [Evidence tree](https://github.com/diegoami/borg-fights/tree/3d3bc30c011166856222b38bb5040fa5f189ae70) · [Manifest](../evidence/checkpoint-pilot.json)

## Prespecified sampling

The [primary plan](../evidence/checkpoint-plan.json) fixed three ordinary births and three later selected saves. For each run and each of the win and escape strata, select the first resolved exchange with a corroborated same-visit checkpoint. The checkpoint must precede the first ordinary exchange message in both game turn and key position and be at most 300 engine ticks earlier. Choose the most recent eligible snapshot. The eight empty strata from this plan remain visible in primary/audit.json. All three primary birth runs used the Human race and the documented ordinary exchange classifier. The selected-save strata are independent of ordinary-play frequency estimates. [Primary plan commit](https://github.com/diegoami/borg-fights/commit/2c70d95)

The primary plan yielded four wins and no eligible escapes. The [supplemental plan](../evidence/checkpoint-escape-plan.json) fixed three additional ordinary births before running them and allowed checkpoints from an earlier visit. The longer deterministic prefix covers intervening level transitions. Two escapes qualified. The Priest cell had no eligible escape under the supplemental rule. Several primary fights began at or near level entry. The 100-tick cadence and the same-visit requirement left no usable checkpoint for those windows. The ordinary contact boundary is the first tactical exchange message. A target can have been perceived before the exchange, as in the Rogue case. [Supplement plan commit](https://github.com/diegoami/borg-fights/commit/c78f155) · [Exchange definition](coverage.md#encounter-boundaries)

| Case | Contact depth | Snapshot turn | Exchange starts | Decisive turn | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Ordinary Warrior | 1 | 6,508 | 6,569 | 6,569 | Floating eye killed |
| Selected CL24 Druid | 15 | 2,504,304 | 2,504,374 | 2,504,374 | Zombified kobold killed |
| Selected Rogue | 9 | 2,500,101 | 2,500,141 | 2,500,151 | Skeleton orc killed |
| Selected CL27 Warrior | 20 | 2,500,106 | 2,500,146 | 2,500,146 | Mirkwood spider killed |
| Ordinary Druid | 1 | 14,805 | 14,896 | 14,906 | Escaped Fang via stairs |
| Ordinary Paladin | 1 | 9,005 | 9,075 | 9,095 | Escaped via stairs |

Both escape checkpoints were on DL1 during earlier visits. The visit ordinal comes from consecutive depth changes in the per-key state. Sample records include the native checkpoint receipt, retained save SHA-256, source frame and line for contact and outcome, the core decisions at contact, and the decisive think when the consumed keys align unambiguously. Rare-case selection was outside both plans.

## A later fight reproduced

At CL24 and DL15 the Druid’s snapshot was captured at turn **2,504,304** after 444 native keys. In both runs the Borg first registered this zombified kobold at **2,504,374**. Its core chose Earth Rising at think **235**. The engine reflected a net five-SP decrease, awarded XP and logged the kill. The capture-off run from the same hashed starting save replayed the path, contact, decision, consumed keys and engine result through the kill, and matched to the planned stop at 2,508,000. The raw comparison includes the targeting prompt key. The conservative automatic key matcher therefore leaves the decisive alignment empty in the sample report. The single co-observed core think, scoped key sequence and native result are retained for review. [Full capture evidence](https://media.githubusercontent.com/media/diegoami/borg-fights/3d3bc30c011166856222b38bb5040fa5f189ae70/checkpoint-prefix-pilot-9f31964.tgz)

In primary/druid24/{on,off}, open trace-core.jsonl line 235, messages.log lines 426–432, keys.log lines 453–463 and state.log lines 453 and 464. The on arm contains checkpoint-000027-t0002504304.save. The plan pins the original root save at turn 2,500,000, when the Druid was on DL12.

A separate native reload probe used the retained CL27 Warrior snapshot at **2,500,106** with the saved RNG. The live continuation’s first check was borg_flow_old. The reloaded Borg’s first check was borg_flow_dark, with the same queued key. Both then threw oil and killed the spider at 2,500,146. The consumed key streams first differ in game turn at the log position with original turn 2,500,216 and reload turn 2,500,206. The comparison is exclusive of 2,500,246. This direct reload is classified **diverged**. It supports viewing and reconstructing the engine state. The original decision path is verified by replaying the root prefix. [Native save boundary](https://github.com/diegoami/Parametrized-Borg/blob/9f319641a3a65dd09c625206d629c5814b7e5ab1/engine/frontend/main-borgh.c#L654-L657) · [Native reload audit and streams](https://media.githubusercontent.com/media/diegoami/borg-fights/3d3bc30c011166856222b38bb5040fa5f189ae70/checkpoint-prefix-pilot-9f31964.tgz)

## Storage and a bounded Zoo rollout

The nine capture-on runs wrote **902** native snapshots at a requested cadence of 100 game ticks. Long command intervals can skip cadence boundaries. The native save payload was **49,557,252 bytes**, with **190,565 bytes** of native indexes and **384,681 bytes** of supervisor inventories. The six selected saves occupy **434,208 bytes**. The **15,268,643-byte** compressed evidence archive retains those saves, the root saves, the full original capture inventory, both arms’ streams and receipts, and the native reload probe. Sample selection and retention took place after the runs finished.

Zoo already accepts checkpoint_every for borg-rs with retain_evidence and inventories the native checkpoints. A bounded rollout can drain the existing checkpoint index in command order, keep the snapshots needed by the last 300 observed ticks, and pin the selected file on the first eligible sample in each prespecified class, depth and outcome stratum. Keep the root seed or root save, binary and effective settings pins, and the trace and engine logs through the result. Record capture failure and unsampled strata in the aggregate receipt. Selected deep saves and optional rare-case filters require their own strata and labels. [Zoo catalogue validation](https://github.com/diegoami/borg-zoo/blob/6d9eed720ea6c007f46b97117fd920d9a698c7b7/zoo/catalogue.py#L254-L260) · [Zoo native runner](https://github.com/diegoami/borg-zoo/blob/6d9eed720ea6c007f46b97117fd920d9a698c7b7/zoo/borgrs.py#L663-L667)

A live ring needs a shared **last complete command boundary** with game turn and consumed-key count across the message, state and core streams. The current native checkpoint index flushes on its own cadence. Without a common watermark, an observer cannot safely tell whether a later-delivered contact still needs an older snapshot. Verified direct continuation would require serializing the Borg’s private state at that same boundary, including the flow and monster memory, action queue, timers and Borg RNG. The Warrior’s differing first flow check is a concrete decision that the engine save alone cannot explain. Until the watermark exists, use a bounded-duration run and retain selected files after the streams close. [Checkpoint writer](https://github.com/diegoami/Parametrized-Borg/blob/9f319641a3a65dd09c625206d629c5814b7e5ab1/engine/frontend/main-borgh.c#L669-L734)

## Verify and rerun

Download the archive at the URL in the [manifest](../evidence/checkpoint-pilot.json) and verify its recorded SHA-256 before extraction. From the repository root, audit the extracted streams and selected save bytes. Here build/checkpoint-evidence is the extraction directory.

```sh
(cd build/checkpoint-evidence && sha256sum -c SHA256SUMS)
python3 tools/audit_checkpoint_pilot.py evidence/checkpoint-plan.json build/checkpoint-evidence/primary
python3 tools/audit_checkpoint_pilot.py evidence/checkpoint-escape-plan.json build/checkpoint-evidence/escape
python3 tools/audit_checkpoint_reload.py build/checkpoint-evidence
```

For a new paired run, build the pinned reborn checkout with harness/build.sh and use the Cemetery tools checkout pinned in the plan. The recorded build used x86-64 right-to-left C argument evaluation, GCC 14.2.0 and rustc 1.100.1. The pilot sets borg-rs, PBORG_SET=borg_param_hopeless_fight=0 and the native harness’s exact,menu flags. Loaded roots add keep-load-rng. The archive retains the exact per-arm config.txt, resolved settings and pBorg YAML. The pinned harness omits checkpoint_every in the off-arm config. A failed arm can leave partial output on disk. Use a new output directory for a rerun.

```sh
python3 tools/run_checkpoint_pilot.py "$BORG_FIGHTS_REBORN" "$BORG_FIGHTS_CEMETERY" \
  build/checkpoint-evidence/primary/inputs build/checkpoint-primary
python3 tools/run_checkpoint_pilot.py "$BORG_FIGHTS_REBORN" "$BORG_FIGHTS_CEMETERY" \
  build/checkpoint-evidence/primary/inputs build/checkpoint-escape \
  --plan evidence/checkpoint-escape-plan.json
```

To reproduce the direct reload probe, load the retained Warrior snapshot from a working copy. The harness copies the input to its run directory.

```sh
CHECKPOINT_EVERY=0 BORG_CORE=borg-rs PBORG_SET=borg_param_hopeless_fight=0 \
  BORG_CEMETERY_DIR="$BORG_FIGHTS_CEMETERY" \
  "$BORG_FIGHTS_REBORN/harness/run.sh" build/checkpoint-reload 212818316 0 0 2500246 \
  exact,menu,keep-load-rng -- -load \
  "$PWD/build/checkpoint-evidence/primary/warrior27/on/checkpoints/checkpoint-000001-t0002500106.save"
```
