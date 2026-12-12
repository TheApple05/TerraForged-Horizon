# TerraForged Classic on Horizon

This developer branch supplies two world types for **fresh local tests**.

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

Use a **new test checkout** with the [biome mapper](https://github.com/horizon-rust/horizon/pull/20273),
[feature queries](https://github.com/horizon-rust/horizon/pull/21911)
and [preset spawn center](https://github.com/horizon-rust/horizon/pull/21925).
The stock Nightly used in the [editor check](../../docs/horizon/sdk-stock-check.md)
lacks these APIs. These commands reproduce the combined engine in a separate directory.

```sh
git clone --no-checkout https://github.com/horizon-rust/horizon.git horizon-classic-test
git -C horizon-classic-test fetch origin pull/20273/head pull/21911/head pull/21925/head
git -C horizon-classic-test switch --detach b5ab4b2b9418e0bb179967d178fa8ff5a9a169e5
git -C horizon-classic-test merge --no-ff --no-edit 9e305377ba90f4ac3dc7d93f028fd99e94487763
git -C horizon-classic-test merge --no-ff --no-edit 63b098beec6f2dfd2d6283e72ad7a39523feb4f9
git -C horizon-classic-test rev-parse "HEAD^{tree}"
cargo fetch --locked --manifest-path horizon-classic-test/Cargo.toml
python horizon/tools/check_native_sdk.py --horizon horizon-classic-test --output build/qa/sdk-check
python horizon/tools/stage_native_sdk.py --horizon horizon-classic-test --resources /path/to/prepared/26.3 --output build/qa/sdk-mods/terraforged --pack
```

The resulting tree must be `eff4fb5c83f69a44009dea80ebb3ae6c8e15dcef`.
The scripts check the tree and tracked files, then write the exact local
commit to the mod manifest. A local merge has its own commit ID. Use that
engine for development.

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
