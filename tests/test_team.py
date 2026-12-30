import json
import tempfile
import unittest
from pathlib import Path

from team.agents import (ExecutorAgent, PlannerAgent, TestGeneratorAgent,
                         VerifierAgent)
from team.pipeline import run_team
from team.tools import ToolRegistry


class TestAgents(unittest.TestCase):
    def test_planner_produces_plan(self):
        result = PlannerAgent().run("verify events")
        self.assertEqual(result.score, 1.0)
        self.assertGreaterEqual(len(result.evidence["plan"]), 5)

    def test_generator_cases_have_expectations(self):
        _, cases = TestGeneratorAgent().run([])
        self.assertEqual(len(cases), 3)
        self.assertEqual([c["expect_stored"] for c in cases], [True, True, False])

    def test_executor_claims_match_truth_when_honest(self):
        tools = ToolRegistry()
        _, cases = TestGeneratorAgent().run([])
        _, claims = ExecutorAgent(tools).run(cases)
        self.assertEqual([c["claimed_stored"] for c in claims], [True, True, False])

    def test_verifier_passes_honest_executor(self):
        tools = ToolRegistry()
        _, cases = TestGeneratorAgent().run([])
        _, claims = ExecutorAgent(tools).run(cases)
        verdict = VerifierAgent(tools).run(cases, claims)
        self.assertEqual(verdict.score, 1.0)
        self.assertEqual(verdict.evidence["mismatches"], [])

    def test_verifier_catches_flawed_executor(self):
        tools = ToolRegistry()
        _, cases = TestGeneratorAgent().run([])
        _, claims = ExecutorAgent(tools, flawed=True).run(cases)
        verdict = VerifierAgent(tools).run(cases, claims)
        self.assertLess(verdict.score, 1.0)
        self.assertEqual(len(verdict.evidence["mismatches"]), 1)
        mismatch = verdict.evidence["mismatches"][0]
        self.assertEqual(mismatch["case_id"], "TC3-invalid-currency")
        self.assertTrue(mismatch["claimed"]["claimed_stored"])
        self.assertFalse(mismatch["truth"]["stored"])

    def test_tools_are_mcp_shaped(self):
        tools = ToolRegistry().list_tools()
        self.assertEqual({t["name"] for t in tools},
                         {"publish_event", "query_db", "call_enquiry_api"})
        for tool in tools:
            self.assertIn("input_schema", tool)


class TestPipeline(unittest.TestCase):
    def run_in_tmp(self, flawed=False):
        tmp = tempfile.mkdtemp()
        return run_team(flawed_executor=flawed, output_dir=tmp), Path(tmp)

    def test_happy_path_passes_with_five_agents(self):
        report, _ = self.run_in_tmp()
        self.assertEqual(report["verdict"], "PASS")
        self.assertEqual([a["agent"] for a in report["agents"]],
                         ["Planner", "TestGenerator", "Executor", "Verifier", "Reporter"])
        self.assertTrue(all(a["score"] == 1.0 for a in report["agents"]))

    def test_flawed_executor_fails_verdict(self):
        report, _ = self.run_in_tmp(flawed=True)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertEqual(report["mismatches_caught"], 1)

    def test_report_files_written_with_scores_and_timing(self):
        _, out = self.run_in_tmp()
        data = json.loads((out / "report.json").read_text())
        self.assertTrue(all("duration_ms" in a and "score" in a for a in data["agents"]))
        self.assertIn("Verifier", (out / "report.md").read_text())

    def test_deterministic_verdicts(self):
        self.assertEqual(self.run_in_tmp()[0]["verdict"], self.run_in_tmp()[0]["verdict"])


if __name__ == "__main__":
    unittest.main()
