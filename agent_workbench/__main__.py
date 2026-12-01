import argparse
import json
import os
import sys

from .app import create_model, run_agent
from .runtime import AgentError, Message


def main() -> None:
    parser = argparse.ArgumentParser(description="VulnSeek (烛微) · Run a tool-using agent.")
    parser.add_argument("prompt")
    parser.add_argument("--demo", action="store_true", help="Count words offline.")
    parser.add_argument("--trace", action="store_true", help="Write run events to stderr.")
    args = parser.parse_args()
    try:
        model = create_model(demo=args.demo, env=os.environ)
    except ValueError as error:
        parser.error(str(error))
    try:
        print(run_agent(args.prompt, model, on_event=write_event if args.trace else None))
    except AgentError as error:
        parser.exit(1, f"Agent error: {error}\n")


def write_event(event: Message) -> None:
    print(json.dumps(event, ensure_ascii=False), file=sys.stderr)


if __name__ == "__main__":
    main()
