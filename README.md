# FastCollateX
<picture>
    <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results/figures/banner-dark.png">
    <img alt="FastCollateX banner" src="benchmarks/results/figures/banner-light.png">
</picture>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25524173.svg)](https://doi.org/10.5281/zenodo.25524173)

> [!NOTE]
> **FORK** – **FastCollateX** is a community fork of [CollateX](https://github.com/interedition/collatex) 1.7.1 with performance and json-output changes. It is **NOT** an official CollateX release. For the canonical project, refer to `interedition/collatex`. Original README below.

> [!WARNING]
> Python-port and docs are **NOT** maintained here. Please refer to the original.

- [FastCollateX](#fastcollatex)
- [Changes](#changes)
- [Benchmarking CollateX vs FastCollateX](#benchmarking-collatex-vs-fastcollatex)
    - [Results](#results)
    - [Methodology](#methodology)
    - [Synthetic data](#synthetic-data)
    - [A couple notes on memory pressure](#a-couple-notes-on-memory-pressure)
    - [Reproduce the benchmark](#reproduce-the-benchmark)
        - [Collation](#collation)
        - [Data synthesis](#data-synthesis)
        - [Check alignments](#check-alignments)
- [Citation](#citation)
- [Original README.md](#original-readme-md)

# Changes
- performance: `TokenIndexToMatches.java` now skips duplicate combinations before island construction. To achieve this, a packed-long hash set has been used. This file was translated from Kotlin to Java with the help of Claude Opus 5.5.
- performance: `IslandCollection.java` now builds a new list instead of calling `Iterator.remove()`, avoiding O(n^2) shifts.
- performance: `IslandConflictResolver.java` now indexes islands by row and column. This way quadratic pair comparison is avoided and only candidates sharing one axis are checked.
- feature: Transposition export is added to json output (`TranspositionExport.java` was added and wired in in `JsonProcessor.java`).

# Benchmarking CollateX vs FastCollateX
This document briefly presents the results and explains how the benchmarking harness was designed and how to run the tests yourself if you want to.

## Results
FastCollateX finished – under the time constraint, see [Methodology](#methodology) – 52 out of the 54 tests, while CollateX only finished 41.

Leaving aside the trivial cases (i.e. 1000 tokens) where the timing is well within JVM overhead and noise, FastCollateX consistently outperforms original CollateX: it runs faster and with bigger inputs. The performance speedup is represented in this heatmap.

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results/figures/speedup_heatmap-dark.png">
    <img alt="Performance speedup" src="benchmarks/results/figures/speedup_heatmap-light.png">
</picture>

At 20000 tokens, 2 witnesses, 0.05 edit rate, FastCollateX runs ~41x faster. The gold-bordered cells are a generous guess about CollateX, but since its growth fit seems to hit quartic complexity the speedup is probably again between 30x and 40x at least. At this scale, CollateX simply can't run. Having a glance at how time scales with input size shows this quite clearly.

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results/figures/scaling_curves-dark.png">
    <img alt="Performance speedup" src="benchmarks/results/figures/scaling_curves-light.png">
</picture>

Speedup consistency can also be seen through a head-to-head scatter plot.

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results/figures/head_to_head_scatter-dark.png">
    <img alt="Performance speedup" src="benchmarks/results/figures/head_to_head_scatter-light.png">
</picture>

Finally, this grid shows how FastCollateX outperforms CollateX, going faster and bigger.

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results/figures/paired_growth_grid-dark.png">
    <img alt="Performance speedup" src="benchmarks/results/figures/paired_growth_grid-light.png">
</picture>

Automatic textual collation is not solved yet in practical terms. To manage bigger inputs you will still need to chunk your texts and it should still be tested how scaling even more on the number of witnesses is feasible. To this purpose, [passim](https://github.com/dasmiq/passim) and `BLAST` could be used to find better suited chunking anchor points[^1]. Yet, the spectrum of what is feasible is greatly enlarged by FastCollateX.

Credits should still go though to the original creators, whose amazing work enforced philologists with an invaluable tool. The author of this fork sits on their shoulders, just contributing with simple performance fixes.

I chose to fork the original repository because it does not seem to be still maintained. I would still gladly turn this into a pull request if the developers of CollateX are still active.

## Methodology
CollateX vs. FastCollateX performance difference was measured quite straightforwardly. Both versions were given a set of progressively harder datasets to collate and their timing was measured. A 90 minutes timeout constraint was enforced on both sweep runs to ensure feasibility. This means that the failed processes are not in absolute terms computationally impossible. This very same benchmark can be used with a different timeout simply bumping up the relevant parameter in `benchmarks/src//benchmarks/measure_modal.py` or `benchmarks/src/benchmarks/measure.py`, depending on which script you choose to run.

The numbers reported in `benchmarks/results/final_results.csv` are the one-shot values. Due to the limited funding available, it was not possible to repeat the process more than a few times – most of which went in debugging – and therefore no mean or median are reported. On the higher level of computational complexity though, the numbers are way above random noise.

To further ensure that no regression occurred, the json output was canonized and the content's hash was taken. No hash diverged between CollateX and FastCollateX[^2].

## Synthetic data
As far as I know, there is no collation benchmark dataset readily available for the scale I wanted to test here. For this reason, I built a synthetic dataset using _Pride and Prejudice_ by Jane Austin as a base text.

The dataset was built trying to mimic the kind of variance usually seen in manuscript traditions. To this purpose, the [nlpaug](https://github.com/makcedward/nlpaug) python package was used and the perturbations fall into 4 categories:
*   word swap;
*   word delete;
*   word substitution;
*   char substitution.

The grid used to build the data took three variables into account:
*   number of tokens;
*   edit rate[^3];
*   number of witnesses.

The data can be found under `data/synthetic`. The subdirectories are self explanatory, but the following table summarize the different levels of the benchmark.

| Tokens |     Edit rates    |   Witnesses   |
|:------:|:-----------------:|:-------------:|
|  1000  | {0.05, 0.1, 0.17} | {2, 4, 8, 16} |
|  5000  | {0.05, 0.1, 0.17} | {2, 4, 8, 16} |
|  10000 | {0.05, 0.1, 0.17} | {2, 4, 8, 16} |
|  20000 | {0.05, 0.1, 0.17} | {2, 4, 8, 16} |
|  70000 | {0.05, 0.1, 0.17} |     {2, 4}    |

The 70k dataset was restricted to 2 and 4 witnesses, because it was clearly not feasible under the 90 minutes constraint nor for CollateX nor for FastCollateX.

## A couple notes on memory pressure
At first, the benchmark ran on my machine (A M3 MacBook Pro, 18GB), but the measurements ended up being meaningless on the harder datasets because of memory pressure. While capable, such a machine is not enough to stress test Dekker's algorithm. After the trivial cases (i.e. 1000, 5000 tokens), MacOS's unified memory lets the SSD kick in, and time is only measuring I/O instead of actual computation. Even running the JVM with `-Xmx12g`, this issue could not be solved[^4]. To run the benchmark being aware of the pressure on your machine, run it in parallel with `benchmarks/scripts/monitor.py`. This will log swap I/O activity to `benchmarks/results/memory_watch.log`.

For this reason, I resorted to sending the benchmark function to a remote worker through [Modal](https://modal.com). The remote worker requested was the same for both CollateX and FastCollateX: 98GB of memory, with at least two cpu cores[^5].

## Reproduce the benchmark
### Collation
You can run the benchmark yourself both locally and through Modal.

Move to the `benchmarks` subdirectory and launch the commands with `uv` (or with `pip` and an explicit venv if you prefer).

For Modal:
```bash
uv run modal run src/benchmarks/measure_modal.py \
    --tag my_bench \
    --dir-path data/synthetic \
    --xmx 48g
```
> [!WARNING]
> `@app.function()` in `measure_modal.py` has `nonpreemptible` set to `True`. This will ensure Modal will never stop your execution, but they will bill 3x both cpu and memory. If you don't wish this behavior, just set it to `False` before running the command.

Locally:
```bash
uv run bench measure --tag my_bench \
    --dir-path data/synthetic
```
> [!WARNING]
> If you run locally, remember to run `monitor.py`. Refer back to the section on memory pressure.

In both local and Modal command, the argument passed as `--tag` will determine the names of the subdirectories stored under `benchmarks/results`.

In both `measure.py` (local) and `measure_modal.py` the jar path has to be specified as well as the Java path. Placeholders can be found at the top of both scripts.

### Data synthesis
You can build your own data also just running

```bash
uv run bench perturb --file-path TXT_FILE_PATH \
    --tokens-count TOKENS_COUNT [TOKENS_COUNT ...] \
    --edit-rates EDIT_RATES [EDIT_RATES ...] \
    --n-witnesses N_WITNESSES [N_WITNESSES ...]
```
If multiple values are passes to `--tokens-count` etc., the subcommand will build the full grid into `data/synthetic` and relevant subdirectories. Refer to the top comment in `benchmarks/src/benchmarks/perturb.py` for a tree example.

### Check alignments
You can print the alignments in the terminal using `benchmarks/scripts/print_alignment.py`. Open the script and change the target to print a specific collation.

# Citation
If you use this software in academic work, please cite the following references. This fork license (which is the same of the original software) does not require you to, but it would still be very much appreciated.

```bibtex
@software{dekker_collatex,
  author  = {Dekker, Ronald Haentjens and Middell, Gregor and {The Interedition Developers}},
  title   = {{CollateX}},
  version = {1.7.1},
  url     = {https://github.com/interedition/collatex},
}
```

```bibtex
@article{dekker_computer_supported_2015,
  author  = {Dekker, Ronald Haentjens and van Hulle, Dirk and Middell, Gregor and Neyt, Vincent and van Zundert, Joris},
  title   = {Computer-supported collation of modern manuscripts: {CollateX} and the {Beckett} {Digital} {Manuscript} {Project}},
  journal = {Digital Scholarship in the Humanities},
  volume  = {30},
  number  = {3},
  pages   = {452--470},
  year    = {2015},
  doi     = {10.1093/llc/fqu007},
}
```

```bibtex
@software{scalia_fastcollatex_2026,
  author  = {Scalia, Andrea},
  title   = {{FastCollateX}: a performance-focused fork of {CollateX}},
  version = {0.0.1},
  year    = {2026},
  month   = dec,
  doi     = {10.5281/zenodo.25524173},
  url     = {https://github.com/ndrscalia/FastCollateX},
}
```

# Original README.md
[CollateX](http://collatex.net/) is a software to

 1. read **multiple (≥ 2) versions of a text**, splitting each version into parts (tokens) to be compared,
 1. **identify similarities of and differences between the versions** (including moved/transposed segments) by aligning tokens, and
 1. output the alignment results in a **variety of formats for further processing**, for instance
 1. to support **the production of a critical apparatus** or the stemmatical analysis of a text's genesis.

It resembles software used to compute differences between files (e.g. [diff](http://en.wikipedia.org/wiki/Diff)) or tools for [sequence alignment](http://en.wikipedia.org/wiki/Sequence_alignment) which are commonly used in Bioinformatics. While CollateX shares some of the techniques and algorithms with those tools, it mainly aims for a flexible and configurable approach to the problem of finding similarities and differences in texts, sometimes trading computational soundness or complexity for the user's ability to influence results.

As such it is primarily designed for use cases in disciplines like [Philology](http://en.wikipedia.org/wiki/Philology) or – more specifically – the field of [Textual Criticism](http://en.wikipedia.org/wiki/Textual_criticism) where the assessment of findings is based on interpretation and therefore can be supported by computational means but is not necessarily computable.

Please go to <http://collatex.net/> for further information.

[^1]:   I am grateful to Gleb Schmidt and Jan Maliszewski for suggesting these options.
[^2]:   The output is stored under `benchmarks/results/outputs`.
[^3]:   These rates should not be taken at face value, because in the pipeline they are further modified. The same edit rate on word-level perturbations would be catastrophic on char-level perturbations. For the actual implementation, have a look at `perturb.py`.
[^4]:   The synthetic dataset is, based on my experience, way harder to process than a regular tradition, harder even than a tradition produced with HTR (if the CER stays within reason). This means that an actual textual tradition is probably way more affordable on such a machine.
[^5]:   The core specification is actually a soft limit in Modal, and the machine can use much more if needed. While this clearly does not reflect the average machine available to a CollateX user, the same conditions applied to every run on this benchmark.