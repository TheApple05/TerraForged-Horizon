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

## Build the matching engine

Use a **new test checkout** with the [biome mapper](https://github.com/horizon-rust/horizon/pull/20273)
and [feature queries](https://github.com/horizon-rust/horizon/pull/21911).
An unmodified Nightly cannot load this branch. These commands reproduce the
two tested revisions in a separate directory.

```sh
git clone --no-checkout https://github.com/horizon-rust/horizon.git horizon-classic-test
git -C horizon-classic-test fetch origin pull/20273/head pull/21911/head
git -C horizon-classic-test switch --detach b5ab4b2b9418e0bb179967d178fa8ff5a9a169e5
git -C horizon-classic-test merge --no-ff --no-edit 9e305377ba90f4ac3dc7d93f028fd99e94487763
git -C horizon-classic-test rev-parse "HEAD^{tree}"
cargo fetch --locked --manifest-path horizon-classic-test/Cargo.toml
python horizon/tools/check_native_sdk.py --horizon horizon-classic-test --output build/qa/sdk-check
python horizon/tools/stage_native_sdk.py --horizon horizon-classic-test --resources /path/to/prepared/26.3 --output build/qa/sdk-mods/terraforged
```

The resulting tree must be `f35a9468786b2fe8c8b81d3ae60f2cc476fea4c8`.
The scripts check the tree and tracked files, then write the exact local
commit to the mod manifest. A local merge has its own commit ID. Use that
engine for development. The staged data contains settings from your own
installation. Keep it local and keep 0.1.0 saves on their matching runtime.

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
scale to 750. Omitted settings use the bundled preset. Nodes with the same settings
share a sampler, and nodes with different settings can coexist for the same seed.
