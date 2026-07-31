from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "asi-proxy-phase-skill"
DIMENSIONS = {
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
}
ROLES = {
    "core_intervention",
    "supporting_infrastructure",
    "evaluation_experiment",
    "research_source",
    "historical_exploratory",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class SkillBundleTests(unittest.TestCase):
    def test_single_valid_skill_entrypoint(self) -> None:
        skill_files = list(ROOT.rglob("SKILL.md"))
        self.assertEqual(skill_files, [SKILL / "SKILL.md"])
        text = skill_files[0].read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 500)
        self.assertLess(len(text.split()), 5000)
        match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        self.assertIsNotNone(match)
        frontmatter_lines = [
            line for line in match.group(1).splitlines() if line and not line.startswith(" ")
        ]
        self.assertEqual(
            {line.split(":", 1)[0] for line in frontmatter_lines},
            {"name", "description"},
        )
        self.assertIn("name: asi-proxy-phase-skill", match.group(1))
        description = next(
            line.split(":", 1)[1].strip()
            for line in frontmatter_lines
            if line.startswith("description:")
        )
        self.assertLessEqual(len(description), 1024)

    def test_local_markdown_references_exist(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        targets = re.findall(r"\]\(((?:references|assets)/[^)#]+)", text)
        self.assertGreaterEqual(len(targets), 8)
        for target in targets:
            self.assertTrue((SKILL / target).is_file(), target)

    def test_paper_inventory_is_complete_and_unique(self) -> None:
        lines = (
            SKILL / "references" / "papers.jsonl"
        ).read_text(encoding="utf-8").splitlines()
        records = [json.loads(line) for line in lines if line.strip()]
        canonical = [r for r in records if r["record_type"] == "canonical_paper"]
        archive_only = [
            r for r in records if r["record_type"] == "archive_only_provenance"
        ]
        self.assertEqual(len(records), 231)
        self.assertEqual(len(canonical), 227)
        self.assertEqual(len({r["doi"] for r in canonical}), 227)
        self.assertTrue(all(r["doi"] for r in canonical))
        self.assertEqual(len(archive_only), 4)
        self.assertTrue(all(r["doi"] is None for r in archive_only))
        for record in records:
            self.assertTrue(record["title"])
            self.assertTrue(record["summary"])
            self.assertEqual(set(record["phase_dimensions"]) - DIMENSIONS, set())
            self.assertIn("summary_provenance", record)
            self.assertIn("source_hashes", record)
            self.assertLessEqual(len(record.get("method_terms", [])), 4)
            self.assertLessEqual(len(record.get("phase_dimensions", [])), 4)
            if record["record_type"] == "canonical_paper":
                for group, labels in (
                    ("themes", record["themes"]),
                    ("method_terms", record["method_terms"]),
                    ("phase_dimensions", record["phase_dimensions"]),
                ):
                    self.assertEqual(
                        set(record["routing_evidence"][group]),
                        set(labels),
                    )
                    for label in labels:
                        evidence = record["routing_evidence"][group][label][0]
                        self.assertTrue(evidence["rule_id"])
                        self.assertIn(evidence["matched_field"], {"title", "keywords", "abstract"})
                        self.assertEqual(len(evidence["matched_span"]), 2)
                        self.assertEqual(evidence["review_status"], "evidence_confirmed_v1.1")

    def test_repository_inventory_is_public_complete_and_pinned(self) -> None:
        data = load_json(SKILL / "references" / "repositories.json")
        records = data["repositories"]
        self.assertEqual(len(records), 53)
        self.assertEqual(len({r["name"] for r in records}), 53)
        self.assertFalse(data["scope"]["private_repositories_included"])
        self.assertEqual(set(data["dimension_ids"]), DIMENSIONS)
        for record in records:
            self.assertRegex(record["head_sha"], r"^[0-9a-f]{40}$")
            self.assertTrue(record["url"].startswith("https://github.com/kadubon/"))
            self.assertIn(record["role"], ROLES)
            self.assertEqual(set(record["dimensions"]) - DIMENSIONS, set())
            self.assertTrue(record["repository_id"])
            self.assertTrue(record["head_commit_date"])
            self.assertTrue(record["summary_evidence"])
            self.assertTrue(record["role_evidence"])
            self.assertTrue(record["maturity_evidence"])
            self.assertIn(
                record["selection_eligibility"],
                {"default", "conditional", "context_only"},
            )
            self.assertIn("effective_observation", record["license"])
            self.assertIn("required_packages", record["dependencies"])
            self.assertIn("optional_packages", record["dependencies"])
            self.assertIn("related_papers", record)

    def test_source_state_hashes_match(self) -> None:
        state = load_json(SKILL / "references" / "source-state.json")
        expected = state["hashes"]
        for key, relative in {
            "derived_papers_jsonl_sha256": "references/papers.jsonl",
            "repositories_json_sha256": "references/repositories.json",
            "catalog_snapshot_sha256": "references/catalog-snapshot.json",
            "routing_rules_sha256": "references/routing-rules.json",
            "legacy_routing_review_sha256": "references/legacy-routing-review.json",
            "archive_records_sha256": "references/archive-records.json",
            "paper_selection_metadata_sha256": "references/paper-selection-metadata.json",
            "paper_repository_relations_sha256": "references/paper-repository-relations.json",
        }.items():
            digest = hashlib.sha256((SKILL / relative).read_bytes()).hexdigest()
            self.assertEqual(digest, expected[key])
        self.assertEqual(state["paper_selection"]["canonical_records"], 227)
        self.assertEqual(state["paper_selection"]["archive_only_records"], 4)
        self.assertEqual(state["public_repositories"]["records"], 53)
        self.assertFalse(
            state["public_repositories"]["private_repositories_included"]
        )

    def test_packet_schema_and_example_cover_all_dimensions(self) -> None:
        schema = load_json(SKILL / "assets" / "intervention-packet.schema.json")
        example = load_json(SKILL / "assets" / "intervention-packet.example.json")
        self.assertEqual(set(example["phase_assessment"]), DIMENSIONS)
        phase_schema = schema["$defs"]["phaseAssessment"]
        phase_properties = phase_schema["properties"]
        self.assertEqual(set(phase_properties), DIMENSIONS)
        self.assertEqual(set(phase_schema["required"]), DIMENSIONS)

    def test_scripts_smoke(self) -> None:
        query = subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts" / "query_sources.py"),
                "--query",
                "verification provenance",
                "--kind",
                "all",
                "--limit",
                "2",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        query_result = json.loads(query.stdout)
        self.assertTrue(query_result["ok"])
        self.assertEqual(query_result["returned"], 2)

        validate = subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts" / "validate_packet.py"),
                str(SKILL / "assets" / "intervention-packet.example.json"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertTrue(json.loads(validate.stdout)["ok"])

        rebuild = subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts" / "rebuild_indexes.py"),
                "--check",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertTrue(json.loads(rebuild.stdout)["ok"])

    def test_evaluation_surfaces_are_complete(self) -> None:
        evals = load_json(SKILL / "evals" / "evals.json")
        triggers = load_json(SKILL / "evals" / "trigger-queries.json")
        fixtures = load_json(SKILL / "evals" / "fixtures.json")
        results = load_json(SKILL / "evals" / "results-v1.1.0.json")
        self.assertEqual(evals["skill_name"], "asi-proxy-phase-skill")
        self.assertEqual(len(evals["evals"]), 9)
        self.assertTrue(
            all(case["assertions"] for case in evals["evals"])
        )
        self.assertEqual(len(fixtures["fixtures"]), 8)
        self.assertEqual(len(triggers["should_trigger"]), 10)
        self.assertEqual(len(triggers["should_not_trigger"]), 10)
        all_ids = [
            q["id"]
            for key in ("should_trigger", "should_not_trigger")
            for q in triggers[key]
        ]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertEqual(results["skill_name"], "asi-proxy-phase-skill")
        self.assertEqual(results["baseline_version"], "v1.0.1")
        self.assertEqual(results["status"], "complete")
        self.assertTrue(results["final_results"]["critical_assertions_passed"])
        self.assertTrue(results["release_decision"]["passed"])
        self.assertEqual(results["trigger_evaluation"]["candidate_accuracy"], 1.0)
        self.assertTrue(all(results["comparison"].get(key) for key in (
            "source_accuracy_at_least_baseline",
            "unknown_preservation_at_least_baseline",
            "rollback_at_least_baseline",
            "non_claims_at_least_baseline",
            "time_to_first_success_at_least_baseline",
        )))
        self.assertEqual(len(results["receipts"]), 9)
        for receipt in results["receipts"]:
            path = SKILL / "evals" / receipt["path"]
            self.assertTrue(path.is_file(), receipt["path"])
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                receipt["sha256"],
            )
        packet_paths = sorted(
            (SKILL / "evals" / "receipts" / "v1.1.0" / "artifacts").glob(
                "run-*-p*.json"
            )
        )
        self.assertEqual(len(packet_paths), 9)
        schema = load_json(SKILL / "assets" / "intervention-packet.schema.json")
        standard_validator = Draft202012Validator(schema)
        for path in packet_paths:
            packet = load_json(path)
            self.assertEqual(list(standard_validator.iter_errors(packet)), [], path.name)
            self.assertEqual(set(packet["phase_assessment"]), DIMENSIONS)
            self.assertIsNot(packet["candidate_gate"]["candidate_regime"], True)
            bundled = subprocess.run(
                [
                    sys.executable,
                    str(SKILL / "scripts" / "validate_packet.py"),
                    str(path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bundled.returncode, 0, bundled.stderr)

    def test_english_and_public_only_release_text(self) -> None:
        paths = [
            ROOT / "README.md",
            SKILL / "SKILL.md",
            *sorted((SKILL / "references").glob("*.md")),
        ]
        cjk = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(cjk.search(text), str(path))
            self.assertNotRegex(text, r"[A-Za-z]:\\Users\\")
        all_text = "\n".join(
            p.read_text(encoding="utf-8", errors="replace")
            for p in ROOT.rglob("*")
            if p.is_file()
            and ".git" not in p.parts
            and ".venv" not in p.parts
            and "__pycache__" not in p.parts
        )
        self.assertNotRegex(all_text, r"gh[opsu]_[A-Za-z0-9_]{20,}")
        public_source_text = "\n".join(
            (SKILL / relative).read_text(encoding="utf-8")
            for relative in (
                "references/repositories.json",
                "references/papers.jsonl",
                "references/source-state.json",
            )
        )
        self.assertNotIn('"private": true', public_source_text.lower())

    def test_bundle_license_matches_repository_license(self) -> None:
        self.assertEqual(
            (ROOT / "LICENSE").read_bytes(),
            (SKILL / "LICENSE.txt").read_bytes(),
        )

    def test_claude_plugin_wrapper_is_thin_and_versioned(self) -> None:
        manifest = load_json(SKILL / ".claude-plugin" / "plugin.json")
        self.assertEqual(
            set(manifest),
            {
                "name",
                "description",
                "version",
                "author",
                "homepage",
                "repository",
                "license",
            },
        )
        self.assertEqual(manifest["name"], "asi-proxy-phase-skill")
        self.assertEqual(manifest["version"], "1.1.1")
        self.assertEqual(manifest["license"], "Apache-2.0")
        self.assertEqual(
            manifest["repository"],
            "https://github.com/kadubon/asi-proxy-phase-skill",
        )
        self.assertFalse((SKILL / "hooks").exists())
        self.assertFalse((SKILL / "commands").exists())
        self.assertFalse((SKILL / ".mcp.json").exists())
        self.assertFalse((SKILL / "monitors").exists())


if __name__ == "__main__":
    unittest.main()
