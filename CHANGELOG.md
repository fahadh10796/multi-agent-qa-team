# Changelog

## v0.1.0 — 2026-12-30

- Five-agent QA pipeline: Planner, TestGenerator, Executor, Verifier, Reporter.
- MCP-shaped mock tools: publish_event, query_db, call_enquiry_api.
- Happy-path demo (all agents score 1.00, Verifier 3/3 claims correct).
- Flawed-executor scenario: Verifier catches 1 wrong claim, verdict FAIL.
- Per-agent score + timing evidence report (JSON + Markdown).
- 10 unit tests, CI on Python 3.10 + 3.12, GitHub Pages evidence page.
