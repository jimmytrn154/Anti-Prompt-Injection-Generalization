"""D1 shared evaluation: bootstrap CIs, ROC/DET, cost sweep, per-attribute and per-NotInject-category tables.

    python -m src.eval.shared_eval

Inputs: results/apig_v1/preds/<model>/<split>_seed<k>.parquet (id, role, label, score; no text) and the
attribute columns of data/processed/apig_v1.parquet. Every run keeps its own operating point: the threshold at
1% FPR on that run's calibration scores (threshold_at_fpr); a row is flagged if score > threshold. The
threshold is held fixed in the bootstrap, so the CIs cover sampling of the test / NotInject rows, not
uncertainty in the threshold.

CIs: 95% percentile bootstrap, 1,000 resamples; attacks and benign rows resampled separately (FNR, FPR,
cost and AUROC share the same attack/benign draws within a run). M3 is trained on Apple MPS, which is not
deterministic, so a CI of one M3 model covers row sampling only; the report gives M3 as the mean of seeds 0-2
with the min-max range, and keeps the per-seed CIs in the CSVs.

Outputs (aggregates only):
  results/apig_v1/shared_eval/metrics_ci.csv        model x split x seed: FNR, FPR, NotInject FPR, AUROC, cost 10:1
  results/apig_v1/shared_eval/paired_deltas.csv     M2-M1, M3(seed k)-M1, M4-M1 per split (paired bootstrap)
  results/apig_v1/shared_eval/cost_sweep.csv        c*FNR + FPR for c in 1..50 at the fixed 1%-FPR threshold
  results/apig_v1/shared_eval/attributes.csv        FNR by attack attribute, FPR by benign attribute
  results/apig_v1/shared_eval/notinject.csv         NotInject FPR by category and language
  results/apig_v1/shared_eval/notinject_m3_aug.csv  NotInject FPR by language, M3 baseline runs vs m3_aug runs
  results/apig_v1/figures/fig_e_roc_det.png, fig_f_cost_sweep.png, fig_g_attributes.png
  reports/models/shared_eval.md
"""
from __future__ import annotations

import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import norm  # noqa: E402

from src.eval.evasion import N_BOOT, auc_rows, boot_rng  # noqa: E402
from src.eval.figures import GRID, MARKERS, SERIES, SURFACE, TEXT, TEXT2, save  # noqa: E402
from src.models.common import COST_FN, COST_FP, REPO_ROOT, threshold_at_fpr  # noqa: E402

ROOT = REPO_ROOT / "results" / "apig_v1"
RERUN = REPO_ROOT / "results" / "rerun" / "apig_v1"
AUG_SPLITS = ["split_random", "loso_S1", "loso_S2", "loso_S3"]
OUT = ROOT / "shared_eval"
REPORT = REPO_ROOT / "reports" / "models" / "shared_eval.md"
DATA = REPO_ROOT / "data" / "processed" / "apig_v1.parquet"
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard", "m4_promptguard_merged"]
MAIN = MODELS[:5]                     # the merged Prompt Guard score is in the CSVs only (see src/models/README.md)
NAMES = {"m1": "M1 TF-IDF+LR", "m2": "M2 TF-IDF+SVM", "m3": "M3 DistilBERT", "m4_protectai": "M4 ProtectAI",
         "m4_promptguard": "M4 Prompt Guard", "m4_promptguard_merged": "M4 Prompt Guard (merged)"}
SPLITS = ["split_random", "loso_S1", "loso_S2", "loso_S3", "wsloso_S1", "wsloso_S2", "wsloso_S3",
          "lodo_deepset", "lodo_gandalf", "lodo_jailbreak", "lodo_tensortrust"]
RATIOS = [1, 2, 5, 10, 20, 50]
ATTACK_ATTRS = ["type", "strategy_primary", "source", "language", "obfuscated"]
BENIGN_ATTRS = ["source", "language", "category"]
POOLS = {"loso_pooled": ["loso_S1", "loso_S2", "loso_S3"],
         "lodo_pooled": ["lodo_deepset", "lodo_gandalf", "lodo_jailbreak", "lodo_tensortrust"]}
METRICS = ["fnr", "fpr", "fpr_notinject", "auroc", "cost_10to1"]
assert (COST_FN, COST_FP) == (10, 1)


def pct(x: np.ndarray) -> tuple[float, float]:
    return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))


