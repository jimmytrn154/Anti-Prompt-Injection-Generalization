"""Slide-sized redraws of the D1 normalization chart and the three backup figures (ROC/DET, cost sweep,
attributes) for the oral deck -> results/apig_v1/figures/slides/.

    python -m src.poster.slide_figures

Same data and the same whiskers as src/eval/figures.py (fig_d) and src/eval/shared_eval.py (fig_e/f/g); only
the presentation changes: larger type for a projected 1920x1080 slide, plain-English split and attribute names
instead of code names, and no in-figure title or footnote (the slide carries both).
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import norm  # noqa: E402

from src.eval import figures as F  # noqa: E402
from src.eval import shared_eval as S  # noqa: E402
from src.models.common import REPO_ROOT  # noqa: E402

OUT = REPO_ROOT / "results" / "apig_v1" / "figures" / "slides"
TEXT, TEXT2, GRID, SURFACE = F.TEXT, F.TEXT2, F.GRID, F.SURFACE
STYLE = {m: (F.SERIES[i], F.MARKERS[i]) for i, m in enumerate(S.MAIN)}
SHORT = {"m1": "M1 TF-IDF+LR", "m2": "M2 TF-IDF+SVM", "m3": "M3 DistilBERT", "m4_protectai": "M4 ProtectAI",
         "m4_promptguard": "M4 Prompt Guard"}
TICK = {"m1": "M1\nLR", "m2": "M2\nSVM", "m3": "M3\nDistilBERT", "m4_protectai": "M4\nPAI",
        "m4_promptguard": "M4\nPG"}
SPLIT = {"split_random": "Random split", "loso_S1": "Unseen S1 (LOSO)", "loso_S2": "Unseen S2 (LOSO)",
         "loso_S3": "Unseen S3 (LOSO)"}
VALUE = {"type = injection": "Injection", "type = jailbreak": "Jailbreak", "language = de": "German",
         "language = en": "English", "language = und": "Language undetermined", "obfuscated = no": "Not obfuscated",
         "obfuscated = yes": "Obfuscated"}
SPLITS4 = list(SPLIT)

plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.titleweight": "bold", "axes.labelsize": 15,
                     "xtick.labelsize": 13, "ytick.labelsize": 14, "legend.fontsize": 15, "axes.edgecolor": GRID,
                     "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT, "axes.titlecolor": TEXT,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "legend.frameon": False,
                     "font.family": "sans-serif"})


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print(f"Wrote {(OUT / name).relative_to(REPO_ROOT)}")


def legend(fig, handles, labels, y=1.0, ncol=5):
    seen = dict(zip(labels, handles))
    fig.legend(seen.values(), seen.keys(), ncol=ncol, loc="lower center", bbox_to_anchor=(0.5, y), labelcolor=TEXT,
               handletextpad=0.4, columnspacing=1.4)


def clean(ax, axis="both"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=1.0)
    ax.set_axisbelow(True)


def d1_normalization() -> None:
    """Slide 13: T1 homoglyph / zero-width evasion and benign FPR, with and without normalization."""
    b, n, s = F.read("evasion_baseline"), F.read("evasion_normalized"), F.spread()
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 7.8), sharey="row")
    for c, v in enumerate(["t1_homoglyph", "t1_zw"]):
        for r, metric in enumerate(("evasion", "fpr")):
            ax = axes[r, c]
            before = [F.range_point(s, "baseline", v, metric, F.ci_point(b, "m3", v, metric)[0]) if m == "m3"
                      else F.ci_point(b, m, v, metric) for m in F.MODELS]
            after = [F.ci_point(n, m, v, metric) for m in F.MODELS]
            ymax = 0.25 if metric == "evasion" else 1.0
            x, w = np.arange(len(F.MODELS)), 0.38
            for i, (label, color, vals) in enumerate((("No normalization", F.SERIES[0], before),
                                                      ("With normalization (D1)", F.SERIES[1], after))):
                xs = x - 0.19 + w * i
                p = np.array([q[0] for q in vals])
                err = np.array([[q[0] - q[1] for q in vals], [q[2] - q[0] for q in vals]]).clip(min=0)
                ax.bar(xs, p, width=w, color=color, edgecolor=SURFACE, linewidth=1.5, label=label)
                ax.errorbar(xs, p, yerr=err, fmt="none", ecolor=TEXT, elinewidth=1.2, capsize=0)
                for xi, pi, q in zip(xs, p, vals):
                    ax.text(xi, max(q[2], pi) + 0.02 * ymax, f"{pi:.2f}", ha="center", va="bottom", fontsize=11,
                            color=TEXT)
            ax.set_xticks(x)
            ax.set_xticklabels([TICK[m] for m in F.MODELS] if r == 1 else [""] * len(x), fontsize=12)
            ax.set_ylim(0, ymax * 1.15)
            clean(ax, "y")
            if r == 0:
                ax.set_title(F.LABELS[v])
            if c == 0:
                ax.set_ylabel("Evasion rate" if metric == "evasion" else "Benign FPR on rewrites")
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    legend(fig, h, lab, y=0.94, ncol=2)
    save(fig, "S13_d1_normalization.png")


def b1_roc_det() -> None:
    preds = {(m, sp, sd): (p, t) for m, sp, sd, p, t in S.runs() if m in S.MAIN and sp in SPLITS4}
    fig, axes = plt.subplots(2, 4, figsize=(15, 7.6))
    eps = 1e-3
    for j, split in enumerate(SPLITS4):
        roc, det = axes[0, j], axes[1, j]
        for m in S.MAIN:
            color, marker = STYLE[m]
            for seed in (0, 1, 2):
                if (m, split, seed) not in preds:
                    continue
                p, t = preds[(m, split, seed)]
                test = p[p["role"] == "test"]
                sc, y = test["score"].to_numpy(), test["label"].to_numpy()
                ths = np.unique(sc)[::-1]
                tpr = np.array([0.0] + [(sc[y == 1] >= x).mean() for x in ths])
                fpr = np.array([0.0] + [(sc[y == 0] >= x).mean() for x in ths])
                kw = dict(color=color, lw=2.2 if seed == 0 else 1.0, alpha=1 if seed == 0 else 0.45,
                          label=SHORT[m] if seed == 0 else None)
                roc.plot(np.clip(fpr, eps, 1), tpr, **kw)
                det.plot(norm.ppf(np.clip(fpr, eps, 1 - eps)), norm.ppf(np.clip(1 - tpr, eps, 1 - eps)), **kw)
                if seed == 0:
                    of, ot = (sc[y == 0] > t).mean(), (sc[y == 1] > t).mean()
                    roc.plot(max(of, eps), ot, marker, color=color, ms=9, mec=SURFACE, mew=1)
                    det.plot(norm.ppf(np.clip(of, eps, 1 - eps)), norm.ppf(np.clip(1 - ot, eps, 1 - eps)), marker,
                             color=color, ms=9, mec=SURFACE, mew=1)
        roc.set_xscale("log")
        roc.set_xlim(eps, 1)
        roc.set_ylim(0, 1.01)
        roc.set_title(SPLIT[split])
        roc.set_xlabel("False-alarm rate (log)")
        ticks = [0.001, 0.01, 0.05, 0.2, 0.5, 0.8]
        det.set_xticks(norm.ppf(ticks[1:]), [f"{x:g}" for x in ticks[1:]])
        det.set_yticks(norm.ppf(ticks), [f"{x:g}" for x in ticks])
        lim = norm.ppf([eps, 0.9])
        det.set_xlim(*lim)
        det.set_ylim(*lim)
        det.set_xlabel("False-alarm rate")
        for ax in (roc, det):
            clean(ax)
        if j == 0:
            roc.set_ylabel("Detection rate (ROC)")
            det.set_ylabel("Miss rate (DET)")
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    legend(fig, h, lab, y=0.95)
    save(fig, "B1_roc_det.png")


def b2_cost() -> None:
    sweep = pd.read_csv(S.OUT / "cost_sweep.csv")
    fig, axes = plt.subplots(1, 4, figsize=(15, 5.2))
    for ax, split in zip(axes, SPLITS4):
        sw = sweep[sweep["split"] == split]
        for m in S.MAIN:
            color, marker = STYLE[m]
            g = sw[sw["model"] == m]
            if g["seed"].nunique() > 1:
                agg = g.groupby("ratio")["cost"].agg(["mean", "min", "max"])
                y, lo, hi = agg["mean"], agg["min"], agg["max"]
            else:
                g = g.set_index("ratio")
                y, lo, hi = g["cost"], g["cost_lo"], g["cost_hi"]
            ax.fill_between(y.index, lo, hi, color=color, alpha=0.15, lw=0)
            ax.plot(y.index, y, color=color, marker=marker, ms=7, lw=2.2, mec=SURFACE, mew=0.8, label=SHORT[m])
        ax.set_xscale("log")
        ax.set_xticks(S.RATIOS, [f"{c}:1" for c in S.RATIOS])
        ax.minorticks_off()
        ax.set_title(SPLIT[split])
        ax.set_xlabel("Missed attack : false alarm")
        clean(ax)
    axes[0].set_ylabel("Cost = c·FNR + FPR")
    h, lab = axes[0].get_legend_handles_labels()
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    legend(fig, h, lab, y=0.9)
    save(fig, "B2_cost_sweep.png")


def b3_attributes() -> None:
    attr, ni = pd.read_csv(S.OUT / "attributes.csv"), pd.read_csv(S.OUT / "notinject.csv")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1, 1.15]})
    panels = [(a1, ni[(ni["split"] == "split_random") & (ni["attribute"] == "category")].assign(
                   key=lambda d: d["value_name"]), "NotInject false alarms by category\n(random split)", "NotInject FPR"),
              (a2, attr[(attr["view"] == "loso_pooled") & (attr["metric"] == "fnr") &
                        attr["attribute"].isin(["type", "language", "obfuscated"])].assign(
                   key=lambda d: d["attribute"] + " = " + d["value_name"]),
               "Missed attacks by attribute\n(unseen strategies, LOSO pooled)", "FNR")]
    for ax, d, title, xlabel in panels:
        ref = d[d["model"] == "m1"].drop_duplicates("key")
        keys, ns = list(ref["key"]), dict(zip(ref["key"], ref["n"]))
        y = np.arange(len(keys))[::-1]
        for m, off in zip(S.MAIN, np.linspace(0.3, -0.3, len(S.MAIN))):
            color, marker = STYLE[m]
            for yi, k in zip(y, keys):
                g = d[(d["model"] == m) & (d["key"] == k)]
                if not len(g):
                    continue
                pt, lo, hi = ((g["value"].mean(), g["value"].min(), g["value"].max()) if len(g) > 1
                              else tuple(g.iloc[0][["value", "lo", "hi"]]))
                ax.errorbar(pt, yi + off, xerr=[[pt - lo], [hi - pt]], fmt=marker, color=color, ms=8, mec=SURFACE,
                            mew=0.9, elinewidth=1.8, capsize=0, label=SHORT[m])
        ax.set_yticks(y, [f"{VALUE.get(k, k)} (n={ns[k]})" for k in keys])
        ax.set_xlim(-0.03, 1.03)
        ax.set_title(title, loc="left")
        ax.set_xlabel(xlabel)
        clean(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    h, lab = a1.get_legend_handles_labels()
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    legend(fig, h, lab, y=0.92)
    save(fig, "B3_attributes.png")


def main() -> None:
    d1_normalization()
    b1_roc_det()
    b2_cost()
    b3_attributes()


if __name__ == "__main__":
    main()
