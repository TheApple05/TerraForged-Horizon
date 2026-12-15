"""Test TerraForged terrain, biomes and spawn against the pinned Horizon integration tree."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
# First upstream commit with all three Classic APIs. This commit predates
# the ring-search optimization, so keep the faster preview reproducible too.
HORIZON_API_REVISION = "1b5317891151b226c9dfdadfeb1fc63bbd7a0c7a"
# Local merges of the search fix have different commits but the same tree.
HORIZON_TREE = "1df7def398ebd4afa9c08a637fa3f22e85757b63"


def checked_revision(horizon: Path) -> str:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(horizon), *args], text=True).strip()

    head = git("rev-parse", "HEAD")
    if head != HORIZON_API_REVISION and git("rev-parse", head + "^{tree}") != HORIZON_TREE:
        raise ValueError(
            f"Use Horizon commit {HORIZON_API_REVISION} or the optimized integration tree {HORIZON_TREE}"
        )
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
