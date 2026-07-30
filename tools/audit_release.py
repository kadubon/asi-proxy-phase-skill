#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Reject persisted local paths, credentials, and private-source markers."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {
    ".cff",
    ".json",
    ".jsonl",
    ".md",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}
FORBIDDEN = {
    "windows-absolute-path": re.compile(
        r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s\"'<>|]+"
    ),
    "wsl-user-path": re.compile(
        r"/mnt/[a-z]/Users/[A-Za-z0-9._-]+(?:/[^\s\"'<>]+)*",
        re.IGNORECASE,
    ),
    "linux-home-path": re.compile(
        r"/home/[A-Za-z0-9._-]+(?:/[^\s\"'<>]+)*"
    ),
    "root-home-path": re.compile(
        r"/root(?:/[^\s\"'<>]+)+"
    ),
    "macos-user-path": re.compile(
        r"/Users/[A-Za-z0-9._-]+(?:/[^\s\"'<>]+)*"
    ),
    "unix-temporary-path": re.compile(
        r"(?:/tmp|/private/tmp|/var/tmp)/[A-Za-z0-9._-]+(?:/[^\s\"'<>]+)*"
    ),
    "unc-path": re.compile(
        r"\\\\[A-Za-z0-9._-]+\\[A-Za-z0-9$._-]+(?:\\[^\s\"'<>|]+)*"
    ),
    "github-token": re.compile(r"gh[opsu]_[A-Za-z0-9_]{20,}"),
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Scan tracked release sources and an optional skill ZIP for local absolute "
            "paths, credential patterns, and private-source markers."
        )
    )
    parser.add_argument("--zip", type=Path, help="Optional release ZIP to inspect.")
    parser.add_argument("--pretty", action="store_true", help="Indent JSON output.")
    return parser.parse_args()


def tracked_files() -> list[Path]:
    output = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout
    return [
        ROOT / value.decode("utf-8")
        for value in output.split(b"\0")
        if value
    ]


def text_candidate(path: str) -> bool:
    value = Path(path)
    return value.suffix.casefold() in TEXT_SUFFIXES or value.name in {
        "LICENSE",
        "NOTICE",
        ".gitattributes",
        ".python-version",
    }


def scan_text(label: str, text: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    candidates = [text]
    json_unescaped = text.replace("\\\\", "\\")
    if json_unescaped != text:
        candidates.append(json_unescaped)
    seen: set[tuple[str, str]] = set()
    for finding_type, pattern in FORBIDDEN.items():
        for candidate in candidates:
            for match in pattern.finditer(candidate):
                digest = hashlib.sha256(
                    match.group(0).encode("utf-8")
                ).hexdigest()
                key = (finding_type, digest)
                if key in seen:
                    continue
                seen.add(key)
                findings.append(
                    {
                        "source": label,
                        "type": finding_type,
                        "match_sha256": digest,
                    }
                )
    if Path(label.split(":", 1)[-1]).suffix.casefold() in {".json", ".jsonl"} and re.search(
        r'"private"\s*:\s*true', text, re.IGNORECASE
    ):
        findings.append(
                {
                    "source": label,
                    "type": "private-repository-marker",
                    "match_sha256": hashlib.sha256(
                        b'"private": true'
                    ).hexdigest(),
            }
        )
    return findings


def scan_files(paths: Iterable[Path]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        if not text_candidate(relative):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            findings.append(
                {
                    "source": relative,
                    "type": "unreadable-release-text",
                    "error_type": type(exc).__name__,
                }
            )
            continue
        findings.extend(scan_text(relative, text))
    return findings


def scan_zip(path: Path) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not text_candidate(name):
                continue
            try:
                text = archive.read(name).decode("utf-8")
            except UnicodeDecodeError as exc:
                findings.append(
                    {
                        "source": f"{path.name}:{name}",
                        "type": "unreadable-release-text",
                        "error_type": type(exc).__name__,
                    }
                )
                continue
            findings.extend(scan_text(f"{path.name}:{name}", text))
    return findings


def main() -> int:
    args = parse_args()
    findings = scan_files(tracked_files())
    if args.zip is not None:
        if not args.zip.is_file():
            print("audit_release: requested ZIP was not found", file=sys.stderr)
            return 2
        findings.extend(scan_zip(args.zip))
    payload = {
        "ok": not findings,
        "tracked_files_scanned": len(tracked_files()),
        "zip_scanned": args.zip.name if args.zip else None,
        "findings": findings,
    }
    json.dump(
        payload,
        sys.stdout,
        ensure_ascii=True,
        indent=2 if args.pretty else None,
        sort_keys=True,
    )
    sys.stdout.write("\n")
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
