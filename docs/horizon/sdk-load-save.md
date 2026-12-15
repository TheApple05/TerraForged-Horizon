# Load and save check for TerraForged Classic dev4

On seed `3996` with continent size `5300`, world creation time fell from
335 seconds to 11 seconds. Save and Quit just after reopening fell from
245 seconds to 1.33 seconds. A second process on dev4 measured 10.53
and 0.75 seconds respectively. These are local Windows x64 timings on
a busy computer. World creation, opening a save and returning to the
title are separate measurements.

## Why this seed was slow

The stored world spawn was (8544, 63, 12288), in chunk (534, 768).
The initial candidate for stronghold 43 was (501, 739). Generating the
area around spawn also checks structure references outside the visible
chunks. Horizon previously allowed extra reach for unrelated exclusion
zones. If even one search square could be relevant, it resolved every
square, up to 128 × 57 × 57 biome samples. TerraForged can need a new
terrain tile for those distant samples. This work could keep the client
busy even when it reported zero pending chunks.

The [Horizon change](https://github.com/horizon-rust/horizon/pull/24036)
resolves only the searches that could affect the current chunk, including
exclusion chains. Each result is shared. A complete lookup can finish the
rest and return an ordered list. A background worker stops between
searches when its world closes. The mod separately avoids reordering the
tile cache when the most recently used tile is hit again. Both changes
keep the existing save format, cache capacity and terrain settings.

## Run it again

1. Use [the dev4 checkout and its engine instructions](https://github.com/TheApple05/TerraForged-Horizon/blob/c89c27b7bb05670cea2c9c0da0b5cc8d999f936f/horizon/native-sdk/README.md).
   For the older build use [the dev3 checkout](https://github.com/TheApple05/TerraForged-Horizon/tree/e119a7662184626874478ad2fbf0f26063db44fb).
   Keep separate build targets, installations and disposable game folders.
2. Start fresh processes with the same prepared 26.3 resources. Use the
   **TerraForged** preset in Survival, enable commands, and set Continent
   size to 5300. Use seed 3996. Measure Create New World until
   `horizon-ctl wait-ready` returns. Inspect the player, run `/kill @s`,
   respawn and wait for player control. Time Pause through Save and Quit
   until the main menu appears.
3. Reopen the same world from Singleplayer. Include selecting the save
   and waiting for the player in the reopen time. Check health and
   position, then immediately save and return to the title. Create a
   control with seed 3244 and the same settings. Repeat 3996 in another
   new world. Keep the creation and reopen exits separate.
4. In a fresh 12-chunk test world at the original spawn, use
   `/fill 8480 250 12224 8607 250 12351 minecraft:glass`,
   `/setblock 8546 249 12290 minecraft:gold_block` and
   `/give @s minecraft:diamond 3`. Save normally and exit the application.
   Compare separate copies after opening them in fresh processes.
   Read the active inventory using `singleplayer_uuid` in `level.dat`.
   The offline runtime can keep another player record with the same inventory.

The tests used the actual optimized client and TerraForged library in
offscreen developer singleplayer at 1280 × 720, with Vulkan, simulation
distance 12 and a 30 FPS cap. The main series used render distance 6.
Application startup and mod compilation are excluded. Other builds and,
during some tests, separate game clients were active on the same machine.

| Action | dev3 | dev4 | dev4 repeat |
| --- | ---: | ---: | ---: |
| Create 3996 | 335.02 s | 11.02 s | 10.53 s |
| First Save and Quit | 0.94 s | 0.81 s | 0.78 s |
| Reopen 3996 | 11.20 s | 9.89 s | 8.27 s |
| Save and Quit after reopening | 244.70 s | 1.33 s | 0.75 s |
| Create 3244 | 11.70 s | 9.14 s | 7.08 s |
| Save and Quit on 3244 | 0.86 s | 0.78 s | 0.80 s |

Both builds showed zero pending chunks for the expensive same-process
exit on 3996. Whole-client CPU time for that exit fell from 445.92 to
1.88 seconds. Another dev3 process had missed a 480-second creation
deadline and took 295.77 seconds to save after reopening. The table uses
the run with a complete creation time.

The [previous check](sdk-classic-check.md) also found slow exits at
render distance 4. On dev4, returning to the title after reopening took
0.74 seconds with simulation distance 5 and 0.80 seconds with 12.
All eight exits in those two sessions took 0.73 to 0.84 seconds.

## Saved data

Two fresh processes opened matching copies of the same 32-file edited
dev3 save at render distance 12. The original remained unchanged.

| Action | dev3 | dev4 |
| --- | ---: | ---: |
| Open the copy | 99.95 s | 15.06 s |
| Save and Quit | 91.59 s | 0.83 s |

At exit dev3 still reported 132 pending chunks. Dev4 reported zero.
Both retained all 16,384 glass blocks across 64 chunks, the marker,
three diamonds, player position, health, world spawn and settings.
The 308 configured Overworld nodes kept the 5300 override. All 863
previously complete chunks stayed complete, with matching biome samples,
structure starts and references. Across 84,836,352 block IDs, 2,254
changed on dev3 and 833 on dev4. The changes included fluids, fire,
leaves and grass in these live worlds. This is a copy test. Horizon
logged the version change. Use fresh worlds and keep earlier saves with
their original runtime.

The installed developer launcher also opened a new disposable world at
render distance 12 in 22.64 seconds. Save and Quit took 0.81 seconds
with the edits above. A new launcher process reopened the same world in
12.36 seconds and saved in 0.78 seconds. Independent reads confirmed
all edits after both saves.

## Generation checks

- On Classic seed 8675309 I revisited 17 biome samples and travelled to
  156 other regions. After 45 minutes of exploration, Save and Quit
  took 1.19 seconds. Reopening took 18.86 seconds and saving again took
  2.05 seconds. In 1,557 central chunks compared with the earlier run,
  all 2,391,552 biome samples, structure starts and references agreed.
  Of 153,059,328 block IDs, 1,985 differed. These were live worlds, so
  the comparison does not establish identical block generation.
- I repeated the 17 locations with the same client and a control package.
  Only three placement counts changed to zero. All 17 saved biome checks
  passed. With placement enabled the sample chunks had changed columns
  at Bryce (77), Stone Forest (105) and marshland (124). The screenshots
  showed terracotta pillars, tree-topped stone columns and patches of clay,
  dirt and gravel. Other decoration ran in both worlds, so these counts
  differ from the [isolated placement test](sdk-classic-check.md#separating-placement-from-later-changes).
- Two other matching copies started at the old spawn. In spectator,
  `/tp @s 8024.5 152 11832.5 135 24` took 283.95 seconds on dev3 and
  14.63 on dev4 to reach a loaded view at render distance 12. All
  345,600 biome samples and every structure start and reference in 225
  central chunks agreed, including the entire 137-piece stronghold at
  (508, 734), a mineshaft and a desert pyramid. Of 22,118,400 block IDs,
  1,252 differed, mostly water and lava.
- On seed 3244 I waited until the idle ring search had consumed CPU,
  then saved. The old worker was still running 14.4 seconds after the
  menu appeared. The new one was gone by 2.08 seconds. In another
  process I created Classic and both 5300 and 3000 editable worlds with
  seed 8675309, then reopened all three in reverse order. Each kept its
  own spawn, biome source, settings and position. The idle search
  stopped after every world.
- In a separate engine-only check with vanilla terrain, the Java 26.3
  oracle and two Rust workers agreed on all 640 ordered stronghold
  positions for five seeds. Matching 35 starts also gave the same
  5,215 piece bounding boxes in order. For a single worker, the median
  call to generate the 43rd stronghold's start fell from 2,828.21 ms to
  22.10 ms. Requesting the entire list afterwards took 2,686.24 ms
  on the patched engine. This defers work until a full lookup needs it.
- A separate optimized cache loop used 2,097,152 hits, 32 resident tiles
  and six alternating rounds. With 32 calls per selected tile, the median
  fell from 142.86 to 63.86 ms. This loop measures only warm cache hits.
  The client times above include both changes.

## Build identity

| Component | Local test |
| --- | --- |
| Launcher | Horizon 0.2.109, unsigned developer install |
| Package | `0.2.0-classic.dev4`, 216,280 bytes |
| Package SHA-256 | `54f0834f84d81b8f0e84eb08454d5bb574aeef27a7f515ec312d245473dda058` |
| Combined engine commit | `a3a82fa6b5e2176454be222cb157c864655308e8` |
| Combined engine tree | `5b36aff58ed1d191137e7c86aa74f1f930e71508` |
| Installed version | `native-a3a82fa-dec284762d04` |
| Route | Optimized prebuilt API |

The engine includes the [first search patch](https://github.com/horizon-rust/horizon/commit/5df23cc4ec536439ea325942bff5e5a6990b0084).
The later safeguards for per-chunk structure terrain and for exclusion
rules that target concentric sets are outside this build. Use this
version only with the included presets and no extra packs.

Two fresh stages produced identical archives. Of 148 files, only the
two manifests and the tile cache implementation changed from dev3. All
three license files were present. Replaying the merge can change the
commit and package hash. Match the source tree and test that build
with its own package. Keep game-derived resources and saves private.
These checks cover offline Windows singleplayer. Signed-in Play, a
published Nightly with all the APIs and general save migration remain
separate work.

## Check against merged Horizon

All eight SDK tests passed on [the first upstream commit with all three APIs](https://github.com/horizon-rust/horizon/commit/1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a).
The exact-build packer for that checkout produced a 148-file HMOD.
Compared with dev4, only the Horizon revision in `horizon-mod.toml`
changed. The performance numbers above belong to the optimized dev4
client. The upstream commit used for this package predates the search fix.
