import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from core import agent_core, storage


class AgentCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(storage, "DB", Path(self.temp.name) / "nexus.db")
        self.db_patch.start()
        storage.initialize()

    def tearDown(self):
        self.db_patch.stop()
        self.temp.cleanup()

    def test_defaults_are_a_complete_synthetic_team(self):
        agents = agent_core.list_agents()
        self.assertEqual([item["role"] for item in agents], list(agent_core.ROLES))
        self.assertEqual(set(agents[0]), {"id", "name", "role", "instruction"})

    def test_create_and_edit_agents_persist_through_existing_sqlite_state(self):
        created = agent_core.create_agent({"name":"Planner", "role":"proposal",
                                           "instruction":"Divide el objetivo en pasos."})
        updated = agent_core.update_agent(created["id"], {"name":"Planner local",
                                                           "instruction":"Comprueba los requisitos."})
        reloaded = {agent["id"]: agent for agent in agent_core.list_agents()}
        self.assertEqual(updated["role"], "proposal")
        self.assertEqual(reloaded[created["id"]]["name"], "Planner local")
        self.assertEqual(reloaded[created["id"]]["instruction"], "Comprueba los requisitos.")

    def test_invalid_configuration_and_mission_team_are_rejected(self):
        invalid = [
            {"name":"", "role":"proposal", "instruction":"x"},
            {"name":"Other", "role":"provider", "instruction":"x"},
            {"name":"Atlas", "role":"critic", "instruction":"x"},
            {"name":"Other", "role":"proposal", "instruction":"x", "provider":"openai"},
        ]
        for body in invalid:
            with self.subTest(body=body), self.assertRaises(ValueError):
                agent_core.create_agent(body)
        agents = agent_core.list_agents()
        ids = [agent["id"] for agent in agents]
        for body in ({"objective":"x", "agents":ids[:2]},
                     {"objective":"x", "agents":[ids[0],ids[0],ids[2]]},
                     {"objective":"x", "agents":[ids[0],ids[1],"unknown"]},
                     {"objective":"x", "agents":ids, "authorized":True}):
            with self.subTest(body=body), self.assertRaises(ValueError):
                agent_core.prepare_mission(body)

    def test_corrupted_saved_catalog_fails_closed_with_a_validation_error(self):
        storage.update_app_state(agent_core.STATE_KEY, lambda _: 5)
        with self.assertRaisesRegex(ValueError, "configuración guardada"):
            agent_core.list_agents()
        storage.update_app_state(agent_core.STATE_KEY, lambda _: [
            {"id": 42, "name": "X", "role": "proposal", "instruction": "Pasos"},
        ])
        with self.assertRaisesRegex(ValueError, "identificador"):
            agent_core.list_agents()

    def test_concurrent_create_and_edit_preserve_both_writes(self):
        ready = Barrier(2, timeout=3)

        def create():
            ready.wait()
            return agent_core.create_agent({"name": "Planner", "role": "proposal",
                                            "instruction": "Divide el objetivo."})

        def edit():
            ready.wait()
            return agent_core.update_agent("atlas", {"name": "Atlas local",
                                                    "instruction": "Comprueba los pasos."})

        with ThreadPoolExecutor(max_workers=2) as pool:
            created = pool.submit(create)
            edited = pool.submit(edit)
        catalog = {agent["id"]: agent for agent in agent_core.list_agents()}
        self.assertEqual(len(catalog), 4)
        self.assertEqual(catalog[created.result()["id"]], created.result())
        self.assertEqual(catalog["atlas"], edited.result())

    def test_concurrent_duplicate_name_is_rejected_without_losing_data(self):
        ready = Barrier(2, timeout=3)

        def create(name):
            ready.wait()
            try:
                return agent_core.create_agent({"name": name, "role": "critic",
                                                "instruction": "Revisa la propuesta."})
            except ValueError as error:
                return str(error)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(create, ["Revisor", "REVISOR"]))
        self.assertEqual(sum(isinstance(item, dict) for item in results), 1)
        self.assertIn("El nombre o identificador ya está en uso.", results)
        self.assertEqual(len(agent_core.list_agents()), 4)

    def test_mission_team_is_ordered_and_roles_exchange_results(self):
        agents = agent_core.list_agents()
        objective, team = agent_core.prepare_mission({
            "objective":"Preparar un plan de estudio",
            "agents":[agents[2]["id"], agents[0]["id"], agents[1]["id"]],
        })
        self.assertEqual(objective, "Preparar un plan de estudio")
        self.assertEqual([agent.role for agent in team], list(agent_core.ROLES))
        proposal = agent_core.contribution(team[0], objective, "")
        critique = agent_core.contribution(team[1], objective, proposal)
        synthesis = agent_core.contribution(team[2], objective, critique)
        self.assertIn("Propuesta sintética", proposal)
        self.assertIn(proposal, critique)
        self.assertIn("Incertidumbre pendiente", synthesis)


if __name__ == "__main__":
    unittest.main()
