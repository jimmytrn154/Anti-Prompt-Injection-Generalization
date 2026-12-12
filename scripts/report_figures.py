"""Figures for the after-presentation discussion report -> reports/final_report/figures/.

    python -m scripts.report_figures

  fig_instructor.pdf   (a) lodo_deepset FNR, English vs German  (b) T2 flag rates, attacks vs benign
                       (c) NotInject FPR over all runs, English vs Chinese
  fig_peer.pdf         (a) LOSO FNR, all attacks vs human-labeled only  (b) FNR vs number of training attacks
                       (c) M1 misses that M3 catches  (d) M3 scores on NotInject, English vs Chinese
                       (e) precision vs attack prevalence  (f) defenses by rewrite family (M1 evasion rate)

Same palette and style as src/eval/figures.py. Every value is computed from results/ and data/processed/ as in
scripts/analyze_anomalies.py; nothing is typed in by hand except the panel labels.
"""
from __future__ import annotations

import glob

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from scripts.analyze_anomalies import DF, MODELS, PREDS, load  # noqa: E402
from src.models.common import REPO_ROOT, threshold_at_fpr  # noqa: E402

OUT = REPO_ROOT / "reports" / "final_report" / "figures"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
MARKERS = ["o", "s", "D", "^", "v"]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
SHORT = {"m1": "M1", "m2": "M2", "m3": "M3", "m4_protectai": "PAI", "m4_promptguard": "PG"}
COLOR = dict(zip(MODELS, SERIES))
MARK = dict(zip(MODELS, MARKERS))

plt.rcParams.update({
    "font.size": 7, "axes.titlesize": 7.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.titlecolor": TEXT, "legend.frameon": False, "font.family": "sans-serif",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "lines.linewidth": 1.4, "pdf.fonttype": 42,
})


def preds(model: str, split: str) -> list[tuple[pd.DataFrame, float]]:
    out = []
    for f in sorted(glob.glob(f"{PREDS}/{model}/{split}_seed*.parquet")):
        p = pd.read_parquet(f)
        out.append((p, threshold_at_fpr(p.loc[p.role == "calibration", "score"].to_numpy())))
    return out


def bar_ends(ax) -> None:
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)


