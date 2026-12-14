import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class NativePresetEditorWiringTest(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_engine_revision_pins_agree(self):
        manifest = tomllib.loads(self.read("horizon/native-host/horizon-mixin.toml"))
        engine = manifest["compatibility"]["horizon_revision"]
        stage = re.search(
            r'^PIN = "([0-9a-f]{40})"',
            self.read("horizon/tools/stage_native_host.py"),
            re.MULTILINE,
        ).group(1)
        forwarding = re.search(
            r"^PIN='([0-9a-f]{40})'",
            self.read("horizon/tools/generate_pipeline_forwarding.py"),
            re.MULTILINE,
        ).group(1)
        workflow = re.search(
            r"host-source fetch --depth=1 origin ([0-9a-f]{40})",
            self.read(".github/workflows/native-host.yml"),
        ).group(1)
        self.assertEqual({engine, stage, forwarding, workflow}, {engine})

    def test_mixin_revision_pins_agree(self):
        package = re.search(
            r"MIXINS='([0-9a-f]{40})'",
            self.read("horizon/tools/package_native.py"),
        ).group(1)
        workflow = re.search(
            r"mixin-source fetch --depth=1 origin ([0-9a-f]{40})",
            self.read(".github/workflows/native-host.yml"),
        ).group(1)
        self.assertEqual(package, workflow)

    def test_preset_editor_is_staged_and_documented(self):
        stage = self.read("horizon/tools/stage_native_host.py")
        self.assertIn('("preset_editor.rs", "preset_editor.rs")', stage)
        self.assertIn("pub mod preset_editor;", stage)
        self.assertIn(
            "pub mod preset_editor;",
            self.read("horizon/native-adapter/src/lib.rs"),
        )
        self.assertIn(
            "28 supported native controls",
            self.read("docs/horizon/native-preset-customize.md"),
        )


if __name__ == "__main__":
    unittest.main()
