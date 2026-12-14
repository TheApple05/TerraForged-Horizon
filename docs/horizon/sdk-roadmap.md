# Road to 0.2 · TerraForged on Horizon

The goal is one native mod that a player can select, customize, explore and
reopen on a published Horizon build. Keep [0.1.0](windows-0.1.0-release.md)
available with its matching runtime while the new path is in development.
Start with the same Windows x64, Vulkan, Minecraft 26.3 singleplayer scope.

## Next playable milestones

The [stock client check](sdk-stock-check.md) covers the editor and
Re-Create. The stock preview still starts some players underwater. The
separate [Classic development branch](https://github.com/TheApple05/TerraForged-Horizon/tree/codex/sdk-classic-biome-mapper)
tests a continent-centered spawn search and a fallback for centers at sea.

| Milestone | Playable result | Evidence needed to advance |
| --- | --- | --- |
| 1 · Make it yours | Select TerraForged, change a setting and create a world on the [stock SDK branch](https://github.com/TheApple05/TerraForged-Horizon/pull/19). | Check Cancel, Reset and Done. Reopen the save, use Re-Create and inspect both saved configurations. A different world with the same seed must keep its own settings. |
| 2 · Bring back Classic | Visit Bryce, Stone Forest and marshland in a second, fixed preset. | Check all [17 reference locations](../../horizon/tests/fixtures/classic-runtime-v1/targets.json) against saved biome data. Compare actual blocks with decoration enabled and disabled. Inspect the result in the client. |
| 3 · Land safely | Start a survival world near the selected [spawn center](configured-spawn.md). | Test multiple seeds, death and respawn. Keep Horizon's ground, collision and border checks. Verify ordinary worlds retain their usual spawn behavior. |
| 4 · Return to a world | Load a **copy** of a 0.1.0 save and explore past its old frontier. | Compare existing chunks, seed, player data and settings before and after. Generate across the boundary, reopen, then check recovery from an interrupted save. Preserve the original and its runtime. |
| 5 · Qualify a candidate | Install from a clean launcher instance and play the exact package. | Match the [0.1.0 release checks](windows-0.1.0-release.md), including authenticated Play, a 45-minute exploration run and independent save inspection. Record package hashes, exact engine revision, memory, generation stalls and recovery. |

## Keep the two builds independent

The [stock build](https://github.com/TheApple05/TerraForged-Horizon/blob/codex/stock-nightly-density/horizon/native-sdk/README.md) uses only published APIs.
Its terrain settings belong to each Overworld's density nodes. Test it after
each Nightly change before advancing the pin. Switch seeds after a long
trip without restarting the client. A structure search can outlive a world
and still need its terrain cache. Keep comparison inputs fixed so
a change in Horizon's own terrain is distinguishable from a mod regression.

The [Classic integration branch](https://github.com/TheApple05/TerraForged-Horizon/tree/codex/sdk-classic-biome-mapper)
depends on three upstream changes. The [biome mapper](https://github.com/horizon-rust/horizon/pull/20273)
selects biomes for a particular source. The [feature queries](https://github.com/horizon-rust/horizon/pull/21911)
let pillars read nearby unzoomed biomes and let marshes use the world's sea level.
The [spawn center](https://github.com/horizon-rust/horizon/pull/21925)
lets Horizon start looking for safe ground on the selected continent.
Retest on the first published build containing all three before combining
them with the stock package. Keep the Classic settings fixed until terrain, biome
selection and features can all read the same per-world configuration. Two
worlds can share a seed and still need different terrain.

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
