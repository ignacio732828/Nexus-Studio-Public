import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from contextlib import redirect_stdout
import io
import sys
from unittest.mock import patch

from core import budget, settings
from core import storage


class CoreTests(unittest.TestCase):
    def test_settings_recovers_missing_and_invalid_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "settings.json"
            with patch.object(settings, "FILE", file):
                self.assertEqual(settings.initialize()["appearance"]["theme"], "dark")
                file.write_text('{"appearance":{"theme":"bad","extra":1}}')
                result = settings.load()
                self.assertEqual(result["appearance"]["theme"], "dark")
                self.assertNotIn("extra", result["appearance"])

    def test_concurrent_first_start_creates_one_valid_settings_file(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "nested" / "settings.json"
            with patch.object(settings, "FILE", file):
                with ThreadPoolExecutor(max_workers=8) as pool:
                    results = list(pool.map(lambda _: settings.initialize(), range(24)))
                self.assertTrue(all(item["budget"]["pause_threshold"] == 90 for item in results))
                self.assertEqual(settings.load()["application"]["name"], "Nexus Studio")
                self.assertEqual(list(file.parent.glob("*.tmp")), [])

    def test_settings_cli_uses_validated_persistent_budget_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "settings.json"
            with patch.object(settings, "FILE", file):
                with patch.object(sys, "argv", ["nexus-settings", "budget", "--warning-threshold", "55"]), \
                     redirect_stdout(io.StringIO()):
                    settings.main()
                self.assertEqual(settings.load()["budget"]["warning_threshold"], 55)
                with patch.object(sys, "argv", ["nexus-settings", "budget", "--pause-threshold", "50"]), \
                     redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                    settings.main()
                self.assertEqual(settings.load()["budget"]["warning_threshold"], 55)

    def test_budget_partial_data_fails_closed(self):
        result = budget.evaluate({"rateLimits": {"primary": {"usedPercent": 20}}})
        self.assertEqual(result["mode"], "PAUSA PREVENTIVA")
        self.assertEqual(result["primary"], 20)
        self.assertIsNone(result["secondary"])
        self.assertIsNone(result["balance"])

    def test_malformed_provider_shape_fails_closed_without_losing_cli_state(self):
        result = budget.evaluate({"rateLimits": ["unexpected"]})
        self.assertEqual(result["mode"], "PAUSA PREVENTIVA")
        self.assertIsNone(result["primary"])

    def test_budget_complete_data(self):
        limits = {"primary": {"usedPercent": 20}, "secondary": {"usedPercent": 35},
                  "credits": {"balance": "8.50"}, "spendControlReached": False,
                  "rateLimitReachedType": None}
        result = budget.evaluate({"rateLimits": limits, "ordinaryUsageAllowed": True})
        self.assertEqual(result["mode"], "NORMAL")
        self.assertEqual(result["balance"], budget.Decimal("8.50"))

    def test_budget_uses_validated_configured_thresholds(self):
        limits = {"primary": {"usedPercent": 65}, "secondary": {"usedPercent": 30},
                  "credits": {"balance": "8"}, "spendControlReached": False,
                  "rateLimitReachedType": None}
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "settings.json"
            file.write_text('{"budget":{"warning_threshold":50,"economic_threshold":60,"pause_threshold":70}}')
            with patch.object(settings, "FILE", file):
                self.assertEqual(budget.evaluate({"rateLimits": limits, "ordinaryUsageAllowed": True})["mode"], "ECONOMICO")

    def test_clean_storage_initializes_and_is_shared_by_cli_api(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(storage, "DB", Path(directory) / "profiles.db"):
                self.assertEqual(len(storage.list_profiles()), 3)
                storage.add_profile("demo", "synthetic")
                self.assertEqual(storage.list_profiles()[-1]["name"], "synthetic")

    def test_invalid_config_values_restore_safe_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "settings.json"
            file.write_text('{"budget":{"warning_threshold":95,"economic_threshold":20,"pause_threshold":10},"workspace":{"max_parallel_tasks":99},"appearance":{"theme":"auto"}}')
            with patch.object(settings, "FILE", file):
                result = settings.load()
                self.assertEqual(result["budget"]["pause_threshold"], 90)
                self.assertEqual(result["workspace"]["max_parallel_tasks"], 1)
                self.assertEqual(result["appearance"]["theme"], "dark")

    def test_persistent_preferences_cannot_relax_safety_or_spend(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "settings.json"
            file.write_text('{"budget":{"extra_spending_allowed":true,"automatic_topup":true,"automatic_reset":true},"security":{"local_only":false,"require_update_approval":false,"automatic_backups":false},"workspace":{"max_parallel_tasks":8}}')
            with patch.object(settings, "FILE", file):
                result = settings.load()
                self.assertFalse(result["budget"]["extra_spending_allowed"])
                self.assertFalse(result["budget"]["automatic_topup"])
                self.assertFalse(result["budget"]["automatic_reset"])
                self.assertTrue(result["security"]["local_only"])
                self.assertTrue(result["security"]["require_update_approval"])
                self.assertEqual(result["workspace"]["max_parallel_tasks"], 1)


if __name__ == "__main__":
    unittest.main()
