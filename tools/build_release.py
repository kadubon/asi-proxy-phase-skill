#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Build a deterministic, skill-only ZIP and SHA-256 checksum."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "asi-proxy-phase-skill"
TEXT_SUFFIXES = {
    ".json",
    ".jsonl",
    ".md",
    ".py",
    ".txt",
    ".yaml",
    ".yml",
}
FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a deterministic ZIP containing only the Agent Skill directory."
    )
    parser.add_argument(
        "--version",
        required=True,
        help="Release version such as v1.0.1.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "dist",
        help="Destination directory (default: repository dist/).",
    )
    return parser.parse_args()


def normalized_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.casefold() in TEXT_SUFFIXES or path.name in {"LICENSE", "NOTICE"}:
        text = data.decode("utf-8")
        return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    return data


def main() -> int:
    args = parse_args()
    if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.version) is None:
        raise SystemExit("--version must use the form vMAJOR.MINOR.PATCH")
    if not (SKILL / "SKILL.md").is_file():
        raise SystemExit(f"skill entrypoint not found: {SKILL / 'SKILL.md'}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    archive = args.output_dir / f"asi-proxy-phase-skill-{args.version}.zip"
    checksum = archive.with_suffix(".zip.sha256")
    files = sorted(
        (
            path
            for path in SKILL.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        ),
        key=lambda path: path.relative_to(ROOT).as_posix(),
    )
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as handle:
        for path in files:
            relative = path.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(relative, FIXED_TIMESTAMP)
            info.create_system = 3
            info.external_attr = (0o100644 & 0xFFFF) << 16
            info.compress_type = zipfile.ZIP_STORED
            handle.writestr(info, normalized_bytes(path))

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum.write_text(f"{digest}  {archive.name}\n", encoding="ascii", newline="\n")
    print(
        json.dumps(
            {
                "archive": archive.name,
                "checksum": checksum.name,
                "ok": True,
                "sha256": digest,
            },
            ensure_ascii=True,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
