# TerraForged Classic development check

The [dev4 load and save check](sdk-load-save.md) covers the first faster
preview. The results below describe earlier builds. In
particular, the last installation in this report used
[dev3 source and build steps](https://github.com/TheApple05/TerraForged-Horizon/blob/e119a7662184626874478ad2fbf0f26063db44fb/horizon/native-sdk/README.md).
Use those steps to reproduce dev3 and keep its worlds separate.

This is a Windows x64 singleplayer test on Minecraft Java 26.3. Keep
0.1.0 saves on their original runtime. Use fresh instances for the tests
below. The [Classic source](https://github.com/TheApple05/TerraForged-Horizon/tree/ab96c1d22b30ed8158b827ec7bdad3a9e769f678)
provides the mod code for these tests. [Editable terrain on Nightly](sdk-stock-check.md)
uses the stock spawn search.

## Reproduce the paired worlds

Build the [matching dev3 engine and mod](https://github.com/TheApple05/TerraForged-Horizon/blob/e119a7662184626874478ad2fbf0f26063db44fb/horizon/native-sdk/README.md).
Use a clean checkout and keep the engine and resources fixed. Create a
second stage in a separate directory with the same command and
`--zero-geology`. The control sets the placement count to zero for
`bryce_surface`, `stone_forest_surface` and `classic_marsh_surface`.
Keep the two installations separate. Enabling both together would
register the same mod twice.

```sh
python horizon/tools/stage_native_sdk.py --horizon horizon-classic-test --resources /path/to/prepared/26.3 --output build/qa/control/terraforged --zero-geology --pack
```

1. Create a survival world in each instance. Select **TerraForged Classic**
   with seed `8675309`. Enable commands for travel and respawn checks.
   Check that Customize is disabled on Classic and enabled on TerraForged.
2. Record the starting block, the two blocks occupied by the player and
   the block below. Use `/kill @s`, respawn and repeat. Switch to spectator
   mode and visit the [17 reference positions](../../horizon/tests/fixtures/classic-runtime-v1/targets.json)
   in the normal world. In the control visit at least the first three sites
   below. Let each location finish generating before moving on.
3. Save both worlds and exit the clients. Run the reader with a fresh report
   path outside both worlds. Omit `--without-features` to check just the
   preset and biomes.

```sh
python horizon/tools/verify_sdk_classic.py --horizon horizon-classic-test --world /path/to/classic --without-features /path/to/control --report build/qa/observations.json
```

The reader checks for the fixed Classic mapper, the 206 router nodes and
both aquifer inputs (2 and 100 nodes). It reads stored 4 × 4 × 4 biome
samples at the reference coordinates. Paired saves must have identical
world-generation data and identical biome grids in the three comparison
chunks. Each expected material must appear in the differences. At the
pillar sites it also requires stone or orange terracotta where the control
had air. This measures the final saved blocks. Decorations may interact
and simulation can change what remains.

| Site | X | Y | Z |
| --- | ---: | ---: | ---: |
| Bryce | −118532 | 99 | −107012 |
| Stone Forest | 100812 | 72 | −100468 |
| Marshland | −102528 | 63 | −26552 |

### What changed in normal play

The same executable ran both fresh installations. Only the three placement
counts changed in the 148 staged files. All 17 of the target quart samples
matched the expected Classic biomes. The three paired chunks had identical
biome grids and the following changes in the feature-enabled world.

| Site | Changes to feature materials | Columns | Largest count in one column |
| --- | --- | ---: | ---: |
| Bryce | 822 terracotta blocks in four colors | 77 | 25 |
| Stone Forest | 1,708 stone, 141 dirt, 90 grass blocks | 105 | 49 |
| Marshland | 5 clay, 100 dirt, 17 gravel | 121 | 2 |

At Bryce 815 of the terracotta positions were air in the control. At Stone
Forest 1,308 stone positions were air. The counts differ from the isolated
comparison below, which removes other decoration from the custom biomes.

### Compared with 0.1.0

The three-change development client produced 153 full chunks around the
17 sites. All 235,008 saved biome samples matched the original exploration
world. Of 15,040,512 block IDs, 724 differed, including 559 grass block
and dirt substitutions and 57 air and water substitutions. The top
non-air height agreed in 39,146 of 39,168 columns. All three differences
larger than one block involved leaves at Stone Forest. At (100800, −100452)
the old top was oak leaves at Y 101 and the new top was short grass at Y 72.

These are played saves. Some differences vary by run. The separate
[two-input aquifer comparison](sdk-stock-check.md#why-water-changed)
holds the client executable fixed and isolates an earlier improvement.

## Separating placement from later changes

An earlier comparison held the same executable fixed with just the
[mapper](https://github.com/horizon-rust/horizon/pull/20273) and
[feature queries](https://github.com/horizon-rust/horizon/pull/21911).
Its engine tree was `f35a9468786b2fe8c8b81d3ae60f2cc476fea4c8`.
The [aquifer comparison](sdk-stock-check.md#why-water-changed) used that build.

To reproduce that comparison on the dev3 integration tree, stage two
separate test packages with `--isolated-placement`. Add `--zero-geology`
only to the control. Use the same resources and engine for both.

```sh
python horizon/tools/stage_native_sdk.py --horizon horizon-classic-test --resources /path/to/prepared/26.3 --output build/qa/isolated/terraforged --isolated-placement --pack
python horizon/tools/stage_native_sdk.py --horizon horizon-classic-test --resources /path/to/prepared/26.3 --output build/qa/isolated-control/terraforged --isolated-placement --zero-geology --pack
```

In separate fresh instances, select **TerraForged Classic** with seed
`8675309`. Enable commands and set `/gamerule random_tick_speed 0` before
visiting the three positions in the first table. Let the chunks fully
generate, then save and exit both clients. Run the strict comparison.

```sh
python horizon/tools/verify_sdk_classic.py --horizon horizon-classic-test --world /path/to/isolated-world --without-features /path/to/control-world --isolated-placement --report build/qa/isolated-placement.json
```

This mode checks the three landmark biomes, the exact 0.1.0 material and
column counts, and the maximum number of changes in one column. It also
requires air at each corresponding pillar position in the control.

| Site | Changes to feature materials | Columns | Tallest change |
| --- | ---: | ---: | ---: |
| Bryce | 892 terracotta | 81 | 25 |
| Stone Forest | 1,724 stone, 87 dirt, 89 grass | 89 | 48 |
| Marshland | 5 clay, 105 dirt, 17 gravel | 126 | 2 |

All material, column and maximum height counts matched the
[isolated 0.1.0 reference](../validation/horizon-native-geology-placement-v1.json).
Every pillar block in those counts had air in the control. At Bryce four
additional positions changed from lava to air. The two played worlds
therefore differed in more than the measured feature materials.

## Spawn and respawn

The [Java calculation](configured-spawn.md) selects a center to search.
The adapter reproduced 48 Java results across eight seeds, two continent
sizes (3000 and 5300) and three spawn modes. This check used an expanded
set of local Java observations and both debug and release Rust builds.

For seed `-9223372036854775767` the chosen continent is skipped. Both
implementations return (0, 0). The SDK also checks the terrain at that
point and 64 blocks in each cardinal direction. If all five probes are
below the first dry level, it samples a 9 × 9 grid at the saved continent
scale. It asks the continent model for the nearest center at each probe.
It tests distinct candidates in order of distance from the origin, keeping
the first inland center with a dry terrain prediction. If none qualify,
the original center stands. The extra test is a TerraForged policy.
Horizon still chooses the final position.

For a separate terrain check, run seeds 0 through 4095 at each size. Use
the same `land_search_center` function as the SDK. Compare its suggestion
and the Java algorithm's center against `KernelSampler::sample` with terrain
filters and rivers enabled. Sample X and Z offsets 0, −64 and +64 in each
direction until the first scaled height above sea level (63).

| Continent size | Seeds | Centers moved | No dry sample before | No dry sample after |
| ---: | ---: | ---: | ---: | ---: |
| 3000 | 4096 | 463 | 463 | 0 |
| 5300 | 4096 | 468 | 465 | 0 |

At both sizes 439 of the original misses were at (0, 0). Three searches
at size 5300 moved even though the filtered grid had a dry sample.
No move lost the last dry sample. This measures terrain heights. It
cannot see final blocks, fluids or clearance above a player.

### Played worlds

One client created these 11 survival worlds. The first was Classic, seed
`8675309`. It visited all 17 sites and the 0.1.0 frontier before the next
world was created. **Default** and **Edited** both use TerraForged. Edited
changes only continent size to 5300. Negative means `-9223372036854775767`.

| Seed | Presets | Reference X, Z | Suggested X, Z | Stored spawn X, Y, Z |
| --- | --- | --- | --- | --- |
| 8675309 | Default, Classic | 2298, −6656 | 2298, −6656 | 2288, 116, −6656 |
| 8675309 | Edited | 4060, −11758 | 4060, −11758 | 4048, 94, −11760 |
| 77 | Default, Classic | 6794, 3815 | 6794, 3815 | 6784, 81, 3808 |
| Negative | Default, Classic | 0, 0 | 6590, 5810 | 6576, 83, 5808 |
| Negative | Edited | 0, 0 | 11643, 10265 | 11632, 102, 10256 |
| 284 | Default | 1564, −5920 | 5594, 6398 | 5584, 65, 6384 |
| 324 | Default | −5592, 4047 | 6052, 2435 | 6048, 88, 2432 |
| 457 | Default | 5469, −5872 | 5374, 6573 | 5360, 84, 6560 |

All 22 player observations showed 20 health, ground contact and no water,
lava or powder snow at feet or head after 25 ticks. Some landings were on
leaves. Horizon can vary the actual player position around the stored
spawn. Reopening the first world, the edited world at the same seed and
the negative default world preserved their settings and stored spawns.

The raw Java center alone had left both negative seed presets in water.
Seed 324 also started underwater, even with a nonzero center. The extra
terrain check recovered both cases in the client.

### Switching worlds

An earlier session exceeded the 480-second wait on the negative seed after
returning from the Classic trip and opening seed 77. Structure searches
were still sampling terrain across worlds. A single cache slot per preset
could discard one seed's work whenever another seed was sampled. Each
decoded terrain node now holds a sampler while its graph uses it. Nodes
with the same settings and 32-bit kernel seed share the cache. Weak
references let the last owner release it.

The SDK regression test interleaves two seeds and checks sharing and
release. After the fix the same negative seed reached the ready state in
17.99 seconds on the long route. The 11 worlds took 6.45 to 46.88 seconds
each to create with six chunks of render distance after the first trip.
These are local observations with concurrent build activity.

### Checking the shoreline in play

In two more clients, repeat the survival check for each moved center
whose first dry sample was at Y 64. Also try the three moves where
the original filtered grid was dry (1016, 2170, 3382 at size 5300) and
the farthest suggested center at size 5300 (388). The 284 case is
already in the earlier table. Use both presets for seed 536.

| Seed | Preset | Suggested X, Z | Stored spawn X, Y, Z |
| --- | --- | --- | --- |
| 536 | Default and Classic | 2719, 6646 | 2704, 65, 6640 |
| 2478 | Default | 3134, 6088 | 3120, 64, 6080 |
| 299 | Edited | 10819, 10505 | 10816, 64, 10496 |
| 388 | Edited | 11990, 11365 | 11984, 111, 11360 |
| 1016 | Edited | 0, 0 | 0, 80, 0 |
| 1255 | Edited | 5888, 11967 | 5888, 65, 11952 |
| 2170 | Edited | 4193, 9468 | 4192, 95, 9456 |
| 3244 | Edited | 8997, 3999 | 8992, 65, 3984 |
| 3382 | Edited | 9039, 4076 | 9024, 128, 4064 |
| 3996 | Edited | 8548, 12293 | 8544, 63, 12288 |

All 22 player observations in the 11 additional worlds were dry and
grounded with full health. Six reopens preserved the stored spawn and
settings. The fast land test and the filtered terrain sampler can
disagree. On seed 1016 the first grid had a dry filtered sample but the
quick test chose (0, 0). The player landed on grass there.

The seed 3996, size 5300 test returned to the menu after 287 seconds once.
In a fresh process, three saves or reopens took under three seconds to
return to the menu and a second new world at 3996 took 64 seconds to
return. All saved spawn and generation settings matched. During the slow
exit, the main thread was freeing game memory and a background thread
was sampling terrain for strongholds. These observations came from
one machine under concurrent build and storage load.

## Editing and Re-Create on the combined engine

The [editor sequence](sdk-stock-check.md#reproduce-the-editor-check)
also ran on the development engine. The player could use Customize on
TerraForged. It was unavailable on TerraForged Classic. The edited world
and its unchanged Re-Create stored the same generation file. Reset
restored the default generation file. Both hashes matched the corresponding
stock tests. Exploring the two copies left all 32 files in the reopened
source save unchanged.

At continent size 5300 the new world and Re-Create both recorded
(4048, 94, −11760) as the world spawn. Reset brought it back to
(2288, 116, −6656). All six player observations were dry and at full
health. At X 16392, Z −32760 the two copies differed at 93,183 of 884,736
block IDs and all 13,824 biome samples in the nine sampled chunks.

### All 27 controls at once

Run the editor check again on both engines at seed `8675309`. For the
first save, edit every enabled control. In page order at 1280 × 720 and
GUI scale 2, use these values.

| Page | First and last setting | Values in order |
| --- | --- | --- |
| 1 | Continent size to badlands weight | 2600, 0.6, 1500, 0.9, 1.25, OFF, 1.2, 1.5, 1.6, 1.8, 2.1, 1.3 |
| 2 | Torridonian weight to branch river width | 3.1, 5, 2, 350, 10, 175, 65, −0.15, 0.15, 12, 10, 7 |
| 3 | Lake chance to smoothing strength | 0.5, 0.75, 0.7 |

The Classic variants control stayed disabled. Done, reopening and
Re-Create preserved all 27 overrides on all 308 Overworld nodes. Reset
removed the overrides. Neither copy changed the reopened original.
Both engines wrote the same generation files. The edited SHA-256 was
`4fb3566866919b96d2e0a0ee3e729d1e68df0be948a4412e220d0259c9ea8dd6`.
Reset matched the default hash in the stock check.

| Engine | Stored spawn for the edited world and its copy | Player after creation and respawn in both |
| --- | --- | --- |
| Pinned Nightly source build | 8, 64, 8 | Underwater at Y 60 |
| Combined development build | 1696, 71, −6432 | On grass at full health |

A dry start for the unedited seed does not predict a dry start after
changing settings on the stock engine.

### Slider limits and compact layout

On the combined build, drag the continent slider past either end.
The values stopped at 500 and 10000. Cancel restored 3000. A right-button
drag left it unchanged. With Done, seed `8675309` at those limits stored
(368, 81, −1120) and (7648, 68, −22192). Both survival starts and both
respawns were dry. Reopening at 500, 10000 and 500 in that order preserved
the generation files and spawn points.

At GUI scale 3, the same window showed four pages with seven fields
each. All 28 rows appeared once. Changing scale back to 2 on the last page
kept the draft at 5300. Cancel returned the next editor to 3000.
These checks used Horizon's pointer controls. The offscreen controller
did not accept keyboard input at the title screen.

## Ordinary worlds

Create a **Default** Minecraft world (`minecraft:normal`) with seed 77 on
the same engine with and without TerraForged installed. In both clients
use survival and respawn once. Switch to spectator, set random tick speed
to zero and use the same camera positions in the three dimensions. Wait
for the chunks to finish, then save and quit. Compare all block states
and stored biome samples in a 3 × 3 square of full chunks at each point.

| Dimension | Camera block X, Y, Z | Different block states | Different biome samples |
| --- | --- | ---: | ---: |
| Overworld | 2840, 129, 7320 | 0 | 0 |
| Nether | 620, 92, −504 | 0 | 0 |
| End | −2600, 115, 3176 | 0 | 0 |

All 27 sampled chunks matched. The decoded generation settings matched
without any TerraForged density nodes. In both worlds the stored spawn
was (0, 97, 0) and the first player position was (0, 98, −1). The
individual respawns differed within the normal search area.

## A copy of the 0.1.0 exploration world

Keep the original and its launcher intact. This experiment is limited to
default 26.3 Overworlds using the old `terraforged:overworld` noise
settings, the vanilla multi-noise source and the vanilla pack list.
It does not qualify arbitrary save upgrades.

1. Create a new **TerraForged Classic** world on the combined build using
   the same seed, structure and bonus chest settings. Choose a distinct
   test instance for the copy. Close both worlds and back up your files.
2. Use Python 3.11 or newer. Choose an unused path outside either world.

```sh
python horizon/tools/copy_sdk_classic_fixture.py --horizon horizon-classic-test --source /path/to/old-world --template /path/to/fresh-classic --output /path/to/test-instance/saves/Classic-Copy
```

The tool locks both session files and rejects nested destinations, existing
targets, links inside the source, extra packs and mismatched settings.
It compares the decoded generation records allowing exactly two edits,
the Overworld generator and the addition of the Classic preset ID. The
copy receives the entire native generation file from the new save to
preserve tag types. All other files must match by SHA-256, apart from the
session lock which the game recreates. The tool verifies the stored spawn
and seed before publishing the copy under the chosen name.

### Crossing a saved frontier

The reference was the frozen 0.1.0 exploration world, seed `8675309`.
Of 1,702 files, 1,700 were identical in the staged copy. Only the generation
file changed and the lock was omitted. The template's generation file
matched the final development build's newly generated Classic file byte
for byte. After the sessions, every original file still matched its hash.

The copy opened at the previous player position (16392, 80, −32760).
Fly east through X 16664 and stop at X 16712. After saving, the player
returned to (16712, 90, −32760) on reopen. The stored world spawn stayed
at (2288, 116, −6656). Both existing player records remained. One was
byte-identical. In the other, position changed and inventory, ender items,
experience total, health and game mode matched.

All **191,697** old Overworld chunk coordinates survived. Of 704 existing
region files, 700 were byte-identical. The copy added 294 chunks and
finished 34 previously incomplete chunks. No stored biome sample changed
in previously full chunks. In 19 old full chunks, 171 block states changed.
Those changes comprised 165 air or cave air positions becoming water or
lava, five cactus state changes and one new small amethyst bud. The test
includes time in a running world. It cannot attribute these changes to
the generator alone.

Compare the copy with a newly generated Classic world along chunk Z −2048.
Chunks 1036–1038, already full in the old world, differed from fresh
generation at 205, 152 and 273 block states. Chunk 1039 had reached
features and differed at 39. Chunk 1040 had reached terrain and matched.
All seven previously absent chunks from 1041 to 1047 matched in every
decoded block state and biome sample. This one crossing is insufficient
to recommend general upgrades.

### Interrupted saves

On a second copy, save a gold block at (16712, 190, −32760) and three
diamonds in the inventory. Reopen it and switch to spectator. The
offscreen test process was stopped after a jump to (204808, 220, 245768)
with 92 chunks pending. The central chunk was already full on disk.
The marker and diamonds survived the restart, a return trip and another
save and reopen.

For a separate write test, a third disposable copy received a layer of
white stained glass at Y 260 from X 204736 to 204863 and Z 245696 to
245823. The confirmed save contained 16,384 blocks across 64 chunks.
The test replaced white with blue and stopped only that client while
region headers were changing and before a `save-all` acknowledgement.
One region had already changed before the request. The next observed
header change occurred 28 ms after starting it.

All 64 chunks decoded. One contained the complete blue layer and 63
retained the complete white layer. Reopening preserved that mix. The
repeat fill changed the 16,128 remaining blocks. A completed save and
reopen retained all 64 blue layers, the earlier marker, three diamonds,
the world settings and the spawn.

**Back up the full save.** A change spanning chunks can be partly present
after a process interruption. This test covered one process exit on one
machine. It does not simulate storage failure or power loss.

## Testing an installed native package

Use the [developer build instructions](https://github.com/horizon-rust/horizon/blob/63b098beec6f2dfd2d6283e72ad7a39523feb4f9/docs/modding/src/how-to/native-mods/07-local-developer-builds.md)
on a trusted local merge. Build the client, server, preparation and controller
tools, the WebAssembly standard library and exporters. Use a separate launcher
home and game home. Prepare the developer tag with your local Minecraft
installation. Build the matching client SDK from that exact merge using
`python tools/prebuilt_game.py build SDK_FOLDER`. On Windows, match the host
toolchain as well as the version. This launcher uses Rust 1.99.1 for `x86_64-pc-windows-gnu`
with MinGW. The MSVC build could not link this SDK.
Set `HORIZON_LAUNCHER_DEVELOPER_SDK` to the absolute path to that folder for the test process.

Create a fresh instance. Place the entire HMOD in its `horizon-native-mods`
folder and enable TerraForged. Omit the loose project folder when building
from the installed archive. Native mods and unsigned game checkouts run
code with your account's access. Review both before trusting them.

```sh
horizon-launcher native-build --version DEVELOPER_TAG --instance INSTANCE --trust-native-code
horizon-launcher play --version NATIVE_TAG --instance INSTANCE
```

Keep both tags from the local launcher. The official developer singleplayer
mode (`HORIZON_LAUNCHER_DEVELOPER_OFFLINE=1`) applies only to a compatible
unsigned developer installation. The signed Nightly requires normal sign-in.

### Rebuild the local archive

Run `stage_native_sdk.py` with `--pack` as shown in the
[dev3 build instructions](https://github.com/TheApple05/TerraForged-Horizon/blob/e119a7662184626874478ad2fbf0f26063db44fb/horizon/native-sdk/README.md#build-the-matching-engine).
The merged revision has no published compatibility table. The local
packer calls Horizon's `Package::pack_directory` for that exact build.
It checks every file name and uncompressed byte before creating a new
archive. Install either the normal package or its test control in a given
instance.

The local merge commit was `d70db14eb1395f1a0d06b2dc37a524243446b8eb`.
The verified tree, the three contributing revisions and the Rust source
are reproducible. Different merge metadata gives a different local commit
and therefore a different mod manifest and package hash.

| Local build | Bytes | SHA-256 |
| --- | ---: | --- |
| Classic `0.2.0-classic.dev3` | 215,994 | `10e3740a9e02fc215831e36deb68dc29a5f8afdc28e10209c26ed779acdf2824` |
| Same source with `--zero-geology` | 216,065 | `bac211b7138c5b70bedd926578fa36398cab3d7c8307f161943d3904fbb8a073` |

Three stages, including one from the player's fresh 26.3 installation,
matched the original Classic package byte for byte. Each archive in the
table contained 148 files including all three licenses. The negative tests rejected a changed
file, omitted and extra entries and an existing archive.