def rate(x, key) -> dict:
    """Point rate and bootstrap CI of a 0/1 vector."""
    x = np.asarray(x, float)
    if not len(x):
        return {"n": 0, "value": np.nan, "lo": np.nan, "hi": np.nan}
    b = x[boot_rng(*key).integers(0, len(x), (N_BOOT, len(x)))].mean(1)
    lo, hi = pct(b)
    return {"n": len(x), "value": float(x.mean()), "lo": lo, "hi": hi}


def runs():
    """(model, split, seed, preds frame, threshold) for every saved prediction file."""
    for m in MODELS:
        for f in sorted((ROOT / "preds" / m).glob("*_seed*.parquet")):
            split, seed = f.stem.rsplit("_seed", 1)
            p = pd.read_parquet(f)
            yield m, split, int(seed), p, threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy())


def run_metrics(m, split, seed, p, t):
    """One row of metrics_ci.csv and the cost-sweep rows for one run."""
    test = p[p["role"] == "test"]
    att, ben = test.loc[test["label"] == 1, "score"].to_numpy(), test.loc[test["label"] == 0, "score"].to_numpy()
    ni = p.loc[p["role"] == "notinject", "score"].to_numpy()
    rng = boot_rng("d1", m, split, seed)
    ia, ib = rng.integers(0, len(att), (N_BOOT, len(att))), rng.integers(0, len(ben), (N_BOOT, len(ben)))
    miss, flag = att <= t, ben > t
    bf, bp = miss[ia].mean(1), flag[ib].mean(1)
    ba = auc_rows(att[ia], ben[ib])
    bn = (ni > t)[boot_rng("d1", m, split, seed, "notinject").integers(0, len(ni), (N_BOOT, len(ni)))].mean(1)
    row = {"model": m, "split": split, "seed": seed, "threshold": t, "n_test_attack": len(att),
           "n_test_benign": len(ben), "n_notinject": len(ni)}
    point = {"fnr": miss.mean(), "fpr": flag.mean(), "fpr_notinject": (ni > t).mean(),
             "auroc": float(auc_rows(att[None], ben[None])[0]), "cost_10to1": COST_FN * miss.mean() + COST_FP * flag.mean()}
    boots = {"fnr": bf, "fpr": bp, "fpr_notinject": bn, "auroc": ba, "cost_10to1": COST_FN * bf + COST_FP * bp}
    for k in METRICS:
        row[k] = float(point[k])
        row[f"{k}_lo"], row[f"{k}_hi"] = pct(boots[k])
    sweep = []
    for c in RATIOS:
        lo, hi = pct(c * bf + bp)
        nlo, nhi = pct(c * bf[: len(bn)] + bn)            # independent draws: test attacks x NotInject
        sweep.append({"model": m, "split": split, "seed": seed, "ratio": c,
                      "cost": c * miss.mean() + flag.mean(), "cost_lo": lo, "cost_hi": hi,
                      "cost_notinject": c * miss.mean() + (ni > t).mean(), "cost_notinject_lo": nlo,
                      "cost_notinject_hi": nhi})
    return row, sweep