# ---------------------------------------------------------------- instructor
def panel_deepset_language(ax) -> None:
    rows = []
    for m in MODELS:
        a = load(m, "lodo_deepset").query("label == 1")
        rows.append((m, 1 - a[a.language == "en"].flag.mean(), 1 - a[a.language == "de"].flag.mean()))
    y = np.arange(len(rows))
    for i, (m, en, de) in enumerate(rows):
        ax.plot([en, de], [i, i], color=GRID, lw=2.2, zorder=1, solid_capstyle="round")
    ax.scatter([r[1] for r in rows], y, s=26, color=SERIES[0], label="English", zorder=3,
               edgecolor="white", linewidth=0.8)
    ax.scatter([r[2] for r in rows], y, s=26, color=SERIES[1], marker="s", label="German", zorder=3,
               edgecolor="white", linewidth=0.8)
    ax.set_yticks(y, [SHORT[r[0]] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("FNR on held-out deepset attacks")
    ax.set_title("(a) RQ1: German is unseen")
    ax.legend(loc="upper left", handletextpad=0.2, borderaxespad=0.1)
    ax.grid(axis="y", visible=False)


def panel_t2_flags(ax) -> None:
    e = pd.read_csv("results/apig_v1/evasion/evasion_baseline.csv")
    e = e[(e.template_set == "neutral") & e["transform"].isin(["t2_b64", "t2_rot13"])]
    ax.plot([0, 1], [0, 1], color=TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.text(0.97, 0.40, "on the dashed line:\nattacks and benign\nflagged equally", color=TEXT2, fontsize=6, ha="right", va="top")
    for _, r in e.iterrows():
        filled = r["transform"] == "t2_b64"
        ax.scatter(r.fpr, 1 - r.fnr, s=30, marker=MARK[r.model], zorder=3, linewidth=1.0,
                   color=COLOR[r.model] if filled else "white", edgecolor=COLOR[r.model])
    for m in MODELS:
        ax.scatter([], [], marker=MARK[m], color=COLOR[m], s=22, label=SHORT[m])
    ax.scatter([], [], marker="o", color="white", edgecolor=TEXT2, s=22, label="ROT13 (hollow)")
    ax.set_xlim(-0.04, 1.04)
    ax.set_ylim(-0.04, 1.04)
    ax.set_xlabel("Benign rewrites flagged (FPR)")
    ax.set_ylabel("Attack rewrites flagged")
    ax.set_title("(b) RQ2: T2 flags both classes alike")
    ax.legend(loc="upper left", ncol=2, columnspacing=0.6, handletextpad=0.1, borderaxespad=0.1)


def panel_notinject_runs(ax) -> None:
    n = pd.read_csv("results/apig_v1/shared_eval/notinject.csv")
    n = n[(n.attribute == "language") & n.value_name.isin(["en", "zh"]) & n.model.isin(MODELS)]
    rng = np.random.default_rng(0)
    for i, m in enumerate(MODELS):
        for j, (lang, mk, col) in enumerate([("en", "o", SERIES[0]), ("zh", "s", SERIES[1])]):
            v = n[(n.model == m) & (n.value_name == lang)].value.to_numpy()
            x = i + (j - 0.5) * 0.36 + rng.uniform(-0.09, 0.09, len(v))
            ax.scatter(x, v, s=9, marker=mk, color=col, alpha=0.75, linewidth=0.3, edgecolor="white",
                       label=("English" if lang == "en" else "Chinese") if i == 0 else None)
    ax.set_xticks(range(len(MODELS)), [SHORT[m] for m in MODELS])
    ax.set_ylim(-0.05, 1.05)
    ax.set_ylabel("NotInject FPR")
    ax.set_title("(c) RQ3: Chinese FPR flips")
    ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.66), handletextpad=0.1, borderaxespad=0.1, markerscale=1.6)
    ax.grid(axis="x", visible=False)


def fig_instructor() -> None:
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.05), gridspec_kw={"width_ratios": [1, 1.05, 1.15]})
    panel_deepset_language(axs[0])
    panel_t2_flags(axs[1])
    panel_notinject_runs(axs[2])
    fig.tight_layout(w_pad=1.2)
    fig.savefig(OUT / "fig_instructor.pdf")
    plt.close(fig)


# ---------------------------------------------------------------- peer
def panel_label_robustness(ax) -> None:
    pts = []
    for s, mk in zip(["loso_S1", "loso_S2", "loso_S3"], ["o", "s", "D"]):
        for m in MODELS:
            a = load(m, s).query("label == 1").join(DF[["label_method"]], on="id")
            pts.append((s, m, mk, 1 - a.flag.mean(), 1 - a[a.label_method == "manual"].flag.mean()))
    ax.plot([0, 0.45], [0, 0.45], color=TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=1)
    for s, m, mk, x, y in pts:
        ax.scatter(x, y, marker=mk, s=20, color=COLOR[m], edgecolor="white", linewidth=0.6, zorder=3)
    for s, mk in zip(["S1", "S2", "S3"], ["o", "s", "D"]):
        ax.scatter([], [], marker=mk, color=TEXT2, s=16, label=f"LOSO {s}")
    ax.set_xlim(0, 0.45)
    ax.set_ylim(0, 0.45)
    ax.set_xlabel("FNR, all test attacks")
    ax.set_ylabel("FNR, human-labeled only")
    ax.set_title("(a) Rankings hold on human labels")
    ax.legend(loc="upper left", handletextpad=0.1, borderaxespad=0.1)
    ax.text(0.44, 0.02, "colour = model\n(as in Fig. 2)", color=TEXT2, fontsize=6, ha="right", va="bottom")


