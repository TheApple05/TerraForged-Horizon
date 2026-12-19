# Road to 0.2 · TerraForged on Horizon

The goal is one native mod that a player can select, customize, explore and
reopen on a published Horizon build. Keep [0.1.0](windows-0.1.0-release.md)
available with its matching runtime while the new path is in development.
Start with the same Windows x64, Vulkan, Minecraft 26.3 singleplayer scope.

## Public preview

[0.2.0-preview.1](preview-1.md) ships both presets on the signed 7ec3f5b SDK. It uses a native biome source and authored definitions to keep the package independent of game data. The migration and newer-engine work below remains separate.

## Earlier development milestones

[Classic dev8](../../horizon/native-sdk/README.md) uses one upstream
Horizon commit. The [dev5 comparison](sdk-merged-preview.md) isolates
the stronghold change. The [stock client check](sdk-stock-check.md)
covers the editor and Re-Create. The [earlier Classic checks](sdk-classic-check.md)
cover spawn and copied saves.

**Start a fresh world on the development build.** Try seed `8675309`
in both presets. Choose **TerraForged Classic** for the
[landmark tour](sdk-classic-check.md#reproduce-the-paired-worlds).
Use **TerraForged** to compare continent sizes 3000 and 5300. The stock
branch supports the editor, but two of three default test seeds put the
player underwater on the pinned Nightly.

| Milestone | Playable result | Evidence needed to advance |
| --- | --- | --- |
| 1 · Make it yours | Select TerraForged, change a setting and create a world on the [stock SDK branch](https://github.com/TheApple05/TerraForged-Horizon/pull/19). | Check Cancel, Reset and Done. Reopen the save, use Re-Create and inspect both saved configurations. A different world with the same seed must keep its own settings. |
| 2 · Bring back Classic | Visit Bryce, Stone Forest and marshland in a second, fixed preset. | Check all [17 reference locations](../../horizon/tests/fixtures/classic-runtime-v1/targets.json) against saved biome data. Compare actual blocks with decoration enabled and disabled. Inspect the result in the client. |
| 3 · Land safely | Start a survival world near the selected [spawn center](configured-spawn.md). | Test multiple seeds, death and respawn. Keep Horizon's ground, collision and border checks. Verify ordinary worlds retain their usual spawn behavior. |
| 4 · Return to a world | Load a **copy** of a 0.1.0 save and explore past its old frontier. | Compare existing chunks, seed, player data and settings before and after. Generate across the boundary, reopen, then check recovery from an interrupted save. Preserve the original and its runtime. |
| 5 · Qualify a candidate | Install from a clean launcher instance and play the exact package. | Match the [0.1.0 release checks](windows-0.1.0-release.md), including authenticated Play, a 45-minute exploration run and independent save inspection. Record package hashes, exact engine revision, memory, generation stalls and recovery. |

## What works in the development build

The [dev8 Windows tests](sdk-classic-dev8.md) cover all 27 editor
controls and a restart with three worlds sharing a seed. The 17 Classic
biome samples and the three isolated placement comparisons matched their
references. All 16 survival cases had dry starts and respawns. These are
observed cases. The [earlier terrain sweep](sdk-classic-check.md#spawn-and-respawn)
checked 4096 seeds at two continent sizes for nearby dry land. Only the
played worlds tested player collision and fluids.

A converted copy of a 0.1.0 world generated across its frontier and
reopened. The original stayed unchanged. The active player ID changed in
offline copies. Keep older worlds with their matching installation. In a
separate interruption test, all previously saved edits survived an exit
during generation and two further launches. An [earlier interruption](sdk-classic-check.md#interrupted-saves)
during a 64-chunk edit kept only one chunk of the change. Choose Save
and Quit and wait for the title before closing the client.

For load and save checks, start with seed `3996` at continent size
`5300`. Repeat with `3244`, including a run with that seed first. Time
Save and Quit immediately after reopening and again after the chunk
queue empties. Measure the full round trip so moving the wait between
those steps is visible. Time explicit stronghold lookups separately.
Reopen a copy in a fresh process and check the edited blocks, inventory,
player position, spawn and world settings on disk.

## Keep the two builds independent

The [stock build](https://github.com/TheApple05/TerraForged-Horizon/blob/ecb7380e67388f2ef774ccf363a2e1a63fe1c7cf/horizon/native-sdk/README.md) uses only published APIs.
Its terrain settings belong to each Overworld's density nodes. Test it after
each Nightly change before advancing the pin. Switch seeds after a long
trip without restarting the client. A structure search can outlive a world
and still need its terrain cache. Keep comparison inputs fixed so
a change in Horizon's own terrain is distinguishable from a mod regression.

The [Classic integration branch](https://github.com/TheApple05/TerraForged-Horizon/tree/codex/sdk-classic-biome-mapper)
uses three upstream APIs. The [biome mapper](https://github.com/horizon-rust/horizon/pull/20273)
selects biomes for a particular source. The [feature queries](https://github.com/horizon-rust/horizon/pull/21911)
let pillars read nearby unzoomed biomes and let marshes use the world's sea level.
The [spawn center](https://github.com/horizon-rust/horizon/pull/21925)
lets Horizon start looking for safe ground on the selected continent.
TerraForged can suggest a nearby continent if the first center falls in
the ocean. Keep the [Java reference calculation](configured-spawn.md)
and the extra land check separate so each can be tested independently.

## Move from the development engine to Nightly

[Dev8](../../horizon/native-sdk/README.md) pins the
[upstream merge](https://github.com/horizon-rust/horizon/commit/1daf1291092fefb78a223b81972bbe8bdea728a8)
that includes all three APIs, the [stronghold fix](https://github.com/horizon-rust/horizon/pull/24036)
and [local chunk delivery](https://github.com/horizon-rust/horizon/pull/24539).
The [older measurements](sdk-load-save.md#check-against-merged-horizon)
used the first revision with the three APIs.

On December 15, 2026, Horizon launcher 0.2.110 listed
`nightly-2026-12-13-7ec3f5b` as the newest Nightly.
[That revision](https://github.com/horizon-rust/horizon/commit/7ec3f5b46c2cd06bff377e8080bffef3e7edff19)
includes the spawn hook. It predates the mapper, feature queries and
both loading fixes. An official launcher can run a local developer
build. To qualify a Nightly, test its own game and matching SDK.

1. **Retest spawn on a signed build.** Keep the same three
   stock seeds as controls. Add the two failure cases covered by the
   [land check](sdk-classic-check.md#spawn-and-respawn). A centered start
   can still be underwater. Require a dry survival start and respawn in the
   played worlds before recommending the preview for survival.
2. **Bring Classic across as a unit.** Wait for a published engine with
   the mapper, feature queries, spawn hook and both loading fixes. Pin
   the published revision in `check_native_sdk.py` and the `sdk` job of
   `.github/workflows/native-noise.yml`. The package gets the pin from
   `stage_native_sdk.py`. Rebuild the package from a fresh stage with new
   resources. Repeat both client checks on that exact installation.
3. **Keep Classic fixed while testing the editor.** Only expose Customize
   there once terrain, biome selection and feature placement can all read
   the same per-world configuration. Test two saved worlds with the same
   seed and different settings in both opening orders. A cache keyed only
   by seed would let one world's decorations leak into the other.
4. **Choose a save policy from the comparison.** Verify a copy at the old
   frontier. Keep 0.1.0 available even if a particular copy works.
   Decide separately whether to support upgrades or ship a fresh-world
   preview.

## Release decisions

- Run the vanilla comparisons with and without the mod. A registration alone
  must leave unrelated Overworlds, the Nether and the End unchanged.
- Check saved chunks as well as screenshots. A biome label alone cannot prove
  a pillar or marsh feature actually placed blocks.
- If old saves cannot migrate safely, document a fresh-world preview and
  continue opening old saves with their matching runtime. No in-place upgrades.
- Stage game-derived settings from each local installation. Keep those
  files, private saves and authentication data out of source and public builds.
  Retain all project and upstream notices.
- Multiplayer, additional platforms, arbitrary modpacks and full historical
  Java scenery parity need their own evidence before expanding support.
