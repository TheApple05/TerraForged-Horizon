import hashlib
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import package_native
import verify_native_package


class NativePackageTargetTest(unittest.TestCase):
    def test_build_and_probe_use_the_stage_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / "build/qa/horizon/example"
            workspace = stage / "staged"
            package_dir = workspace / "crates/horizon-mods"
            (package_dir / "src/bin").mkdir(parents=True)
            (workspace / "Cargo.toml").write_text(
                '[workspace]\nresolver = "2"\nmembers = ["crates/horizon-mods"]\n', encoding="utf-8"
            )
            (package_dir / "Cargo.toml").write_text(
                '[package]\nname = "horizon-mods"\nversion = "0.1.0"\nedition = "2021"\n'
                '[features]\nindex = []\n', encoding="utf-8"
            )
            (package_dir / "src/lib.rs").touch()
            subprocess.run(
                ["cargo", "+stable", "generate-lockfile", "--offline", "--manifest-path", str(workspace / "Cargo.toml")],
                check=True,
            )
            (stage / "stage-result.json").write_text(json.dumps({
                "fullEngineSourceIncluded": True,
                "automaticWorldSelectionIncluded": True,
                "inputFiles": {},
                "horizonRevision": "test",
            }), encoding="utf-8")
            bundle = stage / "mods/terraforged_native"
            bundle.mkdir(parents=True)
            driver = root / "horizon/tests/rust/native_package_probe.rs"
            driver.parent.mkdir(parents=True)
            driver.write_text(
                'fn main() { println!("{{}}"); eprintln!("NATIVE_PACKAGE_READERS_OK"); }\n', encoding="utf-8"
            )
            archive = root / "temp.hmod"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("horizon-native.json", '{"version":"0.1.0"}')
            report = root / "result.json"
            other_target = root / "inherited-target"
            args = ["verify_native_package", "--workspace", str(workspace), "--report", str(report),
                    "--original", str(archive), "--package", str(archive)]
            with (patch.object(verify_native_package, "ROOT", root),
                  patch.object(sys, "argv", args),
                  patch.dict(os.environ, {"CARGO_TARGET_DIR": str(other_target)}),
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertEqual(verify_native_package.main(), 0)
            receipt = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(receipt["status"], "passed-native-package-readers")
            self.assertFalse(other_target.exists())


def make_package_tree(
    root,
    *,
    automatic=True,
    horizon="a" * 40,
    version="0.1.1-test",
    input_files=None,
    bundle_id="terraforged_native",
    bundle_revision=None,
    extra_bundle=None,
):
    stage = root / "build/qa/horizon/example"
    bundle = stage / "mods/terraforged_native"
    bundle.mkdir(parents=True)
    inputs = input_files or {}
    for relative, data in inputs.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (stage / "stage-result.json").write_text(json.dumps({
        "fullEngineSourceIncluded": True,
        "automaticWorldSelectionIncluded": automatic,
        "inputFiles": {relative: hashlib.sha256(data).hexdigest() for relative, data in inputs.items()},
        "horizonRevision": horizon,
    }), encoding="utf-8")
    (bundle / "horizon-mixin.toml").write_text(
        f'[mod]\nid = "{bundle_id}"\nversion = "{version}"\n\n'
        f'[compatibility]\nhorizon_revision = "{bundle_revision or horizon}"\n',
        encoding="utf-8",
    )
    (bundle / "kernel/src").mkdir(parents=True)
    (bundle / "kernel/src/lib.rs").write_text("// staged source\n", encoding="utf-8")
    for relative, data in (extra_bundle or {}).items():
        path = bundle / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    content = root / "horizon/native-content"
    (content / "assets/terraforged/lang").mkdir(parents=True)
    (content / "assets/terraforged/lang/en_us.json").write_text('{"key":"value"}\n', encoding="utf-8")
    (content / "data/terraforged/worldgen/world_preset").mkdir(parents=True)
    (content / "data/terraforged/worldgen/world_preset/default.json").write_text('{}\n', encoding="utf-8")
    (stage / "pristine").mkdir()
    (stage / "pristine/LICENSE").write_text("staged Horizon license\n", encoding="utf-8")
    for relative in ("licenses/ReTerraForged-MIT.txt", "licenses/TerraForged-MIT.txt", "horizon/LICENSE"):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{relative}\n", encoding="utf-8")
    return stage, bundle


class NativePackageVerifierGuardTest(unittest.TestCase):
    def run_verifier(self, root, workspace, report, original=None, package=None):
        original = original or root / "original.hmod"
        package = package or root / "package.hmod"
        args = [
            "verify_native_package",
            "--workspace", str(workspace),
            "--original", str(original),
            "--package", str(package),
            "--report", str(report),
        ]
        with patch.object(verify_native_package, "ROOT", root), \
             patch.object(sys, "argv", args), \
             contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            return verify_native_package.main()

    def make_stage(self, root, *, full=True, automatic=True, inputs=None):
        workspace = root / "build/qa/horizon/example/staged"
        workspace.mkdir(parents=True)
        (workspace.parent / "stage-result.json").write_text(json.dumps({
            "fullEngineSourceIncluded": full,
            "automaticWorldSelectionIncluded": automatic,
            "inputFiles": inputs or {},
            "horizonRevision": "test",
        }), encoding="utf-8")
        (workspace.parent / "mods/terraforged_native").mkdir(parents=True)
        return workspace

    def test_rejects_workspace_outside_a_fresh_full_source_stage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for workspace in (
                root / "build/other/horizon/staged",
                root / "build/qa/horizon/not-staged",
            ):
                workspace.mkdir(parents=True)
                with self.assertRaises(SystemExit) as raised:
                    self.run_verifier(root, workspace, root / "result.json")
                self.assertEqual(raised.exception.code, 2)

    def test_requires_full_engine_entry_mode_stage(self):
        for full, automatic in ((False, True), (True, False)):
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                workspace = self.make_stage(root, full=full, automatic=automatic)
                report = root / "result.json"
                with self.assertRaises(SystemExit) as raised:
                    self.run_verifier(root, workspace, report)
                self.assertEqual(raised.exception.code, 2)
                self.assertFalse(report.exists())

    def test_refuses_to_replace_report_or_restaged_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = self.make_stage(root)
            report = root / "result.json"
            report.write_text("existing evidence\n", encoding="utf-8")
            with self.assertRaises(SystemExit) as raised:
                self.run_verifier(root, workspace, report)
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual(report.read_text(encoding="utf-8"), "existing evidence\n")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "horizon/tools/source.txt"
            source.parent.mkdir(parents=True)
            source.write_text("changed source\n", encoding="utf-8")
            expected = hashlib.sha256(b"staged source\n").hexdigest()
            workspace = self.make_stage(root, inputs={"horizon/tools/source.txt": expected})
            report = root / "result.json"
            with self.assertRaisesRegex(ValueError, "Restage changed source horizon/tools/source.txt"):
                self.run_verifier(root, workspace, report)
            self.assertFalse(report.exists())

    def test_refuses_package_source_that_differs_from_stage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = self.make_stage(root)
            bundle = workspace.parent / "mods/terraforged_native/kernel"
            bundle.mkdir(parents=True)
            (bundle / "lib.rs").write_text("staged source\n", encoding="utf-8")
            archive = root / "package.hmod"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("mixins/terraforged_native/kernel/lib.rs", "tampered source\n")
            report = root / "result.json"
            with self.assertRaisesRegex(ValueError, "Packaged source differs"):
                self.run_verifier(root, workspace, report, package=archive)
            self.assertFalse(report.exists())
            self.assertFalse((workspace.parent / "result").exists())

    def test_refuses_conflicting_probe_in_existing_stage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = self.make_stage(root)
            driver = root / "horizon/tests/rust/native_package_probe.rs"
            driver.parent.mkdir(parents=True)
            driver.write_text("fn main() {}\n", encoding="utf-8")
            binary = "terraforged_package_probe_" + hashlib.sha256(driver.read_bytes()).hexdigest()[:12]
            dest = workspace / "crates/horizon-mods/src/bin" / (binary + ".rs")
            dest.parent.mkdir(parents=True)
            dest.write_text("conflicting probe\n", encoding="utf-8")
            archive = root / "package.hmod"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("horizon-native.json", '{"version":"0.1.0"}')
            report = root / "result.json"
            with self.assertRaisesRegex(ValueError, "Existing probe source differs"):
                self.run_verifier(root, workspace, report, package=archive)
            self.assertFalse(report.exists())

    def test_failed_compile_records_failed_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = self.make_stage(root)
            driver = root / "horizon/tests/rust/native_package_probe.rs"
            driver.parent.mkdir(parents=True)
            driver.write_text("fn main() {}\n", encoding="utf-8")
            archive = root / "package.hmod"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("horizon-native.json", '{"version":"0.1.0"}')
            report_path = root / "result.json"
            failed = subprocess.CompletedProcess([], 1, stdout="compile failed\n", stderr="")
            with patch.object(verify_native_package.subprocess, "run", return_value=failed):
                code = self.run_verifier(root, workspace, report_path, original=archive, package=archive)
            self.assertEqual(code, 1)
            receipt = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(receipt["status"], "failed")
            self.assertEqual(receipt["compileExitCode"], 1)
            self.assertTrue(receipt["packagedSourcesMatchStagedBundle"])
            self.assertFalse(receipt["gameAssetsReadOrDownloaded"])
            self.assertNotIn("observations", receipt)
            self.assertEqual((workspace.parent / "result/build.log").read_text(encoding="utf-8"), "compile failed\n")


class NativePackagePackagerTest(unittest.TestCase):
    def run_packager(self, root, stage, output):
        args = ["package_native", "--stage", str(stage), "--output", str(output)]
        with patch.object(package_native, "ROOT", root), \
             patch.object(sys, "argv", args), \
             contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            return package_native.main()

    def test_packages_deterministic_verified_archive_and_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage, bundle = make_package_tree(root, horizon="b" * 40, version="0.1.1-test")
            first = root / "build/distributions/first.hmod"
            second = root / "build/distributions/second.hmod"
            self.assertEqual(self.run_packager(root, stage, first), 0)
            self.assertEqual(self.run_packager(root, stage, second), 0)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            expected_entries = {
                "assets/terraforged/lang/en_us.json",
                "data/terraforged/worldgen/world_preset/default.json",
                "horizon-mod.toml",
                "horizon-native.json",
                "mixins/terraforged_native/horizon-mixin.toml",
                "mixins/terraforged_native/kernel/src/lib.rs",
                "mixins/terraforged_native/LICENSE",
                "mixins/terraforged_native/LICENSE-HORIZON",
                "mixins/terraforged_native/LICENSE-RETERRAFORGED",
                "mixins/terraforged_native/LICENSE-TERRAFORGED",
                "mixins/terraforged_native/README-TERRAFORGED.txt",
            }
            with zipfile.ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), sorted(expected_entries))
                self.assertEqual(
                    archive.read("mixins/terraforged_native/kernel/src/lib.rs"),
                    (bundle / "kernel/src/lib.rs").read_bytes(),
                )
                self.assertEqual(
                    archive.read("mixins/terraforged_native/LICENSE-HORIZON"),
                    (stage / "pristine/LICENSE").read_bytes(),
                )
                manifest = json.loads(archive.read("horizon-native.json"))
                self.assertEqual(manifest, {
                    "schema": 1,
                    "id": "terraforged_native",
                    "version": "0.1.1-test",
                    "game": "26.3",
                    "horizon": "b" * 40,
                    "mixins": package_native.MIXINS,
                })
                self.assertIn('version = "0.1.1-test"', archive.read("horizon-mod.toml").decode("utf-8"))
                receipt = json.loads(first.with_suffix(".hmod.json").read_text(encoding="utf-8"))
                self.assertEqual(receipt["status"], "packaged-procedural-native-source-not-player-qualified")
                self.assertEqual(receipt["sha256"], hashlib.sha256(first.read_bytes()).hexdigest())
                self.assertEqual(
                    receipt["stageResultSha256"],
                    hashlib.sha256((stage / "stage-result.json").read_bytes()).hexdigest(),
                )
                self.assertEqual(receipt["manifest"], manifest)
                self.assertEqual(set(receipt["entrySha256"]), expected_entries)
                for name in archive.namelist():
                    self.assertEqual(receipt["entrySha256"][name], hashlib.sha256(archive.read(name)).hexdigest())
            self.assertFalse(receipt["containsMinecraftResources"])
            self.assertFalse(receipt["containsTerrainSnapshots"])
            self.assertFalse(receipt["containsJavaOrQaRuntimeBinaries"])

    def test_rejects_invalid_stage_output_and_artifact_paths(self):
        cases = [
            ("stage outside", {"stage": "work/stage"}, SystemExit),
            ("output outside", {"output": "build/other/x.hmod"}, SystemExit),
            ("existing output", {"existing_output": True}, SystemExit),
            ("existing report", {"existing_report": True}, SystemExit),
            ("entry mode", {"automatic": False}, ValueError),
            ("bundled id", {"bundle_id": "other"}, ValueError),
            ("bundle revision", {"bundle_revision": "c" * 40}, ValueError),
            ("build artifact", {"extra_bundle": {"target/debug/tool.exe": b"x"}}, ValueError),
            ("lockfile", {"extra_bundle": {"Cargo.lock": b"x"}}, ValueError),
        ]
        for label, options, error in cases:
            with self.subTest(label):
                with tempfile.TemporaryDirectory() as temp:
                    root = Path(temp)
                    stage, _ = make_package_tree(
                        root,
                        automatic=options.get("automatic", True),
                        bundle_id=options.get("bundle_id", "terraforged_native"),
                        bundle_revision=options.get("bundle_revision"),
                        extra_bundle=options.get("extra_bundle"),
                    )
                    output = root / "build/distributions/terra.hmod"
                    if options.get("existing_output"):
                        output.parent.mkdir(parents=True)
                        output.write_bytes(b"existing output")
                    if options.get("existing_report"):
                        output.parent.mkdir(parents=True)
                        output.with_suffix(".hmod.json").write_text("{}", encoding="utf-8")
                    stage_argument = root / options["stage"] if "stage" in options else stage
                    if "output" in options:
                        output = root / options["output"]
                    with self.assertRaises(error):
                        self.run_packager(root, stage_argument, output)
                    if (
                        "stage" not in options
                        and "output" not in options
                        and not options.get("existing_output")
                        and not options.get("existing_report")
                    ):
                        self.assertFalse(output.exists())
                        self.assertFalse(output.with_suffix(".hmod.json").exists())

    def test_rejects_source_changed_after_stage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage, _ = make_package_tree(root, input_files={"horizon/tools/input.txt": b"expected\n"})
            (root / "horizon/tools/input.txt").write_bytes(b"changed\n")
            output = root / "build/distributions/terra.hmod"
            with self.assertRaisesRegex(ValueError, "Restage changed input horizon/tools/input.txt"):
                self.run_packager(root, stage, output)
            self.assertFalse(output.exists())
            self.assertFalse(output.with_suffix(".hmod.json").exists())


if __name__ == "__main__":
    unittest.main()