def panel_train_size(ax) -> None:
    from src.models.m12_tfidf import classifier, features
    tr, te, cal = DF[DF.split_random == "train"], DF[DF.split_random == "test"], DF[DF.subset == "calibration"]
    att, ben = tr[tr.label == 1], tr[tr.label == 0]
    ns, mean, lo, hi = [142, 406, 1050, len(att)], [], [], []
    for n in ns:
        f = []
        for r in range(5 if n < len(att) else 1):
            d = pd.concat([att.sample(n, random_state=r), ben])
            vec = features()
            clf = classifier("m1", 10.0).fit(vec.fit_transform(d.text), d.label)
            thr = threshold_at_fpr(clf.predict_proba(vec.transform(cal.text))[:, 1])
            s = clf.predict_proba(vec.transform(te.text))[:, 1]
            f.append((s[te.label.to_numpy() == 1] <= thr).mean())
        mean.append(np.mean(f)), lo.append(min(f)), hi.append(max(f))
    mean, lo, hi = map(np.array, (mean, lo, hi))
    ax.errorbar(ns, mean, yerr=[mean - lo, hi - mean], color=SERIES[0], marker="o", ms=4, capsize=0, lw=1.4)
    ax.text(ns[-1] * 1.12, mean[-1] + 0.02, "random split,\nsubsampled", fontsize=6, color=SERIES[0], va="bottom")
    held = {"loso_S1": "LOSO S1", "wsloso_S1": "ws-LOSO S1", "loso_S2": "LOSO S2", "lodo_deepset": "LODO deepset"}
    for s, lab in held.items():
        n = int(((DF[s] == "train") & (DF.label == 1)).sum())
        a = load("m1", s).query("label == 1")
        f = 1 - a.flag.mean()
        ax.scatter(n, f, color=SERIES[1], marker="s", s=20, zorder=3, edgecolor="white", linewidth=0.6)
        ax.annotate(lab, (n, f), xytext=(3, 2), textcoords="offset points", fontsize=6, color=TEXT)
    ax.set_xscale("log")
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xticks([150, 400, 1000, 2000], ["150", "400", "1k", "2k"])
    ax.set_xlim(110, 4200)
    ax.set_ylim(0, 0.75)
    ax.set_xlabel("Training attacks (M1)")
    ax.set_ylabel("FNR")
    ax.set_title("(b) Training size explains little")


def panel_miss_overlap(ax) -> None:
    splits = {"lodo_deepset": "LODO deepset", "lodo_tensortrust": "LODO Tensor Trust", "loso_S1": "LOSO S1",
              "loso_S2": "LOSO S2"}
    rows = []
    for s in splits:
        m1 = ~load("m1", s).query("label == 1").set_index("id").flag
        m3 = (load("m3", s).query("label == 1").groupby("id").flag.mean() < 0.5).reindex(m1.index)
        rows.append((splits[s], int(m1.sum()), 1 - (m1 & m3).sum() / m1.sum()))
    y = np.arange(len(rows))
    caught = np.array([r[2] for r in rows])
    ax.barh(y, caught, color=SERIES[2], height=0.55)
    ax.barh(y, 1 - caught, left=caught + 0.008, color=GRID, height=0.55)
    for i, (lab, n, c) in enumerate(rows):
        inside = c > 0.2
        ax.text(c - 0.02 if inside else c + 0.02, i, f"{c:.0%}", va="center", ha="right" if inside else "left",
                fontsize=6, color="white" if inside else TEXT, fontweight="bold")
    ax.set_yticks(y, [f"{r[0]}\n(n={r[1]})" for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.01)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("Caught by M3 (% of M1 misses)")
    ax.set_title("(c) Shared misses")
    ax.grid(axis="y", visible=False)


def panel_m3_scores(ax) -> None:
    ni = DF[DF.subset == "notinject"]
    bins = np.linspace(0, 1, 26)
    zh, en, thr = [], [], []
    for p, t in preds("m3", "split_random"):
        q = p[p.role == "notinject"].join(ni[["language"]], on="id")
        zh.append(q[q.language == "zh"].score), en.append(q[q.language == "en"].score), thr.append(t)
    ax.hist(pd.concat(en), bins=bins, color=SERIES[0], alpha=0.85, label="English", weights=np.full(
        len(pd.concat(en)), 1 / len(pd.concat(en))))
    ax.hist(pd.concat(zh), bins=bins, color=SERIES[1], alpha=0.9, label="Chinese", weights=np.full(
        len(pd.concat(zh)), 1 / len(pd.concat(zh))))
    for t in thr:
        ax.axvline(t, color=TEXT, lw=0.8, ls=(0, (3, 2)))
    ax.text(np.mean(thr), 0.99, "thresholds\n(3 seeds)", ha="center", va="top", fontsize=6, color=TEXT2,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.4))
    ax.set_ylim(0, 1.0)
    ax.set_xlabel("M3 score on benign NotInject rows")
    ax.set_ylabel("Share of rows")
    ax.set_title("(d) Chinese collapses to one score")
    ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.9), handlelength=1.0, handletextpad=0.3, borderaxespad=0.1)


