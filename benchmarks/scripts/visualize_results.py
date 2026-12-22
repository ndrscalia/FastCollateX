"""Produce comparison figures from the fastcollatex-vs-baseline final_results.csv

Run from the benchmarks/ directory:
    uv run --with matplotlib,pandas python scripts/visualize_results.py

Each figure is rendered twice — once for light and once for dark GitHub themes,
with suffixes `-light.png` and `-dark.png`.

Opus 4.7 helped with the `theme()` helper function to manage appearence based on
the user's preferences.
"""
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


RESULTS_CSV = Path("results/final_results.csv")
FIGURES_DIR = Path("results/figures")
TIMEOUT_S = 90 * 60


def theme(dark: bool) -> dict:
    return {
        "style": "dark_background" if dark else "default",
        "fast": "#4ea3ff" if dark else "#1f77b4",
        "base": "#ff6b6b" if dark else "#d62728",
        "neutral_line": "#dddddd" if dark else "black",
        "guide_near": "#6fcf6f" if dark else "green",
        "guide_far": "#2fa84f" if dark else "darkgreen",
        "to_border": "#f5c518",
    }


def load() -> pd.DataFrame:
    df = pd.read_csv(RESULTS_CSV)
    df = df.rename(columns={
        "perf_fastcollatex_elapsed_s": "fast_s",
        "perf_originalcollatex_elapsed_s": "baseline_s",
    })
    df["speedup"] = df["baseline_s"] / df["fast_s"]
    df["baseline_completed"] = df["baseline_s"].notna()
    return df


def speedup_heatmap(df: pd.DataFrame, out: Path, dark: bool = False) -> None:
    t = theme(dark)
    with plt.style.context(t["style"]):
        rates = sorted(df["edit_rate"].unique())
        fig, axes = plt.subplots(
            1, len(rates), figsize=(5.2 * len(rates), 4.6),
            sharey=True, constrained_layout=True,
        )
        axes = np.atleast_1d(axes)

        vmax = df["speedup"].max()
        norm = mcolors.LogNorm(vmin=1, vmax=vmax)
        cmap = plt.get_cmap("magma")

        for ax, rate in zip(axes, rates):
            sub = df[df["edit_rate"] == rate]
            speedup_pivot = sub.pivot(index="tokens", columns="n_witnesses", values="speedup")
            fast_pivot = sub.pivot(index="tokens", columns="n_witnesses", values="fast_s")
            completed = sub.pivot(index="tokens", columns="n_witnesses", values="baseline_completed")

            im = ax.imshow(speedup_pivot, aspect="auto", origin="lower", cmap=cmap, norm=norm)

            ax.set_xticks(range(len(speedup_pivot.columns)), speedup_pivot.columns)
            ax.set_yticks(range(len(speedup_pivot.index)), speedup_pivot.index)
            ax.set_xlabel("n_witnesses")
            ax.set_title(f"edit rate = {rate}", fontsize=11)

            text_stroke = [pe.withStroke(linewidth=2.2, foreground="black", alpha=0.75)]
            for y in range(speedup_pivot.shape[0]):
                for x in range(speedup_pivot.shape[1]):
                    value = speedup_pivot.iat[y, x]
                    done = completed.iat[y, x]
                    if pd.isna(done) or not done:
                        fast_time = fast_pivot.iat[y, x]
                        if pd.isna(fast_time):
                            continue
                        lower_bound = TIMEOUT_S / fast_time
                        ax.add_patch(plt.Rectangle(
                            (x - 0.5, y - 0.5), 1, 1,
                            fill=True, facecolor=cmap(norm(lower_bound)),
                            edgecolor=t["to_border"], linewidth=2.8,
                        ))
                        ax.text(x, y, f"≥{lower_bound:.1f}×", ha="center", va="center",
                                color="white", fontsize=10, fontweight="bold",
                                path_effects=text_stroke)
                    elif not pd.isna(value):
                        ax.text(x, y, f"{value:.1f}×", ha="center", va="center",
                                color="white", fontsize=9, fontweight="bold",
                                path_effects=text_stroke)

        axes[0].set_ylabel("tokens per witness")
        fig.colorbar(im, ax=axes.tolist(), shrink=0.85,
                     label="speedup  (baseline ÷ fastcollatex)")
        fig.suptitle(
            "FastCollateX speedup over CollateX 1.7.1  —  gold-bordered cells: baseline timed out, "
            "'≥N×' is a lower bound (real speedup is unbounded)",
            fontsize=11,
        )

        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=160, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)


