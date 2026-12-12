# Stock SDK client check · Windows x64

The [SDK build](../../horizon/native-sdk/README.md) used the 26.3 Nightly
`11cd4438f756aa5ed1fb90802dfde0cf7a9e38be`. Its four SDK tests passed.
Horizon Launcher 0.2.109 compiled the flat project and selected
`native-11cd443-71644e9898c1` in a separate instance. Installing the same
source as a local HMOD selected the cached optimized build. The archive was
packed twice with that revision's `Package::pack_directory`, with identical
bytes. All 73 entries matched the flat project, including three license files.
The package check reported an unsigned, exact-build-only native mod.

The isolated launcher profile had no signed-in account. The interaction tests
below used an offscreen source build of that same Horizon revision, its
`horizon_mod_host::main_with` entry point, the launcher-staged TerraForged
source, the official controller and a copy of locally prepared resources.
This exercises actual client screens, survival, generation and saves.
Authenticated launcher Play on the packaged binary is still outstanding.

## Reproduce the editor check

1. Select TerraForged in a fresh instance. Use seed `8675309`. On the first
   editor page change continent size from 3000 to 5300 and turn fancy mountains
   off. Cancel, then reopen. Both controls returned to their initial states.
2. Visit pages two and three. Classic variants were unavailable. Return to the
   first page, repeat both edits and use Reset. Both defaults returned.
3. Change only the continent size to 5300. Done followed by Customize showed
   5300. Create the world, save, reopen it and save again. The player returned
   to the same block after respawning and the generation file stayed identical.
4. Select Re-Create. The editor and seed were restored. Create under a new name,
   then repeat from the original with Reset and Done. Compare
   `data/minecraft/world_gen_settings.dat` with Horizon's `tools/world_compare.py`.

All 206 Overworld `terraforged:cell` nodes in the original and first copy
contained the same single override. The reset copy had no override. There
were no TerraForged nodes in the other dimensions. The original and first
copy shared generation-file SHA-256
`5918bed1fb3b2cc96a6c96d544230d571e5a053078b15365de3d78f7c2aea7f2`.
The reset copy recorded
`35499445fb569cb5451cf52d6fd2d84dce6a9d3c723d2939c0d5719122c767d4`.
All 35 files of the original save remained byte-identical after both copies
were created and explored.

## Where the terrain changes

In each copy, go to X 16392, Z −32760. Compare the full 3×3 chunks centered
on chunk (1024, −2048) from Y −64 through 319. The default setting produced
desert and the larger setting produced ocean. The saves differed in 90,704
of 884,736 block IDs and all 13,824 stored biome samples. Both views were
also observed at Y 80, yaw 135°, pitch 22° and render distance 8.

Do not use a byte comparison of played chunks to certify generation parity.
At spawn, the original and the unchanged Re-Create had the same 13,824 biome
samples, but 405 block IDs differed. These involved water, gravel, dirt and
grass after different amounts of simulation.

## Survival observations

Each default-preset test used a fresh save with commands enabled for the
death check. At both observations health was 20, the player was on the
ground and both body blocks were air.

| Seed | First block position | Respawn | Observation |
| --- | --- | --- | --- |
| 77 | −4, 61, 12 | 4, 60, 12 | Grass |
| 8675309 | 0, 79, 7 | −9, 83, −10 | Birch leaves |
| −9223372036854775767 | 53, 32, −34 | 49, 63, −23 | Cave beside waterfalls, then higher ground |

One return to the title screen exceeded the controller's 90-second timeout.
The client subsequently listed all six saves, exited normally and all six
generation files were readable. Concurrent builds make these timings
unsuitable for a performance claim. The stock search still begins near the
origin. See the [legacy center](configured-spawn.md) and [remaining release
checks](sdk-roadmap.md).