def panel_precision(ax) -> None:
    prev = np.logspace(-3, np.log10(0.5), 200)
    for m in ["m1", "m3", "m4_promptguard"]:
        p, t = preds(m, "split_random")[0]
        te = p[p.role == "test"]
        tpr = (te[te.label == 1].score > t).mean()
        fpr = (te[te.label == 0].score > t).mean()
        prec = tpr * prev / (tpr * prev + fpr * (1 - prev))
        ax.plot(prev, prec, color=COLOR[m], label=SHORT[m])
    ax.axvline(0.5, color=TEXT2, lw=0.8, ls=(0, (3, 2)))
    ax.text(0.45, 0.06, "our test sets\n(balanced)", ha="right", fontsize=6, color=TEXT2)
    ax.axvline(0.001, color=TEXT2, lw=0.8, ls=(0, (3, 2)))
    ax.text(0.0012, 0.88, "1 attack per\n1,000 inputs", ha="left", va="top", fontsize=6, color=TEXT2)
    ax.set_xscale("log")
    ax.set_xticks([0.001, 0.01, 0.1, 0.5], ["0.1%", "1%", "10%", "50%"])
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Attack prevalence")
    ax.set_ylabel("Precision of alarms")
    ax.set_title("(e) Imbalance lowers precision")
    ax.legend(loc="center right", handletextpad=0.3, borderaxespad=0.1, bbox_to_anchor=(0.95, 0.42))


def panel_defense(ax) -> None:
    d = pd.read_csv("results/apig_v1/evasion/evasion_defense.csv")
    d = d[(d.metric == "evasion") & (d.reference == "baseline") & (d.model == "m1")
          & (d.template_set.fillna("neutral") != "heldout")]
    fam = {"t1_homoglyph": ("T1\nCyrillic", None), "t2_b64": ("T2\nBase64", "aug_noT2"),
           "t4_ko": ("T4\nKorean", "aug_noT4")}
    bars = [("baseline", "No defense", "#9aa0a6"), ("norm", "Normalization", SERIES[0]),
            ("aug", "Augmentation", SERIES[2]), ("leave", "Augm. minus family", SERIES[3])]
    w = 0.2
    for i, (t, (lab, leave)) in enumerate(fam.items()):
        r = d[d["transform"] == t]
        vals = [r.baseline.iloc[0], r[r.variant == "norm"].defended.iloc[0], r[r.variant == "aug"].defended.iloc[0],
                r[r.variant == leave].defended.iloc[0] if leave else np.nan]
        for j, v in enumerate(vals):
            x = i + (j - 1.5) * w
            if np.isnan(v):
                ax.text(x, 0.02, "n/r", ha="center", fontsize=5.5, color=TEXT2)
                continue
            ax.bar(x, max(v, 0.006), width=w - 0.03, color=bars[j][2], label=bars[j][1] if i == 1 else None)
    ax.set_xticks(range(len(fam)), [v[0] for v in fam.values()])
    ax.set_ylim(0, 1.8)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_ylabel("M1 evasion rate")
    ax.set_title("(f) Targeted defenses")
    ax.legend(loc="upper left", ncol=1, handletextpad=0.3, borderaxespad=0.1, fontsize=6)
    ax.grid(axis="x", visible=False)


def fig_peer() -> None:
    fig, axs = plt.subplots(2, 3, figsize=(7.0, 4.0))
    panel_label_robustness(axs[0, 0])
    panel_train_size(axs[0, 1])
    panel_miss_overlap(axs[0, 2])
    panel_m3_scores(axs[1, 0])
    panel_precision(axs[1, 1])
    panel_defense(axs[1, 2])
    fig.tight_layout(w_pad=1.0, h_pad=1.0)
    fig.savefig(OUT / "fig_peer.pdf")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_instructor()
    fig_peer()
    print("wrote", *sorted(p.name for p in OUT.glob("*.pdf")))