def scaling_curves(df: pd.DataFrame, out: Path, dark: bool = False) -> None:
    t = theme(dark)
    with plt.style.context(t["style"]):
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True, constrained_layout=True)

        n_values = sorted(df["n_witnesses"].unique())
        rate_values = sorted(df["edit_rate"].unique())
        n_cmap = plt.get_cmap("plasma", len(n_values) + 1)
        rate_styles = {r: style for r, style in zip(rate_values, ["-", "--", ":"])}

        for ax, (col, label) in zip(axes, [("fast_s", "FastCollateX"),
                                            ("baseline_s", "Baseline CollateX 1.7.1")]):
            for i, n in enumerate(n_values):
                for rate in rate_values:
                    sub = df[(df["n_witnesses"] == n) & (df["edit_rate"] == rate)].dropna(subset=[col])
                    if sub.empty:
                        continue
                    sub = sub.sort_values("tokens")
                    ax.plot(
                        sub["tokens"], sub[col], rate_styles[rate],
                        color=n_cmap(i), marker="o", markersize=4, linewidth=1.3,
                        label=f"n={n:>2}, r={rate}",
                    )
            ax.axhline(TIMEOUT_S, color=t["base"], linestyle=":", linewidth=1, alpha=0.9)
            ax.text(1100, TIMEOUT_S * 1.1, "90-min budget", color=t["base"], fontsize=8)
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel("tokens per witness")
            ax.set_title(label, fontsize=11)
            ax.grid(True, which="both", alpha=0.25)

        axes[0].set_ylabel("elapsed seconds (log)")
        axes[1].legend(
            loc="center left", bbox_to_anchor=(1.02, 0.5),
            fontsize=7.5, title="witnesses, edit rate",
        )
        fig.suptitle(
            "Runtime scaling with input size  —  each line = (n_witnesses, edit_rate)",
            fontsize=12,
        )

        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=160, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)


def paired_growth_grid(df: pd.DataFrame, out: Path, dark: bool = False) -> None:
    t = theme(dark)
    with plt.style.context(t["style"]):
        n_values = sorted(df["n_witnesses"].unique())
        rate_values = sorted(df["edit_rate"].unique())
        fig, axes = plt.subplots(
            len(n_values), len(rate_values),
            figsize=(3.4 * len(rate_values), 2.6 * len(n_values)),
            sharex=True, sharey=True, constrained_layout=True,
        )
        axes = np.atleast_2d(axes)

        for row, n in enumerate(n_values):
            for col, rate in enumerate(rate_values):
                ax = axes[row, col]
                sub = df[(df["n_witnesses"] == n) & (df["edit_rate"] == rate)].sort_values("tokens")

                fast = sub.dropna(subset=["fast_s"])
                base = sub.dropna(subset=["baseline_s"])

                if not fast.empty:
                    ax.plot(fast["tokens"], fast["fast_s"], "-o",
                            color=t["fast"], markersize=4.5, linewidth=1.5,
                            label="FastCollateX")
                if not base.empty:
                    ax.plot(base["tokens"], base["baseline_s"], "-s",
                            color=t["base"], markersize=4.5, linewidth=1.5,
                            label="CollateX 1.7.1")

                ax.axhline(
                    TIMEOUT_S, color=t["base"], linestyle="--", linewidth=1.1, alpha=0.8,
                    label="timeout threshold" if row == 0 and col == 0 else None,
                )
                ax.set_xscale("log")
                ax.set_yscale("log")
                ax.grid(True, which="both", alpha=0.2)

                if row == 0:
                    ax.set_title(f"edit rate = {rate}", fontsize=10)
                if col == 0:
                    ax.set_ylabel(f"n = {n}\nelapsed (s)", fontsize=9)
                if row == len(n_values) - 1:
                    ax.set_xlabel("tokens per witness")

        axes[0, 0].legend(loc="upper left", fontsize=7.5, framealpha=0.9)
        fig.suptitle(
            "Paired growth curves  —  FastCollateX vs CollateX 1.7.1 at each (n, edit rate)",
            fontsize=12,
        )

        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=160, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)


