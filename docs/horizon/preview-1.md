# Windows playtest for 0.2.0-preview.1

[Install the preview](../../horizon/native-sdk/README.md) · [Horizon source](https://github.com/horizon-rust/horizon/commit/7ec3f5b46c2cd06bff377e8080bffef3e7edff19) · [Signed SDK](https://github.com/horizon-rust/horizon/releases/tag/sdk-7ec3f5b46c2cd06bff377e8080bffef3e7edff19)

On December 19, 2026 the Windows x64 launcher 0.2.110 installed `nightly-2026-12-13-7ec3f5b` in a new instance. It prepared Java 26.3 from the tester's Prism installation. The tests used an authenticated owner account and an offscreen 1280 × 720 Vulkan client with render and simulation distances of six chunks. Other builds were running on this PC.

## Package

- Two clean stages produced the same 190,216-byte HMOD with 151 entries and SHA-256 `24444f69f76f251b7848cf20ed113334615ab69bba2101a8ede5c1e70564090b`.
- The [registry checker](https://github.com/horizon-rust/horizon/commit/11cd4438f756aa5ed1fb90802dfde0cf7a9e38be) accepted the native package. Nine SDK tests, six public content and preset tests, two packaging tests and three router tests passed.
- The launcher built the installed HMOD with Rust 1.99.1 for Windows GNU using the optimized prebuilt API. Its manifest pins game commit `7ec3f5b` and mixins `e59da90`. The package uses no function replacement. All installed source files matched the HMOD byte for byte.

## Signed-in singleplayer

The initial world creation used the staged source. The final HMOD added the Noise2D licence and normalized text line endings. Its game code and preset data otherwise matched that stage. After closing the game, we rebuilt from the actual HMOD, launched through Play and loaded both worlds again.

| Check | TerraForged | TerraForged Classic |
| --- | --- | --- |
| Seed | 3244 | 8675309 |
| Settings | Continent size changed from 3000 to 5300 | Fixed |
| Spawn | 8992, 65, 3984 | 2288, 116, −6656 |
| Respawn and return after restart | 8990, 66, 3978 | 2290, 119, −6660 |
| Saved biome source | `minecraft:multi_noise` | `terraforged:classic` |

Both players spawned and respawned on grass at full health. Independent save reads found all 12 terrain nodes in each Overworld in agreement. The edited size and both dimension hashes survived a process restart. The Nether and End contained no TerraForged density nodes.

The Classic camera stops in the [tour](../../horizon/native-sdk/README.md#tour-classic) showed banded towers in Bryce, grass-topped pillars in Stone Forest and marsh pools. Distant terrain can take tens of seconds to fill in. Seed and placement results apply to this preview. Prior builds use a different biome selection method.

This is an experimental fresh-world release. Multiplayer, old-save migration, other platforms, exact Java parity and recovery during an interrupted save are outside this test.
