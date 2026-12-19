"""Classic's distributable 26.3 biomes, independent of any game installation.

The climate overrides and native geology follow classic_biome_data.rs. Vegetation,
wildlife and mineral distributions are authored here for these variants. The
game resolves all minecraft: references against the player's own registries.
"""

from copy import deepcopy
from pathlib import Path


# Temperature, rainfall and the vegetation selected for each landform.
# Choose vegetation from one shared ordering so two biomes can never disagree
# on which of two shared placements comes first in the decoration graph.
_VARIANTS = {
    "bryce": (1.65, 0.0, ("dead_bush", "cactus")),
    "cold_steppe": (0.2, 0.025, ("dead_bush", "short_grass", "fern")),
    "cold_marshland": (0.2, 0.5, ("short_grass", "fern", "reeds", "lilies")),
    "fir_forest": (0.34, 0.78, ("fir", "short_grass", "fern", "mushroom")),
    "flower_plains": (0.67, 0.66, ("blossom", "flowers", "short_grass", "tall_grass")),
    "frozen_lake": (-0.32, 0.42, ("lake_grass",)),
    "frozen_marsh": (0.14999, 0.15, ("fern", "lake_grass")),
    "lake": (0.55, 0.74, ("lake_grass", "reeds")),
    "marshland": (0.7, 0.94, ("fern", "short_grass", "reeds", "lilies", "orchids", "mushroom")),
    "savanna_scrub": (1.34, 0.0, ("dead_bush", "short_grass", "tall_grass")),
    "shattered_savanna_scrub": (1.28, 0.0, ("acacia", "dead_bush", "short_grass")),
    "snowy_fir_forest": (-0.36, 0.64, ("fir", "fern", "mushroom")),
    "snowy_taiga_scrub": (-0.18, 0.45, ("fern", "short_grass")),
    "steppe": (1.2, 0.05, ("dead_bush", "short_grass", "tall_grass")),
    "stone_forest": (0.91, 0.87, ("canopy", "fern", "tall_grass", "mushroom")),
    "taiga_scrub": (0.31, 0.62, ("short_grass", "fern", "dead_bush")),
    "warm_beach": (1.0, 0.38, ("lake_grass", "reeds")),
}

# Configured feature reference and number of attempts per chunk. Placement
# definitions and their IDs belong to this mod, even when the feature doesn't.
_PLANTS = {
    "fir": ("trees_taiga", 12),
    "canopy": ("trees_jungle", 9),
    "blossom": ("trees_flower_forest", 2),
    "acacia": ("trees_savanna", 2),
    "dead_bush": ("dead_bush", 3),
    "cactus": ("cactus", 2),
    "short_grass": ("grass", 8),
    "tall_grass": ("tall_grass", 3),
    "fern": ("large_fern", 4),
    "flowers": ("flower_flower_forest", 10),
    "orchids": ("flower_swamp", 3),
    "mushroom": ("brown_mushroom", 2),
    "reeds": ("sugar_cane", 6),
    "lilies": ("waterlily", 4),
    "lake_grass": ("seagrass_short", 6),
}

# Attempts and the vertical band for each deposit. The configured features
# handle the stone/deepslate distinction and vein shape at runtime.
_DEPOSITS = {
    "ore_gravel": (6, -54, 142),
    "ore_dirt": (5, -24, 154),
    "ore_coal": (25, 8, 194),
    "ore_iron": (22, -40, 94),
    "ore_copper_small": (13, -10, 102),
    "ore_gold": (5, -58, 18),
    "ore_redstone": (7, -60, 7),
    "ore_lapis": (4, -42, 32),
    "ore_diamond_small": (6, -60, -9),
}

_GEOLOGY = {
    "bryce": ("bryce_surface", {"type": "terraforged:classic_pillar", "stone_forest": False}),
    "stone_forest": ("stone_forest_surface", {"type": "terraforged:classic_pillar", "stone_forest": True}),
    "marshland": ("classic_marsh_surface", {
        "type": "terraforged:swamp_surface",
        "clay_material": {"id": "minecraft:clay"},
        "gravel_material": {"id": "minecraft:gravel"},
        "dirt_material": {"id": "minecraft:dirt"},
    }),
}

