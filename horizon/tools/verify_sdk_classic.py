"""Read the 17 reference columns in a closed Classic world and compare an optional control."""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterator
import json
from pathlib import Path
import shutil
import sys
import tempfile

from check_native_sdk import ROOT, checked_revision


def cells(node: object) -> Iterator[dict]:
    if isinstance(node, dict):
        if node.get("type") == "terraforged:cell":
            yield node
        else:
            for child in node.values():
                yield from cells(child)
    elif isinstance(node, list):
        for child in node:
            yield from cells(child)


def settings(reader, save: Path) -> dict:
    data = reader.read_dat(save / "data/minecraft/world_gen_settings.dat")["data"]
    if data.get("horizon:world_preset") != "terraforged:classic":
        raise ValueError(f"Expected a TerraForged Classic save in {save}")
    dimensions = data["dimensions"]
    generator = dimensions["minecraft:overworld"]["generator"]
    source = generator["biome_source"]
    if generator["type"] != "minecraft:noise" or source != {
        "type": "terraforged:classic",
        "config": {},
        "base": {"type": "minecraft:multi_noise", "preset": "minecraft:overworld"},
    }:
        raise ValueError("Expected the fixed Classic mapper with the bundled preset")
    terrain = generator["settings"]
    aquifers = terrain["aquifers"]
    roots = (terrain["noise_router"], aquifers["exclusion"], aquifers["surface_level"])
    if [sum(1 for _ in cells(root)) for root in roots] != [206, 2, 100]:
        raise ValueError("Expected the pinned Classic terrain and both TerraForged aquifer inputs")
    if any(node.get("preset", {}) != {} for node in cells(terrain)):
        raise ValueError("Expected the bundled terrain on every Classic density node")
    for name, stem in dimensions.items():
        if name != "minecraft:overworld" and any(cells(stem)):
            raise ValueError(f"Unexpected TerraForged density node in {name}")
    return data


def chunk(reader, save: Path, x: int, z: int) -> dict:
    path = reader.region_folder(save, "overworld")
    if not path:
        raise ValueError(f"Missing Overworld regions in {save.name}")
    folder = Path(path)
    region = folder / f"r.{x // 32}.{z // 32}.mca"
    if not region.is_file():
        raise ValueError(f"Visit chunk ({x}, {z}) before checking {save.name}")
    # Horizon's reader decodes every occupied slot. In a private copy of the
    # region, expose only the requested entry in the Anvil location table.
    with tempfile.TemporaryDirectory() as tmp:
        slot = 4 * (x % 32 + (z % 32) * 32)
        with region.open("rb") as source, (Path(tmp) / region.name).open("xb") as copy:
            locations = source.read(4096)
            if len(locations) != 4096:
                raise ValueError(f"Incomplete location table in {region.name}")
            table = bytearray(4096)
            table[slot:slot + 4] = locations[slot:slot + 4]
            copy.write(table)
            shutil.copyfileobj(source, copy)
        external = folder / f"c.{x}.{z}.mcc"
        if external.is_file():
            shutil.copyfile(external, Path(tmp) / external.name)
        column = reader.read_chunks(tmp).get((x, z))
    if not column or column.get("Status") != "minecraft:full":
        raise ValueError(f"Chunk ({x}, {z}) is not complete in {save.name}")
    if (column["xPos"], column["zPos"]) != (x, z):
        raise ValueError(f"Unexpected chunk coordinates in {region.name}")
    return column


def placement(reader, actual: dict, control: dict, reference: dict) -> dict:
    if reader.biomes(actual) != reader.biomes(control):
        raise ValueError(f"Different biome palettes for {reference['biome']}")
    after, before = reader.blocks(actual), reader.blocks(control)
    if after.keys() != before.keys():
        raise ValueError(f"Different section ranges for {reference['biome']}")
    materials, columns, from_air = Counter(), Counter(), Counter()
    changed = 0
    for y, section in after.items():
        for i, (new, old) in enumerate(zip(section, before[y], strict=True)):
            if new == old:
                continue
            changed += 1
            if new in reference["materials"]:
                materials[new] += 1
                columns[i % 256] += 1
                if old in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
                    from_air[new] += 1
    return {
        "chunk": reference["chunk"],
        "changedBlockIds": changed,
        "changesToFeatureMaterials": dict(sorted(materials.items())),
        "changesFromAirToFeatureMaterials": dict(sorted(from_air.items())),
        "allFeatureMaterialsSeen": materials.keys() == reference["materials"].keys(),
        "affectedColumns": len(columns),
        "maxColumnChanges": max(columns.values(), default=0),
        "matchesIsolatedMaterialCounts": materials == reference["materials"]
        and len(columns) == reference["changedColumns"]
        and max(columns.values(), default=0) == reference["maxChangedColumn"],
    }


