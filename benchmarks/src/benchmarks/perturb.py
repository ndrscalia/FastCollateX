"""
This subcommand builds synthetic data using a sweep grid.
For every number of witnesses (`N_WITNESSES`) a different set
for every edit rate (`EDIT_RATES`) is built. The end result is
stored in `data/synthetic` with a subfolder for every edit rate.
Every subfolder also contains the subfolders for every number of witnesses.

Example:

data/synthetic
├─ rate_0.02
│  ├── n_2
│  │   ├── w00.txt
│  │   └── w01.txt
│  └── n_4
│      ├── w00.txt
│      ├── w01.txt
│      ├── w02.txt
│      └── w03.txt
├─ rate_0.05
   ├── n_2
   │   ├── w00.txt
   │   └── w01.txt
   └── n_4
       ├── w00.txt
       ├── w01.txt
       └── w02.txt

On an M3 MacBook a command like the following one takes ~20 mins:

```
uv run bench perturb \
        --file-path ... \
        --seed 42 \
        --max-chars 0
```
"""
import argparse
import re
from tqdm import tqdm
from pathlib import Path

import nlpaug.flow as naf
import nlpaug.augmenter.char as nac
import nlpaug.augmenter.word as naw

import numpy as np

EDIT_RATES = [0.02, 0.05, 0.1]
N_WITNESSES = [2, 4, 8, 16]

def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--file-path", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-chars", type=int, default=500, help="Choose how many chars of the base text to use. If set to `0` the full text will be used.")
    parser.add_argument("--one-shot", action="store_true", help="Builds a single witness.")
    parser.set_defaults(func=run)


def run(args: argparse.Namespace) -> None:
    max_chars = args.max_chars if args.max_chars != 0 else None
    with open(args.file_path, "r") as f:
        text = f.read().replace("\n", " ")
        text = re.sub(r"\s+", " ", text).strip()
        text = text[0:max_chars]

    if args.one_shot:
        np.random.seed(args.seed)

        pipeline = naf.Sequential([
            naw.RandomWordAug(action="swap", aug_p=0.02, aug_max=None),
            naw.RandomWordAug(action="delete", aug_p=0.02, aug_max=None),
            nac.RandomCharAug(action="swap", aug_word_p=0.01, aug_word_max=None, aug_char_max=None),
            nac.RandomCharAug(action="insert", aug_word_p=0.01, aug_word_max=None, aug_char_max=None),
            nac.RandomCharAug(action="delete", aug_word_p=0.01, aug_word_max=None, aug_char_max=None),
            ])

        augmented_text = pipeline.augment(text)

        print(augmented_text)

    else:
        total = sum(N_WITNESSES) * len(EDIT_RATES)
        with tqdm(total=total, desc="Building synthetic data...") as prog_bar:
            for n in N_WITNESSES:
                for j in range(n):
                    for idx, e in enumerate(EDIT_RATES):
                        np.random.seed(args.seed + j * len(EDIT_RATES) + idx) # this ensures per-pair reproducibility
                        pipeline = naf.Sequential([
                            naw.RandomWordAug(action="swap", aug_p=e, aug_max=None),
                            naw.RandomWordAug(action="delete", aug_p=e, aug_max=None),
                            nac.RandomCharAug(action="swap", aug_word_p=e/2),
                            nac.RandomCharAug(action="insert", aug_word_p=e/2),
                            nac.RandomCharAug(action="delete", aug_word_p=e/2),
                            ])

                        augmented_text = pipeline.augment(text)[0]
                        output_dir = Path(f"data/synthetic/rate_{e}/n_{n}")
                        output_dir.mkdir(parents=True, exist_ok=True)
                        (output_dir / f"w{j:02d}.txt").write_text(augmented_text)
                        prog_bar.set_postfix(n=n, rate=e, witness=j)
                        prog_bar.update(1)