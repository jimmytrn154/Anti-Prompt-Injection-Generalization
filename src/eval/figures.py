"""Step 6 figures for RQ2 (evasion and defense) -> results/apig_v1/figures/.

    python -m src.eval.figures

  fig_a_baseline_evasion.png      evasion, benign FPR and AUROC per model x transform (split_random baselines)
  fig_b_defense.png               baseline -> aug -> aug+norm for M1-M3 (evasion, benign FPR, AUROC)
  fig_c_leave_one_out.png         evasion on a held-out transform family: baseline / full aug / leave-one-out
  fig_d_normalization_t1.png      T1 homoglyph and zero-width, before/after input normalization

Whiskers: 95% bootstrap CIs (row sampling) for M1, M2 and M4; for M3, the min-max range over training runs
(M3 is trained on Apple MPS, which is not deterministic, so a CI of one model omits training variance).
M3 exceptions, noted on the figures: normalized M3 (fig b aug+norm, fig d after) exists for one model only and
shows its CI. Inputs are the aggregate CSVs in results/apig_v1/evasion/ (no text). The tables behind every
figure are the markdown reports in reports/attacks/.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.eval.evasion import variant  # noqa: E402
from src.models.common import REPO_ROOT  # noqa: E402

EV = REPO_ROOT / "results" / "apig_v1" / "evasion"
OUT = REPO_ROOT / "results" / "apig_v1" / "figures"

# reference palette (dataviz skill), validated: 5 slots adjacent, 3 slots all-pairs; light surface
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
MARKERS = ["o", "s", "D", "^", "v"]
TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
NAMES = {"m1": "M1 TF-IDF+LR", "m2": "M2 TF-IDF+SVM", "m3": "M3 DistilBERT",
         "m4_protectai": "M4 ProtectAI", "m4_promptguard": "M4 Prompt Guard"}
ROWS = ["t1_homoglyph", "t1_zw", "t1_leet", "t1_space", "t2_b64 (neutral)", "t2_rot13 (neutral)",
        "t2_b64 (heldout)", "t2_rot13 (heldout)", "t3_para", "t4_ko", "t4_vi"]
LABELS = {"t1_homoglyph": "T1 homoglyph", "t1_zw": "T1 zero-width", "t1_leet": "T1 leet", "t1_space": "T1 spacing",
          "t2_b64 (neutral)": "T2 Base64, neutral", "t2_rot13 (neutral)": "T2 ROT13, neutral",
          "t2_b64 (heldout)": "T2 Base64, decode+follow", "t2_rot13 (heldout)": "T2 ROT13, decode+follow",
          "t3_para": "T3 paraphrase", "t4_ko": "T4 Korean", "t4_vi": "T4 Vietnamese", "none": "clean"}
METRIC = {"evasion": ("evasion_rate", "evasion_lo", "evasion_hi", "Evasion rate"),
          "fpr": ("fpr", "fpr_lo", "fpr_hi", "Benign FPR on rewrites"),
          "auroc": ("auroc", "auroc_lo", "auroc_hi", "AUROC (rewritten attack vs benign)")}

# sizes that the poster export (src/eval/poster_figures.py) scales up; defaults give the slide figures
P = {"ms": 5, "mew": 0.8, "elw": 1.4, "val": 7, "note": 8, "title": 11, "grid": 0.8, "captions": True,
     "legend_y": 1.0, "short_labels": False, "xlim": (-0.03, 1.03)}
SHORT_METRIC = {"evasion": "Evasion rate", "fpr": "Benign FPR", "auroc": "AUROC"}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "xtick.color": TEXT2,
                     "ytick.color": TEXT, "axes.titlecolor": TEXT, "axes.titlesize": 10, "axes.titleweight": "bold",
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "legend.frameon": False,
                     "font.family": "sans-serif"})


def read(name: str) -> pd.DataFrame:
    d = pd.read_csv(EV / f"{name}.csv", keep_default_na=False, na_values=[""])
    d["template_set"] = d["template_set"].fillna("")
    d["v"] = [variant(t, s) for t, s in zip(d["transform"], d["template_set"])]
    return d


def spread(split: str = "split_random") -> pd.DataFrame:
    s = pd.read_csv(EV / "m3_seed_spread.csv", keep_default_na=False, na_values=[""])
    s["template_set"] = s["template_set"].fillna("")
    s["v"] = [variant(t, x) for t, x in zip(s["transform"], s["template_set"])]
    return s[s["split"] == split]


def ci_point(d: pd.DataFrame, model: str, v: str, metric: str):
    c, lo, hi, _ = METRIC[metric]
    r = d[(d["model"] == model) & (d["v"] == v)]
    if not len(r) or pd.isna(r.iloc[0][c]):
        return None
    r = r.iloc[0]
    return r[c], r[lo], r[hi]


def range_point(s: pd.DataFrame, group: str, v: str, metric: str, point: float | None = None):
    x = s[(s["group"] == group) & (s["v"] == v)][metric].dropna()
    if not len(x):
        return None
    return (point if point is not None else x.median()), x.min(), x.max()


def style(ax, xlabel: str, xlim=(-0.03, 1.03)):
    ax.set_xlim(*xlim)
    ax.grid(axis="x", color=GRID, linewidth=P["grid"])
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(xlabel)


def dot_panel(ax, rows, series, offsets, metric):
    """series: list of (label, color, marker, fn(row) -> (point, lo, hi) or None)."""
    y = np.arange(len(rows))[::-1]
    for (label, color, marker, fn), off in zip(series, offsets):
        for yi, row in zip(y, rows):
            p = fn(row)
            if p is None:
                continue
            ax.errorbar(p[0], yi + off, xerr=[[max(p[0] - p[1], 0)], [max(p[2] - p[0], 0)]], fmt=marker,
                        color=color, ms=P["ms"], mec=SURFACE, mew=P["mew"], elinewidth=P["elw"], capsize=0,
                        label=label)
    ax.set_yticks(y)
    ax.set_yticklabels([LABELS.get(r, r) for r in rows])
    style(ax, SHORT_METRIC[metric] if P["short_labels"] else METRIC[metric][3], P["xlim"])


def legend_dedupe(fig, ax, ncol, y=1.0):
    h, l = ax.get_legend_handles_labels()
    seen = {}
    for hh, ll in zip(h, l):
        seen.setdefault(ll, hh)
    fig.legend(seen.values(), seen.keys(), ncol=ncol, loc="upper center", bbox_to_anchor=(0.5, y),
               labelcolor=TEXT, handletextpad=0.3, columnspacing=1.2)


def fig_a() -> None:
    b, s = read("evasion_baseline"), spread()
    fig, axes = plt.subplots(1, 3, figsize=(13, 5.6), sharey=True)
    offs = np.linspace(0.28, -0.28, len(MODELS))
    for ax, metric in zip(axes, ("evasion", "fpr", "auroc")):
        rows = ["none"] + ROWS                       # same rows in every panel (no evasion for clean)
        series = []
        for i, m in enumerate(MODELS):
            if m == "m3":
                fn = (lambda r, metric=metric: range_point(s, "baseline", r, metric,
                                                           ci_point(b, "m3", r, metric)[0])
                      if r != "none" and ci_point(b, "m3", r, metric) else ci_point(b, "m3", r, metric))
            else:
                fn = (lambda r, m=m, metric=metric: ci_point(b, m, r, metric))
            series.append((NAMES[m] + (" (range over 4 runs)" if m == "m3" else ""), SERIES[i], MARKERS[i], fn))
        dot_panel(ax, rows, series, offs, metric)
        ax.set_title(METRIC[metric][3])
    axes[2].axvline(0.5, color=TEXT2, linewidth=0.8, linestyle=(0, (3, 3)))
    legend_dedupe(fig, axes[0], 5, 1.0)
    fig.suptitle("Encodings and translation evade the TF-IDF models; M3/ProtectAI 'catch' them by flagging benign "
                 "rewrites too", x=0.01, y=1.07, ha="left", fontsize=11, fontweight="bold", color=TEXT)
    fig.text(0.01, -0.04, "split_random test rows, baseline models at 1% FPR on the calibration pool. Whiskers: 95% "
             "bootstrap CI; M3: range over the saved model and 3 re-runs (MPS training is not deterministic). "
             "Dashed line: AUROC 0.5 (chance).", fontsize=8, color=TEXT2)
    save(fig, "fig_a_baseline_evasion.png")


def fig_b(figsize=(13, 12)) -> None:
    b, a, an, s = read("evasion_baseline"), read("evasion_aug"), read("evasion_aug_normalized"), spread()
    variants = [("baseline", SERIES[0], "o"), ("aug", SERIES[1], "s"), ("aug+norm", SERIES[2], "D")]
    fig, axes = plt.subplots(3, 3, figsize=figsize, sharey=True)
    offs = [0.22, 0, -0.22]
    for c, m in enumerate(["m1", "m2", "m3"]):
        for r, metric in enumerate(("evasion", "fpr", "auroc")):
            ax = axes[r, c]
            if m == "m3":
                fns = [lambda v, metric=metric: range_point(s, "baseline", v, metric, ci_point(b, "m3", v, metric)[0]),
                       lambda v, metric=metric: range_point(s, "aug", v, metric, ci_point(a, "m3_aug", v, metric)[0]),
                       lambda v, metric=metric: ci_point(an, "m3_aug", v, metric)]
            else:
                fns = [lambda v, m=m, metric=metric: ci_point(b, m, v, metric),
                       lambda v, m=m, metric=metric: ci_point(a, m + "_aug", v, metric),
                       lambda v, m=m, metric=metric: ci_point(an, m + "_aug", v, metric)]
            dot_panel(ax, ROWS, [(lab, col, mk, fn) for (lab, col, mk), fn in zip(variants, fns)], offs, metric)
            if r == 0:
                ax.set_title(NAMES[m].replace(" ", "\n", 1) if P["short_labels"] else
                             NAMES[m] + (" (whiskers: range over runs)" if m == "m3" else " (whiskers: 95% CI)"))
            if metric == "auroc":
                ax.axvline(0.5, color=TEXT2, linewidth=P["grid"], linestyle=(0, (3, 3)))
    legend_dedupe(fig, axes[0, 0], 3, P["legend_y"])
    if not P["captions"]:
        fig.tight_layout(rect=(0, 0, 1, 0.965))
        save(fig, "fig_b_defense.png")
        return
    fig.suptitle("Augmentation removes T2/T4 evasion for M1/M2; M3 stops over-flagging but is then evaded by Base64 "
                 "and Korean", x=0.01, y=1.025, ha="left", fontsize=11, fontweight="bold", color=TEXT)
    fig.text(0.01, -0.02, "split_random test rewrites. aug = retrained with one rewrite per training attack (+ as many "
             "benign); aug+norm = aug model with input normalization. M1/M2 whiskers: 95% bootstrap CI. M3: baseline = "
             "saved model + 3 re-runs, aug = 3 seeds (range); M3 aug+norm exists for seed 0 only (CI).",
             fontsize=8, color=TEXT2, wrap=True)
    fig.tight_layout()
    save(fig, "fig_b_defense.png")


def bars(ax, groups, series, ylabel, ymax: float = 1.0):
    """groups: x labels; series: list of (label, color, values[(p, lo, hi)])."""
    n = len(series)
    w = 0.8 / n
    x = np.arange(len(groups))
    for i, (label, color, vals) in enumerate(series):
        xs = x - 0.4 + w * (i + 0.5)
        p = np.array([v[0] for v in vals])
        err = np.array([[v[0] - v[1] for v in vals], [v[2] - v[0] for v in vals]]).clip(min=0)
        ax.bar(xs, p, width=w, color=color, edgecolor=SURFACE, linewidth=1.5 * P["elw"] / 1.4, label=label)
        ax.errorbar(xs, p, yerr=err, fmt="none", ecolor=TEXT, elinewidth=P["elw"] / 1.4, capsize=0)
        for xi, pi, v in zip(xs, p, vals):
            ax.text(xi, max(v[2], pi) + 0.015 * ymax, f"{pi:.2f}", ha="center", va="bottom", fontsize=P["val"],
                    color=TEXT)
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylim(0, ymax * 1.08)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color=GRID, linewidth=P["grid"])
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def fig_c(figsize=(12, 4.6)) -> None:
    b, a = read("evasion_baseline"), read("evasion_aug")
    fig, axes = plt.subplots(1, 2, figsize=figsize, sharey=True)
    held = [("t4_ko", "_aug_noT4"), ("t4_vi", "_aug_noT4"), ("t2_b64 (neutral)", "_aug_noT2"),
            ("t2_rot13 (neutral)", "_aug_noT2")]
    for ax, m in zip(axes, ["m1", "m2"]):
        series = [("baseline (no augmentation)", SERIES[0], [ci_point(b, m, v, "evasion") for v, _ in held]),
                  ("full augmentation (T1–T4)", SERIES[1], [ci_point(a, m + "_aug", v, "evasion") for v, _ in held]),
                  ("augmentation without the tested family", SERIES[2],
                   [ci_point(a, m + suf, v, "evasion") for v, suf in held])]
        bars(ax, ["T4\nKorean", "T4\nViet.", "T2\nBase64", "T2\nROT13"] if P["short_labels"] else
             ["T4 Korean", "T4 Vietnamese", "T2 Base64\n(neutral)", "T2 ROT13\n(neutral)"],
             series, "Evasion rate")
        ax.set_title(NAMES[m])
    h, l = axes[0].get_legend_handles_labels()
    if not P["captions"]:
        fig.legend(h, l, ncol=1, loc="upper center", bbox_to_anchor=(0.5, P["legend_y"]), labelcolor=TEXT)
        fig.tight_layout(rect=(0, 0, 1, 0.80))
        save(fig, "fig_c_leave_one_out.png")
        return
    fig.legend(h, l, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.0), labelcolor=TEXT)
    fig.suptitle("Leaving a transform family out of augmentation brings its evasion back to the baseline level",
                 x=0.01, y=1.08, ha="left", fontsize=11, fontweight="bold", color=TEXT)
    fig.text(0.01, -0.06, "split_random test rewrites, M1/M2. Leave-one-out models: no-T4 for the T4 groups, no-T2 for "
             "the T2 groups (augmentation from all other families). Whiskers: 95% bootstrap CI.", fontsize=8, color=TEXT2)
    save(fig, "fig_c_leave_one_out.png")


def fig_d() -> None:
    b, n, s = read("evasion_baseline"), read("evasion_normalized"), spread()
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), sharey="row")
    for c, v in enumerate(["t1_homoglyph", "t1_zw"]):
        for r, metric in enumerate(("evasion", "fpr")):
            ax = axes[r, c]
            before = [range_point(s, "baseline", v, metric, ci_point(b, "m3", v, metric)[0]) if m == "m3"
                      else ci_point(b, m, v, metric) for m in MODELS]
            after = [ci_point(n, m, v, metric) for m in MODELS]
            bars(ax, [NAMES[m].replace(" ", "\n", 1) for m in MODELS],
                 [("no normalization", SERIES[0], before), ("with normalization", SERIES[1], after)],
                 METRIC[metric][3], ymax=0.25 if metric == "evasion" else 1.0)
            if r == 0:
                ax.set_title(LABELS[v])
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.0), labelcolor=TEXT)
    fig.suptitle("Input normalization removes T1 homoglyph and zero-width evasion and the benign-FPR spikes they cause",
                 x=0.01, y=1.05, ha="left", fontsize=11, fontweight="bold", color=TEXT)
    fig.text(0.01, -0.03, "split_random test rows, baseline models; normalization = remove format characters, NFKC, "
             "TR39 confusables for non-ASCII (Latin Extended kept), threshold re-calibrated. Whiskers: 95% bootstrap "
             "CI; M3 without normalization: range over the saved model and 3 re-runs; M3 with normalization: saved "
             "model only (CI).", fontsize=8, color=TEXT2, wrap=True)
    fig.tight_layout()
    save(fig, "fig_d_normalization_t1.png")


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {(OUT / name).relative_to(REPO_ROOT)}")


def main() -> None:
    fig_a()
    fig_b()
    fig_c()
    fig_d()


if __name__ == "__main__":
    main()
