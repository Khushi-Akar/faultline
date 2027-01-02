import argparse
import sys

from injector import changes, truth
from injector.failures import FAILURES
from injector.reset import reset


def inject(name):
    if truth.active():
        raise RuntimeError("a failure is already active; run reset first")
    function, service, category = FAILURES[name]
    changes.add_distractors()
    function()
    return truth.start(name, service, category)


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
        try:
            run_id = inject(args.failure)
        except RuntimeError as error:
            sys.exit(str(error))
        print(f"run {run_id}: injected {args.failure}")


if __name__ == "__main__":
    main()
