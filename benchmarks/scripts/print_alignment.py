import os
import json
from rich.console import Console
from rich.table import Table

with open("/Users/andreascalia/code/FastCollatex/benchmarks/results/outputs/fastcollatex/tokens_10000/rate_0.02/n_8.json") as f:
    alignment = json.load(f)

def cell_text(cell):
    # each cell is a list of tokens; CollateX writes back input token objects
    return " ".join((tok["t"] if isinstance(tok, dict) else tok).strip() for tok in cell) or "–"

table = Table(header_style="bold", show_lines=True)
for sigil in alignment["witnesses"]:
    table.add_column(sigil)

for segment in alignment["table"]:
    cells = [cell_text(c) for c in segment]
    table.add_row(*cells, style="yellow" if len(set(cells)) > 1 else None)  # highlight variants

os.environ["LESS"] = "-RS"
console = Console()
with console.pager(styles=True):
    console.print(table)