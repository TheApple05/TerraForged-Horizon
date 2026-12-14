# TerraForged for Horizon

An independent, **unofficial native Rust port of TerraForged** for [Horizon](https://github.com/TheApple05/horizon), targeting Minecraft **26.3**.

The **Minecraft Java 26.2 Fabric and NeoForge port** lives separately in [TerraForged-26.2](https://github.com/TheApple05/TerraForged-26.2).

## Windows 0.1.0

The first stable release targets **Windows x64 Vulkan, Minecraft 26.3, singleplayer and the bundled default preset, with TerraForged alone**. Download [TerraForged 0.1.0](https://github.com/TheApple05/TerraForged-Horizon/releases/tag/v0.1.0), then follow the [Windows installation guide](docs/horizon/windows-0.1.0-release.md). It includes the native source HMOD, compatible launcher, matching project source and checksums. Native compilation and your own Minecraft resources are required.

**Customize is disabled in 0.1.0.** Native Customize work is in draft [PR #17](https://github.com/TheApple05/TerraForged-Horizon/pull/17), tracked by [#16](https://github.com/TheApple05/TerraForged-Horizon/issues/16); the stock SDK port is in draft [PR #19](https://github.com/TheApple05/TerraForged-Horizon/pull/19). Other operating systems, multiplayer/dedicated servers, arbitrary modpacks and complete historical Java feature/scenery parity remain unqualified; this release does not certify the whole Horizon client.

The exact installed candidate passed authenticated launcher Play, default survival creation/death/respawn, three additional seeds, preview-world upgrade and an intentionally interrupted generation/recovery case. A 45-minute exploration run visited all 17 classic targets and 156 fresh central regions, saved and reopened cleanly. Independent readers checked 84,480 saved biome values across these cases, including repeated origin checks. Windows GNU uses the system allocator after the earlier candidate's excessive private-commit growth. See the [selected final evidence](docs/validation/horizon-0.1.0-v2/SUMMARY.json) and [qualification history](docs/horizon/stable-release-readiness.md) for exact identities, camera limits and retained failed attempts. These are functional checks, not an isolated FPS or multi-hour benchmark.

See [classic runtime integration](docs/horizon/classic-runtime-integration.md), [native world selection](docs/horizon/native-world-selector.md), [current-engine client evidence](docs/horizon/current-engine-client.md), and the [component overview](horizon/README.md) for the exact scope. The older finite prepared-world bridge is retained separately from procedural generation.

The [reviewed issue and recovery report](docs/horizon/issues-2026-11-07.md) records CI recovery, loading observations, incomplete acceptance gates, and retained failed attempts.

The native.dev5 [carver performance update](docs/horizon/native-carver-performance.md) preserves six exact terrain snapshots and reduces median generation time for the measured batch from 5.98 to 1.85 seconds. Native.dev7's [fir-forest investigation](docs/horizon/native-fir-investigation.md) identifies tile-cache rebuilding and retains the distance-12 working set, at a default retained tile-payload cost of 75 MiB per sampler (56.25 MiB more than before). Controlled full-client performance and sustained background-ring overlap remain unqualified.

## Current port status and open work

Checked on 2026-12-14 against `main` at [`13aaaa5`](https://github.com/TheApple05/TerraForged-Horizon/commit/13aaaa51d7a419f7dcd03710e88c36d215a2f333) (`Isolate Cargo outputs for classic feature verification (#20)`). Stable 0.1.0 remains the published default-preset release; the work below is unmerged and does not change it.

- [PR #17](https://github.com/TheApple05/TerraForged-Horizon/pull/17) (draft, head [`bc2ac8b`](https://github.com/TheApple05/TerraForged-Horizon/commit/bc2ac8b118bf9daaf0f758f9a1d6c3adc2b89e95), `test: verify native preset Customize schema and pins`) adds the world-local native Customize editor with 28 controls, `terraforged:customized_v1` saved settings and Done/Cancel/Reset/Re-Create behavior. The added tests check the documented schema and English labels, engine pins across staging, forwarding, workflow and mixin manifests, and staging documentation; issue [#16](https://github.com/TheApple05/TerraForged-Horizon/issues/16) reports 4 adapter tests and 13 native Python tool tests passing on the merge tree. Latest workflow runs pass (7 checks: foundation Windows/Linux and five density-graph jobs; earlier superseded push runs failed/cancelled). Remaining blockers: host dependencies [TheApple05/horizon#15](https://github.com/TheApple05/horizon/pull/15) and [#16](https://github.com/TheApple05/horizon/pull/16) are still open drafts not on host main, so PR #17 pins `a07dcaf` and cannot stage against the 0.1.0 host pin `685a756`; signed-in/GUI Play acceptance also remains blocked by the documented computer-use runtime failure. Tracked by [#16](https://github.com/TheApple05/TerraForged-Horizon/issues/16).
- [PR #19](https://github.com/TheApple05/TerraForged-Horizon/pull/19) (draft, head [`b16928c`](https://github.com/TheApple05/TerraForged-Horizon/commit/b16928c952781c82024c8614d188c93cf981b76f), `ci: run TerraForged SDK checks and stop duplicate push runs`) ports the terrain preset and Customize to the public Horizon SDK on pinned Nightly `11cd443`. The PR reports nine adapter tests and five SDK tests passing, launcher build/selection of the unsigned `0.1.1-sdk.dev2` HMOD with all 73 files matching, and offscreen editor, create/save/reopen, six-world switching and block/biome change checks. Latest workflow checks are green: 8/8 (foundation Windows/Linux, five density-graph jobs and `sdk`). Remaining: authenticated Play and survival qualification (two of three default seeds start underwater; use a fresh world and seed `8675309`), plus the upstream Horizon dependencies it tracks, [horizon-rust/horizon#20273](https://github.com/horizon-rust/horizon/pull/20273), [#21911](https://github.com/horizon-rust/horizon/pull/21911) and [#21925](https://github.com/horizon-rust/horizon/pull/21925); the Classic branch stays separate.
- [PR #21](https://github.com/TheApple05/TerraForged-Horizon/pull/21) (open, head [`7f9bcc8`](https://github.com/TheApple05/TerraForged-Horizon/commit/7f9bcc8171807c7b840edcac868990cc4bf229e2), `test: cover native package qualification guards`) adds unit regressions for the machine-checkable guards in `verify_native_package.py` and `package_native.py` (the PR reports 19 unit tests passing; latest CI runs pass: 7 workflow checks, CodeRabbit skipped; earlier superseded push runs failed/cancelled). It covers archive and source-integrity guards only; launcher install/build/pin, ZIP/MRPACK round trips, client save/reopen and signed-in owner acceptance remain open in [#6](https://github.com/TheApple05/TerraForged-Horizon/issues/6).
- [#4](https://github.com/TheApple05/TerraForged-Horizon/issues/4): the carver-selection shortcut is already fixed and present on `main` (host PR 12 merged at `acca265b`, native PR 5 merged at `ce262f7`, staged host pin `685a756` in `horizon/tools/stage_native_host.py`). A comment documenting this was posted on 2026-12-14; no new code or PR was opened. Broader live client/background-ring performance limits remain separate.
- [#6](https://github.com/TheApple05/TerraForged-Horizon/issues/6): combined native package qualification through Horizon launcher and modpacks remains open (authenticated Play and fresh public installation/sign-in unqualified).
- [#16](https://github.com/TheApple05/TerraForged-Horizon/issues/16): native Customize menu tracking issue remains open; see PR #17 above.
- The local **Classic preview dev4** remains in the `Classic SDK preview` folder (S-drive runtime; see its README and the local checkpoint). It is separate from the stock SDK branch and the 0.1.0 release.

## Earlier preview

The [native.dev7 release](https://github.com/TheApple05/TerraForged-Horizon/releases/tag/v0.1.0-native.dev7) remains an experimental preview. Its [installation notes](docs/horizon/native-dev7-release.md) describe that older artifact; use the 0.1.0 guide for the stable release.

## Build and verify

With stable Rust installed, from this repository root:

```sh
cargo test --locked --manifest-path horizon/native-core/Cargo.toml --lib
cargo check --locked --manifest-path horizon/native-adapter/Cargo.toml --all-targets
python horizon/tools/verify_native_scalars.py
```

Native builds and fixture-only checks, including the scalar, utility, and classic-biome verifiers, do not require Java. Regenerating or capturing Java references, and checks that additionally validate Java producer source such as pillar math, require an explicit checkout of the [Java port](https://github.com/TheApple05/TerraForged-26.2):

```powershell
$env:TERRAFORGED_JAVA_ROOT = 'C:\path\to\TerraForged-26.2'
python horizon/tools/generate_noise_vectors.py
python horizon/tools/install_biome_table.py
```

Reference CI pins Java commit `c7a477a4a272ef34df9d3f55a95f185f264b40ec`. Java runtime captures also require that checkout's matching Java 25 build/classpath and the exact production JAR requested by the capture tool.

Full engine integration uses the pinned Horizon and horizon-mixins revisions documented by the staging tools. Use your own locally prepared Minecraft resources; game files and terrain snapshots are not included in this repository or its source packages.

## Layout and provenance

- `horizon/`: native code, content, tools, fixtures, and the earlier prepared prototype.
- `docs/horizon/`: design notes and integration checkpoints.
- `docs/validation/`: retained reports, including failed historical attempts.
- `tests/core/`: shared frozen Java reference observations, used only for verification.

The [repository split record](docs/REPOSITORY-SPLIT.md) explains the extracted history and Java reference boundary.

## Credits and license

Based on the original [TerraForged](https://github.com/TerraForged/TerraForged) by dags, Won-Ton, and contributors, and [ReTerraForged](https://github.com/racoonman2/ReTerraForged) by racoonman2 and contributors. This is not an official release of either project.

The native port is [MIT licensed](LICENSE). Original TerraForged, ReTerraForged, and Noise2D notices are retained under `licenses/`; Horizon and horizon-mixins notices remain with their integration components. The Java port's separate LGPL LanguageProvider implementation is not included here.
