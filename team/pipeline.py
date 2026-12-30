"""Orchestrates the five agents and writes the evidence report."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .agents import (ExecutorAgent, PlannerAgent, ReporterAgent,
                     TestGeneratorAgent, VerifierAgent)
from .tools import ToolRegistry

DEFAULT_GOAL = "verify balance adjustment events are processed end to end"


def run_team(goal: str = DEFAULT_GOAL, flawed_executor: bool = False,
             output_dir: str | Path = "output") -> dict:
    tools = ToolRegistry()
    results = []

    planner = PlannerAgent().run(goal)
    results.append(planner)

    generator, cases = TestGeneratorAgent().run(planner.evidence["plan"])
    results.append(generator)

    executor, claims = ExecutorAgent(tools, flawed=flawed_executor).run(cases)
    results.append(executor)

    verifier = VerifierAgent(tools).run(cases, claims)
    results.append(verifier)

    mismatches = verifier.evidence["mismatches"]
    verdict = "PASS" if verifier.score == 1.0 and not mismatches else "FAIL"

    reporter = ReporterAgent().run(results, verdict)
    results.append(reporter)

    report = {
        "goal": goal,
        "scenario": "flawed-executor" if flawed_executor else "happy",
        "verdict": verdict,
        "mismatches_caught": len(mismatches),
        "agents": [asdict(r) for r in results],
        "tool_calls": len(tools.calls),
    }
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "report.md").write_text(render_markdown(report))
    return report


def render_markdown(report: dict) -> str:
    lines = [f"# Multi-Agent QA Team — evidence report", "",
             f"- Goal: {report['goal']}",
             f"- Scenario: {report['scenario']}",
             f"- Verdict: **{report['verdict']}**",
             f"- Executor mismatches caught by Verifier: {report['mismatches_caught']}",
             f"- Tool calls: {report['tool_calls']}", "",
             "| Agent | Score | Time (ms) | Summary |", "|---|---|---|---|"]
    for a in report["agents"]:
        lines.append(f"| {a['agent']} | {a['score']:.2f} | {a['duration_ms']} | {a['summary']} |")
    return "\n".join(lines) + "\n"


def print_report(report: dict) -> None:
    print(f"Goal: {report['goal']}  (scenario: {report['scenario']})")
    for a in report["agents"]:
        print(f"[{a['agent']:<13}] score {a['score']:.2f}  {a['duration_ms']:>6} ms  {a['summary']}")
    print(f"Verdict: {report['verdict']}  | mismatches caught: {report['mismatches_caught']} "
          f"| tool calls: {report['tool_calls']}")
    print("Evidence: output/report.json + output/report.md")