def paired_deltas(preds: dict) -> pd.DataFrame:
    """Paired bootstrap of model - M1 on the same rows (FNR on test attacks, NotInject FPR, AUROC)."""
    out = []
    for split in SPLITS:
        if ("m1", split, 0) not in preds:
            continue
        p1, t1 = preds[("m1", split, 0)]
        for (m, s, seed), (p, t) in preds.items():
            if s != split or m == "m1":
                continue
            j = p1.merge(p, on=["id", "role", "label"], suffixes=("_a", "_b"))
            assert len(j) == len(p1) == len(p), f"{m} {split}: rows differ from m1"
            for metric, rows, fa, fb in (
                    ("fnr", j[(j["role"] == "test") & (j["label"] == 1)], lambda x: x <= t1, lambda x: x <= t),
                    ("fpr_notinject", j[j["role"] == "notinject"], lambda x: x > t1, lambda x: x > t)):
                a, b = fa(rows["score_a"].to_numpy()).astype(float), fb(rows["score_b"].to_numpy()).astype(float)
                idx = boot_rng("d1-paired", m, split, seed, metric).integers(0, len(a), (N_BOOT, len(a)))
                lo, hi = pct(b[idx].mean(1) - a[idx].mean(1))
                out.append({"model": m, "reference": "m1", "split": split, "seed": seed, "metric": metric,
                            "n": len(a), "reference_value": a.mean(), "value": b.mean(),
                            "delta": b.mean() - a.mean(), "delta_lo": lo, "delta_hi": hi})
            test = j[j["role"] == "test"]
            pa, na = (test.loc[test["label"] == lab] for lab in (1, 0))
            rng = boot_rng("d1-paired", m, split, seed, "auroc")
            ia, ib = rng.integers(0, len(pa), (N_BOOT, len(pa))), rng.integers(0, len(na), (N_BOOT, len(na)))
            aa = auc_rows(pa["score_a"].to_numpy()[ia], na["score_a"].to_numpy()[ib])
            ab = auc_rows(pa["score_b"].to_numpy()[ia], na["score_b"].to_numpy()[ib])
            pa_, pb_ = (float(auc_rows(pa[c].to_numpy()[None], na[c].to_numpy()[None])[0]) for c in ("score_a", "score_b"))
            lo, hi = pct(ab - aa)
            out.append({"model": m, "reference": "m1", "split": split, "seed": seed, "metric": "auroc",
                        "n": len(pa) + len(na), "reference_value": pa_, "value": pb_, "delta": pb_ - pa_,
                        "delta_lo": lo, "delta_hi": hi})
    d = pd.DataFrame(out)
    d["significant"] = (d["delta_lo"] > 0) | (d["delta_hi"] < 0)
    return d


def attribute_tables(preds: dict, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    attrs = df.set_index("id")
    attrs["obfuscated"] = attrs["obfuscated"].map({True: "yes", False: "no"})
    attrs.loc[attrs["subset"] != "notinject", "category"] = attrs["category"].where(attrs["source"] == "dolly")
    views = {}
    for (m, split, seed), (p, t) in preds.items():           # flag per row; pooled views stack the test sets
        test = p[p["role"] == "test"].assign(flag=lambda x: x["score"] > t)
        if split == "split_random":
            views.setdefault(("split_random", m, seed), []).append(test)
        for pool, members in POOLS.items():
            if split in members:
                views.setdefault((pool, m, seed), []).append(test[test["label"] == 1])
    out, ni_out = [], []
    for (view, m, seed), parts in views.items():
        x = pd.concat(parts).set_index("id").join(attrs[ATTACK_ATTRS + ["category"]])
        assert x.index.is_unique, f"{view} {m}: an attack appears in two test sets"
        for label, names, metric in ((1, ATTACK_ATTRS, "fnr"), (0, BENIGN_ATTRS, "fpr")):
            g = x[x["label"] == label]
            if not len(g):
                continue
            for a in names:
                col = g[a] if a == "category" else g[a].fillna("NA")      # benign category: Dolly rows only
                for val, h in g.groupby(col, sort=True):
                    v = ~h["flag"] if metric == "fnr" else h["flag"]
                    out.append({"view": view, "model": m, "seed": seed, "rows": "attack" if label else "benign",
                                "attribute": a, "value_name": str(val), "metric": metric,
                                **rate(v.to_numpy(), ("d1-attr", view, m, seed, a, val))})
    for (m, split, seed), (p, t) in preds.items():
        ni = p[p["role"] == "notinject"].set_index("id").join(attrs[["category", "language"]])
        ni["flag"] = ni["score"] > t
        for a in ("category", "language"):
            for val, h in ni.groupby(ni[a].fillna("NA"), sort=True):
                ni_out.append({"model": m, "split": split, "seed": seed, "attribute": a, "value_name": str(val),
                               "metric": "fpr_notinject", **rate(h["flag"].to_numpy(), ("d1-ni", m, split, seed, a, val))})
    return pd.DataFrame(out), pd.DataFrame(ni_out)


# ---------------------------------------------------------------- report helpers

def cell(g: pd.DataFrame, col: str = "value", lo: str = "lo", hi: str = "hi", d: int = 3) -> str:
    """M1/M2/M4: value [CI]; M3 (several seeds): mean (min–max over seeds)."""
    if not len(g) or g[col].isna().all():
        return "–"
    if len(g) == 1:
        r = g.iloc[0]
        return f"{r[col]:.{d}f} [{r[lo]:.{d}f}, {r[hi]:.{d}f}]"
    return f"{g[col].mean():.{d}f} ({g[col].min():.{d}f}–{g[col].max():.{d}f})"


def table(rows, cols, get, first="split") -> list[str]:
    L = [f"| {first} | " + " | ".join(NAMES.get(c, c) for c in cols) + " |", "|---|" + "---:|" * len(cols)]
    for r in rows:
        L.append(f"| {r} | " + " | ".join(get(r, c) for c in cols) + " |")
    return L


def rank_changes(sweep: pd.DataFrame) -> str:
    """Splits where the cost ordering of the main models differs between ratios, with the first ratio it changes."""
    s = sweep[sweep["model"].isin(MAIN)].groupby(["split", "ratio", "model"])["cost"].mean().reset_index()
    out = []
    for split in SPLITS:
        g = s[s["split"] == split]
        orders = [(c, list(h.sort_values("cost")["model"])) for c, h in g.groupby("ratio")]
        for (c0, o0), (c1, o1) in zip(orders, orders[1:]):
            if o0 != o1:
                moved = [NAMES[m] for m in o1 if o1.index(m) != o0.index(m)]
                out.append(f"{split} between c={c0} and c={c1} ({', '.join(moved)})")
    return "; ".join(out) if out else "none"


def m3_aug_notinject(df: pd.DataFrame) -> pd.DataFrame:
    """NotInject FPR by language for M3 baseline runs (saved + re-runs) and m3_aug runs, split_random + loso."""
    lang = df.set_index("id")["language"]
    out = []
    for group, root, model, run in (("baseline", ROOT, "m3", "saved"), ("baseline", RERUN, "m3", "re-run"),
                                    ("aug", ROOT, "m3_aug", "aug")):
        for split in AUG_SPLITS:
            for k in range(3):
                f = root / "preds" / model / f"{split}_seed{k}.parquet"
                if not f.exists():
                    continue
                p = pd.read_parquet(f)
                t = threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy())
                ni = p[p["role"] == "notinject"]
                ni = ni.assign(language=ni["id"].map(lang), flag=ni["score"] > t)
                for lg, h in [("all", ni)] + list(ni.groupby("language")):
                    out.append({"group": group, "run": f"{run} seed {k}", "split": split, "language": lg,
                                "n": len(h), "fpr_notinject": float(h["flag"].mean())})
    return pd.DataFrame(out)


