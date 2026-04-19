import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.tools import preflight


class PreflightTests(unittest.TestCase):
    def test_is_placeholder_detects_template_values(self):
        self.assertTrue(preflight.is_placeholder("your_key_here"))
        self.assertTrue(preflight.is_placeholder("example-token"))
        self.assertFalse(preflight.is_placeholder("real-secret"))

    def test_parse_host_port_handles_postgres_and_redis_urls(self):
        self.assertEqual(
            preflight.parse_host_port("postgresql+asyncpg://postgres:pw@localhost:5432/bigrnote"),
            ("localhost", 5432),
        )
        self.assertEqual(
            preflight.parse_host_port("redis://127.0.0.1:6379/0"),
            ("127.0.0.1", 6379),
        )

    def test_load_env_file_reads_key_value_pairs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text(
                "# comment\nMINIMAX_API_KEY=test-key\nDEBUG=false\n",
                encoding="utf-8",
            )

            values = preflight.load_env_file(env_path)

        self.assertEqual(values["MINIMAX_API_KEY"], "test-key")
        self.assertEqual(values["DEBUG"], "false")

    def test_check_required_env_reports_missing_values(self):
        result = preflight.check_required_env({"MINIMAX_API_KEY": "ok"})
        self.assertFalse(result.ok)
        self.assertIn("DATA_API_KEY", result.details)

    def test_format_results_includes_summary(self):
        rendered = preflight.format_results(
            [
                preflight.CheckResult(name="env", ok=True, details="ok"),
                preflight.CheckResult(name="imports", ok=False, details="missing fastapi"),
            ]
        )
        self.assertIn("[OK] env: ok", rendered)
        self.assertIn("[FAIL] imports: missing fastapi", rendered)
        self.assertIn("Summary: 1/2 checks passed", rendered)

    def test_run_preflight_uses_project_env_and_service_checks(self):
        fake_env = {
            "MINIMAX_API_KEY": "token",
            "DATA_API_KEY": "data-token",
            "DATA_API_URL": "https://open.justoneapi.com/api",
            "DATABASE_URL": "postgresql+asyncpg://postgres:pw@localhost:5432/bigrnote",
            "REDIS_URL": "redis://localhost:6379/0",
        }
        with patch.object(preflight, "ENV_FILE", BACKEND_ROOT / ".env.example"):
            with patch.object(preflight, "load_env_file", return_value=fake_env):
                with patch.object(preflight, "check_runtime_files", return_value=preflight.CheckResult("files", True, "ok")):
                    with patch.object(preflight, "check_imports", return_value=preflight.CheckResult("imports", True, "ok")):
                        with patch.object(preflight, "check_local_services", return_value=preflight.CheckResult("services", True, "ok")):
                            results = preflight.run_preflight(check_services=True, include_extended_imports=True)

        self.assertEqual(len(results), 5)
        self.assertEqual(results[-1].name, "services")


if __name__ == "__main__":
    unittest.main()
