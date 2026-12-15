# TerraForged Classic on Horizon

This developer branch supplies two world types for **fresh local tests**.
See the [dev5 client check](../../docs/horizon/sdk-merged-preview.md) for
loading, saving and the comparison with unmodified Horizon.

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

## Build the matching engine

Horizon has merged the [biome mapper](https://github.com/horizon-rust/horizon/pull/20273),
[feature queries](https://github.com/horizon-rust/horizon/pull/21911)
and [preset spawn center](https://github.com/horizon-rust/horizon/pull/21925).
There are two tested source targets. Use a **fresh checkout** and keep
the package with the engine that compiled it.

### Build Classic dev5

Start from the upstream revision that contains all three APIs.
Add [the tested search fix](https://github.com/horizon-rust/horizon/pull/24036)
in one merge. This version keeps the original full lookup when a structure
terrain provider is active or an exclusion targets a concentric structure set.
It uses the faster search for the two included presets on their own.

Run these commands from a POSIX shell or Git Bash. Check the tree before
building the game. A later PR head may include other changes.

```sh
set -eu
git clone --no-checkout https://github.com/horizon-rust/horizon.git horizon-classic-test
git -C horizon-classic-test fetch origin pull/24036/head
git -C horizon-classic-test switch --detach 1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a
git -C horizon-classic-test merge --no-ff --no-edit c4ece74512289ee527fcba7d1425fcdf53e6ef66
test "$(git -C horizon-classic-test rev-parse 'HEAD^{tree}')" = 1df7def398ebd4afa9c08a637fa3f22e85757b63
```

For the earlier [dev4 measurements](../../docs/horizon/sdk-load-save.md),
use the [matching TerraForged revision](https://github.com/TheApple05/TerraForged-Horizon/tree/c89c27b7bb05670cea2c9c0da0b5cc8d999f936f)
and its build instructions. Keep the old installation and its saves separate.

### Check the merged APIs

For the first upstream revision with all three APIs, use this shorter
checkout in its own directory. This revision still has the original
stronghold search. The SDK tests passed here with Rust 1.100.0.

```sh
git clone --no-checkout https://github.com/horizon-rust/horizon.git horizon-classic-test
git -C horizon-classic-test switch --detach 1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a
```

### Test and pack either target

From the TerraForged repository, use the prepared 26.3 resource directory
for the target engine. The scripts check the revision or integration tree
and require clean tracked files. Each local merge has its own commit ID.
Staging writes that ID into the mod manifest and isolates the packer
build by revision.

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

Install just the HMOD in a fresh instance. The native code is unsigned
and the staged settings come from your game installation. Keep the
package local and 0.1.0 saves on their matching runtime. See the
[Classic client check](../../docs/horizon/sdk-classic-check.md) for
[launcher setup](../../docs/horizon/sdk-classic-check.md#testing-an-installed-native-package),
survival, decoration and saved-world comparisons.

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