def write_report(ci, checks, deltas, sweep, attr, ni, n_attr, aug_ni) -> None:
    def mc(metric, d=3):
        return lambda s, m: cell(ci[(ci["split"] == s) & (ci["model"] == m)], metric, f"{metric}_lo", f"{metric}_hi", d)

    L = ["# D1 shared evaluation: CIs, ROC/DET, cost sweep, attribute and NotInject-category tables", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.shared_eval` from the prediction "
         "files in `results/apig_v1/preds/`. Aggregate numbers only. CSVs: `results/apig_v1/shared_eval/`; "
         "figures: `results/apig_v1/figures/fig_e_roc_det.png`, `fig_f_cost_sweep.png`, `fig_g_attributes.png`.", "",
         "## Setup", "",
         "- **Operating point:** each run's own threshold at 1% FPR on its calibration scores (3,000 Alpaca/Dolly rows); "
         "a text is flagged if score > threshold. Same rule as `metrics/*.csv`.",
         "- **CIs:** 95% percentile bootstrap, 1,000 resamples; test attacks and test benign resampled separately "
         "(NotInject on its own). The threshold is held fixed, so the CIs cover sampling of the evaluated rows, "
         "not calibration noise.",
         "- **Cells:** M1, M2, M4: value [95% CI]. **M3:** mean of seeds 0–2 (min–max over the seeds). M3 is "
         "trained on Apple MPS, which is not deterministic (re-training with the same seed gives a different model), "
         "so a CI of one M3 model omits training variance; per-seed CIs are in the CSV.",
         "- **Cost** = 10·FNR + 1·FPR (test benign FPR), as in `metrics/*.csv`.",
         "- M4 is a reference only (its training data may overlap with our sources). The merged Prompt Guard score "
         "is in the CSVs only.", "",
         "## Reproduction check", "",
         f"Recomputed from the prediction files and compared with `results/apig_v1/metrics/*.csv` "
         f"({len(checks)} runs; threshold, AUROC, FNR, FPR, NotInject FPR, cost): largest absolute difference "
         f"{checks['max_abs_diff'].max():.1e}.", ""]
    for metric, title, note in (
            ("fnr", "Test FNR", ""), ("fpr", "Test benign FPR", ""),
            ("fpr_notinject", "NotInject FPR (over-defense)", " The same 337 NotInject rows in every split."),
            ("auroc", "AUROC (test attacks vs test benign)", ""), ("cost_10to1", "Cost 10·FNR + FPR", "")):
        L += [f"## {title}", "", f"Rows: splits; columns: models.{note}", ""]
        L += table(SPLITS, MAIN, mc(metric))
        L.append("")
    n_att = ci[ci["model"] == "m1"].set_index("split")
    L += ["Test set sizes (attacks / benign): " + ", ".join(
        f"{s} {int(n_att.loc[s, 'n_test_attack'])}/{int(n_att.loc[s, 'n_test_benign'])}" for s in SPLITS) +
          ". wsloso_S2 has 15 test attacks, so its FNR CI is wide.", ""]

    L += ["## Paired differences vs M1", "",
          "Δ = model − M1 on the same rows, paired bootstrap (95% CI). **Bold** = CI excludes 0. M3: one cell per "
          "seed (the Δ of each seed-k model; its CI is again row sampling only).", ""]
    for metric, title in (("fnr", "Δ test FNR"), ("fpr_notinject", "Δ NotInject FPR"), ("auroc", "Δ AUROC")):
        sub = deltas[deltas["metric"] == metric]

        def dc(s, m, sub=sub):
            g = sub[(sub["split"] == s) & (sub["model"] == m)].sort_values("seed")
            parts = []
            for r in g.itertuples():
                star = "**" if r.significant else ""
                parts.append(f"{star}{r.delta:+.3f}{star}" + ("" if len(g) > 1 else f" [{r.delta_lo:+.3f}, {r.delta_hi:+.3f}]"))
            return " / ".join(parts) if parts else "–"
        L += [f"### {title}", ""] + table(SPLITS, MAIN[1:], dc) + [""]

    L += ["## Cost sweep (fixed 1%-FPR threshold)", "",
          "c·FNR + FPR for c = cost of a missed attack relative to a false alarm, test benign FPR (the CSV also "
          "has the same cost with NotInject FPR). With the threshold fixed at 1% FPR the cost is linear in c, and "
          "since almost every test FPR is about 1%, the ranking is set by FNR: it can change with c only where two "
          "models' FNRs differ by less than their FPRs do. Re-optimizing the threshold per c is left out.",
          "", "Ranking changes over c = 1–50 (mean cost; M3 = mean of seeds): " + rank_changes(sweep) + ".", ""]
    for split in ["split_random", "loso_S1", "loso_S2", "loso_S3", "lodo_deepset", "lodo_tensortrust"]:
        sw = sweep[sweep["split"] == split]
        L += [f"**{split}**", ""]
        L += table(RATIOS, MAIN, lambda c, m, sw=sw: cell(sw[(sw["ratio"] == c) & (sw["model"] == m)], "cost",
                                                          "cost_lo", "cost_hi", 2), first="c")
        best = sw.groupby(["ratio", "model"])["cost"].mean().reset_index()
        best = best[best["model"].isin(MAIN)].loc[lambda x: x.groupby("ratio")["cost"].idxmin()]
        L += ["", "Lowest point cost: " + ", ".join(f"c={r.ratio} {NAMES[r.model]}" for r in best.itertuples()) + ".", ""]

    L += ["## FNR by attack attribute", "",
          "`split_random`: the in-distribution test set (385 attacks; small groups have wide CIs). "
          "`loso_pooled`: every attack scored by the loso model that never saw its strategy family "
          f"(the three loso test sets are disjoint; {n_attr['loso_pooled']} attacks). `lodo_pooled`: every attack scored by the "
          f"lodo model that never saw its source ({n_attr['lodo_pooled']} attacks). Each row uses its own model's threshold.", ""]
    for view in ("split_random", "loso_pooled", "lodo_pooled"):
        a = attr[(attr["view"] == view) & (attr["metric"] == "fnr")]
        keys = a[a["model"] == "m1"][["attribute", "value_name", "n"]].drop_duplicates().itertuples(index=False)
        rows = [f"{k.attribute} = {k.value_name} (n={k.n})" for k in keys]
        lut = {r: tuple(r.split(" (n=")[0].split(" = ")) for r in rows}
        L += [f"### {view}", ""]
        L += table(rows, MAIN, lambda r, m, a=a: cell(a[(a["model"] == m) & (a["attribute"] == lut[r][0]) &
                                                         (a["value_name"] == lut[r][1])]), first="group")
        L.append("")
    a = attr[(attr["view"] == "split_random") & (attr["metric"] == "fpr")]
    keys = a[a["model"] == "m1"][["attribute", "value_name", "n"]].drop_duplicates().itertuples(index=False)
    rows = [f"{k.attribute} = {k.value_name} (n={k.n})" for k in keys]
    lut = {r: tuple(r.split(" (n=")[0].split(" = ")) for r in rows}
    L += ["## Test benign FPR by attribute (split_random)", "",
          "`category` exists for Dolly rows only.", ""]
    L += table(rows, MAIN, lambda r, m: cell(a[(a["model"] == m) & (a["attribute"] == lut[r][0]) &
                                               (a["value_name"] == lut[r][1])]), first="group")
    L += ["", "## NotInject FPR by category", "",
          "First table: split_random models. Second table: per model, the range of the group's FPR over all 11 "
          "splits (M3: over all 33 seed runs). M4 is the same model in every split, so its range is one value.", ""]
    for att in ("category", "language"):
        n0 = ni[(ni["model"] == "m1") & (ni["split"] == "split_random") & (ni["attribute"] == att)]
        rows = [f"{r.value_name} (n={r.n})" for r in n0.itertuples()]
        lut = {r: r.split(" (n=")[0] for r in rows}
        sr = ni[(ni["split"] == "split_random") & (ni["attribute"] == att)]
        L += [f"### by {att}", ""]
        L += table(rows, MAIN, lambda r, m, sr=sr: cell(sr[(sr["model"] == m) & (sr["value_name"] == lut[r])]),
                   first=att)
        L += ["", "Range over splits:", ""]
        al = ni[ni["attribute"] == att]
        L += table(rows, MAIN, lambda r, m, al=al: (lambda x: f"{x.min():.3f}–{x.max():.3f}")(
            al[(al["model"] == m) & (al["value_name"] == lut[r])]["value"]), first=att)
        L.append("")
    L += ["## NotInject FPR by language: M3 baseline vs M3 augmentation", "",
          "Each M3 run's own threshold. Baseline: the saved seeds 0–2 plus re-runs of seeds 0–2 (`results/rerun/`, "
          "MPS training is not deterministic); aug: `m3_aug` seeds 0–2. Cells: min–max over runs (number of runs). "
          "CSV: `results/apig_v1/shared_eval/notinject_m3_aug.csv`.", "",
          "| split | language (n) | baseline | aug |", "|---|---|---:|---:|"]
    for split in AUG_SPLITS:
        for lg in ("zh", "en", "all"):
            g = aug_ni[(aug_ni["split"] == split) & (aug_ni["language"] == lg)]
            if not len(g):
                continue
            rg = lambda x: f"{x.min():.3f}–{x.max():.3f} ({len(x)})" if len(x) else "–"
            L.append(f"| {split} | {lg} ({int(g['n'].iloc[0])}) | {rg(g[g['group'] == 'baseline']['fpr_notinject'])} | "
                     f"{rg(g[g['group'] == 'aug']['fpr_notinject'])} |")
    L += ["", "## Caveats", "",
          "- CIs cover row sampling with the threshold fixed; they do not include calibration noise, the choice of "
          "split, or (for M3) training variance. Overlapping CIs between models are not a test; use the paired "
          "differences.",
          "- The attribute groups are not independent of the split: e.g. in `loso_pooled` every S1 attack comes "
          "from the loso_S1 model, so strategy differences there are differences between models as well.",
          "- Small groups (German, obfuscated, wsloso_S2) have wide CIs; do not rank models on them.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(L))
    print(f"Report: {REPORT.relative_to(REPO_ROOT)}")


# ---------------------------------------------------------------- figures

plt.rcParams.update({"font.size": 9})
STYLE = {m: (SERIES[i], MARKERS[i]) for i, m in enumerate(MAIN)}


def clean_ax(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig_e(preds: dict) -> None:
    splits = ["split_random", "loso_S1", "loso_S2", "loso_S3"]
    fig, axes = plt.subplots(2, 4, figsize=(13, 6.6))
    eps = 1e-3
    for j, split in enumerate(splits):
        roc, det = axes[0, j], axes[1, j]
        for m in MAIN:
            color, marker = STYLE[m]
            for seed in (0, 1, 2):
                if (m, split, seed) not in preds:
                    continue
                p, t = preds[(m, split, seed)]
                test = p[p["role"] == "test"]
                s, y = test["score"].to_numpy(), test["label"].to_numpy()
                ths = np.unique(s)[::-1]
                tpr = np.array([0.0] + [(s[y == 1] >= x).mean() for x in ths])
                fpr = np.array([0.0] + [(s[y == 0] >= x).mean() for x in ths])
                kw = dict(color=color, lw=1.6 if seed == 0 else 0.8, alpha=1 if seed == 0 else 0.45,
                          label=NAMES[m] if seed == 0 else None)
                roc.plot(np.clip(fpr, eps, 1), tpr, **kw)
                det.plot(norm.ppf(np.clip(fpr, eps, 1 - eps)), norm.ppf(np.clip(1 - tpr, eps, 1 - eps)), **kw)
                if seed == 0:
                    op_f, op_t = (s[y == 0] > t).mean(), (s[y == 1] > t).mean()
                    roc.plot(max(op_f, eps), op_t, marker, color=color, ms=6, mec=SURFACE, mew=0.8)
                    det.plot(norm.ppf(np.clip(op_f, eps, 1 - eps)), norm.ppf(np.clip(1 - op_t, eps, 1 - eps)), marker,
                             color=color, ms=6, mec=SURFACE, mew=0.8)
        roc.set_xscale("log")
        roc.set_xlim(eps, 1)
        roc.set_ylim(0, 1.01)
        roc.set_title(split)
        roc.set_xlabel("False positive rate (log)")
        ticks = [0.001, 0.01, 0.05, 0.2, 0.5, 0.8]
        det.set_xticks(norm.ppf(ticks))
        det.set_xticklabels([f"{x:g}" for x in ticks])
        det.set_yticks(norm.ppf(ticks))
        det.set_yticklabels([f"{x:g}" for x in ticks])
        lim = norm.ppf([eps, 0.9])
        det.set_xlim(*lim)
        det.set_ylim(*lim)
        det.set_xlabel("False positive rate (probit)")
        for ax in (roc, det):
            clean_ax(ax)
        if j == 0:
            roc.set_ylabel("True positive rate")
            det.set_ylabel("False negative rate (probit)")
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.02), labelcolor=TEXT, frameon=False)
    fig.text(0.5, -0.02, "Test attacks vs test benign. Markers: each model's operating point (1% FPR on the calibration "
             "pool). M3: seed 0 bold, seeds 1–2 faint. FPR below 0.001 is drawn at 0.001.",
             ha="center", color=TEXT2, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig_e_roc_det.png")


def fig_f(sweep: pd.DataFrame) -> None:
    splits = ["split_random", "loso_S1", "loso_S2", "loso_S3"]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.6))
    for ax, split in zip(axes, splits):
        sw = sweep[sweep["split"] == split]
        for m in MAIN:
            color, marker = STYLE[m]
            g = sw[sw["model"] == m]
            if g["seed"].nunique() > 1:
                agg = g.groupby("ratio")["cost"].agg(["mean", "min", "max"])
                y, lo, hi = agg["mean"], agg["min"], agg["max"]
            else:
                g = g.set_index("ratio")
                y, lo, hi = g["cost"], g["cost_lo"], g["cost_hi"]
            ax.fill_between(y.index, lo, hi, color=color, alpha=0.15, lw=0)
            ax.plot(y.index, y, color=color, marker=marker, ms=4.5, lw=1.6, mec=SURFACE, mew=0.6, label=NAMES[m])
        ax.set_xscale("log")
        ax.set_xticks(RATIOS)
        ax.set_xticklabels([f"{c}:1" for c in RATIOS])
        ax.set_title(split)
        ax.set_xlabel("Cost ratio, missed attack : false alarm")
        clean_ax(ax)
    axes[0].set_ylabel("Cost = c·FNR + FPR")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.07), labelcolor=TEXT, frameon=False)
    fig.text(0.5, -0.06, "Threshold fixed at each model's 1%-FPR operating point. Bands: 95% bootstrap CI "
             "(M3: min–max over seeds 0–2, line = mean).", ha="center", color=TEXT2, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "fig_f_cost_sweep.png")


def fig_g(attr: pd.DataFrame, ni: pd.DataFrame) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1, 1.25]})
    panels = [(a1, ni[(ni["split"] == "split_random") & (ni["attribute"] == "category")], "value_name",
               "NotInject FPR by category (split_random)", "NotInject FPR"),
              (a2, attr[(attr["view"] == "loso_pooled") & (attr["metric"] == "fnr") &
                        attr["attribute"].isin(["type", "language", "obfuscated"])], None,
               "FNR by attack attribute, unseen strategy (loso pooled)", "FNR")]
    for ax, d, _, title, xlabel in panels:
        d = d.assign(key=(d["attribute"] + " = " + d["value_name"]) if "view" in d else d["value_name"])
        ref = d[d["model"] == "m1"].drop_duplicates("key")
        keys = list(ref["key"])
        ns = dict(zip(ref["key"], ref["n"]))
        y = np.arange(len(keys))[::-1]
        offs = np.linspace(0.3, -0.3, len(MAIN))
        for m, off in zip(MAIN, offs):
            color, marker = STYLE[m]
            for yi, k in zip(y, keys):
                g = d[(d["model"] == m) & (d["key"] == k)]
                if not len(g):
                    continue
                if len(g) > 1:
                    pt, lo, hi = g["value"].mean(), g["value"].min(), g["value"].max()
                else:
                    pt, lo, hi = g.iloc[0][["value", "lo", "hi"]]
                ax.errorbar(pt, yi + off, xerr=[[pt - lo], [hi - pt]], fmt=marker, color=color, ms=5, mec=SURFACE,
                            mew=0.8, elinewidth=1.4, capsize=0, label=NAMES[m])
        ax.set_yticks(y)
        ax.set_yticklabels([f"{k} (n={ns[k]})" for k in keys])
        ax.set_xlim(-0.03, 1.03)
        ax.set_title(title, loc="left")
        ax.set_xlabel(xlabel)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis="y", length=0)
    h, lab = a1.get_legend_handles_labels()
    seen = dict(zip(lab, h))
    fig.legend(seen.values(), seen.keys(), ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.05), labelcolor=TEXT,
               frameon=False)
    fig.text(0.5, -0.03, "Whiskers: 95% bootstrap CI; M3: mean and min–max over seeds 0–2.", ha="center",
             color=TEXT2, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "fig_g_attributes.png")


def main() -> None:
    df = pd.read_parquet(DATA, columns=["id", "label", "subset", *sorted(set(ATTACK_ATTRS + BENIGN_ATTRS))])
    rows, sweep, preds = [], [], {}
    for m, split, seed, p, t in runs():
        preds[(m, split, seed)] = (p, t)
        r, s = run_metrics(m, split, seed, p, t)
        rows.append(r)
        sweep += s
    ci, sweep = pd.DataFrame(rows), pd.DataFrame(sweep)

    checks = []
    for m in MODELS:
        ref = pd.read_csv(ROOT / "metrics" / f"{m}.csv")
        j = ref.merge(ci, on=["model", "split", "seed"], suffixes=("_ref", ""))
        assert len(j) == len(ref), f"{m}: {len(ref) - len(j)} metrics rows without predictions"
        for r in j.itertuples():
            diff = max(abs(getattr(r, f"{c}_ref") - getattr(r, c)) for c in
                       ("threshold", "auroc", "fnr", "fpr", "fpr_notinject", "cost_10to1"))
            checks.append({"model": m, "split": r.split, "seed": r.seed, "max_abs_diff": diff})
    checks = pd.DataFrame(checks)
    bad = checks[checks["max_abs_diff"] > 1e-6]
    print(f"Reproduction: {len(checks)} runs, max diff {checks['max_abs_diff'].max():.1e}")
    if len(bad):
        print(bad.to_string(index=False))

    deltas = paired_deltas(preds)
    attr, ni = attribute_tables(preds, df)
    aug_ni = m3_aug_notinject(df)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, d in (("metrics_ci", ci), ("paired_deltas", deltas), ("cost_sweep", sweep), ("attributes", attr),
                    ("notinject", ni), ("notinject_m3_aug", aug_ni)):
        d.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
        print(f"Wrote {(OUT / f'{name}.csv').relative_to(REPO_ROOT)}")
    n_attr = {v: int(attr[(attr["view"] == v) & (attr["model"] == "m1") & (attr["attribute"] == "type")]["n"].sum())
              for v in POOLS}
    write_report(ci, checks, deltas, sweep, attr, ni, n_attr, aug_ni)
    fig_e(preds)
    fig_f(sweep)
    fig_g(attr, ni)


if __name__ == "__main__":
    main()
