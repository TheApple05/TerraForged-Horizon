"""Exercise both release presets without access to a Minecraft installation."""

from pathlib import Path
import json
import subprocess
import unittest

from check_native_sdk import ROOT
from stage_native_sdk import classic_files


class TestPublicPreset(unittest.TestCase):
    def test_engine_resolves_game_ids_and_only_classic_uses_the_custom_source(self):
        editable = json.loads(subprocess.check_output([
            "cargo", "run", "--quiet", "--offline", "--locked",
            "--manifest-path", str(ROOT / "horizon/native-adapter/Cargo.toml"),
            "--bin", "stock_preset", "--", "--public",
        ]))
        files = classic_files(editable)
        classic = files[Path("data/terraforged/worldgen/world_preset/classic.json")]
        regular = editable["dimensions"]["minecraft:overworld"]["generator"]
        fixed = classic["dimensions"]["minecraft:overworld"]["generator"]
        self.assertEqual("minecraft:multi_noise", regular["biome_source"]["type"])
        self.assertEqual({"type": "terraforged:classic"}, fixed["biome_source"])
        self.assertEqual(regular["settings"], fixed["settings"])
        for dimension in ("minecraft:the_nether", "minecraft:the_end"):
            self.assertEqual(editable["dimensions"][dimension], classic["dimensions"][dimension])
            self.assertNotIn("terraforged:", json.dumps(classic["dimensions"][dimension]))

        settings = regular["settings"]
        self.assertEqual("minecraft:overworld", settings["material_rule"])
        for root in (settings["noise_router"]["final_density"],
                     settings["aquifers"]["exclusion"], settings["aquifers"]["surface_level"]):
            encoded = json.dumps(root)
            self.assertIn("terraforged:cell", encoded)
            self.assertNotIn("terraforged:source/", encoded)
            self.assertNotIn("reterraforged:cell", encoded)
        self.assertIn("minecraft:overworld/caves/noodle", json.dumps(settings))


if __name__ == "__main__":
    unittest.main()
