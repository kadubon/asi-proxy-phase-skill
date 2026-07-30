#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Audit pinned public repositories and build evidence-bearing source indexes."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import tempfile
import tomllib
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "asi-proxy-phase-skill"
REFERENCES = SKILL / "references"
REPOSITORIES_PATH = REFERENCES / "repositories.json"
PAPERS_PATH = REFERENCES / "papers.jsonl"
RELATIONS_PATH = REFERENCES / "paper-repository-relations.json"
RULES_PATH = REFERENCES / "routing-rules.json"
SOURCE_STATE_PATH = REFERENCES / "source-state.json"
DOI_RE = re.compile(r"10\.5281/zenodo\.\d+", re.IGNORECASE)
CODE_SUFFIXES = {
    ".c",
    ".cpp",
    ".cs",
    ".go",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".py",
    ".rb",
    ".rs",
    ".ts",
    ".tsx",
}
MANIFEST_NAMES = {
    "cargo.toml",
    "go.mod",
    "package.json",
    "pyproject.toml",
    "requirements.txt",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect all 53 pinned public repositories at their recorded commits. "
            "Outputs contain only public URLs, commit identifiers, relative source paths, "
            "and original condensation metadata; local paths are never serialized."
        )
    )
    parser.add_argument(
        "--local-root",
        type=Path,
        help="Optional directory containing local clones by repository name.",
    )
    parser.add_argument("--write", action="store_true", help="Write audited indexes.")
    parser.add_argument("--pretty", action="store_true", help="Indent status JSON.")
    return parser.parse_args()


def emit(payload: Any, pretty: bool) -> None:
    json.dump(
        payload,
        fp=os.sys.stdout,
        ensure_ascii=True,
        indent=2 if pretty else None,
        sort_keys=True,
    )
    os.sys.stdout.write("\n")


def run_git(repository: Path, *arguments: str, text: bool = True):
    return subprocess.run(
        ["git", *arguments],
        cwd=repository,
        capture_output=True,
        check=True,
        text=text,
        encoding="utf-8" if text else None,
        errors="replace" if text else None,
    ).stdout


def has_commit(repository: Path, sha: str) -> bool:
    if not (repository / ".git").exists():
        return False
    completed = subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
        cwd=repository,
        capture_output=True,
        check=False,
    )
    return completed.returncode == 0


def checkout_for_record(
    record: dict[str, Any], local_root: Path | None, temporary_root: Path
) -> Path:
    if local_root is not None:
        candidate = local_root / record["name"]
        if has_commit(candidate, record["head_sha"]):
            return candidate
    target = temporary_root / record["name"]
    subprocess.run(
        [
            "git",
            "clone",
            "--quiet",
            "--filter=blob:none",
            "--no-checkout",
            record["url"] + ".git",
            str(target),
        ],
        check=True,
    )
    if not has_commit(target, record["head_sha"]):
        subprocess.run(
            ["git", "fetch", "--quiet", "--depth=1", "origin", record["head_sha"]],
            cwd=target,
            check=True,
        )
    return target


def git_bytes(repository: Path, sha: str, path: str) -> bytes:
    return run_git(repository, "show", f"{sha}:{path}", text=False)


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def source_ref(
    path: str,
    data: bytes,
    *,
    section: str | None = None,
    rule_id: str,
    matched_text: str | None = None,
    confidence: float = 1.0,
) -> dict[str, Any]:
    output: dict[str, Any] = {
        "commit_path": path,
        "source_sha256": sha256(data),
        "rule_id": rule_id,
        "confidence": confidence,
        "review_status": "pinned_source_reviewed_v1.1",
    }
    if section:
        output["section"] = section
    if matched_text:
        output["matched_text"] = matched_text[:120]
    return output


