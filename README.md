# FastCollateX
<picture>
    <source media="(prefers-color-scheme: dark)" srcset="benchmarks/results/figures/banner-dark.png">
    <img alt="FastCollateX banner" src="benchmarks/results/figures/banner-light.png">
</picture>

> [!NOTE]
> **FORK** – **FastCollateX** is a community fork of [CollateX](https://github.com/interedition/collatex) 1.7.1 with performance and json-output changes. It is **NOT** an official CollateX release. For the canonical project, refer to `interedition/collatex`. Original README below.

> [!NOTE]
> **COMPARISON** – A detailed comparison will soon be added to PERFORMANCE.md.

> [!WARNING]
> Python-port and docs are **NOT** maintained here. Please refer to the original.

[CollateX](http://collatex.net/) is a software to

 1. read **multiple (≥ 2) versions of a text**, splitting each version into parts (tokens) to be compared,
 1. **identify similarities of and differences between the versions** (including moved/transposed segments) by aligning tokens, and
 1. output the alignment results in a **variety of formats for further processing**, for instance
 1. to support **the production of a critical apparatus** or the stemmatical analysis of a text's genesis.

It resembles software used to compute differences between files (e.g. [diff](http://en.wikipedia.org/wiki/Diff)) or tools for [sequence alignment](http://en.wikipedia.org/wiki/Sequence_alignment) which are commonly used in Bioinformatics. While CollateX shares some of the techniques and algorithms with those tools, it mainly aims for a flexible and configurable approach to the problem of finding similarities and differences in texts, sometimes trading computational soundness or complexity for the user's ability to influence results.

As such it is primarily designed for use cases in disciplines like [Philology](http://en.wikipedia.org/wiki/Philology) or – more specifically – the field of [Textual Criticism](http://en.wikipedia.org/wiki/Textual_criticism) where the assessment of findings is based on interpretation and therefore can be supported by computational means but is not necessarily computable.

Please go to <http://collatex.net/> for further information.