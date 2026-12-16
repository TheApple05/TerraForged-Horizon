# Classic dev8 on Windows

Use a **fresh singleplayer world**. [Build Classic](../../horizon/native-sdk/README.md#build-classic-dev8)
with the exact [Horizon revision](https://github.com/horizon-rust/horizon/commit/1daf1291092fefb78a223b81972bbe8bdea728a8)
and Minecraft Java Edition 26.3 resources from your own installation.
For the fixed biome tour, choose **TerraForged Classic** and seed
`8675309`. For the terrain editor, create a second world and choose
**TerraForged → Customize**.
Classic uses fixed settings so its terrain, biomes and decoration agree.

This is a local Windows x64 Vulkan test of
[Classic source c5248e5](https://github.com/TheApple05/TerraForged-Horizon/commit/c5248e5a134fb2a6f0e06b4a81085c1e6cd0cb76).
It uses the [stronghold search](https://github.com/horizon-rust/horizon/pull/24036)
and [singleplayer chunk delivery](https://github.com/horizon-rust/horizon/pull/24539)
changes merged upstream. The official launcher can run this unsigned
developer build. A public release still needs a published game and
matching native SDK, followed by the same checks on that installation.

## Time to play

The official launcher (0.2.110) started the optimized native module.
An authenticated session used a fresh profile. The selected account matched
the saved owner and player. We checked the marker, player position, three
diamonds and full health after a complete client restart. Separate offline
tests used their own folders. The controller drove the client offscreen
at 1280 × 720. These first measurements used a 30 FPS cap, render
distance 12 and simulation distance 12. Times are in seconds, one run
per row.

| Preset and seed | Create | Save and Quit | Reopen in a new process | Save and Quit |
| --- | ---: | ---: | ---: | ---: |
| Classic, 8675309, signed in | 7.76 | 0.718 | 6.55 | 0.735 |
| Editable, 3996, size 5300, offline | 15.41 | 0.796 | 9.62 | 2.734 |

Readiness measures time from Create or world selection to player control.
Surrounding terrain can keep loading. Application startup and compilation
are separate. On 3996 the save retained all 16,384 edited glass blocks in
64 chunks, a gold marker, three diamonds and all 308 configured terrain
nodes. We also checked 73 locations in the reopened client.

### Repeating the slow seeds

The [earlier load test](sdk-load-save.md) recorded 335.02 seconds to
create editable seed 3996 and 244.70 seconds for Save and Quit just
after reopening. Those incidents predate the stronghold fix. The
following medians use the same two seeds at continent size 5300 in
three independent processes per build. Set render distance 6, simulation
distance 12 and the FPS cap to 30. Use fresh worlds and call
`horizon-ctl wait-ready` after creation. Check a survival respawn, save
and reopen. In the first two runs, exit immediately after reopening.
In the third run, wait for streaming to finish. Reopen times include
menu navigation. The round trip ends when the title screen returns.

| Build | Seed | Create | First save | Reopen | Second save | Round trip |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dev6 | 3996 | 14.48 | 0.734 | 5.781 | 0.797 | 8.625 |
| dev8 | 3996 | 8.05 | 0.750 | 6.593 | 1.375 | 8.297 |
| dev6 | 3244 | 6.39 | 0.734 | 5.578 | 0.765 | 6.343 |
| dev8 | 3244 | 5.23 | 0.719 | 6.125 | 0.719 | 6.844 |

The dev8 exits after reopening 3996 took 2.078, 1.375 and 0.735 seconds.
A fourth dev8 process reversed the seed order. The second saves took
0.718 seconds on 3244 and 0.734 on 3996. Each run preserved the recorded
spawn, respawn position and settings. The long stall did not recur.

At render distance 12 the first explicit stronghold lookup on 3996
still took 98.03 seconds. From (8024, 152, 11832) the command
`/locate structure minecraft:stronghold` found (8128, 11744). The saved
start matched the dev6 hash and retained all 137 pieces after reopening.
Save and Quit took 0.735 seconds after the lookup and 0.734 after
reopening.

## Loading saved scenery

Each build ran once per frame cap, starting from an independent copy of
the same closed 1,686-file Classic world. Both distances were 12. The
comparison uses [dev6](https://github.com/TheApple05/TerraForged-Horizon/commit/2de1fe417eab0d27d74274610bc791628767c15c)
at the stronghold merge and dev8 at the delivery merge. Other Horizon
commits landed between them. These are end-to-end observations on a
shared Windows machine.

| FPS cap | Median travel, dev6 | Median travel, dev8 | Final save, dev6 | Final save, dev8 |
| --- | ---: | ---: | ---: | ---: |
| 30 | 62.930 | 5.046 | 0.735 | 1.594 |
| 60 | 32.742 | 5.695 | 0.703 | 0.719 |
| 120 | 33.501 | 5.204 | 0.719 | 0.703 |
| 120, ticks frozen during travel | 35.297 | 7.766 | 0.703 | 3.531 |

To repeat, visit the following locations in a spectator world, return
to block (1277960, 220, −1916920), save, exit and make a fresh copy
per run. Open the copy and wait for the view to settle before the first
move. Use daytime and clear weather. For the last row, run `/tick freeze`
immediately before the four moves.

```text
/tp @s -118531.5 136 -107011.5 135 19
/tp @s 100800.5 133 -100477.5 -45 29
/tp @s -102527.5 81 -26551.5 -135 24
/tp @s 2288.5 150 -6648.5 135 23
```

Time each move through two stable readings at least 450 ms apart.
Require at least 625 chunks, no pending chunks or uploads, no streaming
work other than meshing, and drawn terrain sections. Check the player
position and loaded center, then probe the 3 × 3 grid at Y 64 with
offsets −112, 0 and 112 on both axes. Report the median of the four
moves. In live dev8 runs the center arrived within 1.02 seconds at
each stop. Bryce still took 27.67–28.59 seconds for the surrounding
view. The travel improvement does not make every save faster.

We compared 25 × 25 saved chunk grids at the four stops. Across all
2,500 complete chunks per cap, biomes, structure starts and reference
sets matched. With ticks frozen, the block states also matched. With
live simulation 11,361, 8,134 and 8,532 states differed at 30, 60 and
120 FPS respectively, including fluids and vegetation.

### New terrain

A separate 120 FPS run started with empty world folders. Creation time
went from 26.48 to 7.31 seconds and median travel from 34.79 to 11.93.
The first comparison found eight incomplete chunks at the outer edge
of Bryce. Entering the neighboring area in a copy completed all eight.
All 2,500 chunks then matched on biomes and structure references. There
were 21,704 different live block states.

The strict structure comparison still differed in one field. In mineshaft
piece 46 at chunk (−7416, −6679), the saved
[spider placement flag](https://github.com/horizon-rust/horizon/blob/1daf1291092fefb78a223b81972bbe8bdea728a8/crates/horizon-world/src/worldgen/structure/mineshaft.rs#L571-L576)
was 1 on dev6 and 0 on dev8. The piece bounds matched. The client and
saved data confirmed the cave-spider spawner at (−118657, 17, −106789)
on dev8, matching dev6. Exactly one such spawner was present in the
entire corridor after the revisit.

## World settings and survival

All 27 editable settings survived Done, reopening and Re-Create. Cancel
restored the starting values. Reset restored the defaults. The source
world kept all 24 file hashes after Re-Create. Across 16 survival cases
with Classic, default and edited terrain, every observed start and respawn
had full health, ground support and dry standing room. These tests used
render distance 6 and included the two earlier problem seeds `77` and
`-9223372036854775767`. The result covers the tested seeds.

With the same dev8 executable and seed 77, Normal worlds generated with
and without the mod had identical spawn, world settings, block states and
biomes in nine sampled chunks per dimension, including the Nether and End.

## A 45-minute trip

Using the [reference positions](../../horizon/tests/fixtures/classic-runtime-v1/targets.json)
and seed `8675309`, the client visited 17 biome targets, then 156 fresh
central regions in spectator mode at a 60 FPS cap. To repeat the route,
number the additional stops from 1 through 156. At stop `i`, use block
`(8192 * i + 8, 220, -12288 * i + 8)`. We checked that the destination
region file was absent before each move, then waited for a loaded center,
drawing and resident sections, stable counts of at least 625 chunks,
and no pending chunks, uploads or streaming work except meshing.

| Same 173 stops, one run each | dev6 | dev8 |
| --- | ---: | ---: |
| Time to final scheduled stop | 1 h 45 min 53 s | 43 min 37 s |
| Median per stop | 35.39 s | 7.19 s |
| 95th percentile | 42.86 s | 42.83 s |
| Longest wait | 65.61 s, Lake | 83.76 s, Steppe |
| Stops above 30 seconds | 173 | 23 |
| Peak working set | 1,420 MiB | 1,552 MiB |
| Highest private memory sample at scheduled stops | 1,899 MiB | 2,150 MiB |

Dev8 reduced the typical wait. Long stalls are still possible, and
memory peaked higher. The client visited six extra regions and returned
to stop 156 to reach 45 minutes 15 seconds of gameplay. Save and Quit
took 1.25 seconds. We created two editable worlds on the same seed, at
continent sizes 5300 and 3000. A new process opened those in reverse
order, then Classic. All three kept their own settings, world spawn and
position. The final Classic reopen took 16.28 seconds including menu
navigation. The subsequent save took 2.30 seconds.

All nine central chunks per scheduled stop were complete. Across 1,557
chunks, 2,391,552 biome values and 15 structure starts containing 1,435
pieces matched dev6. The structure reference sets also matched. Of
153,059,328 block IDs, 4,652 differed. The largest groups involved lava,
kelp, water, dirt and grass. Simulation times varied across runs.

A wider stage check covered 25 × 25 positions around each scheduled
stop. After the first trip, dev6 had 108,125 complete chunks and dev8
had 108,122. The three remaining chunks were at the feature stage in
corners of regions 6, 52 and 90. All three completed on a separate copy
when visited at the center of the view. Their biomes, structure starts
and reference sets matched dev6. Seven live block states differed.
After closing that copy, the full scan found 108,125 complete chunks.

### Decoration

The [paired-world check](sdk-classic-check.md#reproduce-the-paired-worlds)
matched all 17 saved biome samples. We compared the regular build with a
second package that suppressed the three geology placements. At Bryce
815 terracotta blocks had air at the corresponding control positions.
The equivalent count for Stone Forest was 1,313 stone blocks. At Marshland
the measured materials changed in 123 columns.

A second pair used the [isolated placement test](sdk-classic-check.md#separating-placement-from-later-changes)
at render distance 6. Both had random block ticks disabled and no other
features in the custom biomes. The three material breakdowns, column counts
and maximum changes per column matched the
[0.1.0 reference](../validation/horizon-native-geology-placement-v1.json).
The isolated packages are for testing only.

| Location | Changed columns | Maximum changes per column | Changes to target materials |
| --- | ---: | ---: | ---: |
| Bryce | 81 | 25 | 892 |
| Stone Forest | 89 | 48 | 1,900 |
| Marshland | 126 | 2 | 127 |

## Save boundaries

A copy of an already converted 0.1.0 test world generated across its
old frontier and reopened at the new position. All 1,705 source files
outside the session lock kept their hashes. Of 704 existing Overworld
terrain region files in the copy, 702 were byte-identical. The other
two retained all 855 existing entries. All 673 previously complete
chunks in those files stayed complete, with matching biomes, structure
starts and references. There were 2,763 different live block states.

A different test deliberately interrupted a disposable offline client
during generation with 29 chunks pending. It reopened at the previously
saved position. The glass, marker, three diamonds, settings and full
health survived two further launches. The new destination generated and
saved. A forced stop can still lose uncommitted changes.

The active player ID changed on both offline copies. The old records
remained and the active inventories matched. Horizon
[loads the named player and saves the current profile](https://github.com/horizon-rust/horizon/blob/1daf1291092fefb78a223b81972bbe8bdea728a8/crates/horizon-client/src/lan/playerdata.rs#L130-L172).
The authenticated test retained the selected owner. Keep older worlds
with their original engine. The copy tests do not establish in-place
upgrade support or verify entity ownership.
