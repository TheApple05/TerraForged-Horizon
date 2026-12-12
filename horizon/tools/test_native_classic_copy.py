"""File and metadata checks for disposable 0.1.0 fixture copies."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import copy_sdk_classic_fixture as upgrade


class FixtureReader:
    """Use small JSON records for file handling tests, without a game checkout."""

    @staticmethod
    def read_dat(path):
        return json.loads(path.read_text(encoding="utf-8"))

    @classmethod
    def world_info(cls, world):
        return cls.read_dat(world / upgrade.GENERATION)["data"]["seed"], (0, 80, 0)


class ClassicCopyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.source, self.template, self.output = (root / n for n in ("source", "template", "copy"))
        for world in (self.source, self.template):
            (world / upgrade.GENERATION).parent.mkdir(parents=True)
            (world / "level.dat").write_bytes(b"level")
            (world / "datapacks.json").write_text('{"enabled":["vanilla"]}', encoding="utf-8")
            (world / upgrade.LOCK).write_bytes(b"lock")
        data = {"seed": 77, "dimensions": {
            upgrade.OVERWORLD: {"type": upgrade.OVERWORLD, "generator": upgrade.LEGACY}
        }}
        self.record = {"DataVersion": 5023, "data": data}
        (self.source / upgrade.GENERATION).write_text(json.dumps(self.record), encoding="utf-8")
        data["horizon:world_preset"] = "terraforged:classic"
        cell = {"type": "terraforged:cell"}
        self.generator = {
            "type": "minecraft:noise",
            "biome_source": {"type": "terraforged:classic", "config": {}, "base": upgrade.LEGACY["biome_source"]},
            "settings": {"noise_router": [cell] * 206,
                         "aquifers": {"exclusion": [cell] * 2, "surface_level": [cell] * 100}},
        }
        data["dimensions"][upgrade.OVERWORLD]["generator"] = self.generator
        self.before = upgrade.inventory(self.source)

    def copy(self):
        (self.template / upgrade.GENERATION).write_text(json.dumps(self.record), encoding="utf-8")
        return upgrade.copy_fixture(FixtureReader, self.source, self.template, self.output)

    def tearDown(self):
        self.assertEqual(upgrade.inventory(self.source), self.before)

    def test_copy_changes_only_generation_settings_and_omits_lock(self):
        self.assertEqual(self.copy(), 2)
        expected = {**self.before, upgrade.GENERATION: upgrade.sha256(self.template / upgrade.GENERATION)}
        self.assertEqual(upgrade.inventory(self.output), expected)
        self.assertFalse((self.output / upgrade.LOCK).exists())
        self.assertFalse((self.output / "level.dat").samefile(self.source / "level.dat"))
        with self.assertRaisesRegex(ValueError, "new output"):
            self.copy()

    def test_nested_target_rejected_before_creation(self):
        self.output = self.source / "inside" / "copy"
        with self.assertRaisesRegex(ValueError, "separate"):
            self.copy()
        self.assertFalse(self.output.parent.exists())

    def test_rejects_mismatched_seed(self):
        self.record["data"]["seed"] = 78
        with self.assertRaisesRegex(ValueError, "Seed"):
            self.copy()
        self.assertFalse(self.output.exists())

    def test_rejects_unexpected_base_biome_source(self):
        self.generator["biome_source"]["base"] = {"type": "minecraft:fixed"}
        with self.assertRaisesRegex(ValueError, "Classic mapper"):
            self.copy()
        self.assertFalse(self.output.exists())

    def test_rejects_extra_template_packs(self):
        (self.template / "datapacks.json").write_text('{"enabled":["vanilla","file/other"]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "default data packs"):
            self.copy()
        self.assertFalse(self.output.exists())

    def test_rejects_destination_inside_an_unrelated_world(self):
        other = self.output.parent / "other"
        other.mkdir()
        (other / "level.dat").write_bytes(b"other world")
        self.output = other / "backups" / "copy"
        with self.assertRaisesRegex(ValueError, "outside any existing world"):
            self.copy()
        self.assertFalse(self.output.parent.exists())

    def test_rejects_a_link_to_files_outside_the_source(self):
        link = self.source / "linked"
        try:
            link.symlink_to(self.template, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Cannot create a test link: {error}")
        try:
            with self.assertRaisesRegex(ValueError, "link"):
                self.copy()
            self.assertFalse(self.output.exists())
        finally:
            link.unlink()

    def test_incomplete_copy_stays_out_of_saves(self):
        with patch.object(upgrade.shutil, "copyfile", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.copy()
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
