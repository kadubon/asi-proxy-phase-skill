#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Run offline installation and integrity checks for the installed skill."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def result(name: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "passed": passed, "detail": detail}


def main() -> int:
    checks: list[dict[str, Any]] = []
    checks.append(
        result(
            "python-version",
            sys.version_info >= (3, 11),
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        )
    )

    skill_files = sorted(SKILL_ROOT.rglob("SKILL.md"))
    checks.append(
        result(
            "single-skill-entrypoint",
            skill_files == [SKILL_ROOT / "SKILL.md"],
            ", ".join(str(path.relative_to(SKILL_ROOT)) for path in skill_files),
        )
    )

    required = [
        SKILL_ROOT / "SKILL.md",
        SKILL_ROOT / "LICENSE.txt",
        SKILL_ROOT / "NOTICE.txt",
        SKILL_ROOT / "references" / "papers.jsonl",
        SKILL_ROOT / "references" / "repositories.json",
        SKILL_ROOT / "references" / "source-state.json",
        SKILL_ROOT / "assets" / "intervention-packet.schema.json",
        SKILL_ROOT / "assets" / "intervention-packet.example.json",
    ]
    missing = [str(path.relative_to(SKILL_ROOT)) for path in required if not path.is_file()]
    checks.append(result("required-files", not missing, ", ".join(missing) or "complete"))

    try:
        papers = [
            json.loads(line)
            for line in (SKILL_ROOT / "references" / "papers.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        canonical = [
            record
            for record in papers
            if record.get("record_type") == "canonical_paper"
        ]
        archive_only = [
            record
            for record in papers
            if record.get("record_type") == "archive_only_provenance"
        ]
        paper_ok = (
            len(papers) == 231
            and len(canonical) == 227
            and len(archive_only) == 4
            and len({record.get("doi") for record in canonical}) == 227
        )
        checks.append(
            result(
                "paper-index",
                paper_ok,
                f"canonical={len(canonical)}, archive_only={len(archive_only)}",
            )
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        checks.append(result("paper-index", False, str(exc)))

    try:
        repositories = load_json(
            SKILL_ROOT / "references" / "repositories.json"
        )["repositories"]
        repo_ok = (
            len(repositories) == 53
            and len({record.get("name") for record in repositories}) == 53
            and all(
                isinstance(record.get("head_sha"), str)
                and len(record["head_sha"]) == 40
                for record in repositories
            )
        )
        checks.append(result("repository-index", repo_ok, f"records={len(repositories)}"))
    except (OSError, TypeError, KeyError, ValueError, json.JSONDecodeError) as exc:
        checks.append(result("repository-index", False, str(exc)))

    try:
        state = load_json(SKILL_ROOT / "references" / "source-state.json")
        expected = state["hashes"]
        actual_papers = sha256(SKILL_ROOT / "references" / "papers.jsonl")
        actual_repositories = sha256(
            SKILL_ROOT / "references" / "repositories.json"
        )
        hashes_ok = (
            expected["derived_papers_jsonl_sha256"] == actual_papers
            and expected["repositories_json_sha256"] == actual_repositories
        )
        checks.append(
            result(
                "internal-hashes",
                hashes_ok,
                (
                    f"papers={actual_papers}; "
                    f"repositories={actual_repositories}"
                ),
            )
        )
    except (OSError, TypeError, KeyError, ValueError, json.JSONDecodeError) as exc:
        checks.append(result("internal-hashes", False, str(exc)))

    repository_license = SKILL_ROOT.parent / "LICENSE"
    if repository_license.is_file():
        license_ok = repository_license.read_bytes() == (
            SKILL_ROOT / "LICENSE.txt"
        ).read_bytes()
        license_detail = "root and bundle licenses match"
    else:
        license_ok = (SKILL_ROOT / "LICENSE.txt").is_file()
        license_detail = "installed skill license is present"
    checks.append(result("license", license_ok, license_detail))

    commands = [
        (
            "packet-example",
            [
                sys.executable,
                str(SKILL_ROOT / "scripts" / "validate_packet.py"),
                str(SKILL_ROOT / "assets" / "intervention-packet.example.json"),
            ],
        ),
        (
            "offline-search",
            [
                sys.executable,
                str(SKILL_ROOT / "scripts" / "query_sources.py"),
                "--query",
                "verification provenance",
                "--kind",
                "all",
                "--limit",
                "2",
            ],
        ),
    ]
    for name, command in commands:
        completed = subprocess.run(
            command,
            cwd=SKILL_ROOT,
            capture_output=True,
            check=False,
        )
        detail = (
            completed.stdout.decode("ascii", errors="replace").strip()
            if completed.returncode == 0
            else completed.stderr.decode("utf-8", errors="replace").strip()
        )
        checks.append(result(name, completed.returncode == 0, detail[:500]))

    ok = all(check["passed"] for check in checks)
    json.dump(
        {
            "ok": ok,
            "skill_root": str(SKILL_ROOT),
            "python_executable": sys.executable,
            "checks": checks,
        },
        sys.stdout,
        ensure_ascii=True,
        sort_keys=True,
    )
    sys.stdout.write("\n")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
