"""
Modal sweep runner. Sends cells out to remote workers.
"""
import csv
import logging
from pathlib import Path

import modal
from tqdm import tqdm

from benchmarks.core import canonical_sha, collate_cell, count_cells, iter_cells


#JAR_LOCAL = Path.home() / "tools" / "fastcollatex-tools-0.0.1.jar"
#JAR_LOCAL = Path.home() / "tools" / "collatex-tools-patched-v2.jar"
JAR_LOCAL = Path.home() / "tools" / "collatex-tools.jar"
JAR_CONTAINER = "/root/jar.jar"
DATA_LOCAL = Path("data/synthetic")
DATA_CONTAINER = "/root/data"

image = (
    modal.Image.from_registry("eclipse-temurin:11-jre-jammy", add_python="3.11")
    .pip_install("tqdm")
    .add_local_file(str(JAR_LOCAL), JAR_CONTAINER, copy=True)
    .add_local_dir(str(DATA_LOCAL), DATA_CONTAINER, copy=True)
    .add_local_python_source("benchmarks")
)

app = modal.App("benchmark-sweep", image=image)


@app.function(cpu=2, memory=98304, timeout=90*60, nonpreemptible=True)
def run_cell(
        tokens_dir_name: str,
        rate_dir_name: str,
        n_dir_name: str,
        tokens: int,
        edit_rate: float,
        xmx: str
        ) -> dict:
    """
    Run one sweep cell on a Modal worker and return timing + stdout, or error info.
    """
    cell_dir = Path(DATA_CONTAINER) / tokens_dir_name / rate_dir_name / n_dir_name
    witnesses = [w for w in sorted(cell_dir.glob("*.txt")) if w.is_file()]
    out = {
        "tokens": tokens,
        "edit_rate": edit_rate,
        "n_witnesses": len(witnesses),
        "tokens_dir_name": tokens_dir_name,
        "rate_dir_name": rate_dir_name,
        "n_dir_name": n_dir_name,
        "elapsed_s": None,
        "sha256": None,
        "stdout": None,
        "error": None,
        "stderr": None,
    }
    try:
        elapsed, result = collate_cell(witnesses, Path(JAR_CONTAINER), "java", xmx=xmx)
    except Exception as e:
        out["error"] = repr(e)
        out["stderr"] = getattr(e, "stderr", "")
        return out

    out["elapsed_s"] = elapsed
    out["sha256"] = canonical_sha(result.stdout)
    out["stdout"] = result.stdout
    if not result.stdout.strip():
        out["stderr"] = result.stderr
    return out


@app.local_entrypoint()
def main(tag: str, dir_path: str = "data/synthetic", xmx: str = "48g") -> None:
    """
    Dispatch the sweep over Modal workers and persist CSV + per-cell JSON locally.
    Results stream back in input order, so the CSV grows the same way as the local runner.
    """
    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=f"results/collation_{tag}.log", level=logging.ERROR)

    main_dir = Path(dir_path)
    total = count_cells(main_dir)

    def _json_path(tokens_dir_name: str, rate_dir_name: str, n_dir_name: str) -> Path:
        return results_dir / "outputs" / tag / tokens_dir_name / rate_dir_name / f"{n_dir_name}.json"

    pending_cells = [c for c in iter_cells(main_dir)
                     if not _json_path(c.tokens_dir.name, c.rate_dir.name, c.n_dir.name).exists()]
    specs = [
        (c.tokens_dir.name, c.rate_dir.name, c.n_dir.name, c.tokens, c.edit_rate, xmx)
        for c in pending_cells
    ]
    already_done = total - len(specs)

    csv_path = Path(f"results/perf_{tag}.csv")
    results = []
    if csv_path.exists():
        with open(csv_path, newline="") as f:
            reader = csv.reader(f)
            next(reader, None)  # skip header
            for row in reader:
                results.append((int(row[0]), float(row[1]), int(row[2]), float(row[3]), row[4]))

    with tqdm(total=total, initial=already_done, desc="Running collation benchmark (modal)") as prog_bar:
        for spec, out in zip(specs, run_cell.starmap(specs, return_exceptions=True)):
            if isinstance(out, Exception):
                logging.error("modal-level failure for %s/%s/%s: %r", spec[0], spec[1], spec[2], out)
                prog_bar.update(1)
                continue
            if out["error"]:
                logging.error("collation failed for %s/%s/%s (stderr: %s) -- %s",
                              out["tokens_dir_name"], out["rate_dir_name"], out["n_dir_name"],
                              out["stderr"], out["error"])
                prog_bar.update(1)
                continue
            if out["stderr"]:
                logging.error("empty output for %s/%s/%s (stderr: %s)",
                              out["tokens_dir_name"], out["rate_dir_name"], out["n_dir_name"],
                              out["stderr"])

            results.append((out["tokens"], out["edit_rate"], out["n_witnesses"], out["elapsed_s"], out["sha256"]))

            json_out_dir = results_dir / "outputs" / tag / out["tokens_dir_name"] / out["rate_dir_name"]
            json_out_dir.mkdir(parents=True, exist_ok=True)
            (json_out_dir / f"{out['n_dir_name']}.json").write_text(out["stdout"])

            with open(csv_path, "w", newline="") as f:
                csv.writer(f).writerows(
                        [
                            ("tokens", "edit_rate", "n_witnesses", "elapsed_s", "sha256"),
                            *results
                        ])
            prog_bar.set_postfix(tokens=out["tokens_dir_name"], rate=out["rate_dir_name"], n=out["n_dir_name"])
            prog_bar.update(1)