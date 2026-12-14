# Stock SDK client check · Windows x64

**Use a fresh test world.** Seed `8675309` gave a dry survival start. Two
of the three default seeds put the player underwater on creation and
respawn. This is an editor and terrain preview. Keep 0.1.0 saves on the
matching release.

## Build and install

The [stock source](https://github.com/TheApple05/TerraForged-Horizon/tree/3f8a2b342563bff452a2a287bd7bc4fac320b1ae)
targets Horizon Nightly `11cd4438f756aa5ed1fb90802dfde0cf7a9e38be`
for Minecraft Java 26.3. All nine adapter tests and five SDK tests passed.
The pinned `Package::pack_directory` produced identical archives twice.
The package checker reported an unsigned, exact-build-only native mod.
The local `0.1.1-sdk.dev2` HMOD is 158,099 bytes, SHA-256
`c6a2de40bd540364132703b654a7558b04b03333a9420c655e12b4a9dbf17b93`.

Horizon Launcher 0.2.109 built the installed HMOD in a fresh instance and
selected `native-11cd443-71520dbd9298`. All 73 staged files matched the
installed archive, including three licenses. The isolated profile was
signed out. Authenticated Play of this package remains unverified.

The interaction checks used the matching offscreen Horizon source build,
its `horizon_mod_host::main_with` entry point, the same 73 files, the
official controller and locally prepared resources. Rebuilding the preset
changed only the Overworld settings in the default preset file. The client executable
was identical for both continent settings.

## Reproduce the editor check

1. Select TerraForged in a fresh instance. Use seed `8675309`. On the first
   editor page change continent size from 3000 to 5300 and turn fancy mountains
   off. Cancel, then reopen. Both controls returned to their initial states.
2. Visit pages two and three. Classic variants were unavailable. Return to the
   first page, repeat both edits and use Reset. Both defaults returned.
3. Change only the continent size to 5300. Done followed by Customize showed
   5300. Create the world, save, reopen it and save again. The generation file
   stayed identical across both saves.
4. Select Re-Create. The editor and seed were restored. Create under a new name,
   then repeat from the original with Reset and Done. Compare
   `data/minecraft/world_gen_settings.dat` with Horizon's `tools/world_compare.py`.

All 308 Overworld `terraforged:cell` nodes in the original and first copy
contained the single override. The reset copy had no overrides. No other
dimension contained these nodes. After both copies were explored, all 33
files in the source save were unchanged. The original, reopened original
and unchanged Re-Create shared the generation-file SHA-256
`f3048b9d4f592d086d2b697302ceccba9e4f0e9daed3be02ee886f9df6b87515`.
The reset copy recorded
`0c3d54293320b3a172e0bbae46a5a11ec541e57e08bc81fd04ac15f2b8673b94`.

## Where the terrain changes

In each copy, visit X 16392, Z −32760. Use Y 80, yaw 135°, pitch 22° and
render distance 8. At size 3000 the view shows desert and a village. At
5300 it shows ocean. In the full 3 × 3 chunks centered on (1024, −2048),
from Y −64 to 319, 93,181 of 884,736 block IDs and all 13,824 stored biome
samples differed.

Even identical settings can leave differences in played worlds. Near the
origin the original and unchanged Re-Create had identical biome samples
and differed at 11 block IDs. Use generator snapshots for exact parity.

## Switching worlds

A structure search can still be running when the next world opens. One
shared slot used to evict the previous seed’s terrain cache. A terrain
node now keeps its sampler while its graph is alive. Other nodes with the
same terrain and kernel seed share that cache. The final owner releases
it. The SDK test alternates two seeds and checks both sharing and release.
The client session below changed worlds without restarting the game.

## Why water changed

Horizon decodes the aquifer settings separately from the noise router.
The prior stock adapter left the exclusion and preliminary surface inputs
pointing at vanilla densities. The same per-world definitions now apply
to the 206 router nodes, 2 exclusion nodes and 100 surface-level nodes.

As a separate test, a Classic development client with the biome mapper
and feature queries generated seed `8675309` twice. Both runs used the
same binary. Only those two aquifer inputs changed. In each run the
comparison used the same 0.1.0 exploration save and 3 × 3 full chunks
around each of the [17 sites](../../horizon/tests/fixtures/classic-runtime-v1/targets.json).

| Compared with 0.1.0 across 153 chunks | Earlier settings | Corrected settings |
| --- | ---: | ---: |
| Different block IDs out of 15,040,512 | 161,286 | 532 |
| Air versus water in either direction | 98,272 | 12 |
| Different stored biomes out of 235,008 | 0 | 0 |
| Columns with the same top non-air Y out of 39,168 | 36,572 | 39,148 |

Grass and dirt account for 441 of the remaining differences. Fluid,
vegetation and snow changes also remain. These are independently played
saves. The experiment does not establish identical generation or safe
migration. Previously created saves retain their original embedded settings.

## Survival observations

Each test used a fresh default-preset save, with commands enabled for
a death and respawn check. The controller sampled the player after 25
ticks. All observations showed 20 health. In the two underwater cases
the stored world spawn was (8, 64, 8). The player had already descended
to Y 60 when sampled.

| Seed | First observation | Respawn | Footing |
| --- | --- | --- | --- |
| 77 | 8, 60, 8 | 8, 60, 8 | In water both times |
| 8675309 | 0, 79, 7 | −1, 81, −4 | Standing on birch leaves |
| −9223372036854775767 | 8, 60, 8 | 8, 60, 8 | In water both times |

The client opened the three default worlds again in a different order.
All six generation files were readable after normal exit. Their settings
and spawn positions survived the reopen checks.

The stock search starts near the origin. Follow the
[preset spawn center](https://github.com/horizon-rust/horizon/pull/21925)
for the separate search change and the [roadmap](sdk-roadmap.md) for
the remaining release checks.
