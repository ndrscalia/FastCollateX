"""
Shared primitives for the collation sweep: cell arrangement, subprocess execution,
output hashing. With this refactor now local and cloud sweep can easily access
the same stuff.
"""
import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import NamedTuple


class Cell(NamedTuple):
    """
    One sweep cell: witnesses sharing a (tokens, edit_rate, n_witnesses) grid point.
    """
    tokens: int
    edit_rate: float
    tokens_dir: Path
    rate_dir: Path
    n_dir: Path
    witnesses: list[Path]


def count_cells(dir_path: Path) -> int:
    """
    Count cells in the sweep without materializing them for tqdm
    to give a proxy of the time left. Still not really accurate though
    because tqdm can't obviously account for growth fit.
    """
    tokens_dirs = [t for t in dir_path.glob("tokens_*") if t.is_dir()]
    return sum(
            len([n for n in r.glob("n_*") if n.is_dir()])
            for t in tokens_dirs if t.is_dir()
            for r in t.glob("rate_*") if r.is_dir()
            )


def iter_cells(dir_path: Path):
    """
    Yield cells in deterministic numeric order (tokens, then edit_rate, then n).
    This way the sweep goes from easiest to hardest run.
    """
    tokens_dirs = [t for t in dir_path.glob("tokens_*") if t.is_dir()]
    for tokens_dir in sorted(tokens_dirs, key=lambda i: int(i.name.split("_")[1])): # avoid sorting alphabetically
        rates = [r for r in tokens_dir.glob("rate_*") if r.is_dir()]
        for rate in sorted(rates, key=lambda i: float(i.name.split("_")[1])): # avoid sorting alphabetically
            n_dirs = [n for n in sorted(rate.glob("n_*"), key=lambda i: int(i.name.split("_")[1])) if n.is_dir()] # avoid sorting alphabetically
            for n_dir in n_dirs:
                witnesses = [w for w in sorted(n_dir.glob("*.txt")) if w.is_file()]
                tokens = int(tokens_dir.name.split("_")[1])
                edit_rate = float(rate.name.split("_")[1])
                yield Cell(tokens, edit_rate, tokens_dir, rate, n_dir, witnesses)


def collate_cell(witnesses, jar: Path, java: str, xmx: str = "12g", timeout: int = 5400):
    """
    Invoke CollateX via subprocess and return (elapsed_s, CompletedProcess).
    Raises on failure or timeout.
    """
    start = time.perf_counter()
    result = subprocess.run(
            [
                java, f"-Xmx{xmx}", "-jar", str(jar),
                "-a", "dekker",
                "-f", "json",
                "-o", "-",
                *map(str, witnesses)
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout
            )
    end = time.perf_counter()
    return end - start, result


def canonical_sha(stdout: str) -> str:
    """
    Hash a canonicalized subset of the CollateX JSON output to compare
    alignments across jar variants. This is needed because FastCollatex's
    jar also add `transpositions` to the json output.
    """
    if stdout.strip():
        obj = json.loads(stdout)
        canonical = json.dumps({"witnesses": obj["witnesses"], "table": obj["table"]}, sort_keys=True)
    else:
        canonical = ""
    return hashlib.sha256(canonical.encode()).hexdigest()