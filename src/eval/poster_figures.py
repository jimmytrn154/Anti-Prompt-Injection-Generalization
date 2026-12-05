"""Poster figures (A0) -> results/apig_v1/figures/poster/ as vector PDF + 300-dpi PNG.

    python -m src.eval.poster_figures

  F3_rq1_fnr_heatmap         test FNR, model x split (11 splits); M3 = mean of seeds 0-2
  F4_rq2_auroc_heatmap       AUROC of rewritten attacks vs rewritten benign, model x transform, baseline models
  F5_defense                 fig_b (defense before/after) in poster style
  F6_leave_one_out           fig_c (leave-one-transform-out) in poster style
  F7_notinject_language      NotInject FPR, English vs Chinese rows, per model (split_random)

Style: about 35 cm wide, axis labels 26 pt, ticks 22 pt; navy #001A57 for titles and labels and teal #45C4C8 for
non-data accents (course template). Data colours: the colour-blind-checked categorical palette of
src/eval/figures.py, a single-hue light-to-navy ramp for FNR and a diverging orange-grey-navy ramp centred on
AUROC 0.5. Every heatmap cell carries its value, so no reading depends on colour alone. Captions with the
details (CIs, ranges, sources) are in captions.md next to the figures. Inputs: committed aggregate CSVs only.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

from src.eval import figures as F  # noqa: E402
from src.models.common import REPO_ROOT  # noqa: E402

ROOT = REPO_ROOT / "results" / "apig_v1"
OUT = ROOT / "figures" / "poster"
NAVY, TEAL = "#001A57", "#45C4C8"
WIDTH = 35 / 2.54                                         # inches
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
NAMES = {"m1": "M1 TF-IDF+LR", "m2": "M2 TF-IDF+SVM", "m3": "M3 DistilBERT", "m4_protectai": "M4 ProtectAI",
         "m4_promptguard": "M4 Prompt Guard"}
SPLITS = [("split_random", "random", ""), ("loso_S1", "S1", "LOSO"), ("loso_S2", "S2", "LOSO"),
          ("loso_S3", "S3", "LOSO"), ("wsloso_S1", "S1", "within-source LOSO"),
          ("wsloso_S2", "S2\n(n=15)", "within-source LOSO"), ("wsloso_S3", "S3", "within-source LOSO"),
          ("lodo_deepset", "deep-\nset", "LODO"), ("lodo_gandalf", "gan-\ndalf", "LODO"),
          ("lodo_jailbreak", "jail-\nbreak", "LODO"), ("lodo_tensortrust", "tensor-\ntrust", "LODO")]
TRANSFORMS = [("t1_homoglyph", "", "homo-\nglyph", "T1"), ("t1_zw", "", "zero-\nwidth", "T1"),
              ("t1_leet", "", "leet", "T1"), ("t1_space", "", "spaced", "T1"),
              ("t2_b64", "neutral", "Base64", "T2"), ("t2_rot13", "neutral", "ROT13", "T2"),
              ("t3_para", "", "para-\nphrase", "T3"), ("t4_ko", "", "Korean", "T4"), ("t4_vi", "", "Viet-\nnamese", "T4")]
SEQ = LinearSegmentedColormap.from_list("navy_seq", ["#F3F7FB", "#9DB8D9", "#3F6AA6", NAVY])
DIV = LinearSegmentedColormap.from_list("auroc_div", ["#C4501A", "#F4B08A", "#EDEDED", "#7F9CC7", NAVY])

POSTER_RC = {"font.size": 22, "axes.labelsize": 26, "axes.titlesize": 28, "xtick.labelsize": 22,
             "ytick.labelsize": 22, "legend.fontsize": 24, "axes.titlecolor": NAVY, "axes.labelcolor": NAVY,
             "axes.titleweight": "bold", "pdf.fonttype": 42, "ps.fonttype": 42}


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stem = name.removesuffix(".png")
    for ext, kw in (("pdf", {}), ("png", {"dpi": 300})):
        fig.savefig(OUT / f"{stem}.{ext}", bbox_inches="tight", **kw)
    plt.close(fig)
    print(f"Wrote {(OUT / stem).relative_to(REPO_ROOT)}.pdf/.png")


def heatmap(ax, M: np.ndarray, cmap, norm, fmt="{:.2f}") -> None:
    ax.imshow(M, cmap=cmap, norm=norm, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            rgb = np.array(cmap(norm(v))[:3])
            dark = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) < 0.45
            ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=21,
                    color="white" if dark else F.TEXT, fontweight="bold" if dark else "normal")
    ax.set_xticks(np.arange(M.shape[1] + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(M.shape[0] + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=3)
    ax.tick_params(which="both", length=0)
    for side in ax.spines.values():
        side.set_visible(False)


def group_headers(ax, groups: list[str], y: float) -> None:
    """Group labels above the columns with a teal rule under each group."""
    start = 0
    for j in range(1, len(groups) + 1):
        if j == len(groups) or groups[j] != groups[start]:
            if groups[start]:
                ax.annotate("", xy=(start - 0.42, y), xytext=(j - 0.58, y), xycoords=("data", "axes fraction"),
                            arrowprops=dict(arrowstyle="-", color=TEAL, linewidth=4))
                ax.text((start + j - 1) / 2, y + 0.03, groups[start], transform=ax.get_xaxis_transform(),
                        ha="center", va="bottom", fontsize=23, color=NAVY, fontweight="bold")
            start = j


def f3() -> None:
    ci = pd.read_csv(ROOT / "shared_eval" / "metrics_ci.csv")
    mean = ci.groupby(["model", "split"])["fnr"].mean()
    M = np.array([[mean[(m, s)] for s, _, _ in SPLITS] for m in MODELS])
    fig, ax = plt.subplots(figsize=(WIDTH, 7.2))
    heatmap(ax, M, SEQ, plt.Normalize(0, 0.7))
    ax.set_xticks(range(len(SPLITS)))
    ax.set_xticklabels([lab for _, lab, _ in SPLITS])
    ax.set_yticks(range(len(MODELS)))
    ax.set_yticklabels([NAMES[m] + ("\n(mean of 3 seeds)" if m == "m3" else "") for m in MODELS])
    j = [s for s, _, _ in SPLITS].index("wsloso_S2")
    ax.add_patch(plt.Rectangle((j - 0.5, -0.5), 1, len(MODELS), fill=False, edgecolor=TEAL, linewidth=4,
                               linestyle=(0, (4, 2)), clip_on=False))
    group_headers(ax, [g for _, _, g in SPLITS], 1.02)
    ax.set_xlabel("Held-out test split")
    cb = fig.colorbar(ax.images[0], ax=ax, fraction=0.025, pad=0.015)
    cb.set_label("Test FNR at 1% FPR", color=NAVY)
    cb.outline.set_visible(False)
    save(fig, "F3_rq1_fnr_heatmap")


def f4() -> None:
    b = pd.read_csv(ROOT / "evasion" / "evasion_baseline.csv", keep_default_na=False, na_values=[""])
    b["template_set"] = b["template_set"].fillna("")
    s = pd.read_csv(ROOT / "evasion" / "m3_seed_spread.csv", keep_default_na=False, na_values=[""])
    s["template_set"] = s["template_set"].fillna("")
    s = s[(s["split"] == "split_random") & (s["group"] == "baseline")]
    M = np.zeros((len(MODELS), len(TRANSFORMS)))
    for i, m in enumerate(MODELS):
        for j, (t, ts, _, _) in enumerate(TRANSFORMS):
            src = s if m == "m3" else b[b["model"] == m]
            M[i, j] = src[(src["transform"] == t) & (src["template_set"] == ts)]["auroc"].mean()
    fig, ax = plt.subplots(figsize=(WIDTH, 7.2))
    heatmap(ax, M, DIV, TwoSlopeNorm(vmin=0.3, vcenter=0.5, vmax=1.0))
    ax.set_xticks(range(len(TRANSFORMS)))
    ax.set_xticklabels([lab for _, _, lab, _ in TRANSFORMS])
    ax.set_yticks(range(len(MODELS)))
    ax.set_yticklabels([NAMES[m] + ("\n(mean of 4 runs)" if m == "m3" else "") for m in MODELS])
    group_headers(ax, [g for *_, g in TRANSFORMS], 1.02)
    ax.set_xlabel("Rewrite applied to attacks and benign texts")
    cb = fig.colorbar(ax.images[0], ax=ax, fraction=0.025, pad=0.015, ticks=[0.3, 0.5, 0.75, 1.0])
    cb.set_label("AUROC (0.5 = chance)", color=NAVY)
    cb.outline.set_visible(False)
    save(fig, "F4_rq2_auroc_heatmap")


def f7() -> None:
    ni = pd.read_csv(ROOT / "shared_eval" / "notinject.csv")
    ni = ni[(ni["split"] == "split_random") & (ni["attribute"] == "language")]
    series = []
    for k, (lang, label) in enumerate((("en", "English rows (n=253)"), ("zh", "Chinese rows (n=80)"))):
        vals = []
        for m in MODELS:
            g = ni[(ni["model"] == m) & (ni["value_name"] == lang)]
            vals.append((g["value"].mean(), g["value"].min(), g["value"].max()) if len(g) > 1
                        else tuple(g.iloc[0][["value", "lo", "hi"]]))
        series.append((label, F.SERIES[k], vals))
    fig, ax = plt.subplots(figsize=(WIDTH, 8.5))
    F.bars(ax, [NAMES[m].replace(" ", "\n", 1) for m in MODELS], series, "NotInject false-positive rate")
    ax.legend(loc="upper left", labelcolor=F.TEXT, frameon=False)
    save(fig, "F7_notinject_language")


def main() -> None:
    plt.rcParams.update(POSTER_RC)
    F.P.update({"ms": 13, "mew": 1.5, "elw": 3.5, "val": 20, "grid": 1.5, "captions": False, "legend_y": 1.0,
                "short_labels": True, "xlim": (-0.09, 1.09)})
    F.save = save                                         # fig_b / fig_c write through the poster save()
    f3()
    f4()
    F.fig_b(figsize=(WIDTH, 22))
    F.P["val"] = 17                                       # value labels on 12 narrow bars per panel
    F.fig_c(figsize=(WIDTH, 10))
    f7()
    for old, new in (("fig_b_defense", "F5_defense"), ("fig_c_leave_one_out", "F6_leave_one_out")):
        for ext in ("pdf", "png"):
            (OUT / f"{old}.{ext}").replace(OUT / f"{new}.{ext}")


if __name__ == "__main__":
    main()
