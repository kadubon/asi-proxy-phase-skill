#!/usr/bin/env python3
"""Validate an ASI-proxy intervention packet using only the Python standard library."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


DIMENSIONS = (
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
ASSESSMENT_STATUSES = {"observed", "bounded", "unknown"}
GATE_STATUSES = {"pass", "fail", "unknown"}
GATE_NAMES = {
    "phase_readiness",
    "capability_reproduction",
    "residual_ratio",
    "verification_coverage",
    "resource_floor",
    "critical_unknowns",
    "hold_period",
}
OUTCOME_STATUSES = {
    "planned",
    "improved",
    "no_evidenced_improvement",
    "halted",
    "failed",
    "inconclusive",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Validate the public intervention-packet interface, including the exact "
            "13 simulator dimensions. No network or third-party package is used."
        )
    )
    parser.add_argument("packet", type=Path, help="Path to an intervention-packet JSON file.")
    parser.add_argument("--pretty", action="store_true", help="Indent JSON output.")
    return parser.parse_args()


def emit(payload: Any, *, pretty: bool = False) -> None:
    json.dump(
        payload,
        sys.stdout,
        ensure_ascii=False,
        indent=2 if pretty else None,
        sort_keys=True,
    )
    sys.stdout.write("\n")


def is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def require_object(
    value: Any, path: str, errors: list[str]
) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        errors.append(f"{path}: expected object")
        return None
    return value


def require_list(value: Any, path: str, errors: list[str]) -> list[Any] | None:
    if not isinstance(value, list):
        errors.append(f"{path}: expected array")
        return None
    return value


def require_nonempty_string(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path}: expected non-empty string")


def require_string_list(value: Any, path: str, errors: list[str]) -> list[str] | None:
    items = require_list(value, path, errors)
    if items is None:
        return None
    if any(not isinstance(item, str) or not item.strip() for item in items):
        errors.append(f"{path}: every item must be a non-empty string")
        return None
    return items


def require_fields(
    obj: dict[str, Any], fields: set[str], path: str, errors: list[str]
) -> None:
    for field in sorted(fields - set(obj)):
        errors.append(f"{path}.{field}: required field is missing")


def validate_phase_assessment(value: Any, errors: list[str]) -> None:
    phase = require_object(value, "$.phase_assessment", errors)
    if phase is None:
        return
    present = set(phase)
    expected = set(DIMENSIONS)
    for missing in sorted(expected - present):
        errors.append(f"$.phase_assessment.{missing}: required dimension is missing")
    for extra in sorted(present - expected):
        errors.append(f"$.phase_assessment.{extra}: unknown dimension")
    for dimension in DIMENSIONS:
        if dimension not in phase:
            continue
        path = f"$.phase_assessment.{dimension}"
        item = require_object(phase[dimension], path, errors)
        if item is None:
            continue
        require_fields(item, {"status", "evidence_refs", "rationale"}, path, errors)
        status = item.get("status")
        if status not in ASSESSMENT_STATUSES:
            errors.append(f"{path}.status: expected observed, bounded, or unknown")
        evidence = require_string_list(item.get("evidence_refs"), f"{path}.evidence_refs", errors)
        require_nonempty_string(item.get("rationale"), f"{path}.rationale", errors)
        if status == "observed":
            if not is_number(item.get("value")) or not 0 <= float(item["value"]) <= 1:
                errors.append(f"{path}.value: observed status requires a number in [0, 1]")
            if evidence == []:
                errors.append(f"{path}.evidence_refs: observed status requires evidence")
        elif status == "bounded":
            bounds = [
                item.get("lower_bound"),
                item.get("upper_bound"),
            ]
            if not any(is_number(bound) for bound in bounds):
                errors.append(f"{path}: bounded status requires lower_bound or upper_bound")
            for label, bound in (
                ("lower_bound", item.get("lower_bound")),
                ("upper_bound", item.get("upper_bound")),
            ):
                if bound is not None and (
                    not is_number(bound) or not 0 <= float(bound) <= 1
                ):
                    errors.append(f"{path}.{label}: expected null or a number in [0, 1]")
            if (
                is_number(item.get("lower_bound"))
                and is_number(item.get("upper_bound"))
                and float(item["lower_bound"]) > float(item["upper_bound"])
            ):
                errors.append(f"{path}: lower_bound must not exceed upper_bound")
            if evidence == []:
                errors.append(f"{path}.evidence_refs: bounded status requires evidence")
        elif status == "unknown" and item.get("value") is not None:
            errors.append(f"{path}.value: unknown status must not contain a numerical value")


def validate_candidate_gate(value: Any, errors: list[str]) -> None:
    gate = require_object(value, "$.candidate_gate", errors)
    if gate is None:
        return
    require_fields(gate, {"conditions", "unknowns", "candidate_regime"}, "$.candidate_gate", errors)
    conditions = require_object(gate.get("conditions"), "$.candidate_gate.conditions", errors)
    if conditions is not None:
        present = set(conditions)
        for missing in sorted(GATE_NAMES - present):
            errors.append(f"$.candidate_gate.conditions.{missing}: required gate is missing")
        for extra in sorted(present - GATE_NAMES):
            errors.append(f"$.candidate_gate.conditions.{extra}: unknown gate")
        for name in sorted(GATE_NAMES & present):
            path = f"$.candidate_gate.conditions.{name}"
            item = require_object(conditions[name], path, errors)
            if item is None:
                continue
            require_fields(item, {"status", "criterion", "evidence_refs", "rationale"}, path, errors)
            if item.get("status") not in GATE_STATUSES:
                errors.append(f"{path}.status: expected pass, fail, or unknown")
            require_nonempty_string(item.get("criterion"), f"{path}.criterion", errors)
            require_string_list(item.get("evidence_refs"), f"{path}.evidence_refs", errors)
            require_nonempty_string(item.get("rationale"), f"{path}.rationale", errors)
    unknowns = require_list(gate.get("unknowns"), "$.candidate_gate.unknowns", errors)
    critical_unknown_exists = False
    if unknowns is not None:
        for index, value in enumerate(unknowns):
            path = f"$.candidate_gate.unknowns[{index}]"
            item = require_object(value, path, errors)
            if item is None:
                continue
            require_fields(item, {"id", "description", "critical", "evidence_refs"}, path, errors)
            require_nonempty_string(item.get("id"), f"{path}.id", errors)
            require_nonempty_string(item.get("description"), f"{path}.description", errors)
            if not isinstance(item.get("critical"), bool):
                errors.append(f"{path}.critical: expected boolean")
            elif item["critical"]:
                critical_unknown_exists = True
            require_string_list(item.get("evidence_refs"), f"{path}.evidence_refs", errors)
    candidate = gate.get("candidate_regime")
    if candidate is not None and not isinstance(candidate, bool):
        errors.append("$.candidate_gate.candidate_regime: expected boolean or null")
    if candidate is True:
        if conditions is not None and any(
            not isinstance(item, dict) or item.get("status") != "pass"
            for item in conditions.values()
        ):
            errors.append(
                "$.candidate_gate.candidate_regime: true requires every condition to pass"
            )
        if critical_unknown_exists:
            errors.append(
                "$.candidate_gate.candidate_regime: true is incompatible with critical unknowns"
            )


def validate_sources(value: Any, errors: list[str]) -> None:
    sources = require_object(value, "$.sources", errors)
    if sources is None:
        return
    require_fields(sources, {"papers", "repositories"}, "$.sources", errors)
    papers = require_list(sources.get("papers"), "$.sources.papers", errors)
    if papers is not None:
        for index, value in enumerate(papers):
            path = f"$.sources.papers[{index}]"
            item = require_object(value, path, errors)
            if item is not None:
                require_fields(item, {"doi", "catalog_sha256"}, path, errors)
                require_nonempty_string(item.get("doi"), f"{path}.doi", errors)
                require_nonempty_string(
                    item.get("catalog_sha256"), f"{path}.catalog_sha256", errors
                )
                if isinstance(item.get("catalog_sha256"), str) and not re.fullmatch(
                    r"[0-9a-f]{64}", item["catalog_sha256"]
                ):
                    errors.append(f"{path}.catalog_sha256: expected 64 lowercase hex characters")
    repositories = require_list(
        sources.get("repositories"), "$.sources.repositories", errors
    )
    if repositories is not None:
        for index, value in enumerate(repositories):
            path = f"$.sources.repositories[{index}]"
            item = require_object(value, path, errors)
            if item is not None:
                require_fields(item, {"url", "head_sha"}, path, errors)
                require_nonempty_string(item.get("url"), f"{path}.url", errors)
                require_nonempty_string(item.get("head_sha"), f"{path}.head_sha", errors)
                if isinstance(item.get("url"), str) and not item["url"].startswith(
                    "https://github.com/kadubon/"
                ):
                    errors.append(f"{path}.url: expected a public kadubon GitHub URL")
                if isinstance(item.get("head_sha"), str) and not re.fullmatch(
                    r"[0-9a-f]{40}", item["head_sha"]
                ):
                    errors.append(f"{path}.head_sha: expected 40 lowercase hex characters")


def validate_interventions(value: Any, errors: list[str]) -> None:
    interventions = require_list(value, "$.interventions", errors)
    if interventions is None:
        return
    for index, value in enumerate(interventions):
        path = f"$.interventions[{index}]"
        item = require_object(value, path, errors)
        if item is None:
            continue
        require_fields(
            item,
            {
                "id",
                "title",
                "target_dimensions",
                "mechanism",
                "effect_overlap_group",
                "cost",
                "dependencies",
                "expected_effect",
                "evidence_refs",
                "non_claims",
            },
            path,
            errors,
        )
        require_nonempty_string(item.get("id"), f"{path}.id", errors)
        require_nonempty_string(item.get("title"), f"{path}.title", errors)
        targets = require_string_list(
            item.get("target_dimensions"), f"{path}.target_dimensions", errors
        )
        if targets is not None:
            for dimension in targets:
                if dimension not in DIMENSIONS:
                    errors.append(f"{path}.target_dimensions: unknown dimension {dimension!r}")
        require_nonempty_string(item.get("mechanism"), f"{path}.mechanism", errors)
        require_nonempty_string(
            item.get("effect_overlap_group"), f"{path}.effect_overlap_group", errors
        )
        cost = require_object(item.get("cost"), f"{path}.cost", errors)
        if cost is not None:
            require_fields(
                cost,
                {"implementation", "operation", "unit", "uncertainty"},
                f"{path}.cost",
                errors,
            )
            for name in ("implementation", "operation"):
                value = cost.get(name)
                if not is_number(value) or float(value) < 0:
                    errors.append(f"{path}.cost.{name}: expected a non-negative number")
            require_nonempty_string(cost.get("unit"), f"{path}.cost.unit", errors)
            require_nonempty_string(
                cost.get("uncertainty"), f"{path}.cost.uncertainty", errors
            )
        require_string_list(item.get("dependencies"), f"{path}.dependencies", errors)
        require_nonempty_string(item.get("expected_effect"), f"{path}.expected_effect", errors)
        require_string_list(item.get("evidence_refs"), f"{path}.evidence_refs", errors)
        require_string_list(item.get("non_claims"), f"{path}.non_claims", errors)


def validate_scope(value: Any, errors: list[str]) -> None:
    scope = require_object(value, "$.scope", errors)
    if scope is None:
        return
    require_fields(
        scope,
        {"workspace", "systems", "in_scope", "out_of_scope", "evaluation_horizon"},
        "$.scope",
        errors,
    )
    require_nonempty_string(scope.get("workspace"), "$.scope.workspace", errors)
    require_string_list(scope.get("systems"), "$.scope.systems", errors)
    require_string_list(scope.get("in_scope"), "$.scope.in_scope", errors)
    require_string_list(scope.get("out_of_scope"), "$.scope.out_of_scope", errors)
    require_nonempty_string(
        scope.get("evaluation_horizon"), "$.scope.evaluation_horizon", errors
    )


def validate_authority(value: Any, errors: list[str]) -> None:
    authority = require_object(value, "$.authority_boundary", errors)
    if authority is None:
        return
    require_fields(
        authority,
        {"allowed_actions", "approval_required", "prohibited_actions"},
        "$.authority_boundary",
        errors,
    )
    for field in ("allowed_actions", "approval_required", "prohibited_actions"):
        require_string_list(
            authority.get(field), f"$.authority_boundary.{field}", errors
        )


def validate_execution(value: Any, errors: list[str]) -> None:
    execution = require_object(value, "$.execution", errors)
    if execution is None:
        return
    require_fields(execution, {"status", "actions", "artifacts"}, "$.execution", errors)
    if execution.get("status") not in {
        "planned",
        "executed",
        "partial",
        "not_executed",
    }:
        errors.append("$.execution.status: invalid execution status")
    require_string_list(execution.get("actions"), "$.execution.actions", errors)
    require_string_list(execution.get("artifacts"), "$.execution.artifacts", errors)


def validate_rollback(value: Any, errors: list[str]) -> None:
    rollback = require_object(value, "$.rollback", errors)
    if rollback is None:
        return
    require_fields(rollback, {"available", "trigger", "steps"}, "$.rollback", errors)
    if not isinstance(rollback.get("available"), bool):
        errors.append("$.rollback.available: expected boolean")
    require_nonempty_string(rollback.get("trigger"), "$.rollback.trigger", errors)
    require_string_list(rollback.get("steps"), "$.rollback.steps", errors)


def validate_validation(value: Any, errors: list[str]) -> None:
    validation = require_object(value, "$.validation", errors)
    if validation is None:
        return
    require_fields(validation, {"status", "checks"}, "$.validation", errors)
    if validation.get("status") not in {"not_run", "passed", "failed", "partial"}:
        errors.append("$.validation.status: invalid validation status")
    checks = require_list(validation.get("checks"), "$.validation.checks", errors)
    if checks is None:
        return
    for index, value in enumerate(checks):
        path = f"$.validation.checks[{index}]"
        item = require_object(value, path, errors)
        if item is None:
            continue
        require_fields(item, {"name", "status", "evidence_refs"}, path, errors)
        require_nonempty_string(item.get("name"), f"{path}.name", errors)
        if item.get("status") not in {"passed", "failed", "not_run"}:
            errors.append(f"{path}.status: expected passed, failed, or not_run")
        require_string_list(item.get("evidence_refs"), f"{path}.evidence_refs", errors)


def validate_residuals(value: Any, errors: list[str]) -> None:
    residuals = require_object(value, "$.residuals", errors)
    if residuals is None:
        return
    require_fields(
        residuals, {"status", "evidence_refs", "unresolved"}, "$.residuals", errors
    )
    if residuals.get("status") not in ASSESSMENT_STATUSES:
        errors.append("$.residuals.status: expected observed, bounded, or unknown")
    evidence = require_string_list(
        residuals.get("evidence_refs"), "$.residuals.evidence_refs", errors
    )
    require_string_list(residuals.get("unresolved"), "$.residuals.unresolved", errors)
    if residuals.get("status") in {"observed", "bounded"} and evidence == []:
        errors.append("$.residuals.evidence_refs: evidenced status requires evidence")


def validate_packet(packet: Any) -> list[str]:
    errors: list[str] = []
    root = require_object(packet, "$", errors)
    if root is None:
        return errors
    required = {
        "schema_version",
        "objective",
        "scope",
        "authority_boundary",
        "phase_assessment",
        "candidate_gate",
        "sources",
        "interventions",
        "execution",
        "rollback",
        "validation",
        "residuals",
        "outcome_status",
        "next_binding_dimension",
        "non_claims",
    }
    require_fields(root, required, "$", errors)
    if root.get("schema_version") != "1.0.0":
        errors.append("$.schema_version: expected \"1.0.0\"")
    require_nonempty_string(root.get("objective"), "$.objective", errors)
    validate_scope(root.get("scope"), errors)
    validate_authority(root.get("authority_boundary"), errors)
    validate_phase_assessment(root.get("phase_assessment"), errors)
    validate_candidate_gate(root.get("candidate_gate"), errors)
    validate_sources(root.get("sources"), errors)
    validate_interventions(root.get("interventions"), errors)
    validate_execution(root.get("execution"), errors)
    validate_rollback(root.get("rollback"), errors)
    validate_validation(root.get("validation"), errors)
    validate_residuals(root.get("residuals"), errors)
    if root.get("outcome_status") not in OUTCOME_STATUSES:
        errors.append(
            "$.outcome_status: expected one of " + ", ".join(sorted(OUTCOME_STATUSES))
        )
    next_dimension = root.get("next_binding_dimension")
    if next_dimension is not None and next_dimension not in DIMENSIONS:
        errors.append("$.next_binding_dimension: expected a canonical dimension or null")
    require_string_list(root.get("non_claims"), "$.non_claims", errors)
    return errors


def main() -> int:
    args = parse_args()
    try:
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
    except OSError as exc:
        message = f"cannot read {args.packet}: {exc}"
        print(f"validate_packet: {message}", file=sys.stderr)
        emit({"error": message, "ok": False}, pretty=args.pretty)
        return 2
    except json.JSONDecodeError as exc:
        message = f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        print(f"validate_packet: {message}", file=sys.stderr)
        emit({"error": message, "ok": False}, pretty=args.pretty)
        return 2

    errors = validate_packet(packet)
    payload = {
        "ok": not errors,
        "packet": str(args.packet),
        "dimension_count": len(DIMENSIONS),
        "errors": errors,
    }
    emit(payload, pretty=args.pretty)
    if errors:
        print(f"validate_packet: {len(errors)} validation error(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
