#!/usr/bin/env python3
"""Multi-Agent QA Team demo.

Default: run happy path, then flawed-executor scenario; exit 0 only if the
happy path passes AND the Verifier catches the flawed Executor.
Single scenario: --scenario happy (exit 0) / --scenario flawed-executor (exit 1).
"""
import argparse
import sys

from team.pipeline import DEFAULT_GOAL, print_report, run_team


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-Agent QA Team")
    parser.add_argument("--goal", default=DEFAULT_GOAL)
    parser.add_argument("--scenario", choices=["happy", "flawed-executor", "both"], default="both")
    args = parser.parse_args()

    if args.scenario in ("happy", "flawed-executor"):
        report = run_team(args.goal, flawed_executor=args.scenario == "flawed-executor")
        print_report(report)
        return 0 if report["verdict"] == "PASS" else 1

    happy = run_team(args.goal, flawed_executor=False)
    print_report(happy)
    print()
    flawed = run_team(args.goal, flawed_executor=True)
    print_report(flawed)
    caught = flawed["verdict"] == "FAIL" and flawed["mismatches_caught"] >= 1
    print()
    print("Team result:", "PASS — happy path clean, Verifier caught the flawed Executor"
          if happy["verdict"] == "PASS" and caught else "FAIL")
    return 0 if happy["verdict"] == "PASS" and caught else 1


if __name__ == "__main__":
    sys.exit(main())
