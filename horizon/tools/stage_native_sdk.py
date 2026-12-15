"""Stage editable terrain and fixed Classic worlds against the verified Horizon checkout."""

from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from check_native_sdk import ROOT, checked_revision
from stage_classic_datapack import generated_files

MIXINS_REVISION = "e59da9094f0c2fdda6c627fe9eff22dec6a906f0"
VERSION = "0.2.0-classic.dev5"
GEOLOGY = {
    "bryce": "bryce_surface",
    "stone_forest": "stone_forest_surface",
    "marshland": "classic_marsh_surface",
}


def isolate_placement(files: dict[Path, object]) -> None:
    """Match the 0.1.0 placement fixture without changing vanilla biomes or tags."""
    root = Path("data/reterraforged/worldgen/biome")
    for biome, feature in GEOLOGY.items():
        steps = files[root / f"{biome}.json"]["features"]
        if not steps or f"reterraforged:{feature}" not in steps[0]:
            raise ValueError(f"Expected {feature} in the first step of {biome}")
    for path, biome in files.items():
        if path.parent == root:
            steps = [[] for _ in biome["features"]]
            if path.stem in GEOLOGY:
                steps[0].append(f"reterraforged:{GEOLOGY[path.stem]}")
            biome["features"] = steps


def classic_files(
    resources: Path, preset: dict, *, zero_geology: bool = False, isolated_placement: bool = False
) -> dict[Path, object]:
    files = generated_files(resources)
    files.pop(Path("required-native-features.json"))
    # Keep the original feature resource ids. The registered types belong to
    # the TerraForged mod, as required by the native SDK.
    for path, value in files.items():
        if path.parent == Path("data/reterraforged/worldgen/feature"):
            kind = value["type"]
            if kind not in {"reterraforged:classic_pillar", "reterraforged:swamp_surface"}:
                raise ValueError(f"Unregistered classic feature type {kind}")
            value["type"] = "terraforged:" + kind.split(":", 1)[1]
    if isolated_placement:
        isolate_placement(files)
    if zero_geology:
        # Preserve every configured feature, biome and placement step index.
        # Only suppress the three invocations measured by verify_sdk_classic.
        placed = Path("data/reterraforged/worldgen/placed_feature")
        for name in GEOLOGY.values():
            feature = files[placed / f"{name}.json"]
            if feature["feature"] != f"reterraforged:{name}":
                raise ValueError(f"Unexpected configured feature in {name}")
            feature["placement"] = [{"type": "minecraft:count", "count": 0}]
    classic = copy.deepcopy(preset)
    overworld = classic["dimensions"]["minecraft:overworld"]["generator"]
    overworld["biome_source"] = {
        "type": "terraforged:classic", "base": overworld["biome_source"], "config": {},
    }
    files[Path("data/terraforged/worldgen/world_preset/classic.json")] = classic
    return files


def stage(
    output: Path, horizon: Path, resources: Path | None = None, *,
    zero_geology: bool = False, isolated_placement: bool = False,
) -> str:
    if (zero_geology or isolated_placement) and resources is None:
        raise ValueError("Geology tests need --resources to stage both presets")
    revision = checked_revision(horizon)
    root = ROOT / "horizon"
    preset = None
    if resources is not None:
        adapter = root / "native-adapter"
        preset = json.loads(subprocess.check_output([
            "cargo", "run", "--quiet", "--offline", "--locked",
            "--manifest-path", str(adapter / "Cargo.toml"),
            "--target-dir", str(adapter / "target"),
            "--bin", "stock_preset", "--", str(resources),
        ]))
    output.mkdir(parents=True, exist_ok=False)
    source = output / "src"
    shutil.copytree(root / "native-core/src", source, ignore=shutil.ignore_patterns("bin", "data"))
    tables = source / "data"
    tables.mkdir()
    for name in ("biome-types", "noiseutil-sine"):
        table = (root / f"native-core/src/data/{name}.bin").read_bytes()
        rows = (
            "    " + ", ".join(map(str, table[offset:offset + 32])) + ",\n"
            for offset in range(0, len(table), 32)
        )
        (tables / f"{name}.rs").write_text("[\n" + "".join(rows) + "]\n", encoding="utf-8")
    for name in ("biome", "math_table"):
        path = source / f"{name}.rs"
        text = path.read_text(encoding="utf-8")
        text = text.replace('include_bytes!("data/', '&include!("data/').replace('.bin");', '.rs");')
        path.write_text(text, encoding="utf-8")

    for name, target in (
        ("noise_registry", "noise_registry"),
        ("preset", "preset_input"),
        ("preset_editor", "preset_editor"),
        ("spawn", "spawn"),
    ):
        text = (root / f"native-adapter/src/{name}.rs").read_text(encoding="utf-8")
        text = text.replace("terraforged_native_core::", "crate::").replace("serde_json::", "mod_api::serde_json::")
        (source / f"{target}.rs").write_text(text, encoding="utf-8")

    fixtures = root / "tests/fixtures/kernel-v1"
    for name in ("preset", "noise-registry"):
        json_text = (fixtures / f"{name}.json").read_text(encoding="utf-8")
        (tables / f"{name}.rs").write_text(f'r###"{json_text}"###\n', encoding="utf-8")
    sdk = (root / "native-sdk/src/lib.rs").read_text(encoding="utf-8")
    sdk = sdk.replace("use terraforged_native_adapter::{", "use crate::{").replace(
        "preset::CellPresetInput", "preset_input::CellPresetInput"
    )
    sdk = sdk.replace("use terraforged_native_core::", "use crate::").replace("serde_json::", "mod_api::serde_json::")
    for name in ("preset", "noise-registry"):
        sdk = sdk.replace(f'include_str!("../../tests/fixtures/kernel-v1/{name}.json")', f'include!("data/{name}.rs")')
    (source / "sdk.rs").write_text(sdk, encoding="utf-8")
    shutil.copyfile(root / "native-sdk/src/customize.rs", source / "customize.rs")
    features = (root / "native-sdk/src/features.rs").read_text(encoding="utf-8")
    (source / "features.rs").write_text(
        features.replace("use terraforged_native_core::", "use crate::"), encoding="utf-8"
    )

    lib = source / "lib.rs"
    text = lib.read_text(encoding="utf-8").replace("#![forbid(unsafe_code)]", "#![deny(unsafe_code)]")
    lib.write_text(
        text + "\nmod noise_registry;\nmod preset_input;\npub mod preset_editor;\nmod spawn;\nmod sdk;\npub use sdk::hooks;\n",
        encoding="utf-8",
    )
    for original, name in ((root / "LICENSE", "LICENSE"), (ROOT / "licenses/ReTerraForged-MIT.txt", "LICENSE-RETERRAFORGED"),
                           (ROOT / "licenses/TerraForged-MIT.txt", "LICENSE-TERRAFORGED")):
        shutil.copyfile(original, output / name)
    (output / "Cargo.toml").write_text(f"""[package]
name = "mod-terraforged"
version = "{VERSION}"
edition = "2024"
publish = false

[dependencies]
horizon-mod-api = {{ path = ".horizon/sdk/api/crates/horizon-mod-api" }}
""", encoding="utf-8")
    (output / "horizon-mod.toml").write_text(f"""id = "terraforged"
name = "TerraForged for Horizon"
version = "{VERSION}"
description = "Editable TerraForged terrain and fixed Classic worlds with native spawn search."
authors = ["TerraForged Revival contributors"]
api = "0.2"
side = "both"
capabilities = ["registries"]
namespaces = ["reterraforged"]

[native]
game = "26.3"
horizon = "{revision}"
mixins = "{MIXINS_REVISION}"
""", encoding="utf-8")
    if preset is not None:
        files = {
            **classic_files(resources, preset, zero_geology=zero_geology, isolated_placement=isolated_placement),
            Path("data/terraforged/worldgen/world_preset/default.json"): preset,
            Path("data/minecraft/tags/worldgen/world_preset/normal.json"): {
                "values": ["terraforged:default", "terraforged:classic"],
            },
        }
        for relative, data in files.items():
            path = output / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        shutil.copytree(root / "native-content/assets", output / "assets")
    return revision