def banner(df: pd.DataFrame, out: Path, n: int = 2, rate: float = 0.05,
           dark: bool = False) -> None:
    t = theme(dark)
    sub = df[(df["n_witnesses"] == n) & (df["edit_rate"] == rate)].sort_values("tokens")
    fast = sub.dropna(subset=["fast_s"])
    base = sub.dropna(subset=["baseline_s"])

    with plt.style.context(t["style"]):
        fig, ax = plt.subplots(figsize=(12, 4.5), constrained_layout=True)

        ax.plot(fast["tokens"], fast["fast_s"], "-o",
                color=t["fast"], markersize=8, linewidth=2.2, label="FastCollateX")
        ax.plot(base["tokens"], base["baseline_s"], "-s",
                color=t["base"], markersize=8, linewidth=2.2, label="CollateX 1.7.1")
        ax.axhline(TIMEOUT_S, color=t["base"], linestyle="--", linewidth=1.3,
                   alpha=0.8, label="timeout threshold (90 min)")

        both = sub.dropna(subset=["fast_s", "baseline_s"])
        if not both.empty:
            headline = both.sort_values("tokens").iloc[-1]
            ratio = headline["baseline_s"] / headline["fast_s"]
            ax.annotate(
                f"{ratio:.0f}× faster at\n{int(headline['tokens']):,} tokens",
                xy=(headline["tokens"], headline["fast_s"]),
                xytext=(headline["tokens"] * 1.3, headline["fast_s"] * 0.25),
                fontsize=12, color=t["fast"], fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=t["fast"], lw=1.3),
            )

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("tokens per witness", fontsize=11)
        ax.set_ylabel("elapsed seconds", fontsize=11)
        ax.set_title(
            f"FastCollateX vs CollateX 1.7.1  —  {n} witnesses, {rate:.0%} edit rate",
            fontsize=14, fontweight="bold",
        )
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(loc="upper left", fontsize=10, framealpha=0.95)

        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=180, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)


def head_to_head_scatter(df: pd.DataFrame, out: Path, dark: bool = False) -> None:
    t = theme(dark)
    both = df.dropna(subset=["baseline_s", "fast_s"]).copy()
    with plt.style.context(t["style"]):
        fig, ax = plt.subplots(figsize=(7.2, 6.4), constrained_layout=True)

        n_values = sorted(both["n_witnesses"].unique())
        cmap = plt.get_cmap("plasma", len(n_values) + 1)
        rate_markers = {0.05: "o", 0.1: "s", 0.17: "^"}

        for i, n in enumerate(n_values):
            for rate in sorted(both["edit_rate"].unique()):
                sub = both[(both["n_witnesses"] == n) & (both["edit_rate"] == rate)]
                if sub.empty:
                    continue
                ax.scatter(
                    sub["baseline_s"], sub["fast_s"],
                    c=[cmap(i)], marker=rate_markers.get(rate, "x"),
                    s=60, edgecolors=t["neutral_line"], linewidths=0.4, alpha=0.9,
                    label=f"n={n}, r={rate}",
                )

        lo = min(both["baseline_s"].min(), both["fast_s"].min()) * 0.5
        hi = max(both["baseline_s"].max(), both["fast_s"].max()) * 2
        ax.plot([lo, hi], [lo, hi], color=t["neutral_line"], linestyle="--",
                linewidth=1, alpha=0.6, label="parity (y = x)")
        ax.plot([lo, hi], [lo / 10, hi / 10], color=t["guide_near"], linestyle=":",
                linewidth=1, alpha=0.7, label="10× speedup")
        ax.plot([lo, hi], [lo / 100, hi / 100], color=t["guide_far"], linestyle=":",
                linewidth=1, alpha=0.7, label="100× speedup")

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_xlabel("baseline CollateX 1.7.1  —  elapsed (s)")
        ax.set_ylabel("FastCollateX  —  elapsed (s)")
        ax.set_title("Per-cell head-to-head  —  points below the diagonal = FastCollateX wins")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(loc="upper left", fontsize=7, ncol=2)

        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=160, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)


def main() -> None:
    df = load()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    renderers = {
        "speedup_heatmap": speedup_heatmap,
        "scaling_curves": scaling_curves,
        "paired_growth_grid": paired_growth_grid,
        "head_to_head_scatter": head_to_head_scatter,
        "banner": banner,
    }
    for name, fn in renderers.items():
        for suffix, dark in [("light", False), ("dark", True)]:
            fn(df, FIGURES_DIR / f"{name}-{suffix}.png", dark=dark)

    print(f"wrote figures to {FIGURES_DIR}/")


if __name__ == "__main__":
    main()