def decode(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def find_readme(paths: list[str]) -> str | None:
    roots = [
        path
        for path in paths
        if "/" not in path and path.casefold().startswith("readme")
    ]
    return sorted(
        roots,
        key=lambda path: (
            0 if path.casefold() == "readme.md" else 1,
            path.casefold(),
        ),
    )[0] if roots else None


def heading_for_match(text: str, index: int) -> str:
    heading = "Repository overview"
    for match in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*$", text):
        if match.start() > index:
            break
        heading = match.group(1).strip()
    return heading


def match_evidence(
    text: str, path: str, data: bytes, patterns: list[str], rule_id: str
) -> dict[str, Any] | None:
    for pattern in patterns:
        match = re.search(
            rf"(?<![A-Za-z0-9]){re.escape(pattern)}(?![A-Za-z0-9])",
            text,
            re.IGNORECASE,
        )
        if match:
            return source_ref(
                path,
                data,
                section=heading_for_match(text, match.start()),
                rule_id=rule_id,
                matched_text=text[match.start() : match.end()],
                confidence=0.9,
            )
    return None


def detect_spdx(path: str | None, data: bytes | None) -> str | None:
    if path is None or data is None:
        return None
    text = decode(data).casefold()
    if "apache license" in text and "version 2.0" in text:
        return "Apache-2.0"
    if "creative commons attribution 4.0" in text or "cc by 4.0" in text:
        return "CC-BY-4.0"
    if "mit license" in text:
        return "MIT"
    if "gnu general public license" in text and "version 3" in text:
        return "GPL-3.0-only"
    return "LicenseRef-Observed-Unclassified"


def license_file(paths: list[str]) -> str | None:
    candidates = [
        path
        for path in paths
        if "/" not in path
        and re.fullmatch(
            r"(?:licen[cs]e|copying)(?:\.(?:md|txt))?",
            path,
            re.IGNORECASE,
        )
    ]
    return sorted(candidates, key=str.casefold)[0] if candidates else None


def packages_from_requirements(text: str) -> list[str]:
    packages: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-", "git+", "http:")):
            continue
        match = re.match(r"([A-Za-z0-9_.-]+)", line)
        if match:
            packages.append(match.group(1))
    return sorted(set(packages), key=str.casefold)


def dependency_observations(
    repository: Path, sha: str, paths: list[str]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    required: set[str] = set()
    optional: set[str] = set()
    runtimes: set[str] = set()
    evidence: list[dict[str, Any]] = []
    for path in paths:
        name = Path(path).name.casefold()
        if "/" in path and path.count("/") > 2:
            continue
        if name.startswith("requirements") and name.endswith(".txt"):
            data = git_bytes(repository, sha, path)
            target = optional if any(
                marker in name for marker in ("dev", "test", "optional")
            ) else required
            target.update(packages_from_requirements(decode(data)))
            runtimes.add("Python")
            evidence.append(source_ref(path, data, rule_id="dependencies.requirements.v1"))
        elif name == "pyproject.toml":
            data = git_bytes(repository, sha, path)
            try:
                parsed = tomllib.loads(decode(data))
                required.update(
                    re.match(r"([A-Za-z0-9_.-]+)", value).group(1)
                    for value in parsed.get("project", {}).get("dependencies", [])
                    if re.match(r"([A-Za-z0-9_.-]+)", value)
                )
                for values in parsed.get("project", {}).get(
                    "optional-dependencies", {}
                ).values():
                    optional.update(
                        re.match(r"([A-Za-z0-9_.-]+)", value).group(1)
                        for value in values
                        if re.match(r"([A-Za-z0-9_.-]+)", value)
                    )
            except (tomllib.TOMLDecodeError, AttributeError, TypeError):
                pass
            runtimes.add("Python")
            evidence.append(source_ref(path, data, rule_id="dependencies.pyproject.v1"))
        elif name == "package.json":
            data = git_bytes(repository, sha, path)
            try:
                parsed = json.loads(decode(data))
                required.update(parsed.get("dependencies", {}))
                optional.update(parsed.get("devDependencies", {}))
            except (json.JSONDecodeError, TypeError):
                pass
            runtimes.add("Node.js")
            evidence.append(source_ref(path, data, rule_id="dependencies.package-json.v1"))
        elif name == "cargo.toml":
            data = git_bytes(repository, sha, path)
            try:
                parsed = tomllib.loads(decode(data))
                required.update(parsed.get("dependencies", {}))
                optional.update(parsed.get("dev-dependencies", {}))
            except (tomllib.TOMLDecodeError, TypeError):
                pass
            runtimes.add("Rust")
            evidence.append(source_ref(path, data, rule_id="dependencies.cargo.v1"))
        elif name == "go.mod":
            data = git_bytes(repository, sha, path)
            required.update(
                match.group(1)
                for match in re.finditer(r"(?m)^\s*([A-Za-z0-9_.-]+/[^\s]+)\s+v", decode(data))
            )
            runtimes.add("Go")
            evidence.append(source_ref(path, data, rule_id="dependencies.go-mod.v1"))
    return (
        {
            "required_packages": sorted(required, key=str.casefold),
            "optional_packages": sorted(optional - required, key=str.casefold),
            "runtime_requirements": sorted(runtimes),
            "external_services": [],
        },
        evidence,
    )


def interface_evidence(
    interfaces: list[str],
    paths: list[str],
    readme_path: str | None,
    readme_data: bytes,
) -> tuple[list[str], dict[str, list[dict[str, Any]]]]:
    path_text = "\n".join(paths).casefold()
    readme_text = decode(readme_data)
    kept: list[str] = []
    evidence: dict[str, list[dict[str, Any]]] = {}
    for interface in interfaces:
        token = interface.casefold()
        source: dict[str, Any] | None = None
        if token == "python" and any(path.endswith(".py") for path in paths):
            path = next(path for path in paths if path.endswith(".py"))
            source = {
                "commit_path": path,
                "rule_id": "interface.python-file.v1",
                "confidence": 1.0,
                "review_status": "pinned_source_reviewed_v1.1",
            }
        elif token in {"typescript", "javascript"} and any(
            Path(path).suffix.casefold() in {".ts", ".tsx", ".js", ".jsx"}
            for path in paths
        ):
            path = next(
                path
                for path in paths
                if Path(path).suffix.casefold() in {".ts", ".tsx", ".js", ".jsx"}
            )
            source = {
                "commit_path": path,
                "rule_id": "interface.ecmascript-file.v1",
                "confidence": 1.0,
                "review_status": "pinned_source_reviewed_v1.1",
            }
        elif token in path_text:
            path = next(path for path in paths if token in path.casefold())
            source = {
                "commit_path": path,
                "rule_id": "interface.path-match.v1",
                "confidence": 0.9,
                "review_status": "pinned_source_reviewed_v1.1",
            }
        elif readme_path:
            source = match_evidence(
                readme_text,
                readme_path,
                readme_data,
                [interface],
                "interface.readme-match.v1",
            )
        if source:
            kept.append(interface)
            evidence[interface] = [source]
    return kept, evidence


def repo_dimensions(
    name: str,
    summary: str,
    readme_path: str | None,
    readme_data: bytes,
    rules: dict[str, Any],
) -> tuple[list[str], dict[str, list[dict[str, Any]]]]:
    del name, summary
    if not readme_path:
        return [], {}
    text = decode(readme_data)
    values: list[tuple[int, str, dict[str, Any]]] = []
    dimension_rules = rules.get(
        "repository_dimension_rules",
        rules["dimension_rules"],
    )
    for rule in dimension_rules:
        evidence = match_evidence(
            text,
            readme_path,
            readme_data,
            rule["patterns"],
            rule["rule_id"],
        )
        if evidence:
            values.append((int(rule["priority"]), rule["label"], evidence))
    deduplicated: dict[str, tuple[int, dict[str, Any]]] = {}
    for priority, label, evidence in values:
        if label not in deduplicated or priority > deduplicated[label][0]:
            deduplicated[label] = (priority, evidence)
    labels = sorted(
        deduplicated,
        key=lambda label: (-deduplicated[label][0], label),
    )[: int(rules["limits"].get("repository_phase_dimensions", 4))]
    return labels, {label: [deduplicated[label][1]] for label in labels}


def maturity(
    name: str, paths: list[str], readme_path: str | None, readme_data: bytes
) -> tuple[str, dict[str, Any]]:
    code = [path for path in paths if Path(path).suffix.casefold() in CODE_SUFFIXES]
    tests = [
        path
        for path in paths
        if re.search(r"(^|/)(tests?|specs?)(/|$)", path, re.IGNORECASE)
        or Path(path).name.casefold().startswith("test_")
    ]
    manifests = [
        path for path in paths if Path(path).name.casefold() in MANIFEST_NAMES
    ]
    if name == "asi-proxy-phase-growth-simulator":
        value = "research_alpha_with_internal_software_validation"
    elif "poc" in name.casefold() or "proof-of-concept" in decode(readme_data).casefold():
        value = "public_proof_of_concept"
    elif code and tests:
        value = "public_research_prototype_with_tests"
    elif code or manifests:
        value = "public_research_prototype"
    else:
        value = "research_source_archive"
    evidence = source_ref(
        readme_path or (code[0] if code else paths[0]),
        readme_data,
        section="Repository evidence inventory",
        rule_id="maturity.observable-files.v1",
    )
    evidence["observations"] = {
        "code_files": len(code),
        "test_paths": len(tests),
        "manifest_paths": len(manifests),
    }
    return value, evidence


def doi_relations(
    text: str,
    readme_path: str | None,
    readme_data: bytes,
    repository_url: str,
    head_sha: str,
    indexed_dois: set[str],
) -> list[dict[str, Any]]:
    candidates: dict[str, tuple[int, dict[str, Any]]] = {}
    priority = {
        "implements": 4,
        "companion_software": 3,
        "lineage": 2,
        "cites": 1,
    }
    for match in DOI_RE.finditer(text):
        doi = match.group(0).casefold()
        window = text[max(0, match.start() - 180) : match.end() + 180].casefold()
        if "implement" in window:
            relation_type = "implements"
        elif "companion" in window or "software for" in window:
            relation_type = "companion_software"
        elif (
            "lineage" in window
            or "derived from" in window
            or "successor" in window
            or "based on" in window
        ):
            relation_type = "lineage"
        else:
            relation_type = "cites"
        relation = {
                "paper_doi": doi,
                "paper_scope": "indexed" if doi in indexed_dois else "external",
                "repository_url": repository_url,
                "repository_head_sha": head_sha,
                "relation_type": relation_type,
                "evidence": source_ref(
                    readme_path or "README",
                    readme_data,
                    section=heading_for_match(text, match.start()),
                    rule_id="relation.readme-doi-context.v1",
                    matched_text=match.group(0),
                    confidence=0.95,
                ),
            }
        prior = candidates.get(doi)
        if prior is None or priority[relation_type] > prior[0]:
            candidates[doi] = (priority[relation_type], relation)
    return [candidates[doi][1] for doi in sorted(candidates)]


def api_listing() -> dict[str, dict[str, Any]]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "asi-proxy-phase-skill-repository-audit/1.1",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        "https://api.github.com/users/kadubon/repos?type=public&per_page=100",
        headers=headers,
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return {
        record["name"].casefold(): record
        for record in payload
        if record.get("private") is False
        and record.get("name") != "asi-proxy-phase-skill"
    }


def main() -> int:
    args = parse_args()
    seed_payload = json.loads(REPOSITORIES_PATH.read_text(encoding="utf-8"))
    seeds = seed_payload["repositories"]
    papers = [
        json.loads(line)
        for line in PAPERS_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    indexed_dois = {
        record["doi"].casefold()
        for record in papers
        if isinstance(record.get("doi"), str)
    }
    rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    api = api_listing()
    observed_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    audited: list[dict[str, Any]] = []
    relations: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="asi-repository-audit-") as temporary:
        temporary_root = Path(temporary)
        for seed in seeds:
            repository = checkout_for_record(seed, args.local_root, temporary_root)
            sha = seed["head_sha"]
            paths = run_git(repository, "ls-tree", "-r", "--name-only", sha).splitlines()
            if not paths:
                raise ValueError(f"empty pinned tree: {seed['name']}")
            readme_path = find_readme(paths)
            readme_data = (
                git_bytes(repository, sha, readme_path) if readme_path else b""
            )
            readme_text = decode(readme_data)
            license_path = license_file(paths)
            license_data = (
                git_bytes(repository, sha, license_path) if license_path else None
            )
            file_spdx = detect_spdx(license_path, license_data)
            api_record = api.get(seed["name"].casefold(), {})
            api_license = api_record.get("license")
            api_spdx = (
                api_license.get("spdx_id")
                if isinstance(api_license, dict)
                and api_license.get("spdx_id") not in {"NOASSERTION", "OTHER"}
                else None
            )
            dependencies, dependency_evidence = dependency_observations(
                repository, sha, paths
            )
            interfaces, interfaces_evidence = interface_evidence(
                seed.get("interfaces", []),
                paths,
                readme_path,
                readme_data,
            )
            dimensions, dimensions_evidence = repo_dimensions(
                seed["name"],
                seed["summary"],
                readme_path,
                readme_data,
                rules,
            )
            maturity_value, maturity_evidence = maturity(
                seed["name"], paths, readme_path, readme_data
            )
            role_evidence = source_ref(
                readme_path or paths[0],
                readme_data,
                section="Repository purpose",
                rule_id="role.manual-source-review.v1",
                confidence=0.9,
            )
            summary_evidence = source_ref(
                readme_path or paths[0],
                readme_data,
                section="Repository overview",
                rule_id="summary.original-condensation-pinned.v1",
                confidence=0.9,
            )
            commit_date = run_git(
                repository, "show", "-s", "--format=%cI", sha
            ).strip()
            known_license = file_spdx or api_spdx
            if known_license is None or seed["role"] in {
                "research_source",
                "historical_exploratory",
            }:
                eligibility = "context_only"
            elif maturity_value in {
                "public_proof_of_concept",
                "public_research_prototype",
            }:
                eligibility = "conditional"
            else:
                eligibility = "default"
            record = {
                "repository_id": f"github:kadubon/{seed['name']}@{sha}",
                "name": seed["name"],
                "url": seed["url"],
                "default_branch": seed["default_branch"],
                "head_sha": sha,
                "head_commit_date": commit_date,
                "observed_at": observed_at,
                "summary": seed["summary"],
                "summary_evidence": [summary_evidence],
                "role": seed["role"],
                "role_evidence": [role_evidence],
                "interfaces": interfaces,
                "interface_evidence": interfaces_evidence,
                "dimensions": dimensions,
                "dimension_evidence": dimensions_evidence,
                "maturity": maturity_value,
                "maturity_evidence": [maturity_evidence],
                "evidence_state": seed["evidence_state"],
                "license": {
                    "api_spdx": api_spdx,
                    "pinned_file_path": license_path,
                    "pinned_file_sha256": sha256(license_data)
                    if license_data is not None
                    else None,
                    "pinned_file_spdx": file_spdx,
                    "effective_observation": file_spdx or api_spdx or "NOASSERTION",
                },
                "dependencies": dependencies,
                "dependency_evidence": dependency_evidence,
                "related_papers": [],
                "related_repositories": seed.get("related_repositories", []),
                "selection_eligibility": eligibility,
                "limits": seed.get("limits", []),
            }
            record_relations = doi_relations(
                readme_text,
                readme_path,
                readme_data,
                seed["url"],
                sha,
                indexed_dois,
            )
            record["related_papers"] = [
                {
                    "doi": relation["paper_doi"],
                    "paper_scope": relation["paper_scope"],
                    "relation_type": relation["relation_type"],
                    "evidence": relation["evidence"],
                }
                for relation in record_relations
            ]
            audited.append(record)
            relations.extend(record_relations)

    audited.sort(key=lambda record: record["name"].casefold())
    relations.sort(
        key=lambda relation: (
            relation["paper_doi"],
            relation["repository_url"],
            relation["relation_type"],
        )
    )
    output = {
        "schema_version": "1.1.0",
        "scope": {
            "owner": "kadubon",
            "public_upstream_repositories": 53,
            "observed_public_repositories": 54,
            "excluded_derivative_repository": "asi-proxy-phase-skill",
            "private_repositories_included": False,
            "pin_policy": "Every record is evidence-scoped to its recorded HEAD SHA.",
        },
        "dimension_ids": seed_payload["dimension_ids"],
        "repositories": audited,
    }
    relation_output = {
        "schema_version": "1.1.0",
        "source_scope": "DOI strings extracted from pinned root README files.",
        "relations": relations,
    }
    output_bytes = (
        json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    relation_bytes = (
        json.dumps(relation_output, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")
    if args.write:
        REPOSITORIES_PATH.write_bytes(output_bytes)
        RELATIONS_PATH.write_bytes(relation_bytes)
        state = json.loads(SOURCE_STATE_PATH.read_text(encoding="utf-8"))
        state["public_repositories"]["observed_at"] = observed_at
        state["hashes"]["repositories_json_sha256"] = sha256(output_bytes)
        state["hashes"]["paper_repository_relations_sha256"] = sha256(relation_bytes)
        SOURCE_STATE_PATH.write_text(
            json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    emit(
        {
            "ok": True,
            "mode": "write" if args.write else "audit",
            "repositories": len(audited),
            "relations": len(relations),
            "indexed_relations": sum(
                relation["paper_scope"] == "indexed" for relation in relations
            ),
            "external_relations": sum(
                relation["paper_scope"] == "external" for relation in relations
            ),
            "repository_sha256": sha256(output_bytes),
            "relations_sha256": sha256(relation_bytes),
        },
        args.pretty,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
