#!/usr/bin/env python3
"""Synchronize OGG files with sounds.json and create a clean Minecraft resource-pack ZIP."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOUNDS_DIR = ROOT / "assets" / "kladlend" / "sounds"
SOUNDS_JSON = ROOT / "assets" / "kladlend" / "sounds.json"
SOUND_ID_PART = re.compile(r"^[a-z0-9_-]+$")


class BuildError(Exception):
    pass


def sound_id_for(path: Path) -> str:
    relative = path.relative_to(SOUNDS_DIR).with_suffix("")
    sound_id = relative.as_posix()
    if not all(SOUND_ID_PART.fullmatch(part) for part in sound_id.split("/")):
        raise BuildError(
            f"Unsupported OGG filename/path: {path.relative_to(ROOT).as_posix()}. "
            "Use lowercase letters, digits, underscores, and hyphens."
        )
    return sound_id


def expected_subtitle(sound_id: str) -> str | None:
    # Chase tracks follow the existing KladLend subtitle convention.
    if sound_id.startswith("chase_") and len(sound_id) > len("chase_"):
        suffix = sound_id[len("chase_"):]
        if "/" not in suffix:
            return f"kladlend.chase.{suffix}"
    return None


def load_and_sync_registry(check_only: bool) -> tuple[dict, int]:
    if not SOUNDS_JSON.is_file():
        raise BuildError(f"Missing sound registry: {SOUNDS_JSON.relative_to(ROOT)}")

    try:
        sounds = json.loads(SOUNDS_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BuildError(f"sounds.json is not valid JSON: {exc}") from exc

    if not isinstance(sounds, dict):
        raise BuildError("sounds.json must contain a JSON object")

    if not SOUNDS_DIR.is_dir():
        raise BuildError(f"Missing sounds directory: {SOUNDS_DIR.relative_to(ROOT)}")

    audio_files = sorted(SOUNDS_DIR.rglob("*.ogg"))
    if not audio_files:
        raise BuildError("No .ogg audio files were found in assets/kladlend/sounds/")

    added = 0
    for audio_path in audio_files:
        if audio_path.is_symlink() or not audio_path.is_file():
            raise BuildError(f"Audio asset must be a regular file: {audio_path}")
        with audio_path.open("rb") as handle:
            if handle.read(4) != b"OggS":
                raise BuildError(f"File does not have an OGG container header: {audio_path}")

        sound_id = sound_id_for(audio_path)
        resource_name = f"kladlend:{sound_id}"
        entry = sounds.get(sound_id)

        if entry is None:
            if check_only:
                raise BuildError(f"Unregistered audio file: {audio_path.relative_to(ROOT)}")
            entry = {"sounds": [{"name": resource_name, "stream": True}]}
            subtitle = expected_subtitle(sound_id)
            if subtitle:
                entry["subtitle"] = subtitle
            sounds[sound_id] = entry
            added += 1
            continue

        if not isinstance(entry, dict):
            raise BuildError(f"Sound event '{sound_id}' must be a JSON object")
        entries = entry.get("sounds")
        if not isinstance(entries, list):
            raise BuildError(f"Sound event '{sound_id}' must contain a sounds array")

        has_resource = any(
            item == resource_name
            or (isinstance(item, dict) and item.get("name") == resource_name)
            for item in entries
        )
        if not has_resource:
            if check_only:
                raise BuildError(
                    f"Sound event '{sound_id}' does not reference {resource_name}"
                )
            entries.append({"name": resource_name, "stream": True})
            added += 1

    # Catch registry entries that point to missing KladLend OGG files.
    for event_id, entry in sounds.items():
        if not isinstance(entry, dict):
            raise BuildError(f"Sound event '{event_id}' must be a JSON object")
        entries = entry.get("sounds")
        if not isinstance(entries, list):
            raise BuildError(f"Sound event '{event_id}' must contain a sounds array")
        for item in entries:
            resource_name = item if isinstance(item, str) else (
                item.get("name") if isinstance(item, dict) else None
            )
            if isinstance(resource_name, str) and resource_name.startswith("kladlend:"):
                relative = resource_name.removeprefix("kladlend:")
                if not relative or ".." in Path(relative).parts:
                    raise BuildError(f"Unsafe resource name in event '{event_id}': {resource_name}")
                target = SOUNDS_DIR / f"{relative}.ogg"
                if not target.is_file():
                    raise BuildError(
                        f"Sound event '{event_id}' references a missing file: "
                        f"{target.relative_to(ROOT).as_posix()}"
                    )

    return sounds, added


def create_zip(output_path: Path) -> tuple[int, int]:
    pack_meta = ROOT / "pack.mcmeta"
    assets_dir = ROOT / "assets"

    if not pack_meta.is_file():
        raise BuildError("Missing pack.mcmeta")
    try:
        json.loads(pack_meta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BuildError(f"pack.mcmeta is not valid JSON: {exc}") from exc
    if not assets_dir.is_dir():
        raise BuildError("Missing assets/ directory")

    files = [pack_meta]
    for path in sorted(assets_dir.rglob("*")):
        if path.is_symlink():
            raise BuildError(f"Symlinks are not allowed in the resource pack: {path}")
        if path.is_file():
            files.append(path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        output_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())

    with zipfile.ZipFile(output_path, "r") as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise BuildError(f"ZIP integrity check failed at: {bad_member}")
        roots = {Path(name).parts[0] for name in archive.namelist() if name}
        if roots - {"pack.mcmeta", "assets"}:
            raise BuildError(f"Unexpected top-level files in ZIP: {sorted(roots)}")

    return len(files), output_path.stat().st_size


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Register every OGG sound and build a clean resource-pack ZIP."
    )
    parser.add_argument(
        "--output",
        default="build/KladLend-Resource-Pack.zip",
        help="Output ZIP path (default: build/KladLend-Resource-Pack.zip)",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Fail on missing registrations instead of updating sounds.json.",
    )
    args = parser.parse_args()

    try:
        sounds, added = load_and_sync_registry(args.check_only)
        if added and not args.check_only:
            SOUNDS_JSON.write_text(
                json.dumps(sounds, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"Registered or repaired {added} OGG sound event(s) in sounds.json.")
        else:
            print("Sound registry is synchronized; no changes were needed.")

        output = Path(args.output)
        if not output.is_absolute():
            output = ROOT / output
        file_count, size = create_zip(output)
        print(f"Built {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output}")
        print(f"ZIP contains {file_count} files ({size:,} bytes).")
        print("Included top-level paths: pack.mcmeta, assets/")
        return 0
    except (BuildError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
