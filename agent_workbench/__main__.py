import argparse
import json
import os
import sys

from .app import create_model, run_agent
from .runtime import AgentError, Message
from .web import serve


def main() -> None:
    parser = argparse.ArgumentParser(description="VulnSeek (烛微) · Run a tool-using agent.")
    parser.add_argument("prompt", nargs="?")
    parser.add_argument("--serve", action="store_true", help="Start the local run dashboard.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--database", default="vulnseek.db")
    parser.add_argument("--demo", action="store_true", help="Count words offline.")
    parser.add_argument("--trace", action="store_true", help="Write run events to stderr.")
    args = parser.parse_args()
    if args.serve:
        try:
            serve(args.host, args.port, args.demo, args.database)
        except ValueError as error:
            parser.error(str(error))
        return
    if not args.prompt:
        parser.error("prompt is required unless --serve is used")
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
