import json
import stat
import io
import sys
import threading
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from core import accounts, budget, identity, settings, storage
from providers.base import ProviderIdentity, ProviderSnapshot
from providers import codex, codex_monitor
from providers.codex import CodexAdapter


class IdentityBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "profiles.db"
        self.config = Path(self.temp.name) / "settings.json"
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            storage.initialize()
            settings.initialize()
            self.profile_id = identity.create("openai_codex", "Test Codex")

    def tearDown(self):
        self.temp.cleanup()

    def run_isolated(self, fn, *args, **kwargs):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            return fn(*args, **kwargs)

    def snapshot(self, user="user-1", windows=(25, 40), balance="10"):
        primary, secondary = windows
        return ProviderSnapshot(
            identity=ProviderIdentity(user, "synthetic@test", "plus"), available=True,
            authenticated=True, sessions_isolated=False,
            capabilities=("identity.read", "models.list", "quotas.read"),
            models=({"id": "model-synthetic", "name": "Synthetic"},),
            observed_at=datetime.now(timezone.utc).isoformat(),
            quotas={"ordinaryUsageAllowed": True, "rateLimits": {
                "primary": {"usedPercent": primary, "windowDurationMins": 300,
                            "resetsAt": 2000000000},
                "secondary": {"usedPercent": secondary, "windowDurationMins": 10080,
                              "resetsAt": 2000000000},
                "credits": {"balance": balance}, "spendControlReached": False,
                "rateLimitReachedType": None}})

    def test_migration_preserves_existing_profiles(self):
        legacydb = Path(self.temp.name) / "legacy.db"
        with patch.object(storage, "DB", legacydb):
            import sqlite3
            with sqlite3.connect(legacydb) as conn:
                conn.execute("CREATE TABLE profiles(id INTEGER PRIMARY KEY, provider TEXT NOT NULL, name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(provider,name))")
                conn.execute("INSERT INTO profiles(provider,name) VALUES('openai','legacy')")
            storage.initialize()
            legacy = next(row for row in storage.list_profiles() if row["name"] == "legacy")
            self.assertTrue(legacy["public_id"])
            self.assertEqual(legacy["auth_state"], "pending")

    def test_identity_database_uses_private_file_permissions(self):
        with patch.object(storage, "DB", self.db):
            storage.initialize()
            self.assertEqual(stat.S_IMODE(self.db.stat().st_mode), 0o600)

    def test_identity_verify_persists_identity_catalog_and_quota(self):
        sample = self.snapshot()
        with patch.object(identity, "_profile", wraps=identity._profile), \
             patch.object(identity.ADAPTERS["openai_codex"], "inspect", return_value=sample), \
             patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            result = identity.verify(self.profile_id)
            self.assertEqual(result["auth_state"], "verified")
            self.assertEqual(result["external_id"], "user-1")
            self.assertEqual(result["models"][0]["id"], "model-synthetic")
            self.assertFalse(result["session_scope"] == "isolated")
            self.assertEqual(len(budget.history(self.profile_id)), 1)

    def test_renaming_seed_does_not_recreate_original_on_next_start(self):
        with patch.object(storage, "DB", self.db):
            before = storage.list_profiles()
            identity.rename(before[0]["public_id"], "Nuevo nombre")
            storage.initialize()
            after = storage.list_profiles()
            self.assertEqual(len(before), len(after))
            self.assertEqual(after[0]["name"], "Nuevo nombre")

    def test_connect_uses_existing_session_and_expires_other_shared_identity(self):
        adapter = identity.ADAPTERS["openai_codex"]
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config), \
                patch.object(adapter, "inspect", return_value=self.snapshot()) as inspect, \
                patch.object(adapter, "start_auth") as login:
            other = identity.create("openai", "Anterior")
            storage.update_profile(other, auth_state="verified", external_id="previous")
            self.assertFalse(identity.connect(self.profile_id)["started"])
            self.assertEqual(identity._profile(other)["auth_state"], "expired")
            self.assertEqual(identity._profile(self.profile_id)["auth_state"], "verified")
            self.assertEqual(len(budget.history(self.profile_id)), 1)
            inspect.assert_called_once_with()
            login.assert_not_called()

    def test_codex_missing_session_even_when_quota_error_arrives_first(self):
        process = Mock(returncode=0)
        process.stdin.drain = AsyncMock()
        process.stdout.readline = AsyncMock(side_effect=[
            b'{"id":1, "result":{}}',
            b'{"id":4, "error":{"message":"quota unavailable"}}',
            b'{"id":2, "result":{"account":null}}',
        ])
        with patch("providers.app_server.shutil.which", return_value="fixture"), \
                patch("asyncio.create_subprocess_exec", return_value=process), \
                self.assertRaises(identity.LoginRequired):
            CodexAdapter().inspect()

    def test_connect_only_launches_login_for_confirmed_missing_session(self):
        adapter = identity.ADAPTERS["openai_codex"]
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config), \
                patch.object(adapter, "inspect", side_effect=[identity.ProviderUnavailable("offline"),
                             identity.LoginRequired("Falta sesión")]), \
                patch.object(adapter, "start_auth", return_value={"started": True}) as login:
            with self.assertRaises(identity.ProviderUnavailable):
                identity.connect(self.profile_id)
            login.assert_not_called()
            other = identity.create("openai", "Sesión anterior")
            storage.update_profile(other, auth_state="verified", external_id="previous",
                                   session_scope="shared-default")
            self.assertTrue(identity.connect(self.profile_id)["started"])
            self.assertEqual(identity._profile(other)["auth_state"], "expired")
            login.assert_called_once_with()
            self.assertEqual(identity._profile(self.profile_id)["auth_state"], "pending")

    def test_presets_preserve_custom_values_and_guardrails(self):
        with patch.object(settings, "FILE", self.config):
            manual = settings.update_budget({"warning_threshold": 47, "reserve_percent": 19})
            self.assertFalse(settings.load()["appearance"]["sounds"])
            for key, values in settings.PRESETS.items():
                settings.update("workspace", "efficiency", key)
                settings.update("appearance", "sounds", True)
                settings.update("appearance", "theme", "light")
                config = settings.load()
                effective = config["budget"]
                self.assertEqual({k: effective[k] for k in values}, values)
                self.assertLess(effective["warning_threshold"], effective["economic_threshold"])
                self.assertLess(effective["economic_threshold"], effective["pause_threshold"])
                self.assertLessEqual(effective["pause_threshold"], 100 - effective["reserve_percent"])
                for flag in ("automatic_topup", "automatic_reset", "extra_spending_allowed"):
                    self.assertFalse(effective[flag])
                self.assertTrue(config["security"]["local_only"])
                self.assertEqual(config["workspace"]["max_parallel_tasks"], 1)
            settings.update("workspace", "efficiency", "custom")
            self.assertEqual(settings.load()["budget"], manual)
            self.assertTrue(settings.load()["appearance"]["sounds"])
            settings.update("workspace", "efficiency", "saving")
            settings.update_budget({"reserve_percent": 20})
            self.assertEqual(settings.load()["workspace"]["efficiency"], "custom")
            self.assertEqual(settings.load()["budget"]["warning_threshold"], 47)

    def test_identity_mismatch_does_not_rebind_profile(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            storage.update_profile(self.profile_id, external_id="original", auth_state="verified")
        with patch.object(identity.ADAPTERS["openai_codex"], "inspect", return_value=self.snapshot("other")), \
             patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            with self.assertRaises(RuntimeError):
                identity.verify(self.profile_id)
            result = next(x for x in storage.list_profiles() if x["public_id"] == self.profile_id)
            self.assertEqual(result["external_id"], "original")

    def test_effective_shared_identity_invalidates_profiles_even_when_requested_profile_mismatches(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            first = identity.create("openai", "Shared account A")
            second = identity.create("openai_codex", "Shared account B")
            for profile_id in (first, second):
                storage.update_profile(profile_id, auth_state="verified", external_id="old-account",
                                       session_scope="shared-default")
            storage.update_profile(self.profile_id, auth_state="verified", external_id="registered-account")
            evidence = self.snapshot("effective-account")
            with patch.object(identity.ADAPTERS["openai_codex"], "inspect", return_value=evidence):
                with self.assertRaisesRegex(identity.ProviderUnavailable, "no se vinculó"):
                    identity.verify(self.profile_id)
            profiles = {p["public_id"]: p for p in storage.list_profiles()}
            self.assertEqual(profiles[self.profile_id]["external_id"], "registered-account")
            self.assertEqual(profiles[self.profile_id]["auth_state"], "error")
            for profile_id in (first, second):
                self.assertEqual(profiles[profile_id]["auth_state"], "expired")
                self.assertEqual(profiles[profile_id]["external_id"], "old-account")
                self.assertIn("cambió", profiles[profile_id]["last_error"])

    def test_shared_identity_reconciliation_keeps_profile_already_linked_to_effective_identity(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            old_profile = identity.create("openai", "Previous effective")
            matching = identity.create("openai_codex", "Matching effective")
            storage.update_profile(old_profile, auth_state="verified", external_id="previous",
                                   session_scope="shared-default")
            storage.update_profile(matching, auth_state="verified", external_id="user-1",
                                   session_scope="shared-default")
            storage.update_profile(self.profile_id, auth_state="verified", external_id="recorded")
            with patch.object(identity.ADAPTERS["openai_codex"], "inspect", return_value=self.snapshot("user-1")):
                with self.assertRaises(identity.ProviderUnavailable):
                    identity.verify(self.profile_id)
            self.assertEqual(identity._profile(old_profile)["auth_state"], "expired")
            self.assertEqual(identity._profile(matching)["auth_state"], "verified")
            self.assertEqual(identity._profile(self.profile_id)["external_id"], "recorded")

    def test_connected_state_is_not_invalidated_by_unrelated_network_error(self):
        adapter = identity.ADAPTERS["openai_codex"]
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config), \
                patch.object(adapter, "inspect", side_effect=identity.ProviderUnavailable("offline")):
            old = identity.create("openai", "Existing shared")
            storage.update_profile(old, auth_state="verified", external_id="old-id",
                                   session_scope="shared-default")
            with self.assertRaises(identity.ProviderUnavailable):
                identity.verify(self.profile_id)
            self.assertEqual(identity._profile(old)["auth_state"], "verified")

    def test_provider_failure_expires_previously_verified_session(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            storage.update_profile(self.profile_id, external_id="user-1", auth_state="verified")
        with patch.object(identity.ADAPTERS["openai_codex"], "inspect", side_effect=identity.ProviderUnavailable("offline")), \
             patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            with self.assertRaises(identity.ProviderUnavailable): identity.verify(self.profile_id)
            result = next(x for x in storage.list_profiles() if x["public_id"] == self.profile_id)
            self.assertEqual(result["auth_state"], "expired")

    def test_provider_identity_queries_are_limited_to_one_at_a_time(self):
        another_id = self.run_isolated(identity.create, "openai_codex", "Concurrent profile")
        started, release = threading.Event(), threading.Event()
        sample = self.snapshot()
        errors = []

        def inspect():
            started.set()
            if not release.wait(2):
                raise TimeoutError("test did not release provider fixture")
            return sample

        def first_query():
            try:
                identity.verify(self.profile_id)
            except Exception as error:
                errors.append(error)

        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config), \
             patch.object(identity.ADAPTERS["openai_codex"], "inspect", side_effect=inspect):
            worker = threading.Thread(target=first_query)
            worker.start()
            self.assertTrue(started.wait(1))
            with self.assertRaisesRegex(RuntimeError, "consulta de identidad"):
                identity.verify(another_id)
            release.set()
            worker.join(timeout=3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])

    def test_active_profile_persists_and_archiving_retains_audit(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            identity.select(self.profile_id)
            self.assertTrue(next(item for item in storage.list_profiles() if item["public_id"] == self.profile_id)["active"])
            storage.save_budget(self.profile_id, "openai_codex", {"synthetic": True})
            with self.assertRaisesRegex(ValueError, "historial presupuestario"):
                identity.archive(self.profile_id)
            storage.remove_profile(self.profile_id)
            self.assertFalse(any(item["public_id"] == self.profile_id for item in storage.list_profiles()))
            self.assertEqual(storage.recent_budgets(1)[0]["profile_id"], self.profile_id)

    def test_budget_history_filters_profile_before_applying_limit(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            other_id = identity.create("openai_codex", "Other Codex")
            storage.save_budget(self.profile_id, "openai_codex", {"marker": "target-latest"})
            for index in range(120):
                storage.save_budget(other_id, "openai_codex", {"marker": index})
            result = budget.history(self.profile_id, 1)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["payload"]["marker"], "target-latest")

    def test_profiles_cli_reads_the_shared_auth_state_and_active_selection(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            storage.update_profile(self.profile_id, auth_state="verified", external_id="user-1",
                                   identity_label="synthetic@test", last_verified="2026-01-01T00:00:00+00:00")
            identity.select(self.profile_id)
            output = io.StringIO()
            with patch.object(sys, "argv", ["nexus-accounts", "list"]), redirect_stdout(output):
                accounts.main()
        self.assertIn("Estado: verified", output.getvalue())
        self.assertIn("ACTIVA", output.getvalue())
        self.assertIn("synthetic@test", output.getvalue())
        self.assertNotIn("user-1", output.getvalue())
        self.assertNotIn("token", output.getvalue().lower())

    def test_budget_cli_status_uses_snapshot_without_contacting_provider(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            identity.select(self.profile_id)
            output = io.StringIO()
            with patch.object(sys, "argv", ["nexus-budget"]), \
                 patch.object(identity.ADAPTERS["openai_codex"], "inspect") as inspect, \
                 redirect_stdout(output):
                budget.main()
        inspect.assert_not_called()
        self.assertIn("PAUSA PREVENTIVA", output.getvalue())
        self.assertIn("No disponible", output.getvalue())
        self.assertIn("BLOQUEADA", output.getvalue())

    def test_budget_dashboard_preserves_quota_but_pauses_unverified_profile(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            identity.select(self.profile_id)
            payload = {**self.snapshot().quotas, "provider_available": True,
                       "identity_verified": True, "identity_external_id": "user-1"}
            storage.save_budget(self.profile_id, "openai_codex", payload)
            active = identity.status()["active"]
            result = budget.dashboard(active)
        self.assertEqual(result["primary"], 25)
        self.assertEqual(result["mode"], "PAUSA PREVENTIVA")
        self.assertIn("identidad", result["reason"])

    def test_budget_cli_formats_provider_reported_unlimited_credits(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            identity.select(self.profile_id)
            storage.update_profile(self.profile_id, auth_state="verified", external_id="user-1")
            payload = {**self.snapshot().quotas, "provider_available": True,
                       "identity_verified": True, "identity_external_id": "user-1"}
            payload["rateLimits"]["credits"] = {"balance": None, "unlimited": True}
            storage.save_budget(self.profile_id, "openai_codex", payload)
            output = io.StringIO()
            with patch.object(sys, "argv", ["nexus-budget"]), redirect_stdout(output):
                budget.main()
        self.assertIn("Saldo: Sin límite (informado)", output.getvalue())

    def test_legacy_monitor_uses_shared_budget_cli(self):
        with patch.object(sys, "argv", ["codex_monitor"]), \
             patch.object(codex_monitor, "budget_main") as budget_main:
            codex_monitor.main()
            self.assertEqual(sys.argv, ["codex_monitor", "refresh"])
        budget_main.assert_called_once_with()

    def test_codex_adapter_uses_official_read_methods_only(self):
        sample_identity = {"userId": "u", "account": {"type": "chatgpt", "email": "u@example.test", "planType": "plus"}}
        sample_models = {"data": [{"id": "m", "displayName": "M", "hidden": False}]}
        sample_limits = {"ordinaryUsageAllowed": True, "rateLimits": {}}
        with patch("providers.codex.rpc_many", return_value=[sample_identity, sample_models, sample_limits]) as calls:
            result = CodexAdapter().inspect()
        self.assertEqual(result.identity.external_id, "u")
        self.assertEqual(result.models[0]["id"], "m")
        self.assertFalse(result.sessions_isolated)
        self.assertEqual([method for method, _ in calls.call_args.args[0]],
                         ["account/read", "model/list", "account/rateLimits/read"])

    def test_codex_login_reports_missing_cli(self):
        with patch("shutil.which", return_value=None):
            with self.assertRaisesRegex(identity.ProviderUnavailable, "no está instalado"):
                CodexAdapter().start_auth()

    def test_official_login_child_is_cleaned_up_on_shutdown(self):
        from unittest.mock import Mock
        process = Mock()
        process.poll.return_value = None
        with patch.object(codex, "_login_process", process):
            codex._cleanup_login_process()
        process.terminate.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=2)

    def test_budget_denies_missing_identity_stale_snapshot_and_wrong_profile(self):
        now = datetime.now(timezone.utc)
        snapshot = {"profile_id": self.profile_id, "observed_at": now.isoformat(),
                    "payload": {**self.snapshot().quotas, "provider_available": True,
                                "identity_verified": True, "identity_external_id": "user-1"}}
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            denied = budget.authorization(None, snapshot, "short", now=now)
            self.assertFalse(denied["allowed"])
            stale = dict(snapshot, observed_at=(now-timedelta(hours=1)).isoformat())
            fake = {"public_id": self.profile_id, "external_id": "user-1", "auth_state": "verified", "active": True}
            self.assertFalse(budget.authorization(fake, stale, "short", now=now)["allowed"])
            other = dict(snapshot, profile_id="other")
            self.assertFalse(budget.authorization(fake, other, "short", now=now)["allowed"])

    def test_budget_reserve_and_policy_modes(self):
        now = datetime.now(timezone.utc)
        profile = {"public_id": self.profile_id, "external_id": "user-1", "auth_state": "verified", "active": True}
        raw = {**self.snapshot(windows=(95, 20)).quotas, "provider_available": True,
               "identity_verified": True, "identity_external_id": "user-1"}
        snapshot = {"profile_id": self.profile_id, "observed_at": now.isoformat(), "payload": raw}
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            decision = budget.authorization(profile, snapshot, "short", now=now)
            self.assertFalse(decision["allowed"])
            settings.update_budget({"pause_threshold": 99, "reserve_percent": 20})
            raw2 = {**self.snapshot(windows=(85, 30)).quotas, "provider_available": True,
                    "identity_verified": True, "identity_external_id": "user-1"}
            snapshot["payload"] = raw2
            decision = budget.authorization(profile, snapshot, "short", now=now)
            self.assertFalse(decision["allowed"])
            self.assertIn("reserva", decision["reason"])
            settings.update_budget({"reserve_percent": 10})
            self.assertFalse(budget.authorization(profile, snapshot, "background", now=now)["allowed"])
            self.assertTrue(budget.authorization(profile, snapshot, "short", now=now)["allowed"])
            decision = budget.authorization(profile, snapshot, "short", now=now)
            self.assertTrue(decision["preconditions_met"])
            self.assertFalse(decision["execution_authorized"])
            self.assertFalse(decision["provider_execution_enabled"])
            self.assertEqual(budget.authorization(profile, snapshot, "long", now=now)["mode"], "PAUSA PREVENTIVA")

    def test_dashboard_and_policy_share_reserve_and_precondition_state(self):
        with patch.object(storage, "DB", self.db), patch.object(settings, "FILE", self.config):
            identity.select(self.profile_id)
            storage.update_profile(self.profile_id, auth_state="verified", external_id="user-1")
            settings.update_budget({"pause_threshold": 99, "reserve_percent": 20})
            payload = {**self.snapshot(windows=(85, 30)).quotas, "provider_available": True,
                       "identity_verified": True, "identity_external_id": "user-1"}
            storage.save_budget(self.profile_id, "openai_codex", payload)
            profile = identity.status()["active"]
            snapshot = budget.history(self.profile_id, 1)[0]
            policy = budget.authorization(profile, snapshot, "short")
            dashboard = budget.dashboard(profile)
        self.assertFalse(policy["preconditions_met"])
        self.assertFalse(dashboard["preconditions_met"])
        self.assertEqual(dashboard["mode"], policy["mode"])
        self.assertIn("reserva", dashboard["reason"])

    def test_provider_reported_unlimited_credits_are_distinct_from_unknown(self):
        data = {"ordinaryUsageAllowed": True, "rateLimits": {
            "primary": {"usedPercent": 10}, "secondary": {"usedPercent": 15},
            "credits": {"balance": None, "unlimited": True},
            "spendControlReached": False, "rateLimitReachedType": None}}
        result = budget.evaluate(data)
        self.assertEqual(result["mode"], "NORMAL")
        self.assertIsNone(result["balance"])
        self.assertTrue(result["balance_unlimited"])

    def test_models_remain_disabled_even_after_policy_check_and_lease_serializes(self):
        decision = {"allowed": True, "provider_execution_enabled": False, "reason": "verified"}
        with self.assertRaisesRegex(PermissionError, "deshabilitada"):
            with budget.admitted(decision): pass
        with patch.object(budget, "EXECUTION_ENABLED", True):
            with self.assertRaisesRegex(PermissionError, "deshabilitada"):
                with budget.admitted({"allowed": True, "execution_authorized": False}): pass

    def test_settings_thresholds_reserve_and_reject_unsafe_override(self):
        with patch.object(settings, "FILE", self.config):
            settings.initialize()
            updated = settings.update_budget({"warning_threshold": 50, "economic_threshold": 70,
                                              "pause_threshold": 85, "reserve_percent": 20,
                                              "max_age_seconds": 600})
            self.assertEqual(updated["reserve_percent"], 20)
            with self.assertRaises(ValueError):
                settings.update_budget({"automatic_topup": True})


if __name__ == "__main__":
    unittest.main()
