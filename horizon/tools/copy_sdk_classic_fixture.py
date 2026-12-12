"""Make a disposable test copy of a closed, default 0.1.0 world for the Classic SDK.

Use a freshly created Classic world with the same seed and options as the
template. Both originals stay read-only. Use the copy only for compatibility tests.
Keep the original world on the matching 0.1.0 runtime.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

from check_native_sdk import checked_revision
from verify_sdk_classic import settings

GENERATION = Path("data/minecraft/world_gen_settings.dat")
LOCK = Path("session.lock")
OVERWORLD = "minecraft:overworld"
LEGACY = {
    "type": "minecraft:noise",
    "settings": "terraforged:overworld",
    "biome_source": {"type": "minecraft:multi_noise", "preset": OVERWORLD},
}


def regular(path: Path) -> bool:
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode))):
        raise ValueError(f"Unsupported link or special file in test world: {path}")
    return stat.S_ISREG(info.st_mode)


@contextmanager
def closed_world(world: Path):
    regular(world)
    regular(world / LOCK)
    # Horizon locks the entire session file. Keep a conflicting lock on its
    # first byte through verification. Never create, truncate or copy the lock.
    with (world / LOCK).open("rb") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
                fcntl.lockf(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError(f"Close the world before testing: {world.name}") from error
        yield


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def inventory(world: Path) -> dict[Path, str]:
    result = {}
    for directory, folders, files in os.walk(world, onerror=raise_error):
        for name in folders:
            regular(Path(directory) / name)
        for name in files:
            path = Path(directory) / name
            if path != world / LOCK and regular(path):
                result[path.relative_to(world)] = sha256(path)
    return result


def raise_error(error: OSError) -> None:
    raise error


def validate(reader, source: Path, template: Path) -> None:
    for world in (source, template):
        for item in ("level.dat", "datapacks.json", GENERATION):
            path = world / item
            if path.resolve() != path or not regular(path):
                raise ValueError(f"Unexpected test world path: {path}")
        if json.loads((world / "datapacks.json").read_text(encoding="utf-8"))["enabled"] != ["vanilla"]:
            raise ValueError("Only the default data packs are supported")
        if (world / "datapacks").exists() or (world / GENERATION.with_suffix(".dat_old")).exists():
            raise ValueError("Unexpected world-local packs or generation settings backup")
    old, new = (reader.read_dat(world / GENERATION) for world in (source, template))
    if old["DataVersion"] != 5023 or new["DataVersion"] != 5023:
        raise ValueError("Use Minecraft 26.3 worlds")
    data = old["data"]
    stem = data["dimensions"][OVERWORLD]
    if "horizon:world_preset" in data or stem != {"type": OVERWORLD, "generator": LEGACY}:
        raise ValueError("Source must use the original 0.1.0 TerraForged Overworld")
    classic = settings(reader, template)
    # Compare the entire record with only the two intended changes. Use
    # the engine's own NBT file without re-encoding any numeric tag types.
    stem["generator"] = classic["dimensions"][OVERWORLD]["generator"]
    data["horizon:world_preset"] = "terraforged:classic"
    if old != new:
        raise ValueError("Seed, options or other dimensions differ between worlds")


def copy_fixture(reader, source: Path, template: Path, output: Path) -> int:
    paths = (source, template, output)
    if any(p != p.resolve() for p in paths) or any(
        a.is_relative_to(b) for i, a in enumerate(paths) for j, b in enumerate(paths) if i != j
    ):
        raise ValueError("Use three separate, non-nested world paths without links")
    if output.exists() or any((p / "level.dat").exists() for p in output.parents):
        raise ValueError("Choose a new output outside any existing world")
    with closed_world(source), closed_world(template):
        validate(reader, source, template)
        original = inventory(source)
        expected = {**original, GENERATION: sha256(template / GENERATION)}
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            candidate = Path(temp) / "copy"
            for rel in original:
                path = candidate / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile((template if rel == GENERATION else source) / rel, path)
            if inventory(candidate) != expected or inventory(source) != original:
                raise ValueError("Source or copy changed during the test")
            if sha256(template / GENERATION) != expected[GENERATION]:
                raise ValueError("Template settings changed during the test")
            if reader.world_info(source) != reader.world_info(candidate):
                raise ValueError("Stored seed or spawn changed")
            if output.exists():
                raise FileExistsError(output)
            candidate.rename(output)
        return len(original) - 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("horizon", "source", "template", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    try:
        engine = args.horizon.resolve()
        checked_revision(engine)
        sys.path.insert(0, str(engine / "tools"))
        import world_compare

        count = copy_fixture(world_compare, args.source.absolute(), args.template.absolute(), args.output.absolute())
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(f"Verified {count} unchanged files and the new Classic generation settings in {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
