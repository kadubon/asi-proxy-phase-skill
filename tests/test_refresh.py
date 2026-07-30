from __future__ import annotations

import importlib.util
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "asi-proxy-phase-skill" / "scripts" / "refresh_sources.py"


def load_module():
    spec = importlib.util.spec_from_file_location("refresh_sources", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot import refresh_sources")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module()

    def test_derivative_skill_is_explicitly_excluded(self) -> None:
        observed = [
            {
                "name": "asi-proxy-phase-skill",
                "default_branch": "main",
                "private": False,
            },
            {
                "name": "upstream",
                "default_branch": "main",
                "private": False,
            },
        ]
        with mock.patch.object(
            self.module,
            "fetch_repository_head",
            return_value="a" * 40,
        ) as fetch_head:
            upstream, excluded = self.module.upstream_repositories(observed, 1)
        self.assertEqual([record["name"] for record in upstream], ["upstream"])
        self.assertEqual(excluded[0]["name"], "asi-proxy-phase-skill")
        fetch_head.assert_called_once()

    def test_head_only_drift_is_detected(self) -> None:
        local = [{"name": "upstream", "head_sha": "a" * 40}]
        remote = [
            {
                "name": "upstream",
                "default_branch": "main",
                "_observed_head_sha": "b" * 40,
            }
        ]
        drift = self.module.compare_repositories(local, remote)
        self.assertEqual(drift["added"], [])
        self.assertEqual(drift["not_listed"], [])
        self.assertEqual(drift["changed"][0]["fields"]["head_sha"]["public"], "b" * 40)
        self.assertTrue(drift["changed"][0]["head_refresh_required"])

    def test_timeout_and_rate_limit_propagate_without_secret_data(self) -> None:
        for error in (
            TimeoutError("timed out"),
            urllib.error.HTTPError(
                "https://api.github.com/users/kadubon/repos",
                403,
                "rate limit exceeded",
                {},
                None,
            ),
        ):
            with self.subTest(error=type(error).__name__):
                with mock.patch("urllib.request.urlopen", side_effect=error):
                    with self.assertRaises((OSError, urllib.error.URLError)):
                        self.module.fetch_json(
                            "https://api.github.com/users/kadubon/repos?page=1",
                            0.01,
                        )

    def test_multi_file_write_rolls_back_after_replace_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.json"
            second = Path(directory) / "second.json"
            first.write_text("old-first\n", encoding="utf-8")
            second.write_text("old-second\n", encoding="utf-8")
            real_replace = self.module.os.replace
            calls = 0

            def fail_second(source, destination):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated replacement failure")
                return real_replace(source, destination)

            with mock.patch.object(
                self.module.os, "replace", side_effect=fail_second
            ):
                with self.assertRaises(OSError):
                    self.module.atomic_write_many(
                        {first: "new-first\n", second: "new-second\n"}
                    )
            self.assertEqual(first.read_text(encoding="utf-8"), "old-first\n")
            self.assertEqual(second.read_text(encoding="utf-8"), "old-second\n")


if __name__ == "__main__":
    unittest.main()
