# TerraForged terrain for Horizon's native SDK

**Start with a fresh world and seed `8675309`.** The stock spawn search put
the player underwater on both creation and respawn with seeds `77` and
`-9223372036854775767`. See the [stock client check](../../docs/horizon/sdk-stock-check.md)
for the tested package, reproduction steps and the aquifer comparison.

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

Verify the source against a clean checkout of Horizon `11cd4438f756aa5ed1fb90802dfde0cf7a9e38be`.
Fetch the checkout's locked Cargo dependencies before running the offline check.

```sh
python horizon/tools/check_native_sdk.py --horizon /path/to/horizon --output build/qa/sdk-check
python horizon/tools/stage_native_sdk.py --resources /path/to/prepared/26.3 --output build/qa/sdk-mods/terraforged
horizon-launcher native-build build/qa/sdk-mods --version nightly-2026-12-06-11cd443 --trust-native-code
```

`--resources` uses the local prepared 26.3 worldgen registries to add **TerraForged**
to the Create World type selector. The generated preset embeds its own Overworld
noise settings. Vanilla dimensions, biomes, and unaffected density functions
remain shared. Omit `--resources` for a source project containing only the density
adapter.

The staged folder includes settings derived from the local game installation.
Keep it local. Run `native-build` in a dedicated test instance and trust only
source you have reviewed. Loading this build selects it for that instance.
The folder argument is the **parent of the flat mod project**. It does not
scan for HMOD archives. For an already installed native HMOD, use the
instance's installed mod list by omitting the folder argument.

The launcher can build this revision even when the separate signed SDK
download for `cargo horizon-mod build` is unavailable. An exact-build HMOD
without a compatibility table stays pinned to this Nightly. Do not change
the pin to work around a missing download.

On the World tab, select **TerraForged** and open **Customize**. The editor
stores changes in the new world's Overworld density nodes. **Done** applies
the draft, **Cancel** discards it and **Reset** clears the overrides in the
draft. This Nightly includes the [Re-Create fix](https://github.com/horizon-rust/horizon/pull/20244)
for restoring a custom preset's identity.

This preset previews editable terrain with vanilla biomes. The separate
[Classic branch](https://github.com/TheApple05/TerraForged-Horizon/tree/codex/sdk-classic-biome-mapper)
tracks the optional biome variants, decoration and continent-centered spawn.
Keep existing worlds on their matching runtime. The [roadmap](../../docs/horizon/sdk-roadmap.md)
tracks the remaining compatibility checks.

## Classic biome resources

```sh
python horizon/tools/stage_classic_datapack.py --resources /path/to/prepared/26.3 --output build/qa/classic-data
```

This stages the classic biome definitions, biome tag additions, and feature
definitions under `data/` for SDK integration. It resolves inheritance against
the prepared vanilla registries. The generated `required-native-features.json`
lists the two native algorithms the integrating mod needs to register.
