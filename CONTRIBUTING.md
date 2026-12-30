# Contributing

Thanks for looking. This is a small, readable portfolio project — clarity
beats cleverness.

- Run the demo: `python3 main.py`
- Run tests: `python3 -m unittest discover -s tests -v`
- Keep it stdlib-only and deterministic; no API keys, no network calls.
- New agents must pass evidence (summary, score, evidence dict), and any
  claim an agent makes should be independently verifiable by another agent.
- Generic data only — no company, customer or internal system details.
