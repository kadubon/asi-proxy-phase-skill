from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "asi-proxy-phase-skill"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def papers():
    return [
        json.loads(line)
        for line in (SKILL / "references" / "papers.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]


class KnowledgeAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.papers = papers()
        cls.paper_by_doi = {
            record["doi"]: record for record in cls.papers if record.get("doi")
        }
        cls.repositories = load_json(
            SKILL / "references" / "repositories.json"
        )["repositories"]
        cls.repository_by_name = {
            record["name"]: record for record in cls.repositories
        }

    def test_legacy_routing_review_sets_are_complete(self) -> None:
        audit = load_json(
            SKILL / "references" / "legacy-routing-review.json"
        )
        self.assertEqual(audit["status"], "completed")
        self.assertEqual(audit["counts"]["legacy_optimal_transport_label"], 78)
        self.assertEqual(
            audit["unique_title_counts"][
                "legacy_optimal_transport_without_specific_indicator"
            ],
            48,
        )
        self.assertEqual(audit["counts"]["legacy_four_or_more_dimensions"], 117)
        self.assertEqual(audit["counts"]["legacy_five_or_more_methods"], 58)
        self.assertGreaterEqual(
            audit["counts"]["free_energy_disambiguation"], 15
        )

    def test_negative_routing_boundaries(self) -> None:
        typed_logs = self.paper_by_doi["10.5281/zenodo.19810515"]
        cait = self.paper_by_doi["10.5281/zenodo.20061296"]
        variational = self.paper_by_doi["10.5281/zenodo.16728870"]
        self.assertNotIn(
            "optimal_transport_and_gradient_flows",
            typed_logs["method_terms"],
        )
        self.assertNotIn(
            "optimal_transport_and_gradient_flows",
            cait["method_terms"],
        )
        self.assertNotIn(
            "finite_horizon_resource_persistence",
            variational["phase_dimensions"],
        )
        self.assertIn(
            "bayesian_and_active_inference",
            variational["method_terms"],
        )

    def test_titla_and_cait_corrections(self) -> None:
        titla = next(
            record
            for record in self.papers
            if record.get("title", "").startswith(
                "Transcendent Infinite Transcendence Liberation Axiom"
            )
        )
        self.assertIsNone(titla["date_published"])
        self.assertEqual(titla["document_date_text"], "September 25, 2025")
        self.assertEqual(
            self.paper_by_doi["10.5281/zenodo.19810515"][
                "related_repositories"
            ],
            [],
        )
        cait_relations = self.paper_by_doi["10.5281/zenodo.20061296"][
            "related_repositories"
        ]
        self.assertEqual(len(cait_relations), 1)
        self.assertEqual(
            cait_relations[0]["url"],
            "https://github.com/kadubon/cait-certificate-schema",
        )
        self.assertEqual(cait_relations[0]["relation_type"], "lineage")

    def test_repository_license_and_relation_audit(self) -> None:
        license_counts = Counter(
            record["license"]["effective_observation"]
            for record in self.repositories
        )
        self.assertEqual(license_counts["NOASSERTION"], 3)
        api_missing = [
            record for record in self.repositories if record["license"]["api_spdx"] is None
        ]
        pinned_counts = Counter(
            record["license"]["pinned_file_spdx"] for record in api_missing
        )
        self.assertEqual(pinned_counts["Apache-2.0"], 18)
        self.assertEqual(pinned_counts["CC-BY-4.0"], 2)
        self.assertEqual(pinned_counts[None], 3)
        relations = load_json(
            SKILL / "references" / "paper-repository-relations.json"
        )["relations"]
        self.assertEqual(len(relations), 49)
        self.assertEqual(
            len(
                {
                    relation["paper_doi"]
                    for relation in relations
                    if relation["paper_scope"] == "external"
                }
            ),
            13,
        )
        self.assertEqual(
            len(
                {
                    relation["paper_doi"]
                    for relation in relations
                    if relation["paper_scope"] == "indexed"
                }
            ),
            36,
        )

    def test_repository_selection_is_evidence_gated(self) -> None:
        for record in self.repositories:
            if record["license"]["effective_observation"] == "NOASSERTION":
                self.assertEqual(record["selection_eligibility"], "context_only")
            if record["role"] in {
                "research_source",
                "historical_exploratory",
            }:
                self.assertEqual(record["selection_eligibility"], "context_only")
        simulator = self.repository_by_name[
            "asi-proxy-phase-growth-simulator"
        ]
        self.assertEqual(
            simulator["maturity"],
            "research_alpha_with_internal_software_validation",
        )

    def test_repository_dimensions_use_only_pinned_readme_evidence(self) -> None:
        for repository in self.repositories:
            self.assertEqual(
                set(repository["dimensions"]),
                set(repository["dimension_evidence"]),
                repository["name"],
            )
            for dimension, evidence_items in repository[
                "dimension_evidence"
            ].items():
                self.assertTrue(evidence_items, f"{repository['name']}:{dimension}")
                for evidence in evidence_items:
                    self.assertTrue(
                        evidence["commit_path"].casefold().startswith("readme"),
                        f"{repository['name']}:{dimension}",
                    )
                    self.assertTrue(
                        evidence["rule_id"].startswith("repository-dimension."),
                        f"{repository['name']}:{dimension}",
                    )
                    self.assertRegex(
                        evidence["source_sha256"],
                        r"^[0-9a-f]{64}$",
                    )
                    self.assertTrue(evidence["matched_text"])


class V11CliTests(unittest.TestCase):
    def query(self, *arguments: str):
        completed = subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts" / "query_sources.py"),
                *arguments,
            ],
            capture_output=True,
            check=True,
            text=True,
        )
        return json.loads(completed.stdout)

    def test_exact_doi_and_repository_are_prioritized(self) -> None:
        paper = self.query(
            "--query",
            "10.5281/zenodo.20061296",
            "--kind",
            "paper",
            "--limit",
            "1",
        )
        self.assertEqual(paper["results"][0]["id"], "10.5281/zenodo.20061296")
        repository = self.query(
            "--query",
            "cait-certificate-schema",
            "--kind",
            "repo",
            "--limit",
            "1",
        )
        self.assertEqual(repository["results"][0]["id"], "cait-certificate-schema")

    def test_auto_match_reports_fallback(self) -> None:
        result = self.query(
            "--query",
            "verification nonexistent-token-for-fallback",
            "--kind",
            "all",
            "--match",
            "auto",
            "--limit",
            "2",
        )
        self.assertTrue(result["request"]["auto_fallback_to_any"])
        self.assertEqual(result["request"]["effective_match"], "any")
        self.assertTrue(result["results"])

    def test_role_and_eligibility_filters(self) -> None:
        result = self.query(
            "--kind",
            "repo",
            "--role",
            "core_intervention",
            "--eligible-only",
            "--limit",
            "100",
        )
        self.assertTrue(result["results"])
        self.assertTrue(
            all(
                item["metadata"]["role"] == "core_intervention"
                and item["metadata"]["selection_eligibility"] != "context_only"
                for item in result["results"]
            )
        )

    def test_init_packet_is_valid_and_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            packet = Path(directory) / "packet.json"
            command = [
                sys.executable,
                str(SKILL / "scripts" / "init_packet.py"),
                str(packet),
                "--objective",
                "Test fail-closed initialization.",
            ]
            first = subprocess.run(command, capture_output=True, check=False)
            second = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(first.returncode, 0)
            self.assertEqual(second.returncode, 2)
            validate = subprocess.run(
                [
                    sys.executable,
                    str(SKILL / "scripts" / "validate_packet.py"),
                    str(packet),
                ],
                capture_output=True,
                check=False,
            )
            self.assertEqual(validate.returncode, 0, validate.stderr)
            value = load_json(packet)
            self.assertIsNone(value["candidate_gate"]["candidate_regime"])
            self.assertEqual(len(value["phase_assessment"]), 13)
            self.assertTrue(
                all(
                    item["status"] == "unknown"
                    for item in value["phase_assessment"].values()
                )
            )


if __name__ == "__main__":
    unittest.main()
