"""Test TerraForged terrain, biomes and spawn against the pinned Horizon integration tree."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
# The three upstream branches can be merged locally. Git assigns a new commit id
# to each merge, so verify the resulting source tree and pin the local commit.
HORIZON_TREE = "eff4fb5c83f69a44009dea80ebb3ae6c8e15dcef"


def checked_revision(horizon: Path) -> str:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(horizon), *args], text=True).strip()

    head = git("rev-parse", "HEAD")
    if git("rev-parse", head + "^{tree}") != HORIZON_TREE:
        raise ValueError(f"Build the documented Horizon merge with tree {HORIZON_TREE} first")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Use a Horizon checkout with clean tracked files")
    return head


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizon", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    horizon = args.horizon.resolve()
    output = args.output.resolve()
    if output.exists():
        parser.error("Choose a fresh output directory")
    try:
        checked_revision(horizon)
    except ValueError as error:
        parser.error(str(error))

    def toml_path(path: Path) -> str:
        return json.dumps(path.as_posix(), ensure_ascii=False)

    output.mkdir(parents=True)
    shutil.copyfile(horizon / "Cargo.lock", output / "Cargo.lock")
    (output / "Cargo.toml").write_text(f"""[package]
name = "terraforged-native-sdk-check"
version = "0.1.0"
edition = "2024"
publish = false

[lib]
path = {toml_path(ROOT / 'horizon/native-sdk/src/lib.rs')}

[dependencies]
horizon-mod-api = {{ path = {toml_path(horizon / 'crates/horizon-mod-api')} }}
terraforged-native-core = {{ path = {toml_path(ROOT / 'horizon/native-core')} }}
terraforged-native-adapter = {{ path = {toml_path(ROOT / 'horizon/native-adapter')} }}
serde_json = "=1.0.151"
""", encoding="utf-8")
    return subprocess.call(["cargo", "test", "--offline", "--target-dir", str(output / "target")], cwd=output)


if __name__ == "__main__":
    raise SystemExit(main())
