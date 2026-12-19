# TerraForged for Horizon 0.2.0-preview.1

Two world types ship in [one native mod](https://github.com/TheApple05/TerraForged-Horizon/releases/tag/v0.2.0-preview.1).
Use [Nightly 7ec3f5b](https://github.com/horizon-rust/horizon/releases/tag/sdk-7ec3f5b46c2cd06bff377e8080bffef3e7edff19) for Minecraft Java 26.3. The tested setup is Windows x64 with Vulkan and Horizon launcher 0.2.110.

## Install

1. In a new Horizon instance, install the December 13 Nightly, sign in and prepare 26.3 using your own Minecraft installation.
2. Put `terraforged-0.2.0-preview.1.hmod` in the instance's `horizon-native-mods` folder. Enable TerraForged and build the native mods. The launcher downloads its own toolchain on first use. Review the source before trusting it with your account's permissions.
3. Start **Singleplayer → Create New World → World**. Cycle the world type to **TerraForged** for editable terrain or **TerraForged Classic** for the fixed preset. Customize is available only on the first one.
4. Choose **Save and Quit** and wait for the title screen before closing the game. Keep the mod enabled when returning to your world. Leave older saves with their original installations.

The HMOD is unsigned. Its SHA-256 is `24444f69f76f251b7848cf20ed113334615ab69bba2101a8ede5c1e70564090b`. The launcher validates the signed game and SDK separately.

## Tour Classic

Start a fresh world with seed `8675309` and commands enabled. Use `/gamemode spectator` before teleporting. Wait for distant terrain to load and find solid ground before returning to survival.

| Place | Camera command |
| --- | --- |
| Terracotta spires in Bryce | `/tp @s 121564.5 146 85956.5 135 28` |
| Stone Forest | `/tp @s 22176.5 162 -92063.5 135 28` |
| Marshland | `/tp @s 36744.5 94 -39687.5 135 28` |

## Build the source package

Check out the release tag and run these commands at the repository root with Python 3.11+ and Rust 1.99.1. Choose empty output paths.

```sh
git clone --no-checkout https://github.com/horizon-rust/horizon.git build/horizon
git -C build/horizon checkout --detach 7ec3f5b46c2cd06bff377e8080bffef3e7edff19
cargo fetch --locked --manifest-path build/horizon/Cargo.toml
cargo fetch --locked --manifest-path horizon/native-adapter/Cargo.toml
python horizon/tools/check_native_sdk.py --horizon build/horizon --output build/qa/sdk-check
python -m unittest discover -s horizon/tools -p "test_public_*.py"
python horizon/tools/stage_native_sdk.py --horizon build/horizon --output build/qa/preview/terraforged --pack
```

The last command writes `build/qa/preview/terraforged.hmod` and verifies every file against the staged tree. Only authored source, notices, localization and generated mod definitions are included. Terrain uses the project's own density formulas. Surface material rules, carvers and features are referenced by ID and resolved from the player's game. No prepared Minecraft directory is a packaging input.

## Compatibility

The [Classic biome source](src/classic_source.rs) reads TerraForged climate and terrain directly. Its decoration uses the same source to check biome boundaries. Classic has independent [vegetation, mineral and wildlife settings](../tools/public_classic.py). Coordinates and block placements differ from [private dev8](https://github.com/TheApple05/TerraForged-Horizon/blob/d85192aac18742330c757c1b90a4fabf6d051b0b/horizon/native-sdk/README.md). The signed Nightly predates the later stronghold and chunk delivery changes, so terrain may load slowly after a long trip.

[Windows playtest and package verification](../../docs/horizon/preview-1.md) · [Original projects and licence notices](../../README.md#credits-and-license)
