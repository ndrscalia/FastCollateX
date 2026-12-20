import argparse
import subprocess
import time
import csv
import hashlib
import json
import logging
from pathlib import Path
from tqdm import tqdm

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
    tokens_dirs = [t for t in main_dir.glob("tokens_*") if t.is_dir()]

    total = sum(
            len([n for n in r.glob("n_*") if n.is_dir()])
            for t in tokens_dirs if t.is_dir()
            for r in t.glob("rate_*") if r.is_dir()
            )

    with tqdm(total=total, desc="Running collation benchmark") as prog_bar:
        for tokens_dir in sorted(tokens_dirs, key=lambda i: int(i.name.split("_")[1])): # avoid sorting alphabetically
            rates = [r for r in tokens_dir.glob("rate_*") if r.is_dir()]
            for rate in sorted(rates, key=lambda i: float(i.name.split("_")[1])): # avoid sorting alphabetically
                n_dirs = [n for n in sorted(rate.glob("n_*"), key=lambda i: int(i.name.split("_")[1])) if n.is_dir()] # avoid sorting alphabetically
                for n_dir in n_dirs:
                    witnesses = [w for w in sorted(n_dir.glob("*.txt")) if w.is_file()]
                    start = time.perf_counter()
                    try:
                        result = subprocess.run(
                                [
                                    JAVA, "-Xmx12g", "-jar", str(JAR),
                                    "-a", "dekker",
                                    "-f", "json",
                                    "-o", "-",
                                    *map(str, witnesses)
                                ],
                                check=True,
                                capture_output=True,
                                text=True,
                                timeout=5400
                                )
                    except Exception as e:
                        logging.exception("collation failed for %s (stderr: %s)", n_dir, getattr(e, "stderr", ""))
                        prog_bar.update(1)
                        continue
                    end = time.perf_counter()

                    if not result.stdout.strip():
                        logging.error("empty output for %s (stderr: %s)", n_dir, result.stderr)

                    elapsed = end - start
                    tokens = int(tokens_dir.name.split("_")[1])
                    edit_rate = float(rate.name.split("_")[1])
                    if result.stdout.strip():
                        obj = json.loads(result.stdout)
                        canonical = json.dumps({"witnesses": obj["witnesses"], "table": obj["table"]}, sort_keys=True)
                    else:
                        canonical = ""
                    sha = hashlib.sha256(canonical.encode()).hexdigest()
                    results.append((tokens, edit_rate, len(witnesses), elapsed, sha))
                    json_out_dir = results_dir / "outputs" / args.tag / tokens_dir.name / rate.name
                    json_out_dir.mkdir(parents=True, exist_ok=True)
                    (json_out_dir / f"{n_dir.name}.json").write_text(result.stdout)
                    with open(f"results/perf_{args.tag}.csv", "w", newline="") as f:
                        csv.writer(f).writerows(
                                [
                                    ("tokens", "edit_rate", "n_witnesses", "elapsed_s", "sha256"),
                                    *results
                                ])
                    prog_bar.set_postfix(tokens=tokens_dir.name, rate=rate.name, n=n_dir.name)
                    prog_bar.update(1)