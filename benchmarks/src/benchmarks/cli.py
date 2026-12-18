import argparse
from collections.abc import Callable

from benchmarks import measure, perturb


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="bench",
        description="Run performance benchmarks for FastCollateX.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    perturb.register(subparsers.add_parser("perturb", help="Generate synthetic witnesses from a base text."))
    measure.register(subparsers.add_parser("measure", help="Run collation and record wall-clock time."))

    args = parser.parse_args()
    handler: Callable[[argparse.Namespace], None] = args.func
    handler(args)