_FIR = ("fir_forest", "snowy_fir_forest")
_SCRUB = ("taiga_scrub", "snowy_taiga_scrub")
_SAVANNA = ("savanna_scrub", "shattered_savanna_scrub", "steppe")
_LAKES = ("lake", "frozen_lake")
_MARSHES = ("marshland", "cold_marshland", "frozen_marsh")
_SNOW = ("snowy_taiga_scrub", "snowy_fir_forest", "frozen_marsh", "frozen_lake")

# Append only our own variants. No vanilla biome gets a new attribute or feature.
_TAGS = {
    "is_overworld": tuple(_VARIANTS),
    "is_badlands": ("bryce",),
    "is_taiga": _FIR + _SCRUB + ("cold_steppe", "cold_marshland", "frozen_marsh"),
    "is_beach": ("warm_beach",),
    "is_jungle": ("stone_forest",),
    "is_savanna": _SAVANNA,
    "is_river": _LAKES,
    "allows_surface_slime_spawns": ("marshland",),
    "spawns_white_rabbits": _SNOW,
    "spawns_snow_foxes": _SNOW,
    "spawns_cold_variant_frogs": ("cold_marshland", "frozen_marsh"),
    "has_structure/mineshaft": tuple(name for name in _VARIANTS if name != "bryce"),
    "has_structure/mineshaft_mesa": ("bryce",),
    "has_structure/stronghold": tuple(_VARIANTS),
    "has_structure/trial_chambers": tuple(_VARIANTS),
    "has_structure/shipwreck_beached": ("warm_beach",),
    "has_structure/buried_treasure": ("warm_beach",),
    "has_structure/village_taiga": ("fir_forest", "taiga_scrub"),
    "has_structure/village_snowy": ("snowy_taiga_scrub", "snowy_fir_forest"),
    "has_structure/village_savanna": ("steppe", "savanna_scrub"),
    "has_structure/village_plains": ("flower_plains",),
    "has_structure/jungle_temple": ("stone_forest",),
    "has_structure/swamp_hut": ("marshland",),
    "has_structure/igloo": ("snowy_taiga_scrub", "snowy_fir_forest"),
    "has_structure/trail_ruins": _FIR + ("stone_forest",),
}


def _spawns(name: str) -> dict:
    def mob(entity: str, weight: int, count: int) -> dict:
        return {"type": f"minecraft:{entity}", "weight": weight, "count": count}

    groups = {
        "monster": [mob("zombie", 12, 3), mob("skeleton", 10, 2),
                    mob("spider", 8, 2), mob("creeper", 7, 1), mob("enderman", 1, 1)],
        "ambient": [mob("bat", 1, 3)],
    }
    if name in _LAKES:
        groups["water_ambient"] = [mob("salmon", 4, 3), mob("cod", 1, 2)]
        groups["water_creature"] = [mob("squid", 1, 2)]
        groups["monster"].append(mob("drowned", 4, 2))
    elif name == "warm_beach":
        groups["creature"] = [mob("turtle", 1, 3)]
        groups["water_ambient"] = [mob("tropical_fish", 1, 5)]
    elif name in _MARSHES:
        groups["creature"] = [mob("frog", 5, 3), mob("pig", 2, 2)]
        if name == "marshland":
            groups["monster"].append(mob("slime", 4, 1))
    elif name == "bryce":
        groups["creature"] = [mob("rabbit", 1, 2)]
        groups["monster"].append(mob("husk", 9, 2))
    else:
        animals = [mob("sheep", 5, 3), mob("chicken", 3, 3), mob("cow", 4, 2)]
        if name in _FIR + _SCRUB + ("cold_steppe",):
            animals.extend([mob("wolf", 2, 3), mob("fox", 2, 2), mob("rabbit", 4, 2)])
        elif name == "stone_forest":
            animals.extend([mob("parrot", 5, 2), mob("panda", 1, 1)])
        else:
            animals.extend([mob("pig", 3, 2), mob("horse", 2, 3)])
        groups["creature"] = animals
    return {"spawns_by_category": groups, "spawn_costs": {}}


