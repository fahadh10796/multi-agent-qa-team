# Multi-Agent QA Team

[![CI](https://github.com/fahadh10796/multi-agent-qa-team/actions/workflows/ci.yml/badge.svg)](https://github.com/fahadh10796/multi-agent-qa-team/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**One agent tests. Five agents verify.** A multi-agent QA pipeline —
Planner → Test Generator → Executor → Verifier → Reporter — where the
Verifier independently re-checks every claim the Executor makes, so a wrong
result gets caught instead of reported as PASS.

**No API key, no broker, no database, no third-party packages** — Python 3.10+
standard library only, MCP-shaped mock tools, deterministic demo. One command
runs it.

## Results (verified run, 2026-12-30)

| Check | Command | Result |
|---|---|---|
| Full demo (happy + flawed) | `python3 main.py` | **PASS** — happy clean, Verifier catches flawed Executor, exit `0` |
| Happy path | `python3 main.py --scenario happy` | **PASS** — 5 agents, all scores 1.00, Verifier 3/3 claims correct, exit `0` |
| Flawed Executor | `python3 main.py --scenario flawed-executor` | **FAIL by design** — Verifier score 0.67, **1 mismatch caught**, exit `1` |
| Unit tests | `python3 -m unittest discover -s tests` | **10 tests, OK** |

![Terminal demo — sample run with mock tools](docs/demo.svg)

*Sample run captured from `python3 main.py` (mock tools, generic data). A
static evidence page is in [`docs/index.html`](docs/index.html)
(GitHub Pages-ready).*

## Quickstart

```bash
python3 main.py
```

That is the whole setup. Optional variants:

```bash
python3 main.py --scenario happy             # clean run only
python3 main.py --scenario flawed-executor   # Executor lies, Verifier catches it
python3 main.py --goal "verify balance adjustment events are processed end to end"
python3 -m unittest discover -s tests -v     # 10 tests
```

> Suggested GitHub topics: `multi-agent` `agentic-ai` `mcp` `ai-testing`
> `test-automation` `python` `sdet` `qa-automation`

## Architecture

```mermaid
flowchart LR
    Goal["Test goal"] --> Planner["1 Planner<br/>goal → plan"]
    Planner --> Generator["2 TestGenerator<br/>3 cases + expectations"]
    Generator --> Executor["3 Executor<br/>runs cases, claims results"]
    Executor --> Tools["MCP-shaped tools<br/>publish_event · query_db · enquiry API"]
    Executor --> Verifier["4 Verifier<br/>re-queries tools, checks claims"]
    Tools --> Verifier
    Verifier --> Reporter["5 Reporter<br/>evidence JSON + MD, per-agent scores"]
```

## The five agents

| Agent | One job | Evidence it passes on |
|---|---|---|
| Planner | Goal → ordered plan | 6-step plan |
| TestGenerator | Cases with expected outcomes | 2 positive + 1 negative case |
| Executor | Run cases via tools, claim results | Per-case claims |
| Verifier | Re-query tools, compare claims vs truth | Checks + mismatches caught |
| Reporter | Assemble evidence report | Per-agent score + timing, verdict |

## Features

- **Agents check each other** — the Verifier never reads the Executor's
  homework as truth; it makes fresh tool calls and recomputes expectations.
- **Flawed-executor scenario included** — a deliberately wrong claim
  (invalid-currency event "stored successfully") is caught as 1 mismatch.
- **Per-agent score + timing** in `output/report.json` and `output/report.md`.
- **MCP-shaped tool registry** — `publish_event` (mock Kafka), `query_db`,
  `call_enquiry_api`, each advertising name/description/input schema.
- **CI-friendly exit codes** — `0` PASS, `1` FAIL.

## WHAT

Given a goal like *"verify balance adjustment events are processed end to
end"*, five small agents divide the QA work and verify each other, producing
an evidence report a human can audit line by line.

## WHY

A single AI test agent grading its own output is a single point of failure:
if it hallucinates a PASS, nothing downstream knows. Splitting planning,
generation, execution, verification and reporting — with the Verifier
independent of the Executor — is how multi-agent QA earns trust. This is the
natural next step after my
[agentic-ai-test-agent](https://github.com/fahadh10796/agentic-ai-test-agent)
(one agent) and
[agent-eval-suite](https://github.com/fahadh10796/agent-eval-suite)
(scoring agents).

## HOW

Each agent is a small readable class in [`team/agents.py`](team/agents.py);
[`team/pipeline.py`](team/pipeline.py) orchestrates them and writes the
report; [`team/tools.py`](team/tools.py) holds the mock system and tool
registry. Deterministic, stdlib-only, no LLM call — the agent *contracts*
(evidence in, evidence out, independent verification) are the point, and a
real LLM can be dropped into any single agent later without changing the rest.

## What this proves

- Multi-agent design with separation of duties, not five prompts in a trench coat.
- Independent verification as a first-class step — claims vs fresh evidence.
- Event-driven testing: publish → store → enquiry, positive and negative cases.
- Evidence-first reporting with per-agent scores, ready for CI gating.

## Design decisions

- **Verifier re-queries instead of re-reading** — shared state would let one
  bug validate itself.
- **Deterministic mock tools** — the demo must run anywhere, every time,
  with the same verdict; flaky demos teach nothing.
- **Scores per agent, not one team score** — when quality drops, you know
  which agent dropped it.
- **Small classes, no framework** — every line explainable in an interview.

## What I learned

The hard part of multi-agent systems is not adding agents — it is defining
what evidence each agent must produce so the next one can distrust it
productively. One agent tests; verification is a team sport.

## Honest caveats

- Mock tools and rule-based agents: no real LLM, Kafka broker or database yet.
- Three test cases; the structure scales, the dataset is a demo.
- Timing numbers are local and tiny; they show shape, not performance claims.

## Roadmap

- [ ] Real MCP server transport for the tool registry
- [ ] LLM-backed Planner/TestGenerator behind the same evidence contracts
- [ ] Kafka harness integration for real broker mode
- [ ] Eval-suite scoring of each agent over a golden dataset

## License

MIT — see [LICENSE](LICENSE).
