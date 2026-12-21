#!/usr/bin/env python3
"""Validated conversion of one approved incoming audio file to OGG Vorbis."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
SAFE_ID = re.compile(r"^[a-z0-9_]+$")
SAFE_SUBTITLE = re.compile(r"^[a-z0-9_.-]+$")
AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac"}


class JobError(Exception):
    pass


def command(args):
    result = subprocess.run(
        args, cwd=ROOT, text=True, capture_output=True, check=False
    )
    if result.returncode:
        raise JobError(
            f"Command failed: {' '.join(args)}\n{result.stderr[-2500:]}"
        )
    return result.stdout.strip()


def repo_path(value, source=False):
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise JobError(f"Unsafe path: {value}")
    resolved = (ROOT / path).resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError:
        raise JobError(f"Path leaves repository: {value}")
    if source:
        try:
            resolved.relative_to((ROOT / "incoming").resolve())
        except ValueError:
            raise JobError("Source audio must be stored inside incoming/")
    return resolved


def probe(path):
    raw = command([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_name,sample_rate,channels",
        "-show_entries", "format=duration",
        "-of", "json", str(path)
    ])
    info = json.loads(raw)
    streams = info.get("streams", [])
    if not streams:
        raise JobError(f"No audio stream found in {path.name}")
    duration = float(info.get("format", {}).get("duration", 0))
    if duration <= 0 or duration > 21600:
        raise JobError(f"Audio duration is invalid or exceeds 6 hours: {duration}")
    return streams[0], duration


def main():
    if len(sys.argv) != 2:
        raise JobError("Usage: process_audio_job.py incoming/queue/job.json")

    manifest_rel = sys.argv[1]
    if not manifest_rel.startswith("incoming/queue/") or not manifest_rel.endswith(".json"):
        raise JobError("Manifest must be a JSON file inside incoming/queue/")

    manifest_path = repo_path(manifest_rel)
    if not manifest_path.is_file():
        raise JobError(f"Manifest not found: {manifest_rel}")

    job = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(job, dict) or job.get("approved") is not True:
        raise JobError('Manifest must explicitly contain "approved": true')

    source_rel = job.get("source")
    sound_id = job.get("sound_id")
    subtitle = job.get("subtitle")
    stream = job.get("stream", True)
    overwrite = job.get("overwrite", False)

    if not isinstance(source_rel, str) or not source_rel:
        raise JobError("Field 'source' is required")
    source = repo_path(source_rel, source=True)
    if not source.is_file() or source.is_symlink():
        raise JobError(f"Source file does not exist or is not regular: {source_rel}")
    if source.suffix.lower() not in AUDIO_EXTENSIONS:
        raise JobError(f"Unsupported audio type: {source.suffix}")
    if not isinstance(sound_id, str) or not SAFE_ID.fullmatch(sound_id):
        raise JobError("sound_id must use lowercase letters, digits, and underscores")
    if subtitle is not None and (
        not isinstance(subtitle, str) or not SAFE_SUBTITLE.fullmatch(subtitle)
    ):
        raise JobError("subtitle contains unsupported characters")
    if not isinstance(stream, bool) or not isinstance(overwrite, bool):
        raise JobError("stream and overwrite must be JSON booleans")

    sounds_path = ROOT / "assets/kladlend/sounds.json"
    output_path = ROOT / f"assets/kladlend/sounds/{sound_id}.ogg"
    sounds = json.loads(sounds_path.read_text(encoding="utf-8"))
    if not isinstance(sounds, dict):
        raise JobError("sounds.json must contain a JSON object")

    if not overwrite and (output_path.exists() or sound_id in sounds):
        raise JobError(
            f"Sound '{sound_id}' already exists. Set overwrite=true only for an intentional replacement."
        )

    source_stream, source_duration = probe(source)
    print(
        f"Input: {source_duration:.2f}s, codec={source_stream.get('codec_name')}, "
        f"sample_rate={source_stream.get('sample_rate')}, channels={source_stream.get('channels')}"
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    command([
        "ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", str(source),
        "-map", "0:a:0", "-vn", "-map_metadata", "-1",
        "-c:a", "libvorbis", "-q:a", "5", str(output_path)
    ])

    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise JobError("FFmpeg did not produce a non-empty output")
    output_stream, output_duration = probe(output_path)
    if output_stream.get("codec_name") != "vorbis":
        raise JobError("Output codec check failed: expected Vorbis")

    entry = {
        "sounds": [{"name": f"kladlend:{sound_id}", "stream": stream}]
    }
    if subtitle:
        entry["subtitle"] = subtitle
    sounds[sound_id] = entry
    sounds_path.write_text(
        json.dumps(sounds, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    output_rel = output_path.relative_to(ROOT).as_posix()
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as handle:
            handle.write(f"output_path={output_rel}\n")
            handle.write(f"sound_id={sound_id}\n")

    print(
        f"Created {output_rel} ({output_path.stat().st_size} bytes, "
        f"{output_duration:.2f}s, OGG Vorbis)."
    )
    print(f"Registered kladlend:{sound_id} in sounds.json.")


if __name__ == "__main__":
    try:
        main()
    except (JobError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        sys.exit(1)
