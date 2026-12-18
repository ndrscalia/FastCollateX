import argparse
import subprocess
import time
from pathlib import Path

JAR = Path.home() / "tools" / "collatex-tools-patched-v2.jar"
JAVA = "/opt/homebrew/opt/openjdk@11/bin/java"

def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dir-path", default="data/synthetic")
    parser.set_defaults(func=run)


def run(args: argparse.Namespace) -> None:
    results = []

    main_dir = Path(args.dir_path)
    rates = [r for r in main_dir.iterdir() if r.is_dir()]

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
            results.append((rate.name, n_dir.name, len(witnesses), elapsed))
            print(f"{rate.name}, {n_dir.name}, n={len(witnesses)}, {elapsed:.2f}s")