"""Local sweep runner: iterate cells sequentially, log failures, write CSV and JSON sidecars."""
import argparse
import csv
import logging
from pathlib import Path
from tqdm import tqdm

from benchmarks.core import canonical_sha, collate_cell, count_cells, iter_cells

#JAR = Path.home() / "tools" / "collatex-tools.jar"
JAR = Path.home() / "tools" / "collatex-tools-patched-v2.jar"
#JAR = Path.home() / "tools" / "fastcollatex-tools-0.0.1.jar"
JAVA = "/opt/homebrew/opt/openjdk@11/bin/java"

def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dir-path", default="data/synthetic")
    parser.add_argument("--tag", required=True)
    parser.set_defaults(func=run)


def run(args: argparse.Namespace) -> None:
    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=f"results/collation_{args.tag}.log", level=logging.ERROR)

    results = []

    main_dir = Path(args.dir_path)
    total = count_cells(main_dir)

    with tqdm(total=total, desc="Running collation benchmark") as prog_bar:
        for cell in iter_cells(main_dir):
            try:
                elapsed, result = collate_cell(cell.witnesses, JAR, JAVA)
            except Exception as e:
                logging.exception("collation failed for %s (stderr: %s)", cell.n_dir, getattr(e, "stderr", ""))
                prog_bar.update(1)
                continue

            if not result.stdout.strip():
                logging.error("empty output for %s (stderr: %s)", cell.n_dir, result.stderr)

            sha = canonical_sha(result.stdout)
            results.append((cell.tokens, cell.edit_rate, len(cell.witnesses), elapsed, sha))
            json_out_dir = results_dir / "outputs" / args.tag / cell.tokens_dir.name / cell.rate_dir.name
            json_out_dir.mkdir(parents=True, exist_ok=True)
            (json_out_dir / f"{cell.n_dir.name}.json").write_text(result.stdout)
            with open(f"results/perf_{args.tag}.csv", "w", newline="") as f:
                csv.writer(f).writerows(
                        [
                            ("tokens", "edit_rate", "n_witnesses", "elapsed_s", "sha256"),
                            *results
                        ])
            prog_bar.set_postfix(tokens=cell.tokens_dir.name, rate=cell.rate_dir.name, n=cell.n_dir.name)
            prog_bar.update(1)