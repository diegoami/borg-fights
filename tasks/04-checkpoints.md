# Validate the five late-game saves and capture checkpoints before contact

The [local rolling pilot](../docs/checkpoint-prefix.md) verifies a later fight from its deterministic root and reports capture parity and storage cost. The bounded live Zoo ring depends on a shared command-boundary watermark.

Start with [the five CL24–37 saved games](https://github.com/diegoami/borg-zoo/issues/904#issuecomment-7317511969). Inventory engine and core pins, exact settings, immutable save hash and URL, turn and saved RNG. Replay from a working copy. A native save may restore the game with fresh Borg memory.

- First verify loading of all available saves. Record unavailable saves and parity through a specified decision horizon where a reference trace exists. Label each replay untested, reconstructed, diverged or verified.
- Design rolling pre-contact capture with zoo. Preserve a prespecified sample across classes/depths including ordinary wins and escapes; record rare-case selection separately.
- Show a newly captured later fight where original decisions, actions and replies can be reproduced through first contact and the decisive action. Store Borg state or a verified deterministic prefix and cite the comparison. Measure capture-on/off parity and storage cost.
