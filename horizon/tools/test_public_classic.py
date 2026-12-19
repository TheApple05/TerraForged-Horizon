"""Public Classic resources must stand alone and only affect the mapped variants."""

from graphlib import TopologicalSorter
import json
from pathlib import Path
import unittest

from public_classic import public_classic_files


class PublicClassicTest(unittest.TestCase):
    def setUp(self):
        self.files = public_classic_files()
        self.biomes = self.registry("biome")
        self.placed = self.registry("placed_feature")
        self.configured = self.registry("feature")

    def registry(self, kind):
        parent = Path(f"data/reterraforged/worldgen/{kind}")
        return {f"reterraforged:{k.stem}": v for k, v in self.files.items() if k.parent == parent}

    def test_only_classic_variants_are_added(self):
        target_file = Path(__file__).parents[1] / "tests/fixtures/classic-runtime-v1/targets.json"
        targets = json.loads(target_file.read_text(encoding="utf-8"))["targets"]
        self.assertEqual(len(self.biomes), 17)
        self.assertEqual(self.biomes.keys(), targets.keys())
        for path, content in self.files.items():
            self.assertIn(path.parts[1], {"minecraft", "reterraforged"})
            if path.parts[1] == "minecraft":
                self.assertEqual(path.parts[2:5], ("tags", "worldgen", "biome"))
            if path.parts[2] == "tags":
                self.assertIs(content["replace"], False)
                self.assertTrue(set(content["values"]) <= self.biomes.keys(), path)
        variants = self.files[Path("data/reterraforged/tags/worldgen/biome/classic_variants.json")]
        self.assertCountEqual(variants["values"], self.biomes)

    def test_resolvable_decorations_without_order_cycles(self):
        # Horizon sorts once across every possible biome. Shared vanilla
        # placements cannot conflict with ours if each step has at most one.
        graph = TopologicalSorter()
        shared = [set() for _ in range(11)]
        used = set()
        for name, biome in self.biomes.items():
            steps = biome["features"]
            self.assertEqual(len(steps), 11, name)
            for i, step in enumerate(steps):
                for key in step:
                    if key.startswith("minecraft:"):
                        shared[i].add(key)
                    else:
                        self.assertIn(key, self.placed, name)
                        used.add(key)
                for before, after in zip(step, step[1:]):
                    graph.add((i, after), (i, before))
        for entries in shared:
            self.assertLessEqual(len(entries), 1)
        graph.prepare()  # raises CycleError for competing orderings
        self.assertEqual(used, self.placed.keys())
        for key, placement in self.placed.items():
            source = placement["feature"]
            if source.startswith("minecraft:"):
                self.assertEqual(placement["placement"][-1]["type"], "minecraft:biome", key)
            else:
                self.assertIn(source, self.configured)

    def test_native_feature_contracts(self):
        for biome, rock in (("bryce", False), ("stone_forest", True), ("marshland", None)):
            [root] = self.biomes[f"reterraforged:{biome}"]["features"][0]
            feature = self.configured[self.placed[root]["feature"]]
            if rock is not None:
                self.assertEqual(feature["type"], "terraforged:classic_pillar")
                self.assertIs(feature["stone_forest"], rock)
            else:
                self.assertEqual(feature["type"], "terraforged:swamp_surface")
                for material in ("clay", "gravel", "dirt"):
                    self.assertEqual(feature[f"{material}_material"]["id"], f"minecraft:{material}")
        self.assertEqual(len(self.configured), 3)

    def test_climate_survival_and_forest_cover(self):
        for key, biome in self.biomes.items():
            groups = biome["attributes"]["minecraft:gameplay/natural_mob_spawns"]["spawns_by_category"]
            self.assertTrue(groups["monster"], key)
            self.assertTrue(groups.get("creature") or groups.get("water_ambient"), key)
            self.assertTrue(biome["features"][6], key)
            if "snowy" in key or "frozen" in key:
                self.assertLess(biome["temperature"], 0.15)
                self.assertTrue(biome["has_precipitation"])
            if key.endswith("fir_forest"):
                self.assertIn("reterraforged:classic_fir", biome["features"][9])

    def test_staging_a_control_pack_does_not_mutate_later_stages(self):
        original = public_classic_files()
        self.configured["reterraforged:classic_marsh_surface"]["clay_material"]["id"] = "test:other"
        self.biomes["reterraforged:bryce"]["features"][0].clear()
        self.assertEqual(original, public_classic_files())


if __name__ == "__main__":
    unittest.main()
