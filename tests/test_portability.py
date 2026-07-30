from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "asi-proxy-phase-skill"
SCHEMA_PATH = SKILL / "assets" / "intervention-packet.schema.json"
EXAMPLE_PATH = SKILL / "assets" / "intervention-packet.example.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_standard_validator():
    path = SKILL / "scripts" / "validate_packet.py"
    spec = importlib.util.spec_from_file_location("packet_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot import standard-library packet validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SchemaValidator


class PacketDifferentialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = load_json(SCHEMA_PATH)
        cls.example = load_json(EXAMPLE_PATH)
        cls.standard_validator = load_standard_validator()(cls.schema)
        cls.official_validator = Draft202012Validator(cls.schema)
        cls.official_validator.check_schema(cls.schema)

    def assert_parity(self, packet, expected: bool) -> None:
        standard_valid = not self.standard_validator.validate(packet)
        official_valid = self.official_validator.is_valid(packet)
        self.assertEqual(standard_valid, official_valid)
        self.assertEqual(standard_valid, expected)

    def test_valid_example(self) -> None:
        self.assert_parity(self.example, True)

    def test_valid_fail_closed_candidate(self) -> None:
        packet = copy.deepcopy(self.example)
        packet["candidate_gate"]["candidate_regime"] = None
        self.assert_parity(packet, True)

    def test_valid_candidate_regime(self) -> None:
        packet = copy.deepcopy(self.example)
        for condition in packet["candidate_gate"]["conditions"].values():
            condition["status"] = "pass"
        packet["candidate_gate"]["unknowns"] = []
        packet["candidate_gate"]["candidate_regime"] = True
        self.assert_parity(packet, True)

    def test_reject_unknown_property(self) -> None:
        packet = copy.deepcopy(self.example)
        packet["unexpected"] = True
        self.assert_parity(packet, False)

    def test_reject_bounded_without_both_bounds(self) -> None:
        packet = copy.deepcopy(self.example)
        del packet["phase_assessment"]["trust_quorum"]["lower_bound"]
        self.assert_parity(packet, False)

    def test_reject_bounded_without_evidence(self) -> None:
        packet = copy.deepcopy(self.example)
        packet["phase_assessment"]["trust_quorum"]["evidence_refs"] = []
        self.assert_parity(packet, False)

    def test_reject_candidate_true_with_failed_gate(self) -> None:
        packet = copy.deepcopy(self.example)
        packet["candidate_gate"]["candidate_regime"] = True
        self.assert_parity(packet, False)

    def test_reject_candidate_true_with_critical_unknown(self) -> None:
        packet = copy.deepcopy(self.example)
        for condition in packet["candidate_gate"]["conditions"].values():
            condition["status"] = "pass"
        packet["candidate_gate"]["candidate_regime"] = True
        self.assert_parity(packet, False)

    def test_reject_duplicate_target_dimension(self) -> None:
        packet = copy.deepcopy(self.example)
        packet["interventions"][0]["target_dimensions"] = [
            "verification_capacity",
            "verification_capacity",
        ]
        self.assert_parity(packet, False)


class PortabilityTests(unittest.TestCase):
    def run_cli(self, script: str, arguments: list[str], encoding: str):
        environment = dict(os.environ)
        environment["PYTHONIOENCODING"] = encoding
        return subprocess.run(
            [sys.executable, str(SKILL / "scripts" / script), *arguments],
            cwd=SKILL,
            env=environment,
            capture_output=True,
            check=False,
        )

    def test_query_json_is_ascii_safe(self) -> None:
        for encoding in ("ascii", "cp1252", "cp932"):
            with self.subTest(encoding=encoding):
                completed = self.run_cli(
                    "query_sources.py",
                    ["--query", "TITLA", "--kind", "paper", "--limit", "2"],
                    encoding,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                completed.stdout.decode("ascii")
                self.assertTrue(json.loads(completed.stdout)["ok"])

    def test_validator_json_is_ascii_safe_for_unicode_path(self) -> None:
        with tempfile.TemporaryDirectory(prefix="skill unicode ") as directory:
            packet = Path(directory) / "packet-日本-é.json"
            packet.write_text(EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            for encoding in ("ascii", "cp1252", "cp932"):
                with self.subTest(encoding=encoding):
                    completed = self.run_cli(
                        "validate_packet.py", [str(packet)], encoding
                    )
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    completed.stdout.decode("ascii")
                    self.assertTrue(json.loads(completed.stdout)["ok"])

    def test_help_and_failure_exit_codes(self) -> None:
        for script in (
            "doctor.py",
            "query_sources.py",
            "refresh_sources.py",
            "validate_packet.py",
        ):
            with self.subTest(script=script):
                completed = self.run_cli(script, ["--help"], "ascii")
                self.assertEqual(completed.returncode, 0)
        bad_query = self.run_cli(
            "query_sources.py", ["--limit", "0"], "ascii"
        )
        self.assertEqual(bad_query.returncode, 2)
        missing_packet = self.run_cli(
            "validate_packet.py", ["does-not-exist.json"], "ascii"
        )
        self.assertEqual(missing_packet.returncode, 2)

    def test_all_tracked_release_text_uses_lf(self) -> None:
        text_suffixes = {
            ".json",
            ".jsonl",
            ".md",
            ".py",
            ".toml",
            ".txt",
            ".yaml",
            ".yml",
        }
        for path in ROOT.rglob("*"):
            if (
                path.is_file()
                and ".git" not in path.parts
                and ".venv" not in path.parts
                and "__pycache__" not in path.parts
                and (path.suffix in text_suffixes or path.name in {"LICENSE", "NOTICE"})
            ):
                self.assertNotIn(b"\r\n", path.read_bytes(), str(path))

    def test_release_build_is_deterministic_and_skill_only(self) -> None:
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            command = [
                sys.executable,
                str(ROOT / "tools" / "build_release.py"),
                "--version",
                "v1.0.1",
            ]
            subprocess.run([*command, "--output-dir", first], check=True)
            subprocess.run([*command, "--output-dir", second], check=True)
            first_zip = Path(first) / "asi-proxy-phase-skill-v1.0.1.zip"
            second_zip = Path(second) / "asi-proxy-phase-skill-v1.0.1.zip"
            self.assertEqual(
                hashlib.sha256(first_zip.read_bytes()).digest(),
                hashlib.sha256(second_zip.read_bytes()).digest(),
            )
            with zipfile.ZipFile(first_zip) as archive:
                names = archive.namelist()
                self.assertTrue(names)
                self.assertTrue(
                    all(name.startswith("asi-proxy-phase-skill/") for name in names)
                )
                papers = archive.read(
                    "asi-proxy-phase-skill/references/papers.jsonl"
                )
                state = json.loads(
                    archive.read(
                        "asi-proxy-phase-skill/references/source-state.json"
                    )
                )
                self.assertEqual(
                    hashlib.sha256(papers).hexdigest(),
                    state["hashes"]["derived_papers_jsonl_sha256"],
                )


if __name__ == "__main__":
    unittest.main()
