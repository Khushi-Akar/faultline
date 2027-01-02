import argparse
import sys

from injector import changes, truth
from injector.failures import FAILURES
from injector.reset import reset


def main():
    parser = argparse.ArgumentParser(prog="injector")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inject").add_argument("failure", choices=FAILURES)
    commands.add_parser("reset")
    commands.add_parser("status")
    args = parser.parse_args()

    truth.init()
    if args.command == "status":
        print(truth.active() or "no active failure")
    elif args.command == "reset":
        reset()
        print("system reset and healthy")
    else:
        if truth.active():
            sys.exit("a failure is already active; run reset first")
        function, service, category = FAILURES[args.failure]
        changes.add_distractors()
        function()
        run_id = truth.start(args.failure, service, category)
        print(f"run {run_id}: injected {args.failure}")


if __name__ == "__main__":
    main()
