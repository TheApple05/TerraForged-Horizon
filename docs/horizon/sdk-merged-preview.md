# TerraForged Classic dev5 on Horizon 26.3

These measurements isolate the loading fix before the move to
[dev6 on unmodified Horizon](https://github.com/TheApple05/TerraForged-Horizon/blob/2de1fe417eab0d27d74274610bc791628767c15c/horizon/native-sdk/README.md).

Use **TerraForged Classic** for the fixed terrain and its 17 biome variants.
Use **TerraForged** to edit a new world's terrain. Start in a fresh Windows
x64 developer instance. Keep older worlds and their runtimes together.
The [build instructions](https://github.com/TheApple05/TerraForged-Horizon/blob/fd0d9705680c6fb538440076f2f570547e1166a0/horizon/native-sdk/README.md#build-classic-dev5)
pin the source for offline singleplayer.

## What changed

The [biome mapper](https://github.com/horizon-rust/horizon/pull/20273),
[feature queries](https://github.com/horizon-rust/horizon/pull/21911)
and [spawn center](https://github.com/horizon-rust/horizon/pull/21925)
are in [Horizon at `1b53178`](https://github.com/horizon-rust/horizon/commit/1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a).
This is the control for the measurements here. Dev5 adds the
[stronghold change](https://github.com/horizon-rust/horizon/pull/24036)
at `c4ece74512`. The [upstream merge](https://github.com/horizon-rust/horizon/commit/3edd64cf965d345b02fd1ffa98d76e25e9229591)
has the same patch ID. Dev5 uses the earlier base so the comparison
isolates this one change. It can check the search squares near a chunk without
waiting for every stronghold. The idle worker can stop between searches
after a world closes. A request for every position still does the full
search. When a structure terrain provider is present or an exclusion
names a concentric set, Horizon keeps the original full lookup.

Both mod packages contain the [same tile cache optimization](sdk-load-save.md)
and the same terrain code. The only changes across their 148 files are the
package version and engine revision in the manifests. This separates the
engine change from the cache improvement measured earlier.

## Where the delay went

The worst delay occurred when a world spawned near a possible stronghold.
On seed `3996` with Continent size 5300, the median time from Create
to a settled view fell from **108.38 seconds on the upstream build to
8.08 on dev5**. The game can show the player much earlier. The controller
also checks pending work, terrain loading and a minimum number of chunks.

These are local offscreen runs on Windows x64 with a 30 FPS cap, render
distance 6 and simulation distance 12. Each process created a world,
tested survival and respawn, saved it, reopened it and saved it again.
It then repeated the sequence with seed `3244`. Each build ran three
times. Other builds were running during the first upstream test.
The OS and driver caches were left in place.

| Seed and action | Upstream | Dev5 |
| --- | ---: | ---: |
| 3996 · Create until `horizon-ctl wait-ready` | 108.38 s | 8.08 s |
| 3996 · First Save and Quit | 0.75 s | 0.75 s |
| 3996 · Select and reopen | 6.59 s | 6.52 s |
| 3996 · Reopen through return to title | 93.77 s | 7.77 s |
| 3244 · Create as the second world | 6.34 s | 12.78 s |
| 3244 · Reopen through return to title | 7.55 s | 7.05 s |

Each row is the median of the three observations. The total includes
the extra wait in the third trial. The two immediate exits after reopening
3996 took 84.77 and 87.17 seconds upstream, with eight and four chunks
pending. Dev5 took 0.77 and 1.25 seconds, with zero and 24 pending.
In the third run we waited for two readings with no pending chunks or
streaming work before saving. That wait took 121.20 seconds upstream and
1.64 on dev5. The exits themselves then took 0.78 and 0.77 seconds.
The wait for generation explains why a long delay could look like slow
storage. A normal first save was already fast.

In a fresh process with 3244 first, creation took 18.12 seconds upstream
and 18.25 on dev5. On each client the idle thread had already spent over
11 CPU seconds searching when we saved. On the upstream client it was
still active 14.31 seconds after the title appeared. Dev5's thread had
exited by the sample at 0.83 seconds.

### Does the order matter?

There was a regression in the 30 FPS sequence. On all three runs the view
for 3244 took longer to settle immediately after testing 3996. That result
did not hold across all opening orders. In a separate run that created 3244
twice, the first views settled in 13.09 seconds upstream and 14.25 on dev5.
The second took 11.86 and 7.17 seconds respectively. We sampled the client
roughly four times a second during these additional tests.

With a 60 FPS cap and 3996 first, the client reported a player in the
playing screen by 5.24 seconds upstream and 5.13 on dev5. The readiness
check passed at 103.14 and 10.48 seconds. The next 3244 world had a
player by 4.59 and 4.69 seconds, with readiness at 7.30 and 8.19.
The cap is a maximum. The idle upstream client reported 30 FPS at the
end of the long load. These checks show where the time was spent.
They do not isolate the reason for the difference on 3244.

## Check edits across a restart

In separate worlds at distance 12, we waited for the edit area to load,
filled a 128 × 128 layer with glass, added a gold marker and gave the
player three diamonds. We checked 73 points in the client and read every
edited block from the closed save. We stood on the glass at
(8544.5, 251, 12288.5) before saving so the player's location could be
checked exactly.

| Action | Upstream | Dev5 |
| --- | ---: | ---: |
| Create a fresh world | 130.14 s | 28.06 s |
| Save the edit | 0.78 s | 0.75 s |
| Reopen in a second process | 41.42 s | 12.20 s |
| Save and Quit after checking the edit | 63.48 s | 0.73 s |

Both retained the exact position, all 16,384 glass blocks in 64 chunks,
the marker and the active player's inventory. The clients reported three
and zero pending chunks respectively at the final exit. Across 121 central
chunks, all 185,856 biome samples and all structure starts and references
agreed. Of 11,894,784 block IDs, 78 differed, including dirt, grass and
leaves. These were played worlds with simulation running.

Two earlier checks had surprises. A player on the ground in an upstream
world moved about 3.6 blocks between the saved position and the first
inspection after reopening. The cause was not isolated. A ground-level
restart on dev5 preserved the observed position. In a separate dev5 run
one corner still appeared as air in a client query soon after the fill.
All 16,384 glass blocks were present on disk. All 73 points, including
that corner, showed glass when we reopened that same save. The paired
test above checked the area before filling and again before saving.

## A deliberate stronghold lookup

The search is deferred. In an existing world near the stronghold, the
old client took 120.41 seconds to reopen in a fresh process. Dev5 took
9.16. The first `/locate structure minecraft:stronghold` then took 1.36
seconds upstream and **94.09 seconds on dev5**. The initial dev5 attempt
via `horizon-ctl command` hit its ten-second server timeout. For the
paired measurement we sent the command through chat and waited for the
response. Both returned (8128, 11744), 136 blocks away. Saving after the
response took 0.77 and 0.75 seconds. A second reopen took 121.48 and
8.55 seconds respectively.

We compared the 15 × 15 chunks centered at (501, 739). All 345,600
biome samples, structure starts and references agreed, including the
137-piece stronghold at (508, 734). Five of 22,118,400 block IDs differed.

## Ordinary worlds

We used seed 77 with the normal preset. For each engine revision we ran
the same native client executable twice, once with no native mods and
once with TerraForged. We left the player near spawn and used Horizon's
`--pregen` option to generate chunks before visiting them.

```text
/execute in minecraft:overworld run pregen start 16 square 2840 7320
/execute in minecraft:the_nether run pregen start 16 square 620 -504
/execute in minecraft:the_end run pregen start 16 square -2600 3176
```

Wait for all nine chunks in each dimension before starting the next job.
The resulting 27 chunks matched in every decoded block state, biome,
structure start and reference. The same comparison also passed between
the two modded builds. All four worlds used the same settings and spawn
(0, 97, 0).

In the played Normal worlds on the upstream control we found two state
differences at (2863, -55, 7337) and the block directly above. One client
had obsidian and water, the other lava and air. The remote test above
had lava and air in both. The dev5 played sample matched in all 27 chunks.

## Classic trip

The dev5 client visited all 17 reference locations and 156 additional
regions in one session lasting 106 minutes 47 seconds. The paired test
with three placement counts set to zero matched all 17 biome samples.
Bryce changed 77 columns, Stone Forest 105 and marshland 123. The client
saved in 1.11 seconds and returned to (1277960, 220, -1916920) after
a full restart. We reopened the two same-seed editable worlds in reverse
order and checked that their saved settings stayed separate.

Against dev4, the central nine chunks at each stop agreed in all 2,391,552
biome samples. There were 4,532 different block IDs out of 153,059,328.
The exact structure check found one differing field. In the mineshaft
starting at chunk (60417, -90625), corridor 109's `hps` flag changed
from 0 to 1. All 1,435 pieces across 15 starts had matching IDs, bounds,
orientation and depth. The references matched. Both saves contained
one spawner in that corridor and its cave-spider block entity at
(966745, -1, -1449970). This leaves one saved metadata difference.

## Installed preview

Two local native builds of the same HMOD produced different DLLs.
For the dev5 comparisons we copied the complete player version into the
isolated test installation and matched all 3,159 files. The client and
loaded TerraForged module were checked at runtime. The unmodified
Horizon control used its own matching native build.

We also launched the player installation itself through Horizon launcher
0.2.109. With saves directed to a disposable game folder, the same edit
test took 34.88 seconds to create and 12.81 to reopen in a new process.
Save and Quit took 0.72 and 0.73 seconds. All blocks, the marker, inventory,
spawn, world settings and exact position passed the checks above. The
real profile retained its first-run accessibility choices.

## Reproduce the comparison

1. Build both targets in the [dev5 SDK guide](https://github.com/TheApple05/TerraForged-Horizon/blob/fd0d9705680c6fb538440076f2f570547e1166a0/horizon/native-sdk/README.md).
   For the original control metadata, use the [dev4 staging scripts](https://github.com/TheApple05/TerraForged-Horizon/tree/c89c27b7bb05670cea2c9c0da0b5cc8d999f936f)
   on Horizon `1b53178`. Run each package with its matching engine,
   launcher data and prepared 26.3 resources in a separate directory.
   Use optimized native builds. Enable no other mods or datapacks.
2. Choose Survival, allow commands, set render distance to 6 chunks
   and simulation distance to 12. Use **TerraForged** and change Continent
   size to 5300. Create seed `3996`, inspect the spawn, run `/kill @s`,
   respawn, save and return to the title. Reopen from Singleplayer and
   save again. Repeat with `3244` as a control.
3. At render distance 12, follow the [64-chunk edit](sdk-load-save.md#run-it-again)
   on a fresh world with the same settings. Wait for the edit area to
   load before the fill. After editing, use `/tp @s 8544.5 251 12288.5`
   to stand on the glass. Save and Quit, close the client, start a second
   process and verify the edit in game and on disk.
4. In another fresh `3996` world at distance 12, enter spectator mode.
   Run `/tp @s 8024.5 152 11832.5 135 24`. Wait for two readings with at
   least 625 chunks and no pending chunks. Save the world and open it
   in a fresh process. Send `/locate structure minecraft:stronghold`
   through chat, then Save and Quit, reopen and save again. Check the
   start in chunk (508, 734) after each save.
5. Use the [paired Classic worlds](sdk-classic-check.md#reproduce-the-paired-worlds)
   at seed `8675309`. The control changes only the placement counts for
   Bryce, Stone Forest and marshland. Try the editable preset at both
   5300 and 3000 with that same seed and reopen all three in reverse order.

## Build identity

| Input | Local value |
| --- | --- |
| Control Horizon commit | `1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a` |
| Stronghold patch | `c4ece74512289ee527fcba7d1425fcdf53e6ef66` |
| Integrated tree | `1df7def398ebd4afa9c08a637fa3f22e85757b63` |
| Local merge commit | `a056563ed7074d94c06ea134eaab1b5f7bd5c78a` |
| Dev5 archive | `0.2.0-classic.dev5` · 216,281 bytes |
| Archive SHA-256 | `01d78aa19302384e5b19154b9c141ff514cbb778fe29a637246cb97f3b3299e4` |

Two fresh packages of the same local merge matched byte for byte.
Both included the three license files. A new merge can change the commit
ID and therefore the package hash. Match the tree, build the game and
stage the mod from that checkout. Keep the locally prepared game files,
archive and saves private.