def pack(stage_dir: Path, horizon: Path, revision: str) -> bytes:
    if checked_revision(horizon) != revision:
        raise ValueError("The Horizon revision changed during staging")
    target = ROOT / "build/qa/sdk-packer" / revision
    # Use the checkout's own exact-build packer and its dependency versions.
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp)
        package = horizon / "crates/horizon-mod-package"
        shutil.copyfile(horizon / "Cargo.lock", project / "Cargo.lock")
        shutil.copyfile(Path(__file__).with_name("pack_native_sdk.rs"), project / "main.rs")
        (project / "Cargo.toml").write_text(f"""[package]
name = "terraforged-sdk-packer"
version = "0.1.0"
edition = "2024"
publish = false

[[bin]]
name = "pack"
path = "main.rs"

[dependencies]
horizon-mod-package = {{ path = {json.dumps(package.as_posix(), ensure_ascii=False)} }}
""", encoding="utf-8")
        return subprocess.check_output([
            "cargo", "run", "--quiet", "--offline", "--target-dir", str(target),
            "--", str(stage_dir),
        ], cwd=project)


def write_archive(stage_dir: Path, archive: Path, contents: bytes) -> None:
    # An exact-build package must preserve every staged file, including licenses.
    files = {p.relative_to(stage_dir).as_posix(): p for p in stage_dir.rglob("*") if p.is_file()}
    with zipfile.ZipFile(io.BytesIO(contents)) as bundle:
        if sorted(bundle.namelist()) != sorted(files):
            raise ValueError("The HMOD file list differs from the freshly staged project")
        for name, path in files.items():
            if bundle.read(name) != path.read_bytes():
                raise ValueError(f"The HMOD changed {name}")
    with archive.open("xb") as output:
        output.write(contents)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--horizon", required=True, type=Path, help="Clean checkout of a supported Horizon revision with the Classic APIs")
    parser.add_argument("--resources", type=Path, help="Prepared Horizon 26.3 resources, to include both world presets")
    parser.add_argument("--zero-geology", action="store_true", help="Test control only. Suppress pillars and marsh placement")
    parser.add_argument("--isolated-placement", action="store_true",
                        help="Test only. Keep only the three geology features in Classic biome feature lists")
    parser.add_argument("--pack", action="store_true", help="Also create a sibling .hmod for this exact engine")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("Choose a fresh output directory")
    output = args.output.resolve()
    archive = output.with_name(output.name + ".hmod") if args.pack else None
    if archive and (archive.exists() or archive.is_symlink()):
        parser.error(f"Choose a stage with no existing package at {archive}")
    try:
        resources = args.resources.resolve() if args.resources is not None else None
        horizon = args.horizon.resolve()
        revision = stage(
            output, horizon, resources,
            zero_geology=args.zero_geology, isolated_placement=args.isolated_placement,
        )
        if archive:
            contents = pack(output, horizon, revision)
            write_archive(output, archive, contents)
            print(f"{hashlib.sha256(contents).hexdigest()}  {archive}")
    except (ValueError, OSError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
