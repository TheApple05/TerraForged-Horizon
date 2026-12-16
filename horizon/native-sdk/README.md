# TerraForged Classic on Horizon

This developer branch supplies two world types for **fresh local tests**.
Classic dev8 uses [unmodified Horizon source](https://github.com/horizon-rust/horizon/commit/1daf1291092fefb78a223b81972bbe8bdea728a8)
for Minecraft Java 26.3. Keep the package with the engine that compiled it.
Use a new instance on Windows x64 with Vulkan. Keep existing saves with their
original launcher, including worlds from 0.1.0.

- **TerraForged** keeps the vanilla biome source. Customize edits the new
  Overworld's terrain. Done commits the draft, Cancel discards it and Reset
  clears the overrides. This build includes the
  [Re-Create fix](https://github.com/horizon-rust/horizon/pull/20244).
- **TerraForged Classic** uses the bundled terrain, 17 biome variants, Bryce
  and Stone Forest pillars and a marsh surface feature. It has no editor.
  Feature placement can read the seed but cannot recover a world's density
  settings. A fixed preset keeps terrain, biome and pillar sampling aligned,
  including when two worlds share a seed.

Both presets use the seed and the saved continent settings for the initial
spawn search. TerraForged first tries the Java reference center. When the
terrain model predicts no land nearby, it checks surrounding continents and
suggests the nearest suitable center. Horizon still picks the column and
height. This is a hint. It cannot guarantee safe ground for every seed.
Loading a world with an established spawn keeps it.

## Build Classic dev8

The [biome mapper](https://github.com/horizon-rust/horizon/pull/20273),
[feature queries](https://github.com/horizon-rust/horizon/pull/21911),
[preset spawn center](https://github.com/horizon-rust/horizon/pull/21925),
[stronghold search](https://github.com/horizon-rust/horizon/pull/24036)
and [local chunk delivery](https://github.com/horizon-rust/horizon/pull/24539)
are all in this commit. From the TerraForged repository, check out Horizon once.

```sh
git clone --no-checkout https://github.com/horizon-rust/horizon.git horizon-classic-test
git -C horizon-classic-test switch --detach 1daf1291092fefb78a223b81972bbe8bdea728a8
```

Build Horizon from this checkout and prepare its Minecraft Java 26.3
resources locally. The SDK check and the packer both require this exact
revision with clean tracked files. Use the prepared resource directory
in the staging command below.

```sh
cargo fetch --locked --manifest-path horizon-classic-test/Cargo.toml
python horizon/tools/check_native_sdk.py --horizon horizon-classic-test --output build/qa/sdk-check
python horizon/tools/stage_native_sdk.py --horizon horizon-classic-test --resources /path/to/prepared/26.3 --output build/qa/sdk-mods/terraforged --pack
```

With `--pack`, staging writes `build/qa/sdk-mods/terraforged.hmod` next
to the project directory and prints the package SHA-256. The script
uses the checked-out Horizon packer, compares every member with the
fresh stage and refuses to replace an existing archive. Omit the flag
if you only need the project. Choose a new output directory for each run.

## Try it in a local launcher instance

Follow Horizon's [developer build instructions](https://github.com/horizon-rust/horizon/blob/1daf1291092fefb78a223b81972bbe8bdea728a8/docs/modding/src/how-to/native-mods/07-local-developer-builds.md).
Use an isolated launcher home and game folder. Build both the game and
the client SDK from the pinned checkout. On Windows our developer game
used Rust 1.99.1 MSVC. The native SDK and mod used Rust 1.99.1 for
`x86_64-pc-windows-gnu` with MinGW. Use the launcher-matched toolchain
for `python tools/prebuilt_game.py build SDK_FOLDER`. Run that command
from the Horizon checkout with a separate Cargo target directory for
each toolchain. Use `python tools/prebuilt_game.py exports SDK_FOLDER`
to check the Windows DLL limits.

After developer installation and preparation, create a fresh instance.
Put just `terraforged.hmod` under its `horizon-native-mods` directory.
Enable `mod.terraforged:true` in that instance's `horizon-mods.txt`.
Set `HORIZON_LAUNCHER_DEVELOPER_SDK` to the absolute SDK path in the
test process. Native mods run with your account's permissions. Review
the source before trusting either unsigned build.

```sh
horizon-launcher native-build --instance INSTANCE --version DEVELOPER_TAG --trust-native-code --profile optimized
horizon-launcher play --instance INSTANCE --version NATIVE_TAG
```

Use the developer tag returned by installation and the native tag
returned by the build. For an offline developer installation set
`HORIZON_LAUNCHER_DEVELOPER_OFFLINE=1` in the test process. Published
game builds use normal sign-in. Keep the package local because staging
uses settings from your game installation. Keep 0.1.0 saves on their
matching runtime. See the [Classic client check](../../docs/horizon/sdk-classic-check.md)
for survival, decoration and copied-save comparisons.

## What was checked in dev8

On Windows x64 all eight SDK tests passed. Three stages of
`0.2.0-classic.dev8` produced identical HMODs with 148 files each.
One used freshly prepared resources from the pinned engine.
The packaged files matched the staging directory, including all three
licenses. Compared with dev7, only the package version and the engine
revision changed in the two manifests. To reproduce the exact archive
hash below, preserve the Windows CRLF line endings of the license files.

| Archive | Value |
| --- | --- |
| Size | 216,279 bytes |
| SHA-256 | `7095b189d954223c8fa1e7af3d2ec64e962346728d56202616c8b94d0530dbf5` |

The [Windows playtest](../../docs/horizon/sdk-classic-dev8.md) covers
the authenticated launcher, all 17 biome targets, the three isolated
placement comparisons, 27 editor controls, a long trip and recovery.
Dev8 still needs a matching published game and SDK for release.

## Earlier dev6 tests

The following measurements used the [dev6 build](https://github.com/TheApple05/TerraForged-Horizon/blob/2de1fe417eab0d27d74274610bc791628767c15c/horizon/native-sdk/README.md)
at [the stronghold merge](https://github.com/horizon-rust/horizon/commit/3edd64cf965d345b02fd1ffa98d76e25e9229591),
before the local chunk delivery change.

### How long does a world take to load?

On this Windows x64 machine, we created worlds with the same two seeds
three times per build. Creation ends when `horizon-ctl wait-ready`
succeeds. A player can appear sooner and distant terrain can continue
to load afterwards. We used the editable preset at continent size 5300,
render distance 6, simulation distance 12 and a 30 FPS cap. These are
medians from local offscreen singleplayer sessions.

| Action | [Earlier Horizon](https://github.com/horizon-rust/horizon/commit/1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a) | Dev6 |
| --- | ---: | ---: |
| Create seed 3996 near a stronghold search area | 108.38 s | 14.48 s |
| First Save and Quit | 0.75 s | 0.73 s |
| Reopen seed 3996 | 6.59 s | 5.78 s |
| Reopen through return to title | 93.77 s | 8.63 s |
| Create seed 3244 second | 6.34 s | 6.39 s |

The two immediate exits after reopening 3996 took 84.77 and 87.17
seconds on the earlier build. Dev6 took 0.81 and 0.80 seconds. The
third run on each build waited for the chunk queue to clear before
saving. The wait alone took 121.20 and 6.23 seconds respectively.
Background load varied and the first control run overlapped a build.
The two revisions include other changes. The
[dev5 comparison](../../docs/horizon/sdk-merged-preview.md) isolates
the stronghold optimization on the earlier base.

We checked the player installation with a disposable game folder.
At render distance 12, create took 41.66 seconds and a fresh process
reopened the edited world in 12.73. The two saves took 0.75 and 0.72
seconds. All 16,384 glass blocks in 64 chunks, the marker, three
diamonds, player position, world spawn and generator settings survived.

We sent `/locate structure minecraft:stronghold` through in-game chat
in two fresh worlds. The command took 47.30 and 87.17 seconds after
the view filled. Both times it reported (8128, 11744), 136 blocks
away. The saved start at chunk (508, 734) retained all 137 pieces
after reopening. Ordinary chunk generation checks nearby candidates.
An explicit lookup can still search all 128 positions.

On Normal seed 77 the same client with and without TerraForged produced
identical block states, biomes, structure starts and references in the
27 pregenerated chunks we compared across all three dimensions.

Use the [archived dev5 instructions](https://github.com/TheApple05/TerraForged-Horizon/blob/fd0d9705680c6fb538440076f2f570547e1166a0/horizon/native-sdk/README.md)
to repeat the isolated comparison.

### What survived the trip?

The Classic world at seed `8675309` started on the snowy ridge. After
death, the player respawned on leaves with full health. We visited the
[17 reference sites](../../docs/horizon/sdk-classic-check.md#reproduce-the-paired-worlds)
and 156 more regions in 105 minutes 53 seconds at render and simulation
distance 12. The client saved in 1.02 seconds. A fresh process opened
the editable worlds in reverse order, checked their different settings,
then restored the final Classic position (1277960, 220, -1916920).

A distant teleport can still leave the view filling in. On the 156
new regions it took a median of 35.38 seconds at a 60 FPS cap to
observe two stable readings with at least 625 chunks, a loaded center
and visible terrain. Some meshes could still be building. The dev4
run on an earlier engine took 7.61 seconds at a 30 FPS cap. The
settings and engine both changed. This measures the whole view after
a large jump, separate from normal world loading and Save and Quit.

All 17 biome checks passed. The paired control disabled the three
placement counts. In the target chunks, the feature materials changed
in 77 columns at Bryce, 105 at Stone Forest and 121 in marshland.
On the Normal preset, the visited samples matched in all 27 chunks
with and without the mod.

The central nine chunks at each stop matched dev4 at all 2,391,552
biome samples. Of 153,059,328 block IDs, 4,493 differed. The strict
structure comparison found one different field, the `hps` marker in
mineshaft corridor 109 at chunk (60417, -90625). Both saves held the
same cave-spider spawner and block entity at (966745, -1, -1449970).
All 1,435 pieces in 15 starts matched in geometry and references.
The dev5 and dev6 starts matched in every saved field.

For the optional 0.1.0 placement regression, use
[`--isolated-placement`](../../docs/horizon/sdk-classic-check.md#separating-placement-from-later-changes)
on both test stages. This keeps the three terrain features and clears
other decoration from the Classic biomes. Add `--zero-geology` only
on the control.

## Resources and settings

Staging resolves inheritance against the local 26.3 registries. Biome and
feature resources keep their `reterraforged:` IDs. Their configured feature
**types** are registered by the mod as `terraforged:classic_pillar` and
`terraforged:swamp_surface`. Only the Overworld in the Classic preset
selects the `terraforged:classic` mapper. A mapper reads its own base
source and configuration, never a process-wide "current world".

The SDK route starts with the bundled TerraForged kernel. A datapack density node can use
`{"type":"terraforged:cell","field":"height"}` or another name from `CellField`.
`"quantize_height":true` selects TerraForged's quantized height calculation.
An optional `"preset"` object applies validated settings to that node's terrain
sampler. Its keys are the configuration pointers supported by the legacy editor.
For example, `"preset":{"/world/continent/continentScale":750}` sets the continent
scale to 750. Omitted settings use the bundled preset.

TerraForged uses the low 32 bits of the seed for its terrain kernel. Nodes
with matching settings and kernel seed share a sampler. Opening another
world keeps the earlier cache alive until its last user finishes. Worlds
that use different settings have separate caches even with the same seed.
