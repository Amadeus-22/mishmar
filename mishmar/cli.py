"""The mishmar command: load the config, run the suite, apply the one policy,
print one report, exit non-zero on breach. Wiring only — no orchestration,
policy, or formatting logic lives here."""
from __future__ import annotations

import argparse
import sys

from . import report
from .config import load_file
from .model import Severity
from .policy import Policy
from .runner import run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mishmar", description="Orchestrate the DevSecOps suite under one gate.")
    ap.add_argument("-c", "--config", default="mishmar.toml", help="config file (default: mishmar.toml)")
    ap.add_argument("-f", "--format", default="text", choices=["text", "json", "markdown"], help="output format")
    ap.add_argument("--fail-on", help="override the config policy: low|medium|high|critical|none")
    args = ap.parse_args(argv)

    try:
        config = load_file(args.config)
    except (OSError, ValueError) as e:
        print(f"mishmar: {e}", file=sys.stderr)
        return 2

    if args.fail_on is not None:
        config.fail_on = None if args.fail_on.lower() == "none" else Severity.from_name(args.fail_on)

    posture = run(config)
    breaches = Policy(config.fail_on).breaches(posture.findings)
    failed = len(breaches) > 0

    if args.format == "json":
        sys.stdout.write(report.to_json(posture, failed))
    elif args.format == "markdown":
        sys.stdout.write(report.to_markdown(posture, failed))
    else:
        sys.stdout.write(report.to_text(posture, failed))

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
