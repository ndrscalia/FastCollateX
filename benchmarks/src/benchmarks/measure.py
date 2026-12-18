import argparse
import subprocess
import time
import csv
from pathlib import Path

JAR = Path.home() / "tools" / "collatex-tools-patched-v2.jar"
JAVA = "/opt/homebrew/opt/openjdk@11/bin/java"

def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dir-path", default="data/synthetic")
    parser.set_defaults(func=run)


def run(args: argparse.Namespace) -> None:
    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)

    results = []

    main_dir = Path(args.dir_path)
    tokens_dirs = [t for t in main_dir.glob("tokens_*")]

    for tokens_dir in sorted(tokens_dirs):
        rates = [r for r in tokens_dir.glob("rate_*") if r.is_dir()]
        for rate in sorted(rates):
            n_dirs = [n for n in sorted(rate.glob("n_*")) if n.is_dir()]
            for n_dir in n_dirs:
                witnesses = [w for w in sorted(n_dir.glob("*.txt")) if w.is_file()]
                start = time.perf_counter()
                subprocess.run(
                        [
                            JAVA, "-Xmx12g", "-jar", str(JAR),
                            "-a", "dekker",
                            "-f", "json",
                            "-o", "-",
                            *map(str, witnesses)
                        ],
                        check=True,
                        capture_output=True,
                        text=True
                        )
                end = time.perf_counter()
                elapsed = end - start
                tokens = int(tokens_dir.name.split("_")[1])
                edit_rate = int(rate.name.split("_")[1])
                results.append((tokens, edit_rate, len(witnesses), elapsed))
                with open("results/perf.csv", "w", newline="") as f:
                    csv.writer(f).writerows(
                            [
                                ("tokens", "edit_rate", "n_witnesses", "elapsed_s"),
                                *results
                            ])