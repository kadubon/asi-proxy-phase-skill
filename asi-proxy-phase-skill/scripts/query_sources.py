#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Search the skill's pinned paper and repository indexes without network access."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable


SKILL_ROOT = Path(__file__).resolve().parents[1]
REFERENCES_DIR = SKILL_ROOT / "references"
PAPERS_PATH = REFERENCES_DIR / "papers.jsonl"
REPOSITORIES_PATH = REFERENCES_DIR / "repositories.json"
WORD_RE = re.compile(r"[a-z0-9][a-z0-9_.:/-]*", re.IGNORECASE)
CANONICAL_DIMENSIONS = (
    "provenance_integrity",
    "trust_quorum",
    "temporal_integrity",
    "structural_reachability",
    "causal_formation",
    "dimensional_consistency",
    "exact_self_maintenance",
    "finite_horizon_resource_persistence",
    "target_bound_generative_catalysis",
    "verification_capacity",
    "effective_independence",
    "coordination_protocol_integrity",
    "perturbation_robustness",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Search the bundled, pinned source index. This command is offline and "
            "does not modify files."
        )
    )
    parser.add_argument(
        "--kind",
        choices=("paper", "repo", "all"),
        default="all",
        help="Source type to search (default: all).",
    )
    parser.add_argument(
        "--query",
        default="",
        help="Free-text query matched against indexed metadata and summaries.",
    )
    parser.add_argument(
        "--dimension",
        default=None,
        help="Require an exact phase-dimension identifier.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum results to return, from 1 to 100 (default: 10).",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Indent JSON output for human inspection.",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Include each complete source record (default output is context-efficient).",
    )
    return parser.parse_args()


def emit(payload: Any, *, pretty: bool = False) -> None:
    json.dump(
        payload,
        sys.stdout,
        ensure_ascii=True,
        indent=2 if pretty else None,
        sort_keys=True,
    )
    sys.stdout.write("\n")


def fail(message: str, *, pretty: bool = False, exit_code: int = 1) -> None:
    print(f"query_sources: {message}", file=sys.stderr)
    emit({"error": message, "ok": False}, pretty=pretty)
    raise SystemExit(exit_code)


def load_papers(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"paper index not found: {path}")
    records: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not raw_line.strip():
            continue
        try:
            record = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name}:{line_number}: invalid JSON: {exc.msg}") from exc
        if not isinstance(record, dict):
            raise ValueError(f"{path.name}:{line_number}: record must be an object")
        records.append(record)
    return records


def load_repositories(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"repository index not found: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name}: invalid JSON: {exc.msg}") from exc
    if isinstance(payload, dict):
        records = payload.get("repositories", payload.get("records"))
    else:
        records = payload
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError(
            f"{path.name}: expected an array or an object containing a repositories array"
        )
    return records


def strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif value is not None and not isinstance(value, bool):
        yield str(value)


def dimensions(record: dict[str, Any]) -> list[str]:
    value = record.get(
        "phase_dimensions",
        record.get("phase_dimension", record.get("dimensions", [])),
    )
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    if isinstance(value, dict):
        return [str(key) for key in value]
    return []


def record_identity(kind: str, record: dict[str, Any]) -> tuple[str, str, str | None]:
    if kind == "paper":
        identifier = str(record.get("doi") or record.get("paper_id") or record.get("id") or "")
        title = str(record.get("title") or identifier)
        url = record.get("canonical_url") or record.get("doi_url") or record.get("url")
    else:
        identifier = str(
            record.get("full_name")
            or record.get("name")
            or record.get("repository_id")
            or record.get("id")
            or ""
        )
        title = str(record.get("name") or record.get("full_name") or identifier)
        url = record.get("html_url") or record.get("url")
    return identifier, title, str(url) if url else None


def score_record(record: dict[str, Any], query: str) -> float:
    if not query.strip():
        return 1.0
    query_normalized = " ".join(WORD_RE.findall(query.casefold()))
    terms = query_normalized.split()
    haystack = " ".join(strings(record)).casefold()
    normalized_haystack = " ".join(WORD_RE.findall(haystack))
    score = 0.0
    if query_normalized and query_normalized in normalized_haystack:
        score += 8.0
    for term in terms:
        occurrences = normalized_haystack.count(term)
        if occurrences:
            score += 1.0 + min(occurrences, 5) * 0.2
    return score


def search(
    records: Iterable[tuple[str, dict[str, Any]]],
    *,
    query: str,
    dimension: str | None,
    limit: int,
    full: bool,
) -> tuple[list[dict[str, Any]], int, int]:
    matches: list[tuple[float, str, dict[str, Any]]] = []
    dimension_key = dimension.casefold() if dimension else None
    examined = 0
    for kind, record in records:
        examined += 1
        record_dimensions = dimensions(record)
        if dimension_key and dimension_key not in {
            item.casefold() for item in record_dimensions
        }:
            continue
        score = score_record(record, query)
        if score <= 0:
            continue
        identifier, title, url = record_identity(kind, record)
        result = {
            "source_type": kind,
            "id": identifier,
            "title": title,
            "url": url,
            "phase_dimensions": record_dimensions,
            "score": round(score, 3),
            "summary": record.get("summary")
            or record.get("central_contribution")
            or record.get("description"),
        }
        if kind == "paper":
            result["metadata"] = {
                "record_type": record.get("record_type"),
                "catalog_sha256": record.get("catalog_sha256"),
                "date_published": record.get("date_published"),
                "themes": record.get("themes", record.get("subject", [])),
                "methods": record.get("method_terms", record.get("methods", [])),
                "related_repositories": record.get("related_repositories", []),
            }
        else:
            result["metadata"] = {
                "head_sha": record.get("head_sha"),
                "role": record.get("role"),
                "interfaces": record.get("interfaces", record.get("primary_interfaces", [])),
                "maturity": record.get("maturity"),
                "evidence_state": record.get(
                    "evidence_state", record.get("evidence_status")
                ),
            }
        if full:
            result["record"] = record
        matches.append((score, identifier.casefold(), result))
    matches.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in matches[:limit]], examined, len(matches)


def main() -> int:
    args = parse_args()
    if not 1 <= args.limit <= 100:
        fail("--limit must be between 1 and 100", pretty=args.pretty, exit_code=2)
    if args.dimension and args.dimension not in CANONICAL_DIMENSIONS:
        fail(
            "--dimension must be one of the 13 canonical dimension identifiers",
            pretty=args.pretty,
            exit_code=2,
        )

    indexed: list[tuple[str, dict[str, Any]]] = []
    try:
        if args.kind in {"paper", "all"}:
            indexed.extend(("paper", record) for record in load_papers(PAPERS_PATH))
        if args.kind in {"repo", "all"}:
            indexed.extend(
                ("repo", record) for record in load_repositories(REPOSITORIES_PATH)
            )
    except (OSError, ValueError) as exc:
        fail(str(exc), pretty=args.pretty)

    results, examined, matched = search(
        indexed,
        query=args.query,
        dimension=args.dimension,
        limit=args.limit,
        full=args.full,
    )
    emit(
        {
            "ok": True,
            "request": {
                "kind": args.kind,
                "query": args.query,
                "dimension": args.dimension,
                "limit": args.limit,
                "full": args.full,
            },
            "examined": examined,
            "matched": matched,
            "returned": len(results),
            "results": results,
        },
        pretty=args.pretty,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
