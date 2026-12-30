"""Five agents, one job each. Agents pass evidence, never just opinions.

Planner -> TestGenerator -> Executor -> Verifier -> Reporter

The Verifier does not trust the Executor: it re-queries the tools itself and
recomputes what the result should be from the test-case spec. If the Executor
claims a wrong result, the Verifier catches the mismatch.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class AgentResult:
    agent: str
    summary: str
    score: float  # 0.0 - 1.0
    duration_ms: float
    evidence: dict = field(default_factory=dict)


def _timed(agent: str, fn):
    start = time.perf_counter()
    summary, score, evidence = fn()
    return AgentResult(agent, summary, round(score, 3),
                       round((time.perf_counter() - start) * 1000, 2), evidence)


class PlannerAgent:
    """Turns a plain-language goal into an ordered test plan."""

    def run(self, goal: str) -> AgentResult:
        def work():
            plan = [
                "Generate positive and negative event test cases",
                "Publish each event via publish_event tool",
                "Assert stored record fields via query_db",
                "Assert enquiry API response",
                "Independently verify every executor claim",
                "Write evidence report with per-agent scores",
            ]
            return f"Plan with {len(plan)} steps for goal: {goal}", 1.0, {"goal": goal, "plan": plan}
        return _timed("Planner", work)


class TestGeneratorAgent:
    """Generates deterministic test cases with expected outcomes."""

    CASES = [
        {"case_id": "TC1-valid-event", "event": {"event_id": "evt-001", "account": "acc-100",
         "amount": 250, "currency": "INR"}, "expect_stored": True},
        {"case_id": "TC2-valid-usd", "event": {"event_id": "evt-002", "account": "acc-200",
         "amount": 75, "currency": "USD"}, "expect_stored": True},
        {"case_id": "TC3-invalid-currency", "event": {"event_id": "evt-003", "account": "acc-300",
         "amount": 100, "currency": "XXX"}, "expect_stored": False},
    ]

    def run(self, plan: list[str]) -> tuple[AgentResult, list[dict]]:
        cases = [dict(c, event=dict(c["event"])) for c in self.CASES]
        result = _timed("TestGenerator", lambda: (
            f"Generated {len(cases)} cases (2 positive, 1 negative)", 1.0,
            {"cases": [c["case_id"] for c in cases]}))
        return result, cases


class ExecutorAgent:
    """Runs cases through the tools and claims a result per case.

    flawed=True simulates a buggy executor that claims the invalid-currency
    case was stored successfully — the exact mistake the Verifier must catch.
    """

    def __init__(self, tools, flawed: bool = False) -> None:
        self.tools, self.flawed = tools, flawed

    def run(self, cases: list[dict]) -> tuple[AgentResult, list[dict]]:
        def work():
            claims = []
            for case in cases:
                event = case["event"]
                published = self.tools.call("publish_event", event=event)
                record = self.tools.call("query_db", event_id=event["event_id"])
                enquiry = self.tools.call("call_enquiry_api", event_id=event["event_id"])
                stored = record is not None
                claim = {"case_id": case["case_id"], "claimed_stored": stored,
                         "claimed_status": record["status"] if record else None,
                         "claimed_http": enquiry["http_status"],
                         "publish_accepted": published["accepted"]}
                if self.flawed and case["case_id"] == "TC3-invalid-currency":
                    claim.update(claimed_stored=True, claimed_status="PROCESSED", claimed_http=200)
                claims.append(claim)
            return f"Executed {len(claims)} cases, claimed results recorded", 1.0, {"claims": claims}
        result = _timed("Executor", work)
        return result, result.evidence["claims"]


class VerifierAgent:
    """Independently re-checks every executor claim against fresh tool calls."""

    def __init__(self, tools) -> None:
        self.tools = tools

    def run(self, cases: list[dict], claims: list[dict]) -> AgentResult:
        def work():
            checks, mismatches = [], []
            by_id = {c["case_id"]: c for c in cases}
            for claim in claims:
                case = by_id[claim["case_id"]]
                eid = case["event"]["event_id"]
                record = self.tools.call("query_db", event_id=eid)          # fresh query
                enquiry = self.tools.call("call_enquiry_api", event_id=eid)  # fresh call
                truth = {"stored": record is not None,
                         "status": record["status"] if record else None,
                         "http": enquiry["http_status"]}
                expected_ok = truth["stored"] == case["expect_stored"]
                claim_ok = (claim["claimed_stored"] == truth["stored"]
                            and claim["claimed_status"] == truth["status"]
                            and claim["claimed_http"] == truth["http"])
                checks.append({"case_id": claim["case_id"], "truth": truth,
                               "expected_ok": expected_ok, "claim_ok": claim_ok})
                if not claim_ok:
                    mismatches.append({"case_id": claim["case_id"], "claimed": claim, "truth": truth})
            passed = sum(1 for c in checks if c["expected_ok"] and c["claim_ok"])
            score = passed / len(checks) if checks else 0.0
            summary = (f"Verified {len(checks)} claims independently: "
                       f"{passed}/{len(checks)} correct, {len(mismatches)} mismatch(es) caught")
            return summary, score, {"checks": checks, "mismatches": mismatches}
        return _timed("Verifier", work)


class ReporterAgent:
    """Assembles the final evidence report from every agent's result."""

    def run(self, results: list[AgentResult], verdict: str) -> AgentResult:
        def work():
            complete = sum(1 for r in results if r.summary and r.evidence)
            score = complete / len(results) if results else 0.0
            return (f"Evidence report assembled from {complete}/{len(results)} upstream agents, verdict {verdict}",
                    score, {"verdict": verdict, "agents_reported": [r.agent for r in results]})
        return _timed("Reporter", work)