def inspect(reader, world: Path, control: Path | None, *, isolated_placement: bool = False) -> dict:
    fixture = ROOT / "horizon/tests/fixtures/classic-runtime-v1/targets.json"
    targets = json.loads(fixture.read_text(encoding="utf-8"))
    data = settings(reader, world)
    if data["seed"] != targets["seed"]:
        raise ValueError(f"Use the reference seed {targets['seed']}")
    if control and (control.samefile(world) or data != settings(reader, control)):
        raise ValueError("The control must be a separate save with identical generation settings")
    observations = {}
    comparisons = {}
    reference = ROOT / "docs/validation/horizon-native-geology-placement-v1.json"
    runs = json.loads(reference.read_text(encoding="utf-8"))["runs"]
    features = {row["biome"]: row for row in runs[0]["observed"]["observations"]}
    for name, point in targets["targets"].items():
        if isolated_placement and name not in features:
            continue
        x, y, z = (point[k] for k in "xyz")
        cx, cz = x // 16, z // 16
        column = chunk(reader, world, cx, cz)
        # The stored noise biome is a 4x4x4 quart, with X fastest, then Z.
        index = (y // 4 % 4) * 16 + (z // 4 % 4) * 4 + x // 4 % 4
        observations[name] = reader.biomes(column)[y // 16][index]
        if control and name in features:
            expected = features[name]
            if expected["chunk"] != [cx, cz]:
                raise ValueError(f"Reference chunk moved for {name}")
            other = chunk(reader, control, cx, cz)
            comparisons[name] = placement(reader, column, other, expected)
    return {
        "seed": data["seed"],
        "preset": data["horizon:world_preset"],
        "matched": sum(name == actual for name, actual in observations.items()),
        "observed": observations,
        "placement": comparisons,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizon", type=Path, required=True)
    parser.add_argument("--world", type=Path, required=True)
    parser.add_argument("--without-features", type=Path)
    parser.add_argument("--isolated-placement", action="store_true",
                        help="Require the 0.1.0 material and column counts in the isolated comparison")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.isolated_placement and args.without_features is None:
        parser.error("--isolated-placement requires --without-features")
    if args.report.exists():
        parser.error("Choose a fresh report path")
    for save in (args.world, args.without_features):
        if save and args.report.resolve().is_relative_to(save.resolve()):
            parser.error("Keep the report outside both worlds")
    try:
        checkout = args.horizon.resolve()
        revision = checked_revision(checkout)
        sys.path.insert(0, str(checkout / "tools"))
        import world_compare

        result = inspect(world_compare, args.world, args.without_features,
                         isolated_placement=args.isolated_placement)
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))
    result["readerHorizonRevision"] = revision
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, sort_keys=True)
        output.write("\n")
    print(f"Matched {result['matched']} of {len(result['observed'])} saved biome samples")
    for name, row in result["placement"].items():
        print(name, row["affectedColumns"], "columns", row["changesToFeatureMaterials"])
    # This is a presence check. Simulation and other decoration can change
    # counts, so preserve the stronger isolated comparison separately.
    ok = result["matched"] == len(result["observed"])
    if args.without_features:
        checks = result["placement"]
        if set(checks) != {"reterraforged:" + key for key in ("bryce", "stone_forest", "marshland")}:
            return 1
        ok &= all(row["allFeatureMaterialsSeen"] for row in checks.values())
        # Changes between grass and dirt under an existing pillar are not
        # evidence of a raised landform. Check stone and terracotta above ground.
        for biome, material in (
            ("reterraforged:bryce", "minecraft:orange_terracotta"),
            ("reterraforged:stone_forest", "minecraft:stone"),
        ):
            ok &= material in checks[biome]["changesFromAirToFeatureMaterials"]
        if args.isolated_placement:
            for biome, row in checks.items():
                matches = row["matchesIsolatedMaterialCounts"]
                if biome in ("reterraforged:bryce", "reterraforged:stone_forest"):
                    matches &= row["changesFromAirToFeatureMaterials"] == row["changesToFeatureMaterials"]
                if not matches:
                    print(f"Isolated 0.1.0 placement differs for {biome}")
                ok &= matches
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