def _placement(source: str, attempts: int, height: dict) -> dict:
    return {
        "feature": f"minecraft:{source}",
        "placement": [
            {"type": "minecraft:count", "count": attempts},
            {"type": "minecraft:in_square"},
            height,
            {"type": "minecraft:biome"},
        ],
    }


def _biome(name: str) -> dict:
    temperature, rainfall, plants = _VARIANTS[name]
    steps = [[] for _ in range(11)]
    if name in _GEOLOGY:
        steps[0] = [f"reterraforged:{_GEOLOGY[name][0]}"]
    steps[1] = ["minecraft:lake_lava_underground"]
    steps[2] = ["minecraft:amethyst_geode"]
    steps[3] = ["minecraft:monster_room"]
    steps[6] = [f"reterraforged:classic_{ore}" for ore in _DEPOSITS]
    steps[8] = ["minecraft:spring_water"]
    steps[9] = ["minecraft:glow_lichen"]
    for plant in sorted(plants, key=tuple(_PLANTS).index):
        steps[9].append(f"reterraforged:classic_{plant}")
    steps[10] = ["minecraft:freeze_top_layer"]
    water = "#508b8c" if name in _MARSHES else "#4082c1"
    if name in _SNOW:
        water = "#415e9a"
    elif name == "warm_beach":
        water = "#29a7be"
    return {
        "temperature": temperature,
        "downfall": rainfall,
        "has_precipitation": name not in _SAVANNA and name != "bryce",
        "effects": {"water_color": water},
        "attributes": {
            "minecraft:visual/sky_color": "#91baff" if temperature < 0.25 else "#7daaf2",
            "minecraft:visual/water_fog_color": "#192e37" if name in _MARSHES else "#101f47",
            "minecraft:gameplay/natural_mob_spawns": _spawns(name),
        },
        "carvers": ["minecraft:cave", "minecraft:canyon", "minecraft:cave_extra_underground"],
        "features": steps,
    }


def public_classic_files() -> dict[Path, object]:
    """Return fresh JSON values for one Classic content pack, without its preset."""
    worldgen = Path("data/reterraforged/worldgen")
    files: dict[Path, object] = {worldgen / f"biome/{name}.json": _biome(name) for name in _VARIANTS}
    for feature, config in _GEOLOGY.values():
        files[worldgen / f"feature/{feature}.json"] = deepcopy(config)
        # The native features already traverse the full chunk and check each
        # column's biome, so they need a single unfiltered call at the origin.
        files[worldgen / f"placed_feature/{feature}.json"] = {
            "feature": f"reterraforged:{feature}", "placement": [],
        }
    for ore, (attempts, low, high) in _DEPOSITS.items():
        files[worldgen / f"placed_feature/classic_{ore}.json"] = _placement(ore, attempts, {
            "type": "minecraft:height_range",
            "height": {
                "type": "minecraft:uniform",
                "min_inclusive": {"absolute": low},
                "max_inclusive": {"absolute": high},
            },
        })
    for plant, (source, attempts) in _PLANTS.items():
        heightmap = "OCEAN_FLOOR_WG" if plant == "lake_grass" else "WORLD_SURFACE_WG"
        files[worldgen / f"placed_feature/classic_{plant}.json"] = _placement(
            source, attempts, {"type": "minecraft:heightmap", "heightmap": heightmap},
        )
    for tag, names in _TAGS.items():
        files[Path(f"data/minecraft/tags/worldgen/biome/{tag}.json")] = {
            "replace": False, "values": [f"reterraforged:{name}" for name in names],
        }
    files[Path("data/reterraforged/tags/worldgen/biome/classic_variants.json")] = {
        "replace": False, "values": [f"reterraforged:{name}" for name in _VARIANTS],
    }
    return